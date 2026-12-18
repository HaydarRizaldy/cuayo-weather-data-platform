---
title: How accurate are BMKG's forecasts?
---

```sql status
select * from cuayo.data_status
```

<DataLabel kind=derived />

CUAYO collects BMKG's public weather forecasts every hour for **20 places** — 12 across
Jabodetabek, where most people check the weather, and 8 other major cities (Bandung, Surabaya,
Medan, Semarang, Yogyakarta, Denpasar, Makassar, Palembang) — and compares each forecast with
what the weather turned out to be, using Open-Meteo reanalysis. Alongside, it keeps a clean
record of BMKG's public earthquake feeds — the other half of BMKG's open data.

<BigValue data={status} value=forecast_hours title="Forecast hours collected" fmt="#,##0" />
<BigValue data={status} value=forecast_issues title="BMKG forecast issues" />
<BigValue data={status} value=matched_pairs title="Forecast hours scored" fmt="#,##0" />
<BigValue data={status} value=days_with_accuracy title="Days with accuracy data" />

Collecting since **{status[0].since_label}**. Reanalysis runs through
**{status[0].reanalysis_label}**.

```sql headline
select
    sum(n_pairs) as scored_hours,
    sum(temperature_mae_c * n_pairs) / sum(n_pairs) as mae_c,
    sum(skill_persistence_abs_error_sum_c) / nullif(sum(skill_n), 0) as persistence_mae_c,
    1 - sum(skill_bmkg_abs_error_sum_c) / nullif(sum(skill_persistence_abs_error_sum_c), 0) as skill
from cuayo.accuracy_daily
where not _placeholder and is_active and lead_bucket = '0-24h'
```

```sql rain_headline
select
    sum(rain_hits)::double / nullif(sum(rain_hits) + sum(rain_misses), 0) as hit_rate,
    sum(rain_hits) + sum(rain_misses) as rain_hours
from cuayo.accuracy_daily
where not _placeholder and is_active and lead_bucket = '0-24h'
```

{#if headline.length > 0 && headline[0].scored_hours > 0}

<div class="my-6 rounded-lg border border-gray-200 bg-gray-50 px-5 py-4 text-lg leading-relaxed">

**In short:** over the {headline[0].scored_hours.toLocaleString('en')} hours scored so far,
BMKG's next-day temperature forecasts were off by **{headline[0].mae_c.toFixed(1)} °C** on
average — {headline[0].skill > 0 ? 'better' : 'worse'} than simply assuming the same temperature
as the day before ({headline[0].persistence_mae_c.toFixed(1)} °C off).
{#if rain_headline[0].rain_hours > 0}When it rained, BMKG had forecast rain
**{Math.round(rain_headline[0].hit_rate * 100)}%** of the time.{/if}
Early numbers: they will move as more days come in.

</div>

## Next-day temperature: BMKG vs a naive guess

<BigValue data={headline} value=mae_c title="BMKG error, 0–24 h ahead (°C)" fmt="0.00" />
<BigValue data={headline} value=persistence_mae_c title="'Same as yesterday' error (°C)" fmt="0.00" />
<BigValue data={headline} value=skill title="BMKG skill vs that guess" fmt="+0%;-0%" />

Skill above 0 means BMKG beats "the same temperature as yesterday at this hour"; below 0 means
it doesn't. Based on <Value data={headline} column=scored_hours fmt="#,##0" /> scored hours, so
**an early reading** — see [Accuracy](/accuracy) for why it can move a lot.

{/if}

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

- **Forecast vs reanalysis, not ground truth.** "Actual" weather is Open-Meteo's reanalysis, a
  model estimate. Errors here are BMKG minus that estimate.
- **Missing values stay missing.** BMKG often omits rainfall; it is shown as *not reported*,
  never as 0 mm. Rain is scored only where both the forecast and the reanalysis are known.
- **Times** are stored in UTC and shown in each place's local time (WIB, WITA or WIT).

Pages: [Accuracy](/accuracy) · [Latest forecast](/forecast) · [About the data](/data-quality) · [Earthquakes](/earthquakes)

<Attribution accessDate={status[0].access_label} derived={true} />
