from __future__ import annotations

import httpx
import pytest
import respx

from ingestion import bmkg_forecast
from ingestion.config import BMKG_FORECAST_URL, Location
from ingestion.maintenance import prune_raw

JAKARTA = Location("31.71.03.1001", "Kemayoran", "Jakarta Pusat", "Asia/Jakarta", -6.16, 106.85)


@pytest.mark.db
@respx.mock
def test_prune_keeps_steps_and_recent_payloads(db, bmkg_payload):
    respx.get(BMKG_FORECAST_URL.format(adm4=JAKARTA.adm4)).mock(
        return_value=httpx.Response(200, json=bmkg_payload)
    )
    with httpx.Client() as c:
        bmkg_forecast.run(db, c, [JAKARTA], sleep=lambda s: None)
    steps = db.execute("select count(*) from raw.bmkg_forecast_step").fetchone()[0]
    assert steps > 0

    assert prune_raw(db)["bmkg_forecast"] == 0  # recent: kept
    with db.transaction():
        db.execute("update raw.bmkg_forecast set first_seen_at = now() - interval '91 days'")
    assert prune_raw(db)["bmkg_forecast"] == 1  # old: payload removed
    assert db.execute("select count(*) from raw.bmkg_forecast_step").fetchone()[0] == steps
