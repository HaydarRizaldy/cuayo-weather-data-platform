---
title: Forecast accuracy
---

```sql status
select * from cuayo.data_status
```

```sql by_lead
select
    lead_bucket,
    sum(n_pairs) as scored_hours,
    sum(temperature_mae_c * n_pairs) / sum(n_pairs) as mae_c,
    sum(temperature_bias_c * n_pairs) / sum(n_pairs) as bias_c,
    sqrt(sum(temperature_rmse_c ^ 2 * n_pairs) / sum(n_pairs)) as rmse_c,
    count(distinct valid_date) as days
from cuayo.accuracy_daily
where not _placeholder and is_active
group by 1
order by 1
```

```sql by_city
select
    city, region,
    case when in_jabodetabek and not in_national then 'Jabodetabek'
         when in_jabodetabek then 'National + Jabodetabek' else 'National' end as location_set,
    sum(n_pairs) as scored_hours,
    sum(temperature_mae_c * n_pairs) / sum(n_pairs) as mae_c,
    sum(temperature_bias_c * n_pairs) / sum(n_pairs) as bias_c
from cuayo.accuracy_daily
where not _placeholder and is_active
group by 1, 2, 3
order by mae_c
```

```sql rain
select
    lead_bucket,
    sum(rain_scored) as scored,
    sum(rain_unknown) as unknown,
    sum(rain_hits) as hits,
    sum(rain_misses) as misses,
    sum(rain_false_alarms) as false_alarms,
    sum(rain_correct_negatives) as correct_no_rain,
    sum(rain_hits)::double / nullif(sum(rain_hits) + sum(rain_misses), 0) as hit_rate,
    sum(rain_false_alarms)::double / nullif(sum(rain_hits) + sum(rain_false_alarms), 0) as false_alarm_ratio
from cuayo.accuracy_daily
where not _placeholder and is_active
group by 1
order by 1
```

<DataLabel kind=derived />

Scores cover the **20 locations currently monitored**. Villages retired from the list keep their
history in the database but are left out here.

{#if by_lead.length == 0}

<Alert status=info>
Nothing to score yet: no collected forecast hour has reanalysis so far. This page fills in
automatically once it does.
</Alert>

{:else}

{#if by_lead.some(r => r.scored_hours < 200)}

<Alert status=warning>
<b>Early results.</b> At least one lead-time bucket has fewer than 200 scored forecast hours, so
these numbers can still move a lot. Read them as provisional; the scored-hours column shows how
much each figure rests on.
</Alert>

{/if}

## Temperature: does accuracy drop with lead time?

Mean absolute error (°C) of BMKG temperature forecasts against reanalysis, by how far ahead the
forecast was made. Bias above 0 means BMKG forecast too warm.

<BarChart data={by_lead} x=lead_bucket y=mae_c sort=false yAxisTitle="MAE (°C)" />

<DataTable data={by_lead}>
  <Column id=lead_bucket title="Lead time" />
  <Column id=scored_hours title="Scored hours" fmt="#,##0" />
  <Column id=days title="Days" />
  <Column id=mae_c title="MAE (°C)" fmt="0.00" />
  <Column id=bias_c title="Bias (°C)" fmt="+0.00;-0.00" />
  <Column id=rmse_c title="RMSE (°C)" fmt="0.00" />
</DataTable>

## By place

<DataTable data={by_city} rows=30>
  <Column id=city />
  <Column id=region />
  <Column id=location_set title="Set" />
  <Column id=scored_hours title="Scored hours" fmt="#,##0" />
  <Column id=mae_c title="MAE (°C)" fmt="0.00" />
  <Column id=bias_c title="Bias (°C)" fmt="+0.00;-0.00" />
</DataTable>

## Rain

Forecast rain = BMKG's rain/thunder/drizzle category. Actual rain = at least 0.2 mm in the 3 hours
ending at the forecast time. Hours where either side is unknown are **counted as unknown and left
out** of the scores, never treated as dry.

<DataTable data={rain}>
  <Column id=lead_bucket title="Lead time" />
  <Column id=scored title="Scored" fmt="#,##0" />
  <Column id=unknown title="Unknown (excluded)" fmt="#,##0" />
  <Column id=hits title="Hits" />
  <Column id=misses title="Misses" />
  <Column id=false_alarms title="False alarms" />
  <Column id=correct_no_rain title="Correct no-rain" />
  <Column id=hit_rate title="Hit rate" fmt="0%" />
  <Column id=false_alarm_ratio title="False-alarm ratio" fmt="0%" />
</DataTable>

{/if}

<Attribution accessDate={status[0].access_label} derived={true} />
