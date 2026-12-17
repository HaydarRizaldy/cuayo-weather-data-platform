---
title: Data quality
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
