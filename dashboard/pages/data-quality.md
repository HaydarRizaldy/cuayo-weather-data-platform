---
title: About the data
sidebar_position: 4
hide_title: true
---

<script>
	import { tr, lang } from '../../components/i18n.js';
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
select hour_wib, source, location_runs, is_gap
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

What the numbers on this site stand on: every collection run, every forecast hour that could or
couldn't be scored, and how often BMKG leaves rainfall out.

## Terms used on this site

| Term | Meaning |
|---|---|
| **Reanalysis** | A weather model's best reconstruction of what happened, hour by hour (Open-Meteo, ERA5-based). Used here as "actual" weather. It is an estimate, not a weather-station reading. |
| **Lead time** | Hours between BMKG issuing a forecast and the hour it forecasts. 0–24 h = "tomorrow-ish". |
| **Error / MAE** | Forecast minus reanalysis. MAE (mean absolute error) is the typical size of the miss, ignoring direction. |
| **Bias** | The average error with its sign: below 0 means BMKG forecast too cool (or too little), above 0 too warm. |
| **RMSE** | Like MAE but weighs big misses more. |
| **Skill** | How much better BMKG is than a naive guess ("same as yesterday at this hour"): above 0 better, below 0 worse. |
| **Hit rate** | Of the hours it rained, the share where BMKG had forecast rain. |
| **False-alarm ratio** | Of the hours BMKG forecast rain, the share where it stayed dry. |
| **Not reported** | BMKG left the value out. Never treated as 0. |

## How this site is built

1. **Collect:** every hour, BMKG's public forecast and earthquake feeds are fetched for 20 places; every day, Open-Meteo's reanalysis for the previous days. Each response is checked; bad ones are quarantined, never loaded.
2. **Store:** raw responses and typed tables in PostgreSQL (Neon). Loading twice adds nothing (idempotent).
3. **Model:** dbt turns raw data into the tables behind each page, with automated tests on every run (grain, joins, time zones, missing values).
4. **Publish:** this static site is rebuilt from those tables once a day, after the tests pass.

## Collection timeline (BMKG forecast, hourly)

Every hour should have a collection run. Hours with none are gaps, and they are shown here, not hidden.
{gap_summary[0].gap_hours} of {gap_summary[0].hours} hours
since collection began had no run ({Math.round(gap_summary[0].gap_share * 100)}%).
Missing hours lose that hour's forecast snapshot; BMKG issues new forecasts only twice a day, so
the forecasts themselves are rarely lost.

</En>
<Id>

Dasar angka-angka di situs ini: setiap pengambilan data, setiap jam prakiraan yang bisa atau tidak
bisa dinilai, dan seberapa sering BMKG tidak menyertakan curah hujan.

## Istilah di situs ini

| Istilah | Arti |
|---|---|
| **Reanalisis** | Rekonstruksi terbaik model cuaca tentang apa yang terjadi, jam demi jam (Open-Meteo, berbasis ERA5). Dipakai di sini sebagai cuaca "sebenarnya". Ini perkiraan, bukan pembacaan stasiun cuaca. |
| **Jarak waktu (lead time)** | Selisih jam antara saat BMKG merilis prakiraan dan jam yang diprakirakan. 0–24 jam ≈ "untuk besok". |
| **Galat / MAE** | Prakiraan dikurangi reanalisis. MAE (galat absolut rata-rata) adalah besar meleset yang umum, tanpa melihat arah. |
| **Bias** | Galat rata-rata beserta tandanya: di bawah 0 berarti BMKG memprakirakan terlalu dingin (atau terlalu sedikit), di atas 0 terlalu hangat. |
| **RMSE** | Seperti MAE, tetapi memberi bobot lebih pada meleset besar. |
| **Skill** | Seberapa jauh BMKG lebih baik dari tebakan naif ("sama seperti jam ini kemarin"): di atas 0 lebih baik, di bawah 0 lebih buruk. |
| **Tingkat tepat (hit rate)** | Dari jam-jam yang hujan, porsi saat BMKG memang memprakirakan hujan. |
| **Rasio alarm palsu** | Dari jam-jam yang diprakirakan hujan oleh BMKG, porsi yang ternyata kering. |
| **Tidak dilaporkan** | BMKG tidak memberikan nilainya. Tidak pernah dianggap 0. |

## Cara situs ini dibuat

1. **Kumpulkan:** setiap jam, feed prakiraan dan gempa publik BMKG diambil untuk 20 tempat; setiap hari, reanalisis Open-Meteo untuk hari-hari sebelumnya. Setiap respons diperiksa; yang rusak dikarantina, tidak pernah dimuat.
2. **Simpan:** respons mentah dan tabel bertipe di PostgreSQL (Neon). Memuat dua kali tidak menambah apa pun (idempoten).
3. **Modelkan:** dbt mengubah data mentah menjadi tabel di balik setiap halaman, dengan uji otomatis di setiap proses (grain, join, zona waktu, nilai kosong).
4. **Publikasikan:** situs statis ini dibangun ulang dari tabel-tabel itu sekali sehari, setelah semua uji lolos.

## Linimasa pengumpulan (prakiraan BMKG, per jam)

Setiap jam semestinya ada pengambilan data. Jam tanpa pengambilan adalah celah, dan celah itu ditampilkan di sini,
tidak disembunyikan. {gap_summary[0].gap_hours} dari {gap_summary[0].hours} jam sejak pengumpulan
dimulai tidak punya pengambilan ({Math.round(gap_summary[0].gap_share * 100)}%). Jam yang terlewat
kehilangan snapshot prakiraan jam itu; BMKG hanya merilis prakiraan baru dua kali sehari, jadi
prakiraannya sendiri jarang hilang.

</Id>

{#key $lang}
<BarChart data={timeline} x=hour_wib y=location_runs yAxisTitle={$tr('Location runs', 'Pengambilan per lokasi')} xAxisTitle={$tr('Hour (WIB)', 'Jam (WIB)')} sort=false />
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

Share of BMKG forecast hours with no rainfall value. These are kept as *unknown*, never as 0 mm.

</En>
<Id>

## Pelaporan curah hujan BMKG

Porsi jam prakiraan BMKG tanpa nilai curah hujan. Jam-jam ini disimpan sebagai *tidak diketahui*,
tidak pernah sebagai 0 mm.

</Id>

{#key $lang}
<BarChart data={rain_missing} x=run_date_wib y=precipitation_null_rate yFmt="0%" yMax=1 yAxisTitle={$tr('Rainfall missing (WIB date)', 'Curah hujan kosong (tanggal WIB)')} />
{/key}

<En>

## Which forecast hours were scored

Every forecast hour is accounted for: **matched** (scored), **awaiting** (reanalysis not
available yet, which is normal), **missing** (inside the reanalysis period but no reanalysis row; this
should be 0), or **negative lead** (forecast time before issue time; excluded).

</En>
<Id>

## Jam prakiraan mana yang dinilai

Setiap jam prakiraan tercatat: **cocok** (dinilai), **menunggu** (reanalisis belum tersedia, ini wajar),
**hilang** (dalam periode reanalisis tetapi tanpa baris reanalisis; seharusnya 0), atau **jarak
negatif** (jam prakiraan sebelum jam rilis; dikecualikan).

</Id>

{#key $lang}
<DataTable data={coverage} rows=30>
  <Column id=city title={$tr('City', 'Kota')} />
  <Column id=region title={$tr('Region', 'Wilayah')} />
  <Column id=forecast_hours title={$tr('Forecast hours', 'Jam prakiraan')} fmt="#,##0" />
  <Column id=matched title={$tr('Matched', 'Cocok')} fmt="#,##0" />
  <Column id=awaiting_actual title={$tr('Awaiting', 'Menunggu')} fmt="#,##0" />
  <Column id=missing_actual title={$tr('Missing', 'Hilang')} fmt="#,##0" />
  <Column id=negative_lead title={$tr('Negative lead', 'Jarak negatif')} />
</DataTable>
{/key}

<Attribution accessDate={status[0].access_label} derived={true} />
