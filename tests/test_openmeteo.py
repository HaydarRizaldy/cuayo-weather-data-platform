"""Open-Meteo collector: window/watermark logic, parsing, revisions, F6 (killed run)."""

from __future__ import annotations

import copy
from datetime import UTC, date, datetime

import httpx
import pytest
import respx

from ingestion import openmeteo
from ingestion.config import Location
from ingestion.openmeteo import ARCHIVE_URL, OpenMeteoError, parse_hourly, window

JAKARTA = Location("31.71.03.1001", "Kemayoran", "Jakarta Pusat", "Asia/Jakarta", -6.16, 106.85)
MEDAN = Location("12.71.01.1001", "Pasar Baru", "Medan", "Asia/Jakarta", 3.58, 98.68)
TODAY = date(2026, 12, 17)
QUIET = {"sleep": lambda s: None}


def test_window_first_run_backfills():
    assert window(None, TODAY, 365) == (date(2025, 12, 17), date(2026, 12, 16))


def test_window_rechecks_last_seven_days():
    wm = datetime(2026, 12, 15, 23, tzinfo=UTC)
    assert window(wm, TODAY, 365) == (date(2026, 12, 8), date(2026, 12, 16))


def test_parse_recorded_payload(openmeteo_payload):
    rows = parse_hourly(openmeteo_payload)
    assert rows and rows[0][0] == datetime(2026, 12, 1, 0, tzinfo=UTC)
    assert len(rows[0]) == 1 + len(openmeteo.VARIABLES)


def test_parse_drops_all_null_hours(openmeteo_payload):
    p = copy.deepcopy(openmeteo_payload)
    for v in openmeteo.VARIABLES:
        p["hourly"][v][-1] = None
    assert len(parse_hourly(p)) == len(parse_hourly(openmeteo_payload)) - 1


def test_parse_rejects_missing_variable(openmeteo_payload):
    del openmeteo_payload["hourly"]["precipitation"]
    with pytest.raises(OpenMeteoError):
        parse_hourly(openmeteo_payload)


def _count(conn, table):
    return conn.execute(f"select count(*) from {table}").fetchone()[0]


@pytest.mark.db
@respx.mock
def test_revised_values_are_updated_not_duplicated(db, openmeteo_payload):
    revised = copy.deepcopy(openmeteo_payload)
    revised["hourly"]["temperature_2m"][0] += 0.5
    respx.get(ARCHIVE_URL).mock(
        side_effect=[httpx.Response(200, json=openmeteo_payload), httpx.Response(200, json=revised)]
    )
    with httpx.Client() as c:
        openmeteo.run(db, c, [JAKARTA], today=TODAY, backfill_days=16, **QUIET)
        n = _count(db, "raw.openmeteo_hourly")
        s = openmeteo.run(db, c, [JAKARTA], today=TODAY, backfill_days=16, **QUIET)
    assert _count(db, "raw.openmeteo_hourly") == n
    assert s.statuses[JAKARTA.adm4] == "success"
    changed = db.execute(
        "select count(*) from raw.openmeteo_hourly where updated_at > first_loaded_at"
    ).fetchone()[0]
    assert changed == 1


@pytest.mark.db
@respx.mock
def test_same_data_twice_changes_nothing(db, openmeteo_payload):
    respx.get(ARCHIVE_URL).mock(return_value=httpx.Response(200, json=openmeteo_payload))
    with httpx.Client() as c:
        openmeteo.run(db, c, [JAKARTA], today=TODAY, backfill_days=16, **QUIET)
        s = openmeteo.run(db, c, [JAKARTA], today=TODAY, backfill_days=16, **QUIET)
    assert s.statuses[JAKARTA.adm4] == "unchanged"
    assert _count(db, "raw.openmeteo_response") == 2  # second window is narrower → own row


@pytest.mark.db
@respx.mock
def test_f6_killed_run_is_safe_to_rerun(db, openmeteo_payload, monkeypatch):
    respx.get(ARCHIVE_URL).mock(return_value=httpx.Response(200, json=openmeteo_payload))
    real = openmeteo.collect_location
    calls = {"n": 0}

    def dies_on_second(*a, **k):
        calls["n"] += 1
        if calls["n"] == 2:
            raise KeyboardInterrupt("runner killed")
        return real(*a, **k)

    monkeypatch.setattr(openmeteo, "collect_location", dies_on_second)
    with httpx.Client() as c, pytest.raises(KeyboardInterrupt):
        openmeteo.run(db, c, [JAKARTA, MEDAN], today=TODAY, backfill_days=16, **QUIET)
    db.rollback()
    loaded = {r[0] for r in db.execute("select distinct adm4 from raw.openmeteo_hourly")}
    assert loaded == {JAKARTA.adm4}

    monkeypatch.undo()
    with httpx.Client() as c:
        s = openmeteo.run(db, c, [JAKARTA, MEDAN], today=TODAY, backfill_days=16, **QUIET)
    assert s.statuses == {JAKARTA.adm4: "unchanged", MEDAN.adm4: "success"}
    per_loc = db.execute(
        "select adm4, count(*) from raw.openmeteo_hourly group by 1 order by 1"
    ).fetchall()
    assert per_loc[0][1] == per_loc[1][1]  # both complete, no duplicates
