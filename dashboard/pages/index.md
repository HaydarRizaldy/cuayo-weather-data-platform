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
what the weather turned out to be, using Open-Meteo reanalysis.

<BigValue data={status} value=forecast_hours title="Forecast hours collected" fmt="#,##0" />
<BigValue data={status} value=forecast_issues title="BMKG forecast issues" />
<BigValue data={status} value=matched_pairs title="Forecast hours scored" fmt="#,##0" />
<BigValue data={status} value=days_with_accuracy title="Days with accuracy data" />

Collecting since **<Value data={status} column=since_label />**. Reanalysis runs through
**<Value data={status} column=reanalysis_label />**.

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
but have no reanalysis row. They are excluded from accuracy and listed on the Data quality page.
</Alert>

{/if}

## Read this first

- **Forecast vs reanalysis, not ground truth.** "Actual" weather is Open-Meteo's reanalysis, a
  model estimate. Errors here are BMKG minus that estimate.
- **Missing values stay missing.** BMKG often omits rainfall; it is shown as *not reported*,
  never as 0 mm. Rain is scored only where both the forecast and the reanalysis are known.
- **Times** are stored in UTC and shown in each place's local time (WIB, WITA or WIT).

Pages: [Accuracy](/accuracy) · [Latest forecast](/forecast) · [Data quality](/data-quality) · [Earthquakes](/earthquakes)

<Attribution accessDate={status[0].access_label} derived={true} />
