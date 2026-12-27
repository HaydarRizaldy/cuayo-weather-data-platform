---
title: Earthquakes
sidebar_position: 3
hide_title: true
og:
  image: https://cuayo.vercel.app/og.png
---

<script>
	import { tr, lang } from '../../components/i18n.js';
	import { chart, bars } from '../../components/chart-style.js';
</script>

```sql quakes
-- Labels live here, not in a .map(): the table's search only works on a query.
select *, if(possible_duplicate, 'Yes', 'No') as duplicate_en, if(possible_duplicate, 'Ya', 'Tidak') as duplicate_id
from cuayo.earthquakes where not _placeholder order by event_time desc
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

<h1 class="cuayo-page-title"><En inline>Earthquakes</En><Id inline>Gempa bumi</Id></h1>

<DataLabel kind=original />

<En>

Earthquakes reported by BMKG, collected every hour from its three public feeds: the latest
event, recent magnitude 5+ events, and recent felt events. One event can show up in several
feeds and in many hourly runs, but it’s stored **once**.

</En>
<Id>

Gempa yang dilaporkan BMKG, dikumpulkan setiap jam dari tiga feed publiknya: gempa terbaru,
gempa magnitudo 5+ terakhir, dan gempa dirasakan terakhir. Satu kejadian bisa muncul di beberapa feed
dan di banyak run per jam, tapi hanya disimpan **sekali**.

</Id>

{#key $lang}
<BigValue data={summary} value=events title={$tr('Events collected', 'Kejadian terkumpul')} />
<BigValue data={summary} value=m5_plus title={$tr('Magnitude 5+', 'Magnitudo 5+')} />
<BigValue data={summary} value=felt title={$tr('Felt', 'Dirasakan')} />
{/key}

{#if summary[0].possible_duplicates > 0}

<Alert status=warning>
<En>{summary[0].possible_duplicates} events have another event within 2 minutes and 100 km (a CUAYO check, not BMKG data).
BMKG gives no event ID, so a revised event can look like a new one. We flag these below
instead of merging them.</En><Id>{summary[0].possible_duplicates} kejadian punya kejadian lain dalam rentang 2 menit dan 100 km (pemeriksaan CUAYO, bukan data BMKG).
BMKG tidak memberi ID kejadian, jadi kejadian yang direvisi bisa terlihat seperti kejadian baru.
Kejadian seperti ini ditandai di bawah, tidak digabung.</Id>
</Alert>

{/if}

{#if quakes.length > 0}

<!-- Classic Evidence's default Carto basemap now needs an API key; OpenStreetMap tiles
     (no key, attribution required) are used instead. -->
<PointMap data={quakes} lat=lat long=lon value=magnitude pointName=region height=420
  basemap={'https://tile.openstreetmap.org/{z}/{x}/{y}.png'}
  attribution="© OpenStreetMap contributors" />

{#key $lang}
<div class="quake-cards all">
<DataTable data={quakes} rows=25 search=true>
  <Column id=time_wib title={$tr('Time (WIB)', 'Waktu (WIB)')} />
  <Column id=magnitude title={$tr('Magnitude', 'Magnitudo')} fmt="0.0" />
  <Column id=depth_km title={$tr('Depth (km)', 'Kedalaman (km)')} />
  <Column id=region title={$tr('Region', 'Wilayah')} wrap=true />
  <Column id=felt_report title={$tr('Felt (MMI)', 'Dirasakan (MMI)')} wrap=true />
  <Column id=tsunami_potential title={$tr('BMKG note (Potensi)', 'Catatan BMKG (Potensi)')} wrap=true />
  <Column id=feeds title="Feeds" />
  <Column id={$tr('duplicate_en', 'duplicate_id')} title={$tr('Possible duplicate (CUAYO check)', 'Kemungkinan duplikat (pemeriksaan CUAYO)')} />
</DataTable>
</div>
{/key}

<En>

## How fast does BMKG publish?

For quakes that happened after CUAYO started collecting: how long until each one first appeared in
BMKG’s feeds. CUAYO checks every hour, so each figure is an upper bound: up to ~60 minutes of it
can be our polling interval rather than BMKG.

</En>
<Id>

## Seberapa cepat BMKG mempublikasikan?

Untuk gempa yang terjadi setelah CUAYO mulai mengumpulkan data: berapa lama sampai gempa itu pertama
kali muncul di feed BMKG. CUAYO mengecek setiap jam, jadi tiap angka adalah batas atas: sampai ~60
menit di antaranya bisa jadi karena interval polling kami, bukan BMKG.

</Id>

{#if live[0].live_events > 0}

{#key $lang}
<BigValue data={live} value=live_events title={$tr('Quakes caught live', 'Gempa terpantau langsung')} />
<BigValue data={live} value=median_min title={$tr('Median time to appear (min)', 'Median waktu muncul (menit)')} fmt="0" />
<BigValue data={live} value=max_min title={$tr('Slowest (min)', 'Paling lambat (menit)')} fmt="0" />

<div class="quake-cards live">
<DataTable data={live_list}>
  <Column id=time_wib title={$tr('Time (WIB)', 'Waktu (WIB)')} />
  <Column id=magnitude title={$tr('Magnitude', 'Magnitudo')} fmt="0.0" />
  <Column id=region title={$tr('Region', 'Wilayah')} wrap=true />
  <Column id=seen_after_minutes title={$tr('First seen after (min)', 'Pertama terlihat setelah (menit)')} />
  <Column id=feeds title="Feeds" />
</DataTable>
</div>
{/key}

{:else}

<Alert status=info><En inline>No quake has happened since collection began.</En><Id inline>Belum ada gempa sejak pengumpulan dimulai.</Id></Alert>

{/if}

<En>

## Magnitude and depth

How often each magnitude shows up (half-unit bins), and how deep the quakes were. Most are
small and shallow; the deep ones are usually subduction-zone quakes.

</En>
<Id>

## Magnitudo dan kedalaman

Seberapa sering tiap magnitudo muncul (kelompok per setengah satuan), dan seberapa dalam gempanya.
Sebagian besar kecil dan dangkal; gempa dalam biasanya gempa di zona subduksi.

</Id>

{#key $lang}
<BarChart data={mag_bins} x=magnitude_from y=events xAxisTitle={$tr('Magnitude (from)', 'Magnitudo (dari)')} yAxisTitle={$tr('Events', 'Kejadian')} sort=false xFmt="0.0" echartsOptions={chart} seriesOptions={bars} />

<ScatterPlot data={quakes} x=magnitude y=depth_km xAxisTitle={$tr('Magnitude', 'Magnitudo')} yAxisTitle={$tr('Depth (km)', 'Kedalaman (km)')} tooltipTitle=region xFmt="0.0" yMin=0 echartsOptions={{ ...chart, grid: { top: 30 }, yAxis: { inverse: true, nameLocation: 'start', nameTextStyle: { verticalAlign: 'bottom', padding: [0, 5, 6, 0] } } }} />
{/key}

<En>

The feeds only list recent events (latest, recent M5+, recent felt), so these counts describe
what BMKG published while CUAYO was collecting, not all of Indonesia’s seismic activity.

</En>
<Id>

Feed-nya hanya memuat kejadian terbaru (terbaru, M5+ terakhir, dirasakan terakhir), jadi jumlah ini
menggambarkan apa yang dipublikasikan BMKG selama CUAYO mengumpulkan data, bukan seluruh aktivitas
gempa di Indonesia.

</Id>

{:else}

<Alert status=info><En inline>No earthquake events collected yet.</En><Id inline>Belum ada kejadian gempa yang terkumpul.</Id></Alert>

{/if}

<En>

Times are BMKG’s origin times, stored in UTC and shown in WIB. A dash (–) in a cell means the feed that event came from doesn’t include that field, not that the answer is "no". Felt reports come from the felt feed, and BMKG’s
*Potensi* note (usually tsunami potential) comes from the M5+ and latest feeds.

</En>
<Id>

Waktu adalah waktu kejadian dari BMKG, disimpan dalam UTC dan ditampilkan dalam WIB. Tanda strip (–)
di sel berarti feed asal kejadian itu tidak memuat kolom tersebut, bukan berarti jawabannya "tidak". Laporan dirasakan berasal dari feed
gempa dirasakan, dan catatan *Potensi* BMKG (biasanya potensi tsunami) berasal dari feed M5+ dan
terbaru.

</Id>

<Attribution accessDate={summary[0].access_label} title="Gempabumi" link="https://www.bmkg.go.id/publik/gempa" reanalysis={false} />
