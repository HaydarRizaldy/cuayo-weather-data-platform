---
title: About the data
sidebar_position: 4
hide_title: true
og:
  image: https://cuayo.vercel.app/og.png
---

<script>
	import { tr, lang, idDate } from '../../components/i18n.js';
	import { chart, bars, hourly } from '../../components/chart-style.js';
	$: tl = hourly(timeline.map((r) => ({ ...r, local_time: r.hour_wib })), { time: 'hour_utc', unit: '', digits: 0, label: (s) => ($lang === 'id' ? idDate(s) : s) });
</script>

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
select hour_utc, hour_wib, source, location_runs, is_gap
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

<h1 class="cuayo-page-title"><En inline>About the data</En><Id inline>Tentang data</Id></h1>

<DataLabel kind=derived />

<En>

What every number on this site rests on: each collection run, every forecast hour that could or
couldn’t be scored, and how often BMKG leaves rainfall out.

## Terms used on this site

| Term | Meaning |
|---|---|
| **Reanalysis** | A weather model’s best reconstruction of what happened, hour by hour (Open-Meteo, based on ERA5). We use it as the "actual" weather. It’s an estimate, not a weather-station reading. |
| **Lead time** | The hours between BMKG issuing a forecast and the hour it forecasts. 0–24 h is roughly "tomorrow". |
| **Error / MAE** | Forecast minus reanalysis. MAE (mean absolute error) is the typical size of a miss, whichever direction it goes. |
| **Bias** | The average error, keeping its sign: below 0 means BMKG forecast too cool (or too little), above 0 too warm. |
| **RMSE** | Like MAE, but big misses count more. |
| **Skill** | How much better BMKG does than a naive guess ("same as yesterday at this hour"): above 0 is better, below 0 is worse. |
| **Hit rate** | Of the hours when it rained, the share where BMKG had forecast rain. |
| **False-alarm ratio** | Of the hours when BMKG forecast rain, the share that stayed dry. |
| **Not reported** | BMKG left the value out. We never treat it as 0. |

## How this site is built

1. **Collect:** every hour, we fetch BMKG’s public forecast and earthquake feeds for 20 places, and every day, Open-Meteo’s reanalysis for the previous days. Each response is checked; bad ones are quarantined and never loaded.
2. **Store:** raw responses and typed tables live in PostgreSQL (Neon). Loading the same data twice adds nothing (idempotent).
3. **Model:** dbt turns the raw data into the tables behind each page, with automated tests on every run (grain, joins, time zones, missing values).
4. **Publish:** this static site is rebuilt from those tables once a day, after the tests pass.

## Collection timeline (BMKG forecast, hourly)

Every hour should have a collection run. Hours without one are gaps, and we show them here instead
of hiding them. {gap_summary[0].gap_hours} of {gap_summary[0].hours} hours
since collection began had no run ({Math.round(gap_summary[0].gap_share * 100)}%).
A missed hour loses that hour’s forecast snapshot, but BMKG only issues new forecasts twice a day,
so the forecasts themselves are rarely lost.

</En>
<Id>

Dasar dari semua angka di situs ini: setiap pengambilan data, setiap jam forecast yang bisa atau tidak
bisa dinilai, dan seberapa sering BMKG tidak menyertakan curah hujan.

## Istilah di situs ini

| Istilah | Arti |
|---|---|
| **Reanalysis** | Rekonstruksi terbaik model cuaca tentang apa yang terjadi, jam demi jam (Open-Meteo, berbasis ERA5). Di sini dipakai sebagai cuaca "sebenarnya". Ini estimasi, bukan hasil pengukuran stasiun cuaca. |
| **Lead time** | Selisih jam antara saat BMKG merilis forecast dan jam yang diprakirakan. 0–24 jam kurang lebih "untuk besok". |
| **Error / MAE** | Forecast dikurangi reanalysis. MAE (mean absolute error) adalah besar meleset yang umum, tanpa melihat arahnya. |
| **Bias** | Rata-rata error beserta tandanya: di bawah 0 berarti BMKG memprakirakan terlalu dingin (atau terlalu sedikit), di atas 0 terlalu hangat. |
| **RMSE** | Mirip MAE, tapi meleset yang besar diberi bobot lebih. |
| **Skill** | Seberapa jauh BMKG lebih baik dari tebakan naif ("sama seperti jam ini kemarin"): di atas 0 lebih baik, di bawah 0 lebih buruk. |
| **Hit rate** | Dari jam-jam yang hujan, porsi saat BMKG memang memprakirakan hujan. |
| **False-alarm ratio** | Dari jam-jam yang diprakirakan hujan oleh BMKG, porsi yang ternyata kering. |
| **Tidak dilaporkan** | BMKG tidak memberikan nilainya. Tidak pernah dianggap 0. |

## Cara situs ini dibuat

1. **Kumpulkan:** setiap jam, feed forecast dan gempa publik BMKG diambil untuk 20 tempat, dan setiap hari, reanalysis Open-Meteo untuk hari-hari sebelumnya. Setiap respons dicek; yang rusak dikarantina dan tidak pernah dimuat.
2. **Simpan:** respons mentah dan tabel bertipe disimpan di PostgreSQL (Neon). Memuat data yang sama dua kali tidak menambah apa pun (idempotent).
3. **Modelkan:** dbt mengubah data mentah jadi tabel di balik setiap halaman, dengan test otomatis di setiap run (grain, join, zona waktu, nilai kosong).
4. **Publikasikan:** situs statis ini di-build ulang dari tabel-tabel itu sekali sehari, setelah semua test lolos.

## Linimasa pengumpulan (forecast BMKG, per jam)

Setiap jam seharusnya ada satu pengambilan data. Jam tanpa pengambilan adalah celah, dan celah itu
ditampilkan di sini, tidak disembunyikan. {gap_summary[0].gap_hours} dari {gap_summary[0].hours} jam sejak pengumpulan
dimulai tidak punya pengambilan ({Math.round(gap_summary[0].gap_share * 100)}%). Jam yang terlewat
kehilangan snapshot forecast jam itu, tapi BMKG hanya merilis forecast baru dua kali sehari, jadi
forecast-nya sendiri jarang hilang.

</Id>

{#key $lang}
<BarChart data={tl.data} x=h y=location_runs yAxisTitle={$tr('Runs per location', 'Pengambilan per lokasi')} xAxisTitle={$tr('Hour (WIB)', 'Jam (WIB)')} sort=false echartsOptions={tl.options} seriesOptions={{ ...bars, barMaxWidth: 7 }} />
{/key}

<En>

## Collection runs (per day, WIB)

</En>
<Id>

## Pengambilan data (per hari, WIB)

</Id>

{#key $lang}
<DataTable data={health} rows=20>
  <Column id=run_date_wib title={$tr('Date', 'Tanggal')} />
  <Column id=source title={$tr('Source', 'Sumber')} />
  <Column id=runs title={$tr('Runs', 'Pengambilan')} />
  <Column id=success title={$tr('New data', 'Data baru')} />
  <Column id=unchanged title={$tr('Unchanged', 'Tidak berubah')} />
  <Column id=skipped title={$tr('Skipped', 'Dilewati')} />
  <Column id=quarantined title={$tr('Quarantined', 'Dikarantina')} />
  <Column id=failed title={$tr('Failed', 'Gagal')} />
</DataTable>
{/key}

<En>

## BMKG rainfall reporting

The share of BMKG forecast hours with no rainfall value. We keep these as *unknown*, never as 0 mm.

</En>
<Id>

## Pelaporan curah hujan BMKG

Porsi jam forecast BMKG yang tidak punya nilai curah hujan. Jam-jam ini disimpan sebagai *tidak
diketahui*, tidak pernah sebagai 0 mm.

</Id>

{#key $lang}
<BarChart data={rain_missing} x=run_date_wib y=precipitation_null_rate yFmt="0%" yMax=1 echartsOptions={chart} seriesOptions={bars} yAxisTitle={$tr('Rainfall missing (WIB date)', 'Curah hujan kosong (tanggal WIB)')} />
{/key}

<En>

## Which forecast hours were scored

Every forecast hour is accounted for: **matched** (scored), **awaiting** (reanalysis isn’t
available yet, which is normal), **missing** (inside the reanalysis period but with no reanalysis
row; this should be 0), or **negative lead** (forecast time before issue time; excluded).

</En>
<Id>

## Jam forecast mana yang dinilai

Setiap jam forecast tercatat: **cocok** (dinilai), **menunggu** (reanalysis belum tersedia, ini normal),
**hilang** (masuk periode reanalysis tapi tidak ada baris reanalysis-nya; seharusnya 0), atau **lead
negatif** (jam forecast sebelum jam rilis; dikecualikan).

</Id>

{#key $lang}
<DataTable data={coverage} rows=30>
  <Column id=city title={$tr('City', 'Kota')} />
  <Column id=region title={$tr('Region', 'Wilayah')} />
  <Column id=forecast_hours title={$tr('Forecast hours', 'Jam forecast')} fmt="#,##0" />
  <Column id=matched title={$tr('Matched', 'Cocok')} fmt="#,##0" />
  <Column id=awaiting_actual title={$tr('Awaiting', 'Menunggu')} fmt="#,##0" />
  <Column id=missing_actual title={$tr('Missing', 'Hilang')} fmt="#,##0" />
  <Column id=negative_lead title={$tr('Negative lead', 'Lead negatif')} />
</DataTable>
{/key}

<Attribution accessDate={status[0].access_label} derived={true} />
