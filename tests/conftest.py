from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def bmkg_payload() -> dict:
    return json.loads((FIXTURES / "recorded" / "bmkg_forecast_31.71.03.1001.json").read_text())


@pytest.fixture
def openmeteo_payload() -> dict:
    return json.loads((FIXTURES / "recorded" / "openmeteo_archive_jakarta.json").read_text())


@pytest.fixture
def db():
    """A clean Postgres for tests that need one (TEST_DATABASE_URL). Skipped otherwise.

    Never point this at production: every test truncates raw and ops tables.
    """
    from ingestion.config import _load_dotenv

    _load_dotenv()
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set")
    from ingestion.db import connect, migrate

    conn = connect(url)
    migrate(conn)
    with conn.transaction():
        conn.execute(
            "truncate raw.bmkg_forecast, raw.bmkg_forecast_step, raw.openmeteo_response,"
            " raw.openmeteo_hourly, raw.bmkg_earthquake, raw.bmkg_earthquake_response,"
            " raw.quarantine, ops.ingestion_run"
        )
    yield conn
    conn.close()
