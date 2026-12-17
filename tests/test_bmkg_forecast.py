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
    route = respx.get(BMKG_FORECAST_URL).mock(
        side_effect=[httpx.Response(503), httpx.Response(503), httpx.Response(200, text="{}")]
    )
    with make_client() as c:
        res = fetch(c, BMKG_FORECAST_URL, **NO_SLEEP)
    assert res.attempts == 3 and route.call_count == 3


@respx.mock
def test_f1_gives_up_after_max_attempts():
    respx.get(BMKG_FORECAST_URL).mock(side_effect=httpx.ConnectTimeout("timeout"))
    with make_client() as c, pytest.raises(FetchError) as exc:
        fetch(c, BMKG_FORECAST_URL, **NO_SLEEP)
    assert exc.value.attempts == 3


@respx.mock
def test_f2_honours_retry_after():
    waits: list[float] = []
    respx.get(BMKG_FORECAST_URL).mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "7"}),
            httpx.Response(200, text="{}"),
        ]
    )
    with make_client() as c:
        fetch(c, BMKG_FORECAST_URL, sleep=waits.append)
    assert waits == [7.0]


@respx.mock
def test_404_is_not_retried():
    route = respx.get(BMKG_FORECAST_URL).mock(return_value=httpx.Response(404))
    with make_client() as c, pytest.raises(FetchError):
        fetch(c, BMKG_FORECAST_URL, **NO_SLEEP)
    assert route.call_count == 1


# --- database-backed: F3, F5, F8 -----------------------------------------------------------


def _count(conn, table: str) -> int:
    return conn.execute(f"select count(*) from {table}").fetchone()[0]


@pytest.mark.db
@respx.mock
def test_f8_running_twice_adds_nothing(db, bmkg_payload):
    respx.get(BMKG_FORECAST_URL).mock(return_value=httpx.Response(200, json=bmkg_payload))
    with make_client() as c:
        first = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
        second = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    assert first.statuses[JAKARTA.adm4] == "success"
    assert second.statuses[JAKARTA.adm4] == "unchanged"
    assert _count(db, "raw.bmkg_forecast") == 1
    assert _count(db, "ops.ingestion_run") == 2


@pytest.mark.db
@respx.mock
def test_republished_forecast_is_kept_as_new_version(db, bmkg_payload):
    revised = copy.deepcopy(bmkg_payload)
    revised["data"][0]["cuaca"][0][0]["t"] += 1
    respx.get(BMKG_FORECAST_URL).mock(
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
    respx.get(BMKG_FORECAST_URL).mock(return_value=httpx.Response(200, json=broken))
    with make_client() as c:
        s = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    assert s.statuses[JAKARTA.adm4] == "quarantined"
    assert _count(db, "raw.bmkg_forecast") == 0
    assert _count(db, "raw.quarantine") == 1


@pytest.mark.db
@respx.mock
def test_f3_non_json_body_is_quarantined(db):
    respx.get(BMKG_FORECAST_URL).mock(
        return_value=httpx.Response(200, text="<html>maintenance</html>")
    )
    with make_client() as c:
        s = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    assert s.statuses[JAKARTA.adm4] == "quarantined"
    row = db.execute("select payload, raw_text from raw.quarantine").fetchone()
    assert row[0] is None and "maintenance" in row[1]


@pytest.mark.db
@respx.mock
def test_f1_one_location_failing_does_not_stop_others(db, bmkg_payload):
    other = Location("12.71.01.1001", "Pasar Baru", "Medan", "Asia/Jakarta", 3.58, 98.68)
    respx.get(BMKG_FORECAST_URL, params={"adm4": other.adm4}).mock(return_value=httpx.Response(503))
    respx.get(BMKG_FORECAST_URL, params={"adm4": JAKARTA.adm4}).mock(
        return_value=httpx.Response(200, json=bmkg_payload)
    )
    with make_client() as c:
        s = bmkg_forecast.run(db, c, [other, JAKARTA], sleep=lambda x: None)
    assert s.statuses == {other.adm4: "failed", JAKARTA.adm4: "success"}
    assert not s.all_failed


@pytest.mark.db
@respx.mock
def test_f5_failed_insert_leaves_nothing_behind(db, bmkg_payload, monkeypatch):
    respx.get(BMKG_FORECAST_URL).mock(return_value=httpx.Response(200, json=bmkg_payload))

    def boom(*a, **k):
        raise RuntimeError("db died mid-load")

    monkeypatch.setattr(bmkg_forecast, "_log", boom)  # fails after the forecast insert
    with make_client() as c, pytest.raises(RuntimeError):
        bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    db.rollback()
    assert _count(db, "raw.bmkg_forecast") == 0  # the insert was rolled back with it

    monkeypatch.undo()
    with make_client() as c:
        s = bmkg_forecast.run(db, c, [JAKARTA], **NO_SLEEP)
    assert s.statuses[JAKARTA.adm4] == "success"
    assert _count(db, "raw.bmkg_forecast") == 1
