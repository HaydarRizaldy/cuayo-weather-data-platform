"""Dagster wiring: definitions load, jobs exist, and an asset raises when every
location fails (so the scheduled run goes red)."""

from __future__ import annotations

import uuid

import pytest
from dagster import Failure, build_asset_context

from orchestration import definitions as d


def test_definitions_load():
    repo = d.defs.get_repository_def()
    assert {j.name for j in repo.get_all_jobs()} >= {"bmkg_forecast_job", "daily_job"}
    assert {s.cron_schedule for s in repo.schedule_defs} == {"17 * * * *", "37 1 * * *"}


def test_all_failed_raises_failure():
    from ingestion.bmkg_forecast import RunSummary

    s = RunSummary(run_id=uuid.uuid4(), statuses={"a": "failed", "b": "failed"})
    with pytest.raises(Failure):
        d._result(s)


def test_partial_failure_still_materializes():
    from ingestion.bmkg_forecast import RunSummary

    s = RunSummary(run_id=uuid.uuid4(), statuses={"a": "failed", "b": "success"})
    meta = d._result(s).metadata
    assert meta["locations_failed"] == 1 and meta["locations_success"] == 1


def test_asset_runs_with_context(monkeypatch):
    from ingestion.bmkg_forecast import RunSummary

    class _Conn:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(d, "connect", lambda: _Conn())
    monkeypatch.setattr(
        d.bmkg_forecast,
        "run",
        lambda *a, **k: RunSummary(run_id=uuid.uuid4(), statuses={"x": "success"}),
    )
    result = d.bmkg_forecast_raw(build_asset_context())
    assert result.metadata["locations_success"] == 1
