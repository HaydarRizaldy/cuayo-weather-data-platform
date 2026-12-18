---
title: Earthquakes
sidebar_position: 3
---

```sql quakes
select * from cuayo.earthquakes where not _placeholder order by event_time desc
```

```sql live
select
    count(seen_after_minutes) as live_events,
    median(seen_after_minutes) as median_min,
    min(seen_after_minutes) as min_min,
    max(seen_after_minutes) as max_min
from cuayo.earthquakes
where not _placeholder
```

```sql live_list
select time_wib, magnitude, region, seen_after_minutes, feeds
from cuayo.earthquakes
where not _placeholder and seen_after_minutes is not null
order by event_time desc
```

```sql mag_bins
select floor(magnitude * 2) / 2 as magnitude_from, count(*) as events
from cuayo.earthquakes where not _placeholder
group by 1 order by 1
```

```sql summary
select
    count(*) as events,
    count(*) filter (where magnitude >= 5) as m5_plus,
    count(*) filter (where is_felt) as felt,
    count(*) filter (where possible_duplicate) as possible_duplicates,
    max(access_label) as access_label
from cuayo.earthquakes
where not _placeholder
```

<DataLabel kind=original />

Earthquakes reported by BMKG, collected every hour from its three public feeds — the latest
event, recent magnitude 5+ events, and recent felt events. One event can appear in several
feeds and in many hourly runs; it is stored **once**.

<BigValue data={summary} value=events title="Events collected" />
<BigValue data={summary} value=m5_plus title="Magnitude 5+" />
<BigValue data={summary} value=felt title="Felt" />

{#if summary[0].possible_duplicates > 0}

<Alert status=warning>
<Value data={summary} column=possible_duplicates /> events have another event within 2 minutes (a CUAYO check, not BMKG data)
and 100 km. BMKG gives no event id, so a revised event can look like a new one; these are
flagged below, not merged.
</Alert>

{/if}

{#if quakes.length > 0}

<!-- Classic Evidence's default Carto basemap now needs an API key; OpenStreetMap tiles
     (no key, attribution required) are used instead. -->
<PointMap data={quakes} lat=lat long=lon value=magnitude pointName=region height=420
  basemap={'https://tile.openstreetmap.org/{z}/{x}/{y}.png'}
  attribution="© OpenStreetMap contributors" />

<DataTable data={quakes} rows=25 search=true>
  <Column id=time_wib title="Time (WIB)" />
  <Column id=magnitude title="Magnitude" />
  <Column id=depth_km title="Depth (km)" />
  <Column id=region title="Region" wrap=true />
  <Column id=felt_report title="Felt (MMI)" wrap=true />
  <Column id=tsunami_potential title="BMKG note (Potensi)" wrap=true />
  <Column id=feeds title="Feeds" />
  <Column id=possible_duplicate title="Possible duplicate (CUAYO check)" />
</DataTable>

## How quickly does BMKG publish?

For quakes that happened after CUAYO started collecting, the time until each first appeared in
BMKG's feeds. CUAYO checks hourly, so each figure is an upper bound: up to ~60 minutes of it can
be our polling interval rather than BMKG.

{#if live[0].live_events > 0}

<BigValue data={live} value=live_events title="Quakes seen live" />
<BigValue data={live} value=median_min title="Median time to appear (min)" fmt="0" />
<BigValue data={live} value=max_min title="Slowest (min)" fmt="0" />

<DataTable data={live_list}>
  <Column id=time_wib title="Time (WIB)" />
  <Column id=magnitude title="Magnitude" />
  <Column id=region title="Region" wrap=true />
  <Column id=seen_after_minutes title="First seen after (min)" />
  <Column id=feeds title="Feeds" />
</DataTable>

{:else}

<Alert status=info>No quake has happened since collection began yet.</Alert>

{/if}

## Magnitude and depth

How often each magnitude appears (half-unit bins), and how deep the quakes were. Most are
small and shallow; deep events are typically subduction-zone quakes.

<BarChart data={mag_bins} x=magnitude_from y=events xAxisTitle="Magnitude (from)" yAxisTitle="Events" sort=false />

<ScatterPlot data={quakes} x=magnitude y=depth_km xAxisTitle="Magnitude" yAxisTitle="Depth (km)" tooltipTitle=region />

The feeds list only recent events (latest, recent M5+, recent felt), so these counts describe
what BMKG published while CUAYO was collecting, not Indonesia's full seismicity.

{:else}

<Alert status=info>No earthquake events collected yet.</Alert>

{/if}

Times are BMKG's origin times, stored in UTC and shown in WIB. "—" means the feed an event came
from doesn't carry that field (felt reports come from the felt feed; BMKG's *Potensi* note — usually
tsunami potential — from the M5+ and latest feeds); it is not a "no".

<Attribution accessDate={summary[0].access_label} title="Gempabumi" link="https://www.bmkg.go.id/publik/gempa" reanalysis={false} />
