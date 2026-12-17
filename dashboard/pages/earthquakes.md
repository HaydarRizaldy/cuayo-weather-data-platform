---
title: Earthquakes
---

```sql quakes
select * from cuayo.earthquakes where not _placeholder order by event_time desc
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

{:else}

<Alert status=info>No earthquake events collected yet.</Alert>

{/if}

Times are BMKG's origin times, stored in UTC and shown in WIB. "—" means the feed an event came
from doesn't carry that field (felt reports come from the felt feed; BMKG's *Potensi* note — usually
tsunami potential — from the M5+ and latest feeds); it is not a "no".

<Attribution accessDate={summary[0].access_label} title="Gempabumi" link="https://www.bmkg.go.id/publik/gempa" reanalysis={false} />
