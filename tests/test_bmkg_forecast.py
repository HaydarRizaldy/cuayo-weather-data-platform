"""Tests for the BMKG collector: parsing, retries (F1/F2), quarantine (F3),
mid-load failure (F5) and idempotency (F8)."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime

import httpx
import pytest
import respx

from ingestion import bmkg_forecast
from ingestion.config import BMKG_FORECAST_URL, Location
from ingestion.http import FetchError, fetch, make_client
from ingestion.models import ForecastPayload

URL = BMKG_FORECAST_URL.format(adm4="31.71.03.1001")
JAKARTA = Location("31.71.03.1001", "Kemayoran", "Jakarta Pusat", "Asia/Jakarta", -6.16, 106.85)
NO_SLEEP = {"sleep": lambda s: None}


# --- parsing -------------------------------------------------------------------------------


def test_recorded_payload_parses(bmkg_payload):
    p = ForecastPayload.model_validate(bmkg_payload)
    assert p.lokasi.adm4 == "31.71.03.1001"
    assert p.analysis_date == datetime(2026, 12, 17, 0, 0, tzinfo=UTC)
    assert 18 <= len(p.steps) <= 24


def test_extra_fields_are_allowed(bmkg_payload):
    bmkg_payload["data"][0]["cuaca"][0][0]["new_field"] = 1
    ForecastPayload.model_validate(bmkg_payload)


def test_missing_optional_measure_is_null_not_zero(bmkg_payload):
    for day in bmkg_payload["data"][0]["cuaca"]:
        for step in day:
            step.pop("tp")  # BMKG really does this
    p = ForecastPayload.model_validate(bmkg_payload)
    assert all(s.tp is None for s in p.steps)


def test_removed_field_is_rejected(bmkg_payload):
    del bmkg_payload["data"][0]["cuaca"][0][0]["analysis_date"]
    with pytest.raises(ValueError):
        ForecastPayload.model_validate(bmkg_payload)


def test_hash_ignores_key_order(bmkg_payload):
    reordered = json.loads(json.dumps(bmkg_payload, sort_keys=True))
    assert bmkg_forecast.payload_hash(bmkg_payload) == bmkg_forecast.payload_hash(reordered)


# --- F1 / F2: retries ----------------------------------------------------------------------


@respx.mock
def test_f1_retries_5xx_then_succeeds():
    route = respx.get(URL).mock(
        side_effect=[httpx.Response(503), httpx.Response(503), httpx.Response(200, text="{}")]
    )
    with make_client() as c:
        res = fetch(c, URL, **NO_SLEEP)
    assert res.attempts == 3 and route.call_count == 3


@respx.mock
def test_f1_gives_up_after_max_attempts():
    respx.get(URL).mock(side_effect=httpx.ConnectTimeout("timeout"))
    with make_client() as c, pytest.raises(FetchError) as exc:
        fetch(c, URL, **NO_SLEEP)
    assert exc.value.attempts == 3


@respx.mock
def test_f2_honours_retry_after():
    waits: list[float] = []
    respx.get(URL).mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "7"}),
            httpx.Response(200, text="{}"),
        ]
    )
    with make_client() as c:
        fetch(c, URL, sleep=waits.append)
    assert waits == [7.0]


@respx.mock
def test_404_is_not_retried():
    route = respx.get(URL).mock(return_value=httpx.Response(404))
    with make_client() as c, pytest.raises(FetchError):
        fetch(c, URL, **NO_SLEEP)
    assert route.call_count == 1


# --- database-backed: F3, F5, F8 -----------------------------------------------------------


def _count(conn, table: str) -> int:
    return conn.execute(f"select count(*) from {table}").fetchone()[0]


@pytest.mark.db
@respx.mock
def test_f8_running_twice_adds_nothing(db, bmkg_payload):
    respx.get(URL).mock(return_value=httpx.Response(200, json=bmkg_payload))
    with make_client() as c:
        first = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
        second = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    assert first.statuses[JAKARTA.adm4] == "success"
    assert second.statuses[JAKARTA.adm4] == "unchanged"
    assert _count(db, "raw.bmkg_forecast") == 1
    assert _count(db, "raw.bmkg_forecast_step") == len(
        ForecastPayload.model_validate(bmkg_payload).steps
    )
    assert _count(db, "ops.ingestion_run") == 2


@pytest.mark.db
@respx.mock
def test_republished_forecast_is_kept_as_new_version(db, bmkg_payload):
    revised = copy.deepcopy(bmkg_payload)
    revised["data"][0]["cuaca"][0][0]["t"] += 1
    respx.get(URL).mock(
        side_effect=[httpx.Response(200, json=bmkg_payload), httpx.Response(200, json=revised)]
    )
    with make_client() as c:
        bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
        bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    assert _count(db, "raw.bmkg_forecast") == 2


@pytest.mark.db
@respx.mock
def test_f3_schema_change_is_quarantined(db, bmkg_payload):
    broken = copy.deepcopy(bmkg_payload)
    for day in broken["data"][0]["cuaca"]:
        for step in day:
            step["temperature"] = step.pop("t")  # field renamed upstream
    respx.get(URL).mock(return_value=httpx.Response(200, json=broken))
    with make_client() as c:
        s = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    assert s.statuses[JAKARTA.adm4] == "quarantined"
    assert _count(db, "raw.bmkg_forecast") == 0
    assert _count(db, "raw.quarantine") == 1


@pytest.mark.db
@respx.mock
def test_f3_non_json_body_is_quarantined(db):
    respx.get(URL).mock(return_value=httpx.Response(200, text="<html>maintenance</html>"))
    with make_client() as c:
        s = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    assert s.statuses[JAKARTA.adm4] == "quarantined"
    row = db.execute("select payload, raw_text from raw.quarantine").fetchone()
    assert row[0] is None and "maintenance" in row[1]


@pytest.mark.db
@respx.mock
def test_f1_one_location_failing_does_not_stop_others(db, bmkg_payload):
    other = Location("12.71.01.1001", "Pasar Baru", "Medan", "Asia/Jakarta", 3.58, 98.68)
    respx.get(BMKG_FORECAST_URL.format(adm4=other.adm4)).mock(return_value=httpx.Response(503))
    respx.get(URL).mock(return_value=httpx.Response(200, json=bmkg_payload))
    with make_client() as c:
        s = bmkg_forecast.run(db, c, [other, JAKARTA], sleep=lambda x: None)
    assert s.statuses == {other.adm4: "failed", JAKARTA.adm4: "success"}
    assert not s.all_failed


@pytest.mark.db
@respx.mock
def test_f5_failed_insert_leaves_nothing_behind(db, bmkg_payload, monkeypatch):
    respx.get(URL).mock(return_value=httpx.Response(200, json=bmkg_payload))

    def boom(*a, **k):
        raise RuntimeError("db died mid-load")

    monkeypatch.setattr(bmkg_forecast, "_log", boom)  # fails after the forecast insert
    with make_client() as c, pytest.raises(RuntimeError):
        bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    db.rollback()
    assert _count(db, "raw.bmkg_forecast") == 0  # the insert was rolled back with it
    assert _count(db, "raw.bmkg_forecast_step") == 0

    monkeypatch.undo()
    with make_client() as c:
        s = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    assert s.statuses[JAKARTA.adm4] == "success"
    assert _count(db, "raw.bmkg_forecast") == 1


# --- R2: timezones -------------------------------------------------------------------------


def test_steps_are_parsed_as_utc_and_match_bmkg_local_time(bmkg_payload):
    """Stored times are UTC; BMKG's own local clock time must equal UTC converted with the
    location's zone (Jakarta = WIB, UTC+7). dbt repeats this check on every stored row for
    WIB, WITA and WIT (assert_bmkg_local_time_matches_timezone)."""
    from zoneinfo import ZoneInfo

    p = ForecastPayload.model_validate(bmkg_payload)
    zone = ZoneInfo(p.lokasi.timezone)
    for st in p.steps:
        utc = datetime.fromisoformat(st.datetime)
        assert utc.utcoffset().total_seconds() == 0
        assert utc.astimezone(zone).replace(tzinfo=None) == datetime.fromisoformat(
            st.local_datetime
        )


@pytest.mark.parametrize(
    "zone,offset_h",
    [("Asia/Jakarta", 7), ("Asia/Pontianak", 7), ("Asia/Makassar", 8), ("Asia/Jayapura", 9)],
)
def test_indonesian_zones_have_fixed_offsets(zone, offset_h):
    """WIB/WITA/WIT have no daylight saving: the offset is the same in Jan and Jul."""
    from zoneinfo import ZoneInfo

    for month in (1, 7):
        assert (
            datetime(2026, month, 1, tzinfo=ZoneInfo(zone)).utcoffset().total_seconds()
            == offset_h * 3600
        )


def test_migrations_never_target_a_different_database(monkeypatch):
    """Regression: with DATABASE_URL on a dev branch and DATABASE_URL_UNPOOLED on
    production, migrations must go to the dev branch."""
    from ingestion import db

    monkeypatch.setattr("ingestion.config._load_dotenv", lambda *a, **k: None)
    prod_direct = "postgresql://u:p@ep-prod.aws.neon.tech/neondb"
    monkeypatch.setenv("DATABASE_URL_UNPOOLED", prod_direct)
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@ep-dev-pooler.aws.neon.tech/neondb")
    assert db.migration_url() == "postgresql://u:p@ep-dev-pooler.aws.neon.tech/neondb"
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@ep-prod-pooler.aws.neon.tech/neondb")
    assert db.migration_url() == prod_direct


# --- concurrent collection (5 workers, own connection each) ----------------------------------


def test_rate_limiter_caps_starts_per_window():
    from ingestion.http import RateLimiter

    t = {"now": 0.0}
    waits: list[float] = []

    def sleep(s):
        waits.append(s)
        t["now"] += s

    lim = RateLimiter(max_calls=3, window_s=60, clock=lambda: t["now"], sleep=sleep)
    for _ in range(4):
        lim.acquire()
    assert waits and abs(sum(waits) - 60) < 1e-6  # 4th start waited for the window


@pytest.mark.db
@respx.mock
def test_concurrent_run_matches_sequential_semantics(db, bmkg_payload):
    """Workers with their own connections: every location loaded once, a second run adds
    nothing (F8), and one failing location doesn't stop the others (F1)."""
    import os

    from ingestion.db import connect

    other = Location("12.71.01.1001", "Pasar Baru", "Medan", "Asia/Jakarta", 3.58, 98.68)
    bad = Location("13.71.01.1001", "Belakang Pondok", "Padang", "Asia/Jakarta", -0.95, 100.36)
    medan = copy.deepcopy(bmkg_payload)
    medan["lokasi"]["adm4"] = medan["data"][0]["lokasi"]["adm4"] = other.adm4
    respx.get(URL).mock(return_value=httpx.Response(200, json=bmkg_payload))
    respx.get(BMKG_FORECAST_URL.format(adm4=other.adm4)).mock(
        return_value=httpx.Response(200, json=medan)
    )
    respx.get(BMKG_FORECAST_URL.format(adm4=bad.adm4)).mock(return_value=httpx.Response(503))
    factory = lambda: connect(os.environ["TEST_DATABASE_URL"])  # noqa: E731
    with make_client() as c:
        first = bmkg_forecast.run(
            None, c, [JAKARTA, other, bad], workers=3, conn_factory=factory, **NO_SLEEP
        )
        second = bmkg_forecast.run(
            None, c, [JAKARTA, other, bad], workers=3, conn_factory=factory, **NO_SLEEP
        )
    assert first.statuses == {JAKARTA.adm4: "success", other.adm4: "success", bad.adm4: "failed"}
    assert second.statuses[JAKARTA.adm4] == "unchanged"
    assert _count(db, "raw.bmkg_forecast") == 2


@respx.mock
def test_retries_count_against_the_rate_limit():
    """Every attempt takes a limiter slot, so retries during an outage can't exceed the
    per-minute budget."""
    from ingestion.http import RateLimiter

    calls = {"n": 0}

    class Counting(RateLimiter):
        def acquire(self):
            calls["n"] += 1

    respx.get(URL).mock(
        side_effect=[httpx.Response(503), httpx.Response(503), httpx.Response(200, text="{}")]
    )
    with make_client() as c:
        fetch(c, URL, limiter=Counting(), **NO_SLEEP)
    assert calls["n"] == 3


def test_default_budget_stays_under_bmkg_limit():
    """Forecast limiter + earthquake worst case must stay below BMKG's 60 requests/min/IP."""
    from ingestion import earthquake
    from ingestion.http import RateLimiter

    earthquake_worst = len(earthquake.FEEDS) * 3  # 3 attempts per feed
    assert RateLimiter().max_calls + earthquake_worst < 60


# --- the monitored location list ------------------------------------------------------------


def test_active_location_allocation():
    """20 active: 12 Jabodetabek + 8 other cities; retired villages stay in the seed."""
    import csv

    from ingestion.config import LOCATIONS_CSV, load_locations

    rows = list(csv.DictReader(LOCATIONS_CSV.open()))
    active = [r for r in rows if r["is_active"] == "true"]
    assert len(load_locations()) == len(active) == 20
    assert sum(r["in_jabodetabek"] == "true" for r in active) == 12
    assert sum(r["in_national"] == "true" for r in active) == 8
    assert len({r["adm4"] for r in rows}) == len(rows)  # no duplicate codes
    assert len(load_locations(include_inactive=True)) == len(rows)  # history kept
    assert all(r["monitored_until"] for r in rows if r["is_active"] != "true")
