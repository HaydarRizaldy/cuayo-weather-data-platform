"""Dagster definitions (M3): assets, jobs and schedules for the platform.

Each asset wraps an ingestion module, so the same code runs from the CLI, from tests
and from Dagster. Locally, `uv run dagster dev -m orchestration.definitions` shows the
asset graph and lets you materialize by hand. In production, GitHub Actions runs a job
with `dagster job execute` on its schedule (Actions' cron is the trigger; the Dagster
schedules below document the same cadence and work if a Dagster daemon is ever used).
"""

# No `from __future__ import annotations`: Dagster inspects the real context type.

import os
import subprocess
import sys
from collections import Counter
from collections.abc import Mapping
from typing import Any

from dagster import (
    AssetExecutionContext,
    AssetKey,
    AssetSelection,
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
from dagster_dbt import DagsterDbtTranslator, DbtCliResource, DbtProject, dbt_assets

from ingestion import bmkg_forecast, earthquake, maintenance, openmeteo
from ingestion.config import load_locations
from ingestion.db import connect
from ingestion.http import make_client
from transform.env import DBT_DIR, dbt_env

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
    # 5 locations at a time, each on its own connection; <= 45 request attempts/min
    # including retries (BMKG allows 60/IP; earthquakes use <= 9 more).
    with make_client() as client:
        summary = bmkg_forecast.run(None, client, load_locations(), workers=5, conn_factory=connect)
    context.log.info(f"BMKG statuses: {dict(Counter(summary.statuses.values()))}")
    return _result(summary)


@asset(group_name="bmkg", retry_policy=RUN_RETRY, kinds={"python", "postgres"})
def bmkg_earthquake_raw(context: AssetExecutionContext) -> MaterializeResult:
    """BMKG earthquake feeds (latest, M5+, felt), one row per event (raw.bmkg_earthquake)."""
    with connect() as conn, make_client() as client:
        summary = earthquake.run(conn, client)
    context.log.info(f"earthquake feeds: {summary.statuses}, new events: {summary.new_events}")
    return _result(summary, {"new_events": summary.new_events})


@asset(group_name="openmeteo", retry_policy=RUN_RETRY, kinds={"python", "postgres"})
def openmeteo_hourly(context: AssetExecutionContext) -> MaterializeResult:
    """Hourly reanalysis per location, from each location's watermark - 7 days to
    yesterday (raw.openmeteo_hourly)."""
    with connect() as conn, make_client(timeout=60) as client:
        summary = openmeteo.run(conn, client, load_locations())
    context.log.info(f"Open-Meteo statuses: {dict(Counter(summary.statuses.values()))}")
    return _result(summary)


# --- dbt ------------------------------------------------------------------------------
# dbt connects with DBT_* variables derived from DATABASE_URL (transform/env.py).
if os.environ.get("DATABASE_URL"):
    for _k, _v in dbt_env(os.environ["DATABASE_URL"]).items():
        os.environ.setdefault(_k, _v)

# The hourly job doesn't touch dbt; CUAYO_SKIP_DBT=1 (set in ingest.yml) skips parsing
# the dbt project at import, which otherwise costs every hourly run several seconds.
SKIP_DBT = os.environ.get("CUAYO_SKIP_DBT") == "1"

dbt_project = DbtProject(project_dir=DBT_DIR, profiles_dir=DBT_DIR)
if not SKIP_DBT:
    dbt_project.prepare_if_dev()  # `dagster dev` re-parses dbt so model edits show up
if (
    not SKIP_DBT and not dbt_project.manifest_path.exists()
):  # fresh checkout or CI: build the manifest once
    subprocess.run(
        [
            sys.executable,
            "-m",
            "dbt.cli.main",
            "parse",
            "--quiet",
            "--project-dir",
            str(DBT_DIR),
            "--profiles-dir",
            str(DBT_DIR),
        ],
        check=True,
    )

# dbt sources read tables our Python assets write, so the graph shows the real lineage:
# raw.bmkg_forecast_step <- bmkg_forecast_raw, raw.openmeteo_hourly <- openmeteo_hourly.
SOURCE_TO_ASSET = {
    ("raw", "bmkg_forecast_step"): AssetKey("bmkg_forecast_raw"),
    ("raw", "openmeteo_hourly"): AssetKey("openmeteo_hourly"),
    ("raw", "bmkg_earthquake"): AssetKey("bmkg_earthquake_raw"),
}


class _Translator(DagsterDbtTranslator):
    def get_asset_key(self, dbt_resource_props: Mapping[str, Any]) -> AssetKey:
        if dbt_resource_props["resource_type"] == "source":
            key = (dbt_resource_props["source_name"], dbt_resource_props["name"])
            if key in SOURCE_TO_ASSET:
                return SOURCE_TO_ASSET[key]
        return super().get_asset_key(dbt_resource_props)


dbt_defs: list = []
if not SKIP_DBT:

    @dbt_assets(manifest=dbt_project.manifest_path, dagster_dbt_translator=_Translator())
    def dbt_models(context: AssetExecutionContext, dbt: DbtCliResource):
        """All dbt models, seeds and tests (`dbt build`): staging, intermediate and marts."""
        yield from dbt.cli(["build"], context=context).stream()

    dbt_defs = [dbt_models]


@asset(
    group_name="maintenance",
    deps=[bmkg_forecast_raw, openmeteo_hourly, bmkg_earthquake_raw],
    kinds={"postgres"},
)
def raw_retention(context: AssetExecutionContext) -> MaterializeResult:
    """Deletes raw JSONB payloads older than 90 days whose typed rows exist."""
    with connect() as conn:
        pruned = maintenance.prune_raw(conn)
    context.log.info(f"pruned: {pruned}")
    return MaterializeResult(metadata={f"pruned_{k}": v for k, v in pruned.items()})


bmkg_forecast_job = define_asset_job(
    "bmkg_forecast_job", selection=[bmkg_forecast_raw, bmkg_earthquake_raw]
)
daily_job = define_asset_job(
    "daily_job", selection=AssetSelection.assets(openmeteo_hourly, raw_retention, *dbt_defs)
)

defs = Definitions(
    assets=[bmkg_forecast_raw, bmkg_earthquake_raw, openmeteo_hourly, raw_retention, *dbt_defs],
    resources={}
    if SKIP_DBT
    else {"dbt": DbtCliResource(project_dir=dbt_project, profiles_dir=DBT_DIR)},
    jobs=[bmkg_forecast_job, daily_job],
    schedules=[
        ScheduleDefinition(
            job=bmkg_forecast_job, cron_schedule="17 * * * *", execution_timezone="UTC"
        ),
        # 01:37 UTC = 08:37 WIB: yesterday's reanalysis is available by then.
        ScheduleDefinition(job=daily_job, cron_schedule="37 1 * * *", execution_timezone="UTC"),
    ],
)
