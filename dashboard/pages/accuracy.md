---
title: Forecast accuracy
sidebar_position: 1
hide_title: true
---

<script>
	import { tr, lang } from '../../components/i18n.js';
	$: ID = $lang === 'id';
	const signed = (r) => (r == null ? '–' : (r > 0 ? '+' : '') + r.toFixed(2));
	const LEAD = { '0-24h': '0–24 jam', '24-48h': '24–48 jam', '48-72h': '48–72 jam' };
	$: lead = (rows) => (ID ? rows.map((r) => ({ ...r, lead_bucket: LEAD[r.lead_bucket] ?? r.lead_bucket })) : rows);
	const LINE = { 'What happened (reanalysis)': 'Yang terjadi (reanalisis)', 'BMKG, 0–24 h ahead': 'BMKG, 0–24 jam sebelumnya', 'BMKG, 24–48 h ahead': 'BMKG, 24–48 jam sebelumnya', 'Same hour yesterday (baseline)': 'Jam yang sama kemarin (pembanding)' };
	const LINE_COLORS = ['#10B981', '#3B82F6', '#A855F7', '#F59E0B'];
	$: lineName = (en) => (ID ? LINE[en] ?? en : en);
	$: lineOrder = Object.keys(LINE).map(lineName);
	$: lineColors = Object.fromEntries(Object.keys(LINE).map((k, i) => [lineName(k), LINE_COLORS[i]]));
	$: fvaL = (rows) => (ID ? rows.map((r) => ({ ...r, line: lineName(r.line) })) : rows);
	const SET = { Jabodetabek: 'Jabodetabek', National: 'Nasional', 'National + Jabodetabek': 'Nasional + Jabodetabek' };
	$: cityL = (rows) => (ID ? rows.map((r) => ({ ...r, location_set: SET[r.location_set] ?? r.location_set, ranked_label: r.ranked_label === 'Yes' ? 'Ya' : 'Belum' })) : rows);
	const VAR = { Humidity: 'Kelembapan', 'Wind speed': 'Kecepatan angin', 'Cloud cover': 'Tutupan awan' };
	$: varL = (rows) => (ID ? rows.map((r) => ({ ...r, variable: VAR[r.variable] ?? r.variable, unit: r.unit === '%-points' ? 'poin %' : r.unit })) : rows);
	$: catL = (rows, names) => (ID ? rows.map((r) => ({ ...r, weather_category: names.find((n) => n.weather_desc_en === r.weather_category)?.weather_desc_id ?? (r.weather_category === '(no category)' ? '(tanpa kategori)' : r.weather_category), counted_as_rain: r.counted_as_rain === 'Yes' ? 'Ya' : 'Tidak' })) : rows);
</script>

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

```sql weather_names
select * from cuayo.weather_conditions where not _placeholder
```

<h1 class="cuayo-page-title"><En inline>Forecast accuracy</En><Id inline>Akurasi prakiraan</Id></h1>

<DataLabel kind=derived />

<En>

Scores cover the **20 locations currently monitored**. Villages retired from the list keep their
history in the database but are left out here.

</En>
<Id>

Skor mencakup **20 lokasi yang saat ini dipantau**. Kelurahan/desa yang sudah dikeluarkan dari
daftar tetap tersimpan riwayatnya di basis data, tetapi tidak ditampilkan di sini.

</Id>

{#if by_lead.length == 0}

<Alert status=info>
<En>Nothing to score yet: no collected forecast hour has reanalysis so far. This page fills in
automatically once it does.</En><Id>Belum ada yang bisa dinilai: belum ada jam prakiraan terkumpul yang punya reanalisis.
Halaman ini terisi otomatis begitu tersedia.</Id>
</Alert>

{:else}

{#if by_lead.some(r => r.scored_hours < 200)}

<Alert status=warning>
<En><b>Early results.</b> At least one lead-time bucket has fewer than 200 scored forecast hours, so
these numbers can still move a lot. Read them as provisional; the scored-hours column shows how
much each figure rests on.</En><Id><b>Hasil awal.</b> Setidaknya satu kelompok jarak waktu punya kurang dari 200 jam prakiraan
yang dinilai, jadi angka-angka ini masih bisa banyak berubah. Anggap sebagai sementara; kolom jam
dinilai menunjukkan dasar tiap angka.</Id>
</Alert>

{/if}

<En>

## Is BMKG better than a naive guess?

An error of 0.8 °C means little on its own. The question is whether BMKG beats the simplest
possible forecast: **"the same temperature as at this hour yesterday"** (more precisely, the same
clock hour on the last full day before BMKG issued its forecast, so the guess only uses what was
known at the time). **Skill** compares the two: above 0 means BMKG is better than the guess, 0
means no better, below 0 means worse.

</En>
<Id>

## Apakah BMKG lebih baik dari tebakan naif?

Galat 0.8 °C tidak banyak berarti jika berdiri sendiri. Pertanyaannya: apakah BMKG mengalahkan
prakiraan paling sederhana, yaitu **"suhu sama seperti jam ini kemarin"** (tepatnya, jam yang sama
pada hari penuh terakhir sebelum BMKG merilis prakiraannya, sehingga tebakan hanya memakai apa yang
sudah diketahui saat itu). **Skill** membandingkan keduanya: di atas 0 berarti BMKG lebih baik dari
tebakan, 0 berarti tidak lebih baik, di bawah 0 berarti lebih buruk.

</Id>

{#key $lang}
<DataTable data={lead(by_lead)}>
  <Column id=lead_bucket title={$tr('Lead time', 'Jarak waktu')} />
  <Column id=skill_n title={$tr('Hours compared', 'Jam dibandingkan')} fmt="#,##0" />
  <Column id=skill_bmkg_mae_c title={$tr('BMKG error (°C)', 'Galat BMKG (°C)')} fmt="0.00" />
  <Column id=persistence_mae_c title={$tr('Naive guess error (°C)', 'Galat tebakan naif (°C)')} fmt="0.00" />
  <Column id=skill title="Skill" fmt="+0%;-0%" contentType=delta />
</DataTable>
{/key}

<Alert status=info>
<En><b>How to read this, early on.</b> Two things handicap BMKG here. BMKG publishes temperatures in
whole degrees, which alone adds about 0.24 °C of error. And the naive guess is taken from the same
reanalysis used as "what happened", so it shares that model's own quirks. With only a day or two
of data, a calm spell also flatters "same as yesterday". The comparison becomes meaningful after
a few weeks, across changing weather.</En><Id><b>Cara membacanya di tahap awal.</b> Dua hal merugikan BMKG di sini. BMKG merilis suhu
dalam derajat bulat, yang dengan sendirinya menambah galat sekitar 0.24 °C. Selain itu, tebakan naif
diambil dari reanalisis yang sama yang dipakai sebagai "yang terjadi", sehingga ikut mewarisi
kekhasan model itu. Dengan data baru satu-dua hari, cuaca yang tenang juga menguntungkan "sama
seperti kemarin". Perbandingan ini baru bermakna setelah beberapa minggu, saat cuaca berganti-ganti.</Id>
</Alert>

<En>

## Forecast vs what happened

The clearest way to see accuracy: BMKG's forecast for each hour against the reanalysis for that
hour, for one place over the last 7 days of reanalysis.

</En>
<Id>

## Prakiraan vs yang terjadi

Cara paling jelas melihat akurasi: prakiraan BMKG untuk tiap jam dibandingkan dengan reanalisis
untuk jam itu, di satu tempat selama 7 hari reanalisis terakhir.

</Id>

<Dropdown data={fva_cities} name=fva_city value=city defaultValue="Kota Adm. Jakarta Pusat" />

{#if fva.length > 0}

{#key $lang}
<LineChart data={fvaL(fva)} x=local_time y=temperature_c series=line
  seriesOrder={lineOrder}
  seriesColors={lineColors}
  yAxisTitle={$tr('Temperature (°C)', 'Suhu (°C)')} yMin=20 sort=false
  title={`${fva_place[0].location_name} · ${$tr('local time', 'waktu setempat')}`} />
{/key}

<En>

Gaps in a BMKG line mean BMKG published no forecast for that hour from that lead time (CUAYO
started collecting on 17 Dec 2026), not a value of zero.

</En>
<Id>

Celah pada garis BMKG berarti BMKG tidak merilis prakiraan untuk jam itu dari jarak waktu tersebut
(CUAYO mulai mengumpulkan pada 17 Des 2026), bukan nilai nol.

</Id>

{:else}

<Alert status=info><En inline>No paired hours for this place yet.</En><Id inline>Belum ada jam berpasangan untuk tempat ini.</Id></Alert>

{/if}

<En>

## Temperature: does accuracy drop with lead time?

Mean absolute error (°C) of BMKG temperature forecasts against reanalysis, by how far ahead the
forecast was made. Bias above 0 means BMKG forecast too warm.

</En>
<Id>

## Suhu: apakah akurasi turun seiring jarak waktu?

Galat absolut rata-rata (°C) prakiraan suhu BMKG terhadap reanalisis, menurut seberapa jauh ke
depan prakiraan dibuat. Bias di atas 0 berarti BMKG memprakirakan terlalu hangat.

</Id>

{#key $lang}
<BarChart data={lead(by_lead)} x=lead_bucket y=mae_c sort=false yAxisTitle={$tr('MAE (°C)', 'Galat absolut rata-rata (°C)')} />

<DataTable data={lead(by_lead)}>
  <Column id=lead_bucket title={$tr('Lead time', 'Jarak waktu')} />
  <Column id=scored_hours title={$tr('Scored hours', 'Jam dinilai')} fmt="#,##0" />
  <Column id=days title={$tr('Days', 'Hari')} />
  <Column id=mae_c title="MAE (°C)" fmt="0.00" />
  <Column id=bias_c title="Bias (°C)" fmt="+0.00;-0.00" />
  <Column id=rmse_c title="RMSE (°C)" fmt="0.00" />
</DataTable>
{/key}

<En>

### Over time

Daily error by lead time. Once weeks of data build up, a lasting step here would hint that BMKG
changed its forecasting model.

</En>
<Id>

### Dari waktu ke waktu

Galat harian menurut jarak waktu. Setelah data terkumpul berminggu-minggu, lonjakan yang menetap di
sini bisa menandakan BMKG mengganti model prakiraannya.

</Id>

{#key $lang}
<LineChart data={lead(over_time)} x=valid_date y=mae_c series=lead_bucket yAxisTitle={$tr('MAE (°C)', 'Galat absolut rata-rata (°C)')} yMin=0 sort=false />
{/key}

<En>

## Time of day (0–24 h ahead)

Does BMKG miss the afternoon peak or the night-time low? Error by each place's local clock hour.
Bias below 0 means BMKG forecast too cool at that hour.

</En>
<Id>

## Waktu dalam sehari (0–24 jam ke depan)

Apakah BMKG meleset pada puncak siang atau titik terendah malam? Galat menurut jam setempat tiap
lokasi. Bias di bawah 0 berarti BMKG memprakirakan terlalu dingin pada jam itu.

</Id>

{#key $lang}
<BarChart data={by_hour} x=hour y=bias_c yAxisTitle="Bias (°C)" xAxisTitle={$tr('Local hour', 'Jam setempat')} yFmt="+0.0;-0.0" sort=false />

<Heatmap data={by_hour_city} x=hour y=city value=bias_c xSort=hour_sort ySort=city ySortOrder=asc valueFmt="+0.0;-0.0" min=-3 max=3 colorPalette={['#3B82F6', '#94A3B8', '#F59E0B']} title={$tr('Bias by place and local hour (°C) · blue = too cool, amber = too warm', 'Bias per tempat dan jam setempat (°C) · biru = terlalu dingin, kuning = terlalu hangat')} />
{/key}

<En>

Blank cells are hours with no scored forecast yet.

## By place

A place's error is only comparable with another's when both rest on enough hours. Each figure
shows a **95% range** (±), and places are **ranked only once they have 100 scored hours**.

</En>
<Id>

Sel kosong adalah jam yang belum punya prakiraan dinilai.

## Per tempat

Galat satu tempat baru bisa dibandingkan dengan tempat lain jika keduanya didukung cukup banyak jam.
Setiap angka menyertakan **rentang 95%** (±), dan tempat **baru diberi peringkat setelah punya 100
jam dinilai**.

</Id>

{#if ranking_status[0].ranked == 0}

<Alert status=info>
<En><b>No ranking yet.</b> The place with the fewest scored hours has
{ranking_status[0].min_hours}; a ranking appears once places reach 100. Until
then the wide ± ranges below overlap, so "best" and "worst" would mostly be noise.</En><Id><b>Belum ada peringkat.</b> Tempat dengan jam dinilai paling sedikit baru punya
{ranking_status[0].min_hours}; peringkat muncul setelah semua tempat mencapai 100. Sampai saat itu,
rentang ± yang lebar di bawah saling tumpang-tindih, jadi "terbaik" dan "terburuk" sebagian besar
hanya derau.</Id>
</Alert>

{/if}

{#key $lang}
<DataTable data={cityL(by_city)} rows=30 wrapTitles=true>
  <Column id=city title={$tr('City', 'Kota')} />
  <Column id=region title={$tr('Region', 'Wilayah')} />
  <Column id=location_set title={$tr('Set', 'Kelompok')} />
  <Column id=scored_hours title={$tr('Scored hours', 'Jam dinilai')} fmt="#,##0" />
  <Column id=mae_c title="MAE (°C)" fmt="0.00" />
  <Column id=ci95_c title="± (95%)" fmt="0.00" />
  <Column id=bias_c title="Bias (°C)" fmt="+0.00;-0.00" />
  <Column id=ranked_label title={$tr('Ranked', 'Diperingkat')} />
</DataTable>
{/key}

<En>

### On the map

Each place coloured by its bias: blue where BMKG forecast too cool, amber where too warm.

</En>
<Id>

### Di peta

Setiap tempat diberi warna menurut biasnya: biru jika BMKG memprakirakan terlalu dingin, kuning jika
terlalu hangat.

</Id>

<PointMap data={error_map} lat=lat long=lon value="Bias (°C)" valueFmt="+0.00;-0.00" min=-2 max=2 pointName=city height=380
  colorPalette={['#3B82F6', '#94A3B8', '#F59E0B']}
  basemap={'https://tile.openstreetmap.org/{z}/{x}/{y}.png'}
  attribution="© OpenStreetMap contributors" />

<En>

### Is the cool bias an elevation effect?

A cool bias in hill towns could come from a height mismatch rather than from BMKG. But
Open-Meteo already corrects its temperatures to each village's own height (from a 90 m terrain
model), and across {elev_corr[0].places} places the correlation between
elevation and bias is {signed(elev_corr[0].r)} (−1 to +1; near 0
means no link). If low-lying places run as cool as hill towns, height isn't the explanation.

</En>
<Id>

### Apakah bias dingin karena ketinggian?

Bias dingin di kota perbukitan bisa berasal dari selisih ketinggian, bukan dari BMKG. Namun
Open-Meteo sudah menyesuaikan suhunya dengan ketinggian tiap kelurahan/desa (dari model medan 90 m),
dan di {elev_corr[0].places} tempat, korelasi antara ketinggian dan bias adalah
{signed(elev_corr[0].r)} (−1 sampai +1; mendekati 0 berarti tidak ada
hubungan). Jika tempat dataran rendah sama dinginnya dengan kota perbukitan, ketinggian bukan
penjelasannya.

</Id>

{#key $lang}
<ScatterPlot data={elevation} x=elevation_m y=bias_c xAxisTitle={$tr('Elevation (m)', 'Ketinggian (m)')} yAxisTitle="Bias (°C)" yFmt="+0.0;-0.0" tooltipTitle=city />
{/key}

<En>

## Humidity, wind and cloud (0–24 h ahead)

Mean absolute error and bias of BMKG's other forecast values against reanalysis. Bias above 0
means BMKG forecast more (more humid, windier, cloudier) than the reanalysis.

</En>
<Id>

## Kelembapan, angin, dan awan (0–24 jam ke depan)

Galat absolut rata-rata dan bias untuk nilai prakiraan BMKG lainnya terhadap reanalisis. Bias di atas
0 berarti BMKG memprakirakan lebih tinggi (lebih lembap, lebih berangin, lebih berawan) daripada
reanalisis.

</Id>

{#key $lang}
<DataTable data={varL(other_vars)}>
  <Column id=variable title={$tr('Variable', 'Variabel')} />
  <Column id=unit title={$tr('Unit', 'Satuan')} />
  <Column id=scored_hours title={$tr('Scored hours', 'Jam dinilai')} fmt="#,##0" />
  <Column id=mae title="MAE" fmt="0.0" />
  <Column id=bias title="Bias" fmt="+0.0;-0.0" />
</DataTable>
{/key}

<En>

Cloud cover sits near 100% on both sides in the rainy season, so its small error says little yet.

## Rain

Forecast rain = BMKG's rain/thunder/drizzle category. Actual rain = at least 0.2 mm in the 3 hours
ending at the forecast time. Hours where either side is unknown are **counted as unknown and left
out** of the scores, never treated as dry.

</En>
<Id>

Tutupan awan berada di sekitar 100% di kedua sisi pada musim hujan, jadi galatnya yang kecil belum
banyak berarti.

## Hujan

Hujan diprakirakan = kategori hujan/badai petir/gerimis BMKG. Hujan sebenarnya = minimal 0.2 mm
dalam 3 jam yang berakhir pada jam prakiraan. Jam yang salah satu sisinya tidak diketahui **dihitung
sebagai tidak diketahui dan tidak dimasukkan** ke skor, tidak pernah dianggap kering.

</Id>

{#key $lang}
<DataTable data={lead(rain)} wrapTitles=true>
  <Column id=lead_bucket title={$tr('Lead time', 'Jarak waktu')} />
  <Column id=scored title={$tr('Scored', 'Dinilai')} fmt="#,##0" />
  <Column id=unknown title={$tr('Unknown (excluded)', 'Tidak diketahui (dikecualikan)')} fmt="#,##0" />
  <Column id=hits title={$tr('Hits', 'Tepat')} />
  <Column id=misses title={$tr('Misses', 'Terlewat')} />
  <Column id=false_alarms title={$tr('False alarms', 'Alarm palsu')} />
  <Column id=correct_no_rain title={$tr('Correct no-rain', 'Tidak hujan, tepat')} />
  <Column id=hit_rate title={$tr('Hit rate', 'Tingkat tepat')} fmt="0%" />
  <Column id=false_alarm_ratio title={$tr('False-alarm ratio', 'Rasio alarm palsu')} fmt="0%" />
</DataTable>
{/key}

<En>

### What each BMKG weather category meant (0–24 h ahead)

When BMKG said "light rain" or "mostly cloudy", how often did it actually rain? "Counted as
rain" shows which categories the scores above treat as a rain forecast.

</En>
<Id>

### Arti tiap kategori cuaca BMKG (0–24 jam ke depan)

Saat BMKG menyebut "hujan ringan" atau "berawan", seberapa sering benar-benar hujan? "Dihitung
hujan" menunjukkan kategori mana yang dianggap prakiraan hujan dalam skor di atas.

</Id>

{#key $lang}
<DataTable data={catL(rain_cats, weather_names)} wrapTitles=true>
  <Column id=weather_category title={$tr('BMKG category', 'Kategori BMKG')} />
  <Column id=counted_as_rain title={$tr('Counted as rain', 'Dihitung hujan')} />
  <Column id=hours_known title={$tr('Hours', 'Jam')} fmt="#,##0" />
  <Column id=share_rained title={$tr('It rained', 'Benar hujan')} fmt="0%" />
  <Column id=avg_rain_3h_mm title={$tr('Avg rain (mm / 3 h)', 'Rata-rata hujan (mm / 3 jam)')} fmt="0.0" />
  <Column id=max_rain_3h_mm title={$tr('Max rain (mm / 3 h)', 'Hujan maks. (mm / 3 jam)')} fmt="0.0" />
</DataTable>
{/key}

<En>

Small categories (a handful of hours) can swing from 0% to 100%; read them once they have more
hours.

## Does BMKG's forecast improve as the hour gets closer?

BMKG issues a new forecast about every 12 hours, so the same hour is forecast several times.
For hours forecast more than once (with reanalysis), the oldest and newest forecasts compared:

</En>
<Id>

Kategori kecil (hanya beberapa jam) bisa berayun dari 0% ke 100%; baca setelah jamnya lebih banyak.

## Apakah prakiraan BMKG membaik saat jamnya makin dekat?

BMKG merilis prakiraan baru sekitar tiap 12 jam, jadi jam yang sama diprakirakan beberapa kali. Untuk
jam yang diprakirakan lebih dari sekali (dan punya reanalisis), prakiraan terlama dan terbaru
dibandingkan:

</Id>

{#if revisions[0].hours > 0}

{#key $lang}
<BigValue data={revisions} value=hours title={$tr('Hours forecast 2+ times', 'Jam diprakirakan 2+ kali')} fmt="#,##0" />
<BigValue data={revisions} value=share_changed title={$tr('BMKG changed its forecast', 'BMKG mengubah prakiraannya')} fmt="0%" />
<BigValue data={revisions} value=oldest_mae_c title={$tr('Oldest forecast error (°C)', 'Galat prakiraan terlama (°C)')} fmt="0.00" />
<BigValue data={revisions} value=newest_mae_c title={$tr('Newest forecast error (°C)', 'Galat prakiraan terbaru (°C)')} fmt="0.00" />
{/key}

<En>

A lower newest-forecast error means the update helped. Up to {revisions[0].max_issues} issues per hour so far; this grows to about six once 3-day forecasts overlap.

</En>
<Id>

Galat prakiraan terbaru yang lebih rendah berarti pembaruan membantu. Sejauh ini paling banyak {revisions[0].max_issues} rilis per jam; jumlah ini akan naik ke sekitar enam setelah prakiraan 3 hari saling tumpang-tindih.

</Id>

{:else}

<Alert status=info><En inline>No hour has been forecast twice with reanalysis yet.</En><Id inline>Belum ada jam yang diprakirakan dua kali dan punya reanalisis.</Id></Alert>

{/if}

{/if}

<Attribution accessDate={status[0].access_label} derived={true} />
