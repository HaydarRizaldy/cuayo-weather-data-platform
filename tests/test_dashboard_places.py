"""The top-bar search's place list (dashboard/components/places.js) matches the seed."""

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_places_js_matches_active_seed_rows():
    with open(ROOT / "dbt/seeds/locations.csv") as f:
        seed = [r for r in csv.DictReader(f) if r["is_active"] == "true"]
    js = (ROOT / "dashboard/components/places.js").read_text()
    places = json.loads(re.search(r"PLACES = (\[.*?\]);", js, re.S).group(1))
    got = [(p["city"], p["location"]) for p in places]
    assert got == [(r["city"], r["location_name"]) for r in seed]
