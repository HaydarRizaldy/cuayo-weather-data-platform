"""Daily status report for GitHub Actions (PRD §12 "let data build up, keep watching").

Writes a Markdown summary to stdout (daily.yml appends it to $GITHUB_STEP_SUMMARY, shown on
the run page) and prints `::warning::` annotations for anything that needs a look. Warnings
don't fail the run — failures already email; these are the quiet signals that wouldn't.

Thresholds (also in the PRD):
- BMKG rainfall missing rate > 60% (same as the dbt warning)
- any forecast hour inside the reanalysis period without reanalysis (missing_actual > 0)
- any dbt test or freshness check that warned or failed in this run
- any UTC hour in the last 24 h without a BMKG forecast collection (scheduler gap)

One condition FAILS the step (exit 1) so GitHub emails: the newest BMKG forecast collection
is older than STALE_AFTER_H hours, i.e. hourly collection has stopped (a dropped schedule
never produces a failed run, so nothing else would notice).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from ingestion.db import connect

ROOT = Path(__file__).resolve().parent.parent
EARLY_RESULTS_MIN = 200  # scored hours per lead bucket before the dashboard drops its warning
STALE_AFTER_H = 2  # hourly collection; > 2 h since the last one means it has stopped


def warn(msg: str) -> None:
    print(f"::warning title=CUAYO::{msg}", file=sys.stderr)


def last_hours(h) -> str:
    return "never" if h is None else f"{float(h):.1f} h"


def dbt_problems() -> list[str]:
    out = []
    for name in ("run_results.json", "sources.json"):
        p = ROOT / "dbt" / "target" / name
        if not p.exists():
            continue
        for r in json.loads(p.read_text()).get("results", []):
            if r.get("status") in ("warn", "fail", "error", "runtime error"):
                out.append(f"{r['unique_id'].split('.')[-1]}: {r['status']}")
    return out


def main() -> int:
    with connect() as c:
        q = lambda sql: c.execute(sql).fetchone()  # noqa: E731
        fc_hours, issues, first_issue = q(
            "select count(*), count(distinct issued_at), min(issued_at)"
            " from marts.fct_forecast_snapshot"
        )
        matched, awaiting, missing = q(
            "select coalesce(sum(matched),0), coalesce(sum(awaiting_actual),0),"
            " coalesce(sum(missing_actual),0) from marts.mart_forecast_match_coverage"
        )
        null_all, null_day = q(
            "select avg((precipitation_mm is null)::int),"
            " avg((precipitation_mm is null)::int)"
            " filter (where first_seen_at > now() - interval '1 day')"
            " from marts.fct_forecast_snapshot"
        )
        quakes = q("select count(*) from marts.fct_earthquake")[0]
        by_lead = c.execute(
            "select lead_bucket, sum(n_pairs),"
            " sum(temperature_mae_c*n_pairs)/nullif(sum(n_pairs),0),"
            " sum(temperature_bias_c*n_pairs)/nullif(sum(n_pairs),0), count(distinct valid_date)"
            " from marts.mart_accuracy_daily group by 1 order by 1"
        ).fetchall()
        last_collect_h, gap_hours = q(
            "select extract(epoch from now() - max(started_at)) / 3600,"
            " (select array_agg(to_char(h, 'MM-DD HH24') order by h)"
            "  from generate_series(date_trunc('hour', now()) - interval '24 hours',"
            "                       date_trunc('hour', now()) - interval '1 hour',"
            "                       interval '1 hour') h"
            "  where h >= date_trunc('hour', (select min(started_at) from ops.ingestion_run"
            "                                 where source = 'bmkg_forecast'))"
            "    and not exists (select 1 from ops.ingestion_run r"
            "                    where r.source = 'bmkg_forecast'"
            "                      and r.started_at >= h and r.started_at < h + interval '1 hour'))"
            " from ops.ingestion_run where source = 'bmkg_forecast'"
        )
        runs = c.execute(
            "select source, sum(failed), sum(quarantined) from marts.mart_pipeline_health"
            " where run_date_wib >= (now() at time zone 'Asia/Jakarta')::date - 1"
            " group by 1 order by 1"
        ).fetchall()

    pct = lambda x: "n/a" if x is None else f"{float(x):.0%}"  # noqa: E731
    lines = [
        "## CUAYO daily status",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Forecast hours collected | {fc_hours:,}"
        f" ({issues} BMKG issues, since {first_issue:%Y-%m-%d}) |",
        f"| Forecast hours scored / awaiting / missing reanalysis |"
        f" {matched:,} / {awaiting:,} / {missing:,} |",
        f"| BMKG rainfall missing (all / last 24 h) | {pct(null_all)} / {pct(null_day)} |",
        f"| Earthquake events | {quakes} |",
        f"| Last BMKG forecast collection | {last_hours(last_collect_h)} ago |",
        f"| UTC hours without collection (last 24 h) | {len(gap_hours or [])} |",
        "",
    ]
    if by_lead:
        lines += [
            "### Temperature accuracy so far",
            "",
            "| Lead | Scored hours | Days | MAE °C | Bias °C |",
            "|---|---|---|---|---|",
        ]
        for lead, n, mae, bias, days in by_lead:
            lines.append(f"| {lead} | {n:,} | {days} | {mae:.2f} | {bias:+.2f} |")
        small = [lead for lead, n, *_ in by_lead if n < EARLY_RESULTS_MIN]
        lines += [
            "",
            (
                f"Early results: {', '.join(small)} below {EARLY_RESULTS_MIN} scored hours."
                if small
                else f"All lead buckets have ≥ {EARLY_RESULTS_MIN} scored hours."
            ),
        ]
    else:
        lines.append("_No forecast hour has been scored yet (reanalysis runs a day behind)._")
    if runs:
        lines += [
            "",
            "### Collection problems (last 2 days, WIB)",
            "",
            "| Source | Failed | Quarantined |",
            "|---|---|---|",
        ] + [f"| {s} | {f} | {qn} |" for s, f, qn in runs]

    if gap_hours:
        lines += ["", "### Hours without BMKG collection (UTC, last 24 h)", ""]
        lines.append(", ".join(gap_hours))

    problems = dbt_problems()
    if problems:
        lines += ["", "### dbt warnings / failures", ""] + [f"- {p}" for p in problems]
    print("\n".join(lines))

    if null_day is not None and float(null_day) > 0.6:
        share = f"{float(null_day):.0%}"
        warn(f"BMKG rainfall missing in {share} of forecast hours (last 24 h), above 60%")
    if missing:
        warn(f"{missing} forecast hours have no reanalysis inside the reanalysis period (data gap)")
    for p in problems:
        warn(f"dbt: {p}")
    for s, f, qn in runs:
        if f or qn:
            warn(f"{s}: {f} failed and {qn} quarantined location runs in the last 2 days")
    if gap_hours:
        warn(f"{len(gap_hours)} UTC hours in the last 24 h had no BMKG collection (scheduler gap)")
    if last_collect_h is None or float(last_collect_h) > STALE_AFTER_H:
        print(
            f"::error title=CUAYO::Hourly BMKG collection has stopped: last run"
            f" {last_hours(last_collect_h)} ago (limit {STALE_AFTER_H} h). Check cron-job.org"
            " and the ingest workflow (docs/operations/scheduling.md).",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
