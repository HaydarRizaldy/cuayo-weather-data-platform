"""Dagster definitions (M3): assets, jobs and schedules for the platform.

Each asset wraps an ingestion module, so the same code runs from the CLI, from tests
and from Dagster. Locally, `uv run dagster dev -m orchestration.definitions` shows the
asset graph and lets you materialize by hand. In production, GitHub Actions runs a job
with `dagster job execute` on its schedule (Actions' cron is the trigger; the Dagster
schedules below document the same cadence and work if a Dagster daemon is ever used).
"""

# No `from __future__ import annotations`: Dagster inspects the real context type.

from collections import Counter

from dagster import (
    AssetExecutionContext,
    Backoff,
    Definitions,
    Failure,
    Jitter,
    MaterializeResult,
    MetadataValue,
    RetryPolicy,
    ScheduleDefinition,
    asset,
    define_asset_job,
)

from ingestion import bmkg_forecast, maintenance, openmeteo
from ingestion.config import load_locations
from ingestion.db import connect
from ingestion.http import make_client

# Whole-asset retry on top of the per-request retries in ingestion.http: covers a
# database blip or a run where every location failed at once.
RUN_RETRY = RetryPolicy(max_retries=2, delay=60, backoff=Backoff.EXPONENTIAL, jitter=Jitter.FULL)


def _result(summary, extra: dict | None = None) -> MaterializeResult:
    counts = Counter(summary.statuses.values())
    problems = {k: v for k, v in summary.statuses.items() if v in ("failed", "quarantined")}
    if summary.all_failed:
        raise Failure(
            description=f"every location failed (run {summary.run_id})",
            metadata={"locations": MetadataValue.json(problems)},
        )
    return MaterializeResult(
        metadata={
            "run_id": str(summary.run_id),
            **{f"locations_{k}": v for k, v in sorted(counts.items())},
            "problems": MetadataValue.json(problems),
            **(extra or {}),
        }
    )


@asset(group_name="bmkg", retry_policy=RUN_RETRY, kinds={"python", "postgres"})
def bmkg_forecast_raw(context: AssetExecutionContext) -> MaterializeResult:
    """BMKG forecasts for every location: raw payload + typed steps
    (raw.bmkg_forecast, raw.bmkg_forecast_step)."""
    with connect() as conn, make_client() as client:
        summary = bmkg_forecast.run(conn, client, load_locations())
    context.log.info(f"BMKG statuses: {dict(Counter(summary.statuses.values()))}")
    return _result(summary)


@asset(group_name="openmeteo", retry_policy=RUN_RETRY, kinds={"python", "postgres"})
def openmeteo_hourly(context: AssetExecutionContext) -> MaterializeResult:
    """Hourly reanalysis per location, from each location's watermark - 7 days to
    yesterday (raw.openmeteo_hourly)."""
    with connect() as conn, make_client(timeout=60) as client:
        summary = openmeteo.run(conn, client, load_locations())
    context.log.info(f"Open-Meteo statuses: {dict(Counter(summary.statuses.values()))}")
    return _result(summary)


@asset(group_name="maintenance", deps=[bmkg_forecast_raw, openmeteo_hourly], kinds={"postgres"})
def raw_retention(context: AssetExecutionContext) -> MaterializeResult:
    """Deletes raw JSONB payloads older than 90 days whose typed rows exist."""
    with connect() as conn:
        pruned = maintenance.prune_raw(conn)
    context.log.info(f"pruned: {pruned}")
    return MaterializeResult(metadata={f"pruned_{k}": v for k, v in pruned.items()})


bmkg_forecast_job = define_asset_job("bmkg_forecast_job", selection=[bmkg_forecast_raw])
daily_job = define_asset_job("daily_job", selection=[openmeteo_hourly, raw_retention])

defs = Definitions(
    assets=[bmkg_forecast_raw, openmeteo_hourly, raw_retention],
    jobs=[bmkg_forecast_job, daily_job],
    schedules=[
        ScheduleDefinition(
            job=bmkg_forecast_job, cron_schedule="17 * * * *", execution_timezone="UTC"
        ),
        # 01:37 UTC = 08:37 WIB: yesterday's reanalysis is available by then.
        ScheduleDefinition(job=daily_job, cron_schedule="37 1 * * *", execution_timezone="UTC"),
    ],
)
