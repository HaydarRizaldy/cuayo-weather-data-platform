"""BMKG earthquakes: parsing all three feeds, dedup across feeds and runs, merging of
feed-specific fields, quarantine of a broken feed."""

from __future__ import annotations

import copy
import json
from datetime import UTC, datetime

import httpx
import pytest
import respx

from ingestion import earthquake
from ingestion.earthquake import FEEDS, parse_feed
from tests.conftest import FIXTURES

QUIET = {"sleep": lambda s: None}


def _load(name):
    return json.loads((FIXTURES / "recorded" / f"bmkg_{name}.json").read_text())


@pytest.fixture
def feeds():
    return {
        "latest": _load("autogempa"),
        "m5": _load("gempaterkini"),
        "felt": _load("gempadirasakan"),
    }


def test_parse_all_feeds(feeds):
    latest = parse_feed(feeds["latest"], "latest")
    assert len(latest) == 1 and latest[0]["shakemap"]
    m5 = parse_feed(feeds["m5"], "m5")
    assert len(m5) == 15 and all(r["magnitude"] >= 5 for r in m5)
    felt = parse_feed(feeds["felt"], "felt")
    assert all(r["felt_report"] for r in felt)


def test_times_are_utc_and_depth_is_numeric(feeds):
    r = parse_feed(feeds["m5"], "m5")[0]
    assert r["event_time"].tzinfo is not None and r["event_time"].utcoffset().total_seconds() == 0
    assert isinstance(r["depth_km"], float)


def test_bad_coordinates_are_rejected(feeds):
    bad = copy.deepcopy(feeds["m5"])
    bad["Infogempa"]["gempa"][0]["Coordinates"] = "300,126"
    with pytest.raises(ValueError):
        parse_feed(bad, "m5")


def _mock_all(feeds):
    for name, url in FEEDS.items():
        respx.get(url).mock(return_value=httpx.Response(200, json=feeds[name]))


def _distinct_events(feeds) -> int:
    keys = set()
    for name in FEEDS:
        keys |= {(r["event_time"], r["coordinates"]) for r in parse_feed(feeds[name], name)}
    return len(keys)


@pytest.mark.db
@respx.mock
def test_events_deduplicated_across_feeds_and_runs(db, feeds):
    _mock_all(feeds)
    with httpx.Client() as c:
        first = earthquake.run(db, c, **QUIET)
        second = earthquake.run(db, c, **QUIET)
    n = db.execute("select count(*) from raw.bmkg_earthquake").fetchone()[0]
    assert n == _distinct_events(feeds) == first.new_events
    assert second.new_events == 0 and set(second.statuses.values()) == {"unchanged"}


@pytest.mark.db
@respx.mock
def test_feed_specific_fields_are_merged(db, feeds):
    _mock_all(feeds)
    with httpx.Client() as c:
        earthquake.run(db, c, **QUIET)
    latest = parse_feed(feeds["latest"], "latest")[0]
    row = db.execute(
        "select feeds, felt_report, shakemap from raw.bmkg_earthquake"
        " where event_time = %s and coordinates = %s",
        (latest["event_time"], latest["coordinates"]),
    ).fetchone()
    assert "latest" in row[0] and row[2] == latest["shakemap"]
    multi = db.execute("select count(*) from raw.bmkg_earthquake where cardinality(feeds) > 1")
    assert multi.fetchone()[0] >= 1  # fixtures share events between feeds


@pytest.mark.db
@respx.mock
def test_broken_feed_is_quarantined_others_load(db, feeds):
    broken = copy.deepcopy(feeds)
    broken["felt"] = {"Infogempa": {"unexpected": []}}
    _mock_all(broken)
    with httpx.Client() as c:
        s = earthquake.run(db, c, **QUIET)
    assert s.statuses["felt"] == "quarantined"
    assert s.statuses["m5"] == "success"
    assert db.execute("select count(*) from raw.quarantine").fetchone()[0] == 1


def test_event_time_must_have_offset(feeds):
    bad = copy.deepcopy(feeds["latest"])
    bad["Infogempa"]["gempa"]["DateTime"] = datetime(2026, 12, 1, tzinfo=UTC).strftime(
        "%Y-%m-%dT%H:%M:%S"
    )
    with pytest.raises(ValueError):
        parse_feed(bad, "latest")
