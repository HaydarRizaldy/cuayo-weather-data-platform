---
title: About the data
sidebar_position: 4
---

```sql status
select * from cuayo.data_status
```

```sql health
select * from cuayo.pipeline_health where not _placeholder order by run_date_wib desc, source
```

```sql rain_missing
select run_date_wib, precipitation_null_rate
from cuayo.pipeline_health
where not _placeholder and source = 'bmkg_forecast' and precipitation_null_rate is not null
order by run_date_wib
```

```sql timeline
select hour_wib, source, location_runs, is_gap
from cuayo.collection_hourly
where not _placeholder and source = 'bmkg_forecast'
order by hour_utc
```

```sql gap_summary
select count(*) as hours, count(*) filter (where is_gap) as gap_hours,
    count(*) filter (where is_gap)::double / count(*) as gap_share
from cuayo.collection_hourly
where not _placeholder and source = 'bmkg_forecast'
```

```sql coverage
select city, region,
    sum(forecast_hours) as forecast_hours, sum(matched) as matched,
    sum(awaiting_actual) as awaiting_actual, sum(missing_actual) as missing_actual,
    sum(negative_lead) as negative_lead
from cuayo.match_coverage
where not _placeholder and is_active
group by 1, 2
order by missing_actual desc, city
```

<DataLabel kind=derived />

What the numbers on this site stand on: every collection run, every forecast hour that could or
couldn't be scored, and how often BMKG leaves rainfall out.

## Terms used on this site

| Term | Meaning |
|---|---|
| **Reanalysis** | A weather model's best reconstruction of what happened, hour by hour (Open-Meteo, ERA5-based). Used here as "actual" weather. It is an estimate, not a weather-station reading. |
| **Lead time** | Hours between BMKG issuing a forecast and the hour it forecasts. 0–24 h = "tomorrow-ish". |
| **Error / MAE** | Forecast minus reanalysis. MAE (mean absolute error) is the typical size of the miss, ignoring direction. |
| **Bias** | The average error with its sign: below 0 means BMKG forecast too cool (or too little), above 0 too warm. |
| **RMSE** | Like MAE but weighs big misses more. |
| **Skill** | How much better BMKG is than a naive guess ("same as yesterday at this hour"): above 0 better, below 0 worse. |
| **Hit rate** | Of the hours it rained, the share where BMKG had forecast rain. |
| **False-alarm ratio** | Of the hours BMKG forecast rain, the share where it stayed dry. |
| **Not reported** | BMKG left the value out. Never treated as 0. |

## How this site is built

1. **Collect** — every hour, BMKG's public forecast and earthquake feeds are fetched for 20 places; every day, Open-Meteo's reanalysis for the previous days. Each response is checked; bad ones are quarantined, never loaded.
2. **Store** — raw responses and typed tables in PostgreSQL (Neon). Loading twice adds nothing (idempotent).
3. **Model** — dbt turns raw data into the tables behind each page, with automated tests on every run (grain, joins, time zones, missing values).
4. **Publish** — this static site is rebuilt from those tables once a day, after the tests pass.

## Collection timeline (BMKG forecast, hourly)

Every hour should have a collection run. Hours with none are gaps — shown here, not hidden.
{gap_summary[0].gap_hours} of {gap_summary[0].hours} hours
since collection began had no run ({Math.round(gap_summary[0].gap_share * 100)}%).
Missing hours lose that hour's forecast snapshot; BMKG issues new forecasts only twice a day, so
the forecasts themselves are rarely lost.

<BarChart data={timeline} x=hour_wib y=location_runs yAxisTitle="Location runs" xAxisTitle="Hour (WIB)" sort=false />


## Collection runs (per day, WIB)

<DataTable data={health} rows=20>
  <Column id=run_date_wib title="Date" />
  <Column id=source />
  <Column id=runs title="Runs" />
  <Column id=success title="New data" />
  <Column id=unchanged />
  <Column id=skipped />
  <Column id=quarantined title="Quarantined" />
  <Column id=failed title="Failed" />
</DataTable>

## BMKG rainfall reporting

Share of BMKG forecast hours with no rainfall value. These are kept as *unknown*, never as 0 mm.

<BarChart data={rain_missing} x=run_date_wib y=precipitation_null_rate yFmt="0%" yMax=1 yAxisTitle="Rainfall missing (WIB date)" />

## Which forecast hours were scored

Every forecast hour is accounted for: **matched** (scored), **awaiting** (reanalysis not
available yet — normal), **missing** (inside the reanalysis period but no reanalysis row — should
be 0), or **negative lead** (forecast time before issue time — excluded).

<DataTable data={coverage} rows=30>
  <Column id=city />
  <Column id=region />
  <Column id=forecast_hours title="Forecast hours" fmt="#,##0" />
  <Column id=matched title="Matched" fmt="#,##0" />
  <Column id=awaiting_actual title="Awaiting" fmt="#,##0" />
  <Column id=missing_actual title="Missing" fmt="#,##0" />
  <Column id=negative_lead title="Negative lead" />
</DataTable>

<Attribution accessDate={status[0].access_label} derived={true} />
