---
title: Forecast accuracy
sidebar_position: 1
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
    count(distinct valid_date) as days,
    sum(skill_n) as skill_n,
    sum(skill_bmkg_abs_error_sum_c) / nullif(sum(skill_n), 0) as skill_bmkg_mae_c,
    sum(skill_persistence_abs_error_sum_c) / nullif(sum(skill_n), 0) as persistence_mae_c,
    1 - sum(skill_bmkg_abs_error_sum_c) / nullif(sum(skill_persistence_abs_error_sum_c), 0) as skill
from cuayo.accuracy_daily
where not _placeholder and is_active
group by 1
order by 1
```

```sql fva_cities
select distinct city from cuayo.forecast_vs_actual where not _placeholder order by city
```

```sql fva
-- Long format: one row per hour x line, so legend labels are shown exactly as written.
with h as (
    select * from cuayo.forecast_vs_actual
    where not _placeholder and city = '${inputs.fva_city.value}'
)
, lines as (
select valid_at_utc, local_time, 'What happened (reanalysis)' as line, actual_temperature_c as temperature_c from h
union all
select valid_at_utc, local_time, 'BMKG, 0–24 h ahead', forecast_0_24h_temperature_c from h
union all
select valid_at_utc, local_time, 'BMKG, 24–48 h ahead', forecast_24_48h_temperature_c from h
union all
select valid_at_utc, local_time, 'Same hour yesterday (baseline)', persistence_temperature_c from h
)
-- Drop empty lines (e.g. no 24-48 h forecasts yet), so the legend lists only real series.
select * from lines where temperature_c is not null
order by valid_at_utc
```

```sql fva_place
select min(location_name) as location_name from cuayo.forecast_vs_actual
where not _placeholder and city = '${inputs.fva_city.value}'
```

```sql by_city
-- 95% interval of each place's MAE: 1.96 x standard error of the absolute errors.
-- Sum of squared errors = RMSE^2 x n, so no extra column is needed.
with t as (
    select
        city, region,
        case when in_jabodetabek and not in_national then 'Jabodetabek'
             when in_jabodetabek then 'National + Jabodetabek' else 'National' end as location_set,
        max(elevation_m) as elevation_m,
        sum(n_pairs) as n,
        sum(temperature_mae_c * n_pairs) as abs_sum,
        sum(temperature_rmse_c ^ 2 * n_pairs) as sq_sum,
        sum(temperature_bias_c * n_pairs) / sum(n_pairs) as bias_c
    from cuayo.accuracy_daily
    where not _placeholder and is_active
    group by 1, 2, 3
)
select
    city, region, location_set, elevation_m, n as scored_hours,
    abs_sum / n as mae_c,
    case when n > 1 then 1.96 * sqrt(greatest(sq_sum - abs_sum ^ 2 / n, 0) / (n - 1) / n) end as ci95_c,
    bias_c,
    n >= 100 as enough_data,
    case when n >= 100 then 'Yes' else 'Not yet' end as ranked_label
from t
-- Ranked places first, best to worst; places without enough data alphabetically, so the
-- table never implies a ranking the data can't support.
order by enough_data desc, case when enough_data then abs_sum / n end, city
```

```sql ranking_status
select
    count(*) filter (where enough_data) as ranked,
    count(*) as places,
    min(scored_hours) as min_hours
from ${by_city}
```

```sql other_vars
select
    'Humidity' as variable, '%-points' as unit,
    sum(humidity_n) as scored_hours,
    sum(humidity_mae_pct * humidity_n) / nullif(sum(humidity_n), 0) as mae,
    sum(humidity_bias_pct * humidity_n) / nullif(sum(humidity_n), 0) as bias
from cuayo.accuracy_daily where not _placeholder and is_active and lead_bucket = '0-24h'
union all
select 'Wind speed', 'km/h', sum(wind_n),
    sum(wind_mae_kmh * wind_n) / nullif(sum(wind_n), 0),
    sum(wind_bias_kmh * wind_n) / nullif(sum(wind_n), 0)
from cuayo.accuracy_daily where not _placeholder and is_active and lead_bucket = '0-24h'
union all
select 'Cloud cover', '%-points', sum(cloud_n),
    sum(cloud_mae_pct * cloud_n) / nullif(sum(cloud_n), 0),
    sum(cloud_bias_pct * cloud_n) / nullif(sum(cloud_n), 0)
from cuayo.accuracy_daily where not _placeholder and is_active and lead_bucket = '0-24h'
```

```sql elevation
select city, elevation_m, bias_c, scored_hours from ${by_city} where elevation_m is not null
```

```sql elev_corr
select corr(elevation_m, bias_c) as r, count(*) as places from ${elevation}
```

```sql over_time
select valid_date, lead_bucket,
    sum(temperature_mae_c * n_pairs) / sum(n_pairs) as mae_c,
    sum(n_pairs) as scored_hours
from cuayo.accuracy_daily
where not _placeholder and is_active
group by 1, 2
order by 1, 2
```

```sql by_hour
select lpad(cast(cast(local_hour as integer) as varchar), 2, '0') || ':00' as hour,
    cast(local_hour as integer) as hour_sort,
    sum(n_pairs) as scored_hours,
    sum(abs_error_sum_c) / sum(n_pairs) as mae_c,
    sum(error_sum_c) / sum(n_pairs) as bias_c
from cuayo.accuracy_by_hour
where not _placeholder and is_active and lead_bucket = '0-24h'
group by 1, 2
order by 2
```

```sql by_hour_city
select city, lpad(cast(cast(local_hour as integer) as varchar), 2, '0') || ':00' as hour,
    cast(local_hour as integer) as hour_sort,
    sum(error_sum_c) / sum(n_pairs) as bias_c
from cuayo.accuracy_by_hour
where not _placeholder and is_active and lead_bucket = '0-24h'
group by 1, 2, 3
order by 3, 1
```

```sql error_map
select b.city, l.lat, l.lon, b.bias_c as "Bias (°C)", b.mae_c, b.scored_hours
from ${by_city} b
join cuayo.locations l on l.city = b.city and l.is_active
```

```sql rain_cats
select weather_category,
    sum(n_known) as hours_known,
    sum(n_rained) as hours_rained,
    sum(n_rained)::double / nullif(sum(n_known), 0) as share_rained,
    sum(avg_rain_3h_mm * n_known) / nullif(sum(n_known), 0) as avg_rain_3h_mm,
    max(max_rain_3h_mm) as max_rain_3h_mm,
    case when bool_or(is_rain_category) then 'Yes' else 'No' end as counted_as_rain
from cuayo.rain_by_category
where not _placeholder and lead_bucket = '0-24h'
group by 1
order by hours_known desc
```

```sql revisions
select
    count(*) as hours,
    max(n_issues) as max_issues,
    avg(forecast_range_c) as avg_change_c,
    count(*) filter (where forecast_range_c > 0)::double / count(*) as share_changed,
    avg(oldest_abs_error_c) as oldest_mae_c,
    avg(newest_abs_error_c) as newest_mae_c
from cuayo.forecast_revisions
where not _placeholder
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

## Is BMKG better than a naive guess?

An error of 0.8 °C means little on its own. The question is whether BMKG beats the simplest
possible forecast: **"the same temperature as at this hour yesterday"** (more precisely, the same
clock hour on the last full day before BMKG issued its forecast, so the guess only uses what was
known at the time). **Skill** compares the two: above 0 means BMKG is better than the guess, 0
means no better, below 0 means worse.

<DataTable data={by_lead}>
  <Column id=lead_bucket title="Lead time" />
  <Column id=skill_n title="Hours compared" fmt="#,##0" />
  <Column id=skill_bmkg_mae_c title="BMKG error (°C)" fmt="0.00" />
  <Column id=persistence_mae_c title="Naive guess error (°C)" fmt="0.00" />
  <Column id=skill title="Skill" fmt="+0%;-0%" contentType=delta />
</DataTable>

<Alert status=info>
<b>How to read this, early on.</b> Two things handicap BMKG here. BMKG publishes temperatures in
whole degrees, which alone adds about 0.24 °C of error. And the naive guess is taken from the same
reanalysis used as "what happened", so it shares that model's own quirks. With only a day or two
of data, a calm spell also flatters "same as yesterday". The comparison becomes meaningful after
a few weeks, across changing weather.
</Alert>

## Forecast vs what happened

The clearest way to see accuracy: BMKG's forecast for each hour against the reanalysis for that
hour, for one place over the last 7 days of reanalysis.

<Dropdown data={fva_cities} name=fva_city value=city defaultValue="Kota Adm. Jakarta Pusat" />

{#if fva.length > 0}

<LineChart data={fva} x=local_time y=temperature_c series=line
  seriesOrder={['What happened (reanalysis)', 'BMKG, 0–24 h ahead', 'BMKG, 24–48 h ahead', 'Same hour yesterday (baseline)']}
  seriesColors={{'What happened (reanalysis)': '#10B981', 'BMKG, 0–24 h ahead': '#3B82F6', 'BMKG, 24–48 h ahead': '#A855F7', 'Same hour yesterday (baseline)': '#F59E0B'}}
  yAxisTitle="Temperature (°C)" yMin=20 sort=false
  title={`${fva_place[0].location_name} · local time`} />

Gaps in a BMKG line mean BMKG published no forecast for that hour from that lead time (CUAYO
started collecting on 17 Dec 2026), not a value of zero.

{:else}

<Alert status=info>No paired hours for this place yet.</Alert>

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

### Over time

Daily error by lead time. Once weeks of data build up, a lasting step here would hint that BMKG
changed its forecasting model.

<LineChart data={over_time} x=valid_date y=mae_c series=lead_bucket yAxisTitle="MAE (°C)" yMin=0 sort=false />

## Time of day (0–24 h ahead)

Does BMKG miss the afternoon peak or the night-time low? Error by each place's local clock hour.
Bias below 0 means BMKG forecast too cool at that hour.

<BarChart data={by_hour} x=hour y=bias_c yAxisTitle="Bias (°C)" xAxisTitle="Local hour" yFmt="+0.0;-0.0" sort=false />

<Heatmap data={by_hour_city} x=hour y=city value=bias_c xSort=hour_sort ySort=city ySortOrder=asc valueFmt="+0.0;-0.0" min=-3 max=3 colorPalette={['#3B82F6', '#94A3B8', '#F59E0B']} title="Bias by place and local hour (°C) · blue = too cool, amber = too warm" />

Blank cells are hours with no scored forecast yet.

## By place

A place's error is only comparable with another's when both rest on enough hours. Each figure
shows a **95% range** (±), and places are **ranked only once they have 100 scored hours**.

{#if ranking_status[0].ranked == 0}

<Alert status=info>
<b>No ranking yet.</b> The place with the fewest scored hours has
{ranking_status[0].min_hours}; a ranking appears once places reach 100. Until
then the wide ± ranges below overlap, so "best" and "worst" would mostly be noise.
</Alert>

{/if}

<DataTable data={by_city} rows=30 wrapTitles=true>
  <Column id=city />
  <Column id=region />
  <Column id=location_set title="Set" />
  <Column id=scored_hours title="Scored hours" fmt="#,##0" />
  <Column id=mae_c title="MAE (°C)" fmt="0.00" />
  <Column id=ci95_c title="± (95%)" fmt="0.00" />
  <Column id=bias_c title="Bias (°C)" fmt="+0.00;-0.00" />
  <Column id=ranked_label title="Ranked" />
</DataTable>

### On the map

Each place coloured by its bias: blue where BMKG forecast too cool, amber where too warm.

<PointMap data={error_map} lat=lat long=lon value="Bias (°C)" valueFmt="+0.00;-0.00" min=-2 max=2 pointName=city height=380
  colorPalette={['#3B82F6', '#94A3B8', '#F59E0B']}
  basemap={'https://tile.openstreetmap.org/{z}/{x}/{y}.png'}
  attribution="© OpenStreetMap contributors" />

### Is the cool bias an elevation effect?

A cool bias in hill towns could come from a height mismatch rather than from BMKG. But
Open-Meteo already corrects its temperatures to each village's own height (from a 90 m terrain
model), and across <Value data={elev_corr} column=places /> places the correlation between
elevation and bias is <Value data={elev_corr} column=r fmt="+0.00;-0.00" /> (−1 to +1; near 0
means no link). If low-lying places run as cool as hill towns, height isn't the explanation.

<ScatterPlot data={elevation} x=elevation_m y=bias_c xAxisTitle="Elevation (m)" yAxisTitle="Bias (°C)" yFmt="+0.0;-0.0" tooltipTitle=city />

## Humidity, wind and cloud (0–24 h ahead)

Mean absolute error and bias of BMKG's other forecast values against reanalysis. Bias above 0
means BMKG forecast more (more humid, windier, cloudier) than the reanalysis.

<DataTable data={other_vars}>
  <Column id=variable title="Variable" />
  <Column id=unit title="Unit" />
  <Column id=scored_hours title="Scored hours" fmt="#,##0" />
  <Column id=mae title="MAE" fmt="0.0" />
  <Column id=bias title="Bias" fmt="+0.0;-0.0" />
</DataTable>

Cloud cover sits near 100% on both sides in the rainy season, so its small error says little yet.

## Rain

Forecast rain = BMKG's rain/thunder/drizzle category. Actual rain = at least 0.2 mm in the 3 hours
ending at the forecast time. Hours where either side is unknown are **counted as unknown and left
out** of the scores, never treated as dry.

<DataTable data={rain} wrapTitles=true>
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

### What each BMKG weather category meant (0–24 h ahead)

When BMKG said "light rain" or "mostly cloudy", how often did it actually rain? "Counted as
rain" shows which categories the scores above treat as a rain forecast.

<DataTable data={rain_cats} wrapTitles=true>
  <Column id=weather_category title="BMKG category" />
  <Column id=counted_as_rain title="Counted as rain" />
  <Column id=hours_known title="Hours" fmt="#,##0" />
  <Column id=share_rained title="It rained" fmt="0%" />
  <Column id=avg_rain_3h_mm title="Avg rain (mm / 3 h)" fmt="0.0" />
  <Column id=max_rain_3h_mm title="Max rain (mm / 3 h)" fmt="0.0" />
</DataTable>

Small categories (a handful of hours) can swing from 0% to 100%; read them once they have more
hours.

## Does BMKG's forecast improve as the hour gets closer?

BMKG issues a new forecast about every 12 hours, so the same hour is forecast several times.
For hours forecast more than once (with reanalysis), the oldest and newest forecasts compared:

{#if revisions[0].hours > 0}

<BigValue data={revisions} value=hours title="Hours forecast 2+ times" fmt="#,##0" />
<BigValue data={revisions} value=share_changed title="BMKG changed its forecast" fmt="0%" />
<BigValue data={revisions} value=oldest_mae_c title="Oldest forecast error (°C)" fmt="0.00" />
<BigValue data={revisions} value=newest_mae_c title="Newest forecast error (°C)" fmt="0.00" />

A lower newest-forecast error means the update helped. Up to <Value data={revisions} column=max_issues /> issues per hour so far; this grows to about six once 3-day forecasts overlap.

{:else}

<Alert status=info>No hour has been forecast twice with reanalysis yet.</Alert>

{/if}

{/if}

<Attribution accessDate={status[0].access_label} derived={true} />
