---
title: How accurate are BMKG's forecasts?
---

```sql status
select * from cuayo.data_status
```

```sql headline
select
    sum(n_pairs) as scored_hours,
    count(distinct valid_date) as days,
    sum(temperature_mae_c * n_pairs) / sum(n_pairs) as mae_c,
    sum(temperature_bias_c * n_pairs) / sum(n_pairs) as bias_c,
    sum(skill_persistence_abs_error_sum_c) / nullif(sum(skill_n), 0) as persistence_mae_c,
    1 - sum(skill_bmkg_abs_error_sum_c) / nullif(sum(skill_persistence_abs_error_sum_c), 0) as skill
from cuayo.accuracy_daily
where not _placeholder and is_active and lead_bucket = '0-24h'
```

```sql by_lead
select lead_bucket, sum(n_pairs) as scored_hours,
    sum(temperature_mae_c * n_pairs) / sum(n_pairs) as mae_c
from cuayo.accuracy_daily
where not _placeholder and is_active
group by 1
```

```sql rain_headline
select
    sum(rain_hits) as hits, sum(rain_misses) as misses,
    sum(rain_false_alarms) as false_alarms, sum(rain_correct_negatives) as correct_dry,
    sum(rain_hits)::double / nullif(sum(rain_hits) + sum(rain_misses), 0) as hit_rate,
    sum(rain_false_alarms)::double / nullif(sum(rain_hits) + sum(rain_false_alarms), 0) as false_alarm_ratio,
    sum(rain_hits) + sum(rain_misses) as rain_hours
from cuayo.accuracy_daily
where not _placeholder and is_active and lead_bucket = '0-24h'
```

```sql health
-- Rainfall completeness: the latest FULL WIB day (today is still in progress; falls back to
-- today when it's the only day). Failures and quarantines: the last 2 WIB days.
with f as (
    select * from cuayo.pipeline_health
    where not _placeholder and source = 'bmkg_forecast'
),
days as (select * from f order by run_date_wib desc limit 2),
rain as (
    select * from (
        select run_date_wib, precipitation_null_rate,
            row_number() over (order by run_date_wib desc) as rn,
            count(*) over () as cnt
        from f where precipitation_null_rate is not null
    ) where rn = least(2, cnt)
)
select
    (select precipitation_null_rate from rain) as rain_missing,
    (select strftime(strptime(run_date_wib, '%Y-%m-%d'), '%-d %b') from rain) as rain_missing_day,
    (select coalesce(sum(failed), 0) from days) as failed_2d,
    (select coalesce(sum(quarantined), 0) from days) as quarantined_2d
```

```sql places
with t as (
    select city, sum(n_pairs) as n from cuayo.accuracy_daily
    where not _placeholder and is_active group by 1
)
select count(*) as places, count(*) filter (where n >= 100) as ranked, min(n) as min_hours from t
```

```sql next_hours
select
    regexp_extract(local_time, '([0-9][0-9]:[0-9][0-9] [A-Z]+)$', 1) as hour_label,
    location_name, weather, temperature_c, humidity, rainfall
from cuayo.latest_forecast
where not _placeholder and city = 'Kota Adm. Jakarta Pusat'
order by valid_at_utc
limit 6
```

```sql quake
select magnitude, region, time_wib, depth_km, felt_report,
    (select count(*) from cuayo.earthquakes where not _placeholder) as events
from cuayo.earthquakes
where not _placeholder
order by event_time desc
limit 1
```

<p class="cuayo-subtitle">BMKG's public forecasts for 20 places — 12 across Jabodetabek and 8 major cities — collected every hour and scored against what the weather turned out to be.</p>

<div class="cuayo-chips">
  <span class="cuayo-chip">Collecting since {status[0].since_label}</span>
  <span class="cuayo-chip">Data as of {status[0].access_label}</span>
  <span class="cuayo-chip">Reanalysis to {status[0].reanalysis_label}</span>
  <span class="cuayo-chip accent">CUAYO analysis · derived from BMKG</span>
</div>

{#if headline.length > 0 && headline[0].scored_hours > 0}

<div class="cuayo-grid two">
  <div class="cuayo-card cuayo-hero">
    <div style="display:flex;justify-content:space-between;gap:12px;align-items:center">
      <span style="font-size:14px;color:var(--base-content-muted)">Temperature error · 0–24 h ahead</span>
      <span class="cuayo-pill-warn">Early results</span>
    </div>
    <div style="font-family:'Plus Jakarta Sans',Inter,sans-serif;font-weight:800;font-size:60px;line-height:1.1;color:var(--base-heading);margin:18px 0 6px;font-variant-numeric:tabular-nums">{headline[0].mae_c.toFixed(2)} °C</div>
    <div style="font-size:16px;color:var(--base-content)">BMKG runs {Math.abs(headline[0].bias_c).toFixed(2)} °C {headline[0].bias_c < 0 ? 'cooler' : 'warmer'} than reanalysis. A naive "same as yesterday" guess is off by {headline[0].persistence_mae_c.toFixed(2)} °C, so BMKG's skill is <b style="color:{headline[0].skill < 0 ? 'var(--warning)' : 'var(--positive)'}">{headline[0].skill > 0 ? '+' : '−'}{Math.abs(Math.round(headline[0].skill * 100))}%</b>.</div>
    <div style="border-top:1px solid var(--base-300);margin-top:18px;padding-top:12px;font-size:13.5px;color:var(--base-content-muted)">{headline[0].scored_hours.toLocaleString('en')} forecast hours scored over {headline[0].days} days · <a href="/accuracy">How to read this →</a></div>
  </div>
  <div class="cuayo-card">
    <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:18px">
      <span style="font-family:'Plus Jakarta Sans',Inter,sans-serif;font-weight:700;font-size:18px;color:var(--base-heading)">Error by lead time</span>
      <span style="font-size:13px;color:var(--base-content-muted)">Mean absolute error</span>
    </div>
    <CuayoLeadBars data={by_lead} max={2} />
    <p style="margin:16px 0 0;font-size:13.5px;color:var(--base-content-muted)">Error should grow the further ahead BMKG forecasts.</p>
  </div>
</div>

## Highlights

<div class="cuayo-grid six">
  <CuayoStat title="Forecast hours collected" value={status[0].forecast_hours} caption="{status[0].forecast_issues} BMKG forecast issues" />
  <CuayoStat title="Forecast hours scored" value={status[0].matched_pairs} caption="the rest await reanalysis" gauge={status[0].matched_pairs / status[0].forecast_hours} />
  <CuayoStat title="Rain hit rate, 0–24 h" value={rain_headline[0].hit_rate} percent caption="{rain_headline[0].hits} hits · {rain_headline[0].misses} misses" gauge={rain_headline[0].hit_rate} />
  <CuayoStat title="Rain false alarms, 0–24 h" value={rain_headline[0].false_alarm_ratio} percent caption="{rain_headline[0].false_alarms} false alarms · {rain_headline[0].correct_dry} correct dry" gauge={rain_headline[0].false_alarm_ratio} gaugeTone="muted" />
  <CuayoStat title="Rainfall not reported" value={health[0].rain_missing} percent tone={health[0].rain_missing > 0.6 ? 'warning' : 'default'} caption="{health[0].rain_missing_day}; alert above 60%" gauge={health[0].rain_missing} gaugeTone="warning" threshold={0.6} />
  <CuayoStat title="Collection health" value={health[0].failed_2d} suffix=" failed" caption="{health[0].quarantined_2d} quarantined, last 2 days" dot={health[0].failed_2d > 0 ? 'negative' : health[0].quarantined_2d > 0 ? 'warning' : 'positive'} />
</div>

{/if}

{#if next_hours.length > 0}

## Next hours · {next_hours[0].location_name}, Jakarta Pusat

<CuayoHours data={next_hours} />

<p style="font-size:13.5px;color:var(--base-content-muted);margin-top:10px">BMKG's newest forecast, local time. Other places on <a href="/forecast">Latest forecast</a>.</p>

{/if}

<div class="cuayo-grid split" style="margin-top:44px">
  <div class="cuayo-card">
    <div style="font-family:'Plus Jakarta Sans',Inter,sans-serif;font-weight:700;font-size:18px;color:var(--base-heading)">Which place does BMKG forecast best?</div>
    {#if places.length > 0 && places[0].places > 0 && places[0].ranked == 0}
      <p style="margin:10px 0 14px;color:var(--base-content)">Not ranked yet. With {places[0].min_hours}–100 hours per place, the differences are still mostly noise, so CUAYO waits until every place has <b>100 scored hours</b>.</p>
      <div style="height:10px;border-radius:9999px;background:var(--base-200);overflow:hidden"><div style="height:100%;width:{Math.min(100, places[0].min_hours)}%;background:var(--primary);border-radius:9999px"></div></div>
      <p style="margin:8px 0 0;font-size:13px;color:var(--base-content-muted)">Fewest scored hours so far: {places[0].min_hours} of 100 · <a href="/accuracy">Every place with its ± range →</a></p>
    {:else if places.length > 0 && places[0].places > 0}
      <p style="margin:10px 0 0">{places[0].ranked} of {places[0].places} places have enough data to rank. <a href="/accuracy">See the ranking →</a></p>
    {:else}
      <p style="margin:10px 0 0;color:var(--base-content-muted)">No scored hours yet.</p>
    {/if}
  </div>
  {#if quake.length > 0}
  <div class="cuayo-card">
    <div style="display:flex;justify-content:space-between;align-items:center">
      <span style="font-family:'Plus Jakarta Sans',Inter,sans-serif;font-weight:700;font-size:18px;color:var(--base-heading)">Latest earthquake</span>
      <span class="cuayo-chip" style="margin:0">BMKG</span>
    </div>
    <div style="font-family:'Plus Jakarta Sans',Inter,sans-serif;font-weight:800;font-size:44px;color:var(--base-heading);margin:10px 0 2px">M{Number(quake[0].magnitude).toFixed(1)}</div>
    <div style="color:var(--base-content)">{quake[0].region}</div>
    <div style="font-size:13.5px;color:var(--base-content-muted);margin-top:4px">{quake[0].time_wib} · {quake[0].depth_km} km deep{quake[0].felt_report && quake[0].felt_report !== '—' ? ' · felt ' + quake[0].felt_report : ''}</div>
    <div style="font-size:13.5px;margin-top:12px"><a href="/earthquakes">{quake[0].events} events collected →</a></div>
  </div>
  {/if}
</div>

{#if status[0].matched_pairs == 0}

<Alert status=info>
No forecast hours can be scored yet. A forecast is scored once Open-Meteo has reanalysis for its
hour, which runs about a day behind. Accuracy results appear here automatically as data
arrives.
</Alert>

{/if}

{#if status[0].missing_actual > 0}

<Alert status=warning>
<Value data={status} column=missing_actual /> forecast hours fall inside the reanalysis period
but have no reanalysis row. They are excluded from accuracy and listed on the About the data page.
</Alert>

{/if}

## Read this first

<div class="cuayo-grid three">
  <div class="cuayo-card"><b style="color:var(--base-heading)">Forecast vs reanalysis, not ground truth.</b><br/><span style="color:var(--base-content-muted)">"Actual" weather is Open-Meteo's reanalysis, a model estimate. Errors are BMKG minus that estimate.</span></div>
  <div class="cuayo-card"><b style="color:var(--base-heading)">Missing stays missing.</b><br/><span style="color:var(--base-content-muted)">Rainfall BMKG omits is shown as <i>not reported</i>, never 0 mm, and left out of rain scores.</span></div>
  <div class="cuayo-card"><b style="color:var(--base-heading)">Local time.</b><br/><span style="color:var(--base-content-muted)">Stored in UTC, shown in each place's local time (WIB, WITA or WIT).</span></div>
</div>

<div style="margin-top:28px"></div>

<DataLabel kind=derived />

<Attribution accessDate={status[0].access_label} derived={true} />
