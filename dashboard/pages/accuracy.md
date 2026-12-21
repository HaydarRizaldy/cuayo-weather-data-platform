---
title: Forecast accuracy
sidebar_position: 1
hide_title: true
---

<script>
	import { tr, lang, idDate } from '../../components/i18n.js';
	import { chart, bars, barsSigned, SERIES, BIAS, dayLabel, hourly } from '../../components/chart-style.js';
	$: ID = $lang === 'id';
	const signed = (r) => (r == null ? '–' : (r > 0 ? '+' : '') + r.toFixed(2));
	const LEAD = { '0-24h': '0–24 jam', '24-48h': '24–48 jam', '48-72h': '48–72 jam' };
	$: lead = (rows) => (ID ? rows.map((r) => ({ ...r, lead_bucket: LEAD[r.lead_bucket] ?? r.lead_bucket })) : rows);
	const LINE = { 'What happened (reanalysis)': 'Yang terjadi (reanalysis)', 'BMKG, 0–24 h ahead': 'BMKG, 0–24 jam sebelumnya', 'BMKG, 24–48 h ahead': 'BMKG, 24–48 jam sebelumnya', 'Same hour yesterday (baseline)': 'Jam yang sama kemarin (baseline)' };
	// What happened is the reference line, in ink; the BMKG lead times use the same blue/amber as everywhere else.
	const LINE_COLORS = [SERIES.ink, SERIES.blue, SERIES.amber, SERIES.violet];
	$: lineName = (en) => (ID ? LINE[en] ?? en : en);
	$: lineOrder = Object.keys(LINE).map(lineName);
	$: lineColors = Object.fromEntries(Object.keys(LINE).map((k, i) => [lineName(k), LINE_COLORS[i]]));
	$: fvaL = (rows) => (ID ? rows.map((r) => ({ ...r, line: lineName(r.line) })) : rows);
	$: fvaH = hourly(fvaL(fva), { label: (s) => (ID ? idDate(s) : s) });
	$: dayL = (rows) => rows.map((r) => ({ ...r, valid_date: ID ? idDate(dayLabel(r.valid_date)) : dayLabel(r.valid_date) }));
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

<h1 class="cuayo-page-title"><En inline>Forecast accuracy</En><Id inline>Akurasi forecast</Id></h1>

<DataLabel kind=derived />

<En>

Scores cover the **20 locations we monitor today**. Villages dropped from the list keep their
history in the database, but they’re left out here.

</En>
<Id>

Skor mencakup **20 lokasi yang dipantau saat ini**. Kelurahan/desa yang sudah keluar dari
daftar tetap tersimpan riwayatnya di database, tapi tidak ditampilkan di sini.

</Id>

{#if by_lead.length == 0}

<Alert status=info>
<En>Nothing to score yet: none of the collected forecast hours has reanalysis so far. This page
fills in on its own once they do.</En><Id>Belum ada yang bisa dinilai: belum ada jam forecast yang punya data reanalysis. Halaman ini
akan terisi otomatis begitu datanya ada.</Id>
</Alert>

{:else}

{#if by_lead.some(r => r.scored_hours < 200)}

<Alert status=warning>
<En><b>Early results.</b> At least one lead-time group has fewer than 200 scored forecast hours, so
these numbers can still move a lot. Treat them as provisional; the scored-hours column shows how
much data each one rests on.</En><Id><b>Hasil awal.</b> Setidaknya satu kelompok lead time punya kurang dari 200 jam forecast yang
dinilai, jadi angkanya masih bisa banyak berubah. Anggap sementara dulu; kolom jam dinilai
menunjukkan seberapa banyak data di balik tiap angka.</Id>
</Alert>

{/if}

<En>

## Does BMKG beat a naive guess?

An error of 0.8 °C doesn’t say much by itself. The real question is whether BMKG beats the
simplest possible forecast: **"the same temperature as this hour yesterday"** (to be exact, the
same clock hour on the last full day before BMKG issued its forecast, so the guess only uses what
was known at the time). **Skill** compares the two: above 0 means BMKG is better than the guess,
0 means no better, below 0 means worse.

</En>
<Id>

## Apakah BMKG lebih baik dari tebakan naif?

Error 0.8 °C tidak banyak artinya kalau berdiri sendiri. Pertanyaan sebenarnya: apakah BMKG bisa
mengalahkan forecast paling sederhana, yaitu **"suhu sama seperti jam ini kemarin"** (tepatnya, jam
yang sama pada hari penuh terakhir sebelum BMKG merilis forecast-nya, jadi tebakan ini hanya memakai
info yang sudah ada saat itu). **Skill** membandingkan keduanya: di atas 0 berarti BMKG lebih baik
dari tebakan, 0 berarti sama saja, di bawah 0 berarti lebih buruk.

</Id>

{#key $lang}
<DataTable data={lead(by_lead)}>
  <Column id=lead_bucket title={$tr('Lead time', 'Lead time')} />
  <Column id=skill_n title={$tr('Hours compared', 'Jam dibandingkan')} fmt="#,##0" />
  <Column id=skill_bmkg_mae_c title={$tr('BMKG error (°C)', 'Error BMKG (°C)')} fmt="0.00" />
  <Column id=persistence_mae_c title={$tr('Naive guess error (°C)', 'Error tebakan naif (°C)')} fmt="0.00" />
  <Column id=skill title="Skill" fmt="+0%;-0%" contentType=delta />
</DataTable>
{/key}

<Alert status=info>
<En><b>How to read this for now.</b> Two things work against BMKG here. BMKG publishes temperatures
in whole degrees, which on its own adds about 0.24 °C of error. And the naive guess comes from the
same reanalysis we use as "what happened", so it shares that model’s quirks. With only a day or
two of data, a calm spell also flatters "same as yesterday". The comparison starts to mean
something after a few weeks of changing weather.</En><Id><b>Cara membacanya untuk sekarang.</b> Ada dua hal yang merugikan BMKG di sini. BMKG merilis suhu
dalam derajat bulat, yang dengan sendirinya menambah error sekitar 0.24 °C. Selain itu, tebakan naif
diambil dari reanalysis yang sama dengan yang kami pakai sebagai "yang terjadi", jadi ikut membawa
kebiasaan model itu. Dengan data baru satu-dua hari, cuaca yang tenang juga menguntungkan "sama
seperti kemarin". Perbandingan ini baru bermakna setelah beberapa minggu, saat cuaca sudah berganti-ganti.</Id>
</Alert>

<En>

## Forecast vs what happened

The clearest way to see accuracy: BMKG’s forecast for each hour next to the reanalysis for that
hour, for one place over the last 7 days of reanalysis.

</En>
<Id>

## Forecast vs yang terjadi

Cara paling jelas melihat akurasi: forecast BMKG untuk tiap jam disandingkan dengan reanalysis untuk
jam yang sama, di satu tempat selama 7 hari reanalysis terakhir.

</Id>

<Dropdown data={fva_cities} name=fva_city value=city defaultValue="Kota Adm. Jakarta Pusat" />

{#if fva.length > 0}

{#key $lang}
<LineChart data={fvaH.data} x=h y=temperature_c series=line
  seriesOrder={lineOrder}
  seriesColors={lineColors}
  yAxisTitle={$tr('Temperature (°C)', 'Suhu (°C)')} yMin=20 sort=false yFmt="0" echartsOptions={fvaH.options}
  title={`${fva_place[0].location_name} · ${$tr('local time', 'waktu setempat')}`} />
{/key}

<En>

A gap in a BMKG line means BMKG published no forecast for that hour at that lead time (CUAYO
started collecting on 17 Dec 2026). It isn’t a value of zero.

</En>
<Id>

Celah di garis BMKG berarti BMKG tidak merilis forecast untuk jam itu pada lead time tersebut
(CUAYO mulai mengumpulkan data pada 17 Des 2026). Itu bukan nilai nol.

</Id>

{:else}

<Alert status=info><En inline>No matched hours for this place yet.</En><Id inline>Belum ada jam yang bisa dipasangkan untuk tempat ini.</Id></Alert>

{/if}

<En>

## Temperature: does accuracy drop with lead time?

The mean absolute error (°C) of BMKG’s temperature forecasts against reanalysis, by how far ahead
each forecast was made. Bias above 0 means BMKG forecast too warm.

</En>
<Id>

## Suhu: apakah akurasi turun seiring lead time?

Mean absolute error (°C) forecast suhu BMKG terhadap reanalysis, dikelompokkan menurut seberapa jauh
ke depan forecast dibuat. Bias di atas 0 berarti BMKG memprakirakan terlalu hangat.

</Id>

{#key $lang}
<BarChart data={lead(by_lead)} x=lead_bucket y=mae_c sort=false yAxisTitle={$tr('MAE (°C)', 'MAE (°C)')} yFmt="0.0" labels=true labelFmt="0.00" echartsOptions={chart} seriesOptions={bars} />

<DataTable data={lead(by_lead)}>
  <Column id=lead_bucket title={$tr('Lead time', 'Lead time')} />
  <Column id=scored_hours title={$tr('Scored hours', 'Jam dinilai')} fmt="#,##0" />
  <Column id=days title={$tr('Days', 'Hari')} />
  <Column id=mae_c title="MAE (°C)" fmt="0.00" />
  <Column id=bias_c title="Bias (°C)" fmt="+0.00;-0.00" />
  <Column id=rmse_c title="RMSE (°C)" fmt="0.00" />
</DataTable>
{/key}

<En>

### Over time

Daily error by lead time. Once a few weeks of data pile up, a lasting jump here could hint that
BMKG changed its forecasting model.

</En>
<Id>

### Dari waktu ke waktu

Error harian per lead time. Kalau data sudah terkumpul beberapa minggu, lonjakan yang menetap di
sini bisa jadi tanda BMKG mengganti model forecast-nya.

</Id>

{#key $lang}
<LineChart data={dayL(lead(over_time))} x=valid_date y=mae_c series=lead_bucket yAxisTitle={$tr('MAE (°C)', 'MAE (°C)')} yMin=0 yFmt="0.0" markers=true markerSize=7 sort=false echartsOptions={chart} />
{/key}

<En>

## Time of day (0–24 h ahead)

Does BMKG miss the afternoon peak or the night-time low? Error by each place’s local clock hour.
Bias below 0 means BMKG forecast too cool at that hour.

</En>
<Id>

## Waktu dalam sehari (0–24 jam ke depan)

Apakah BMKG meleset di puncak siang atau suhu terendah malam? Error menurut jam setempat tiap
lokasi. Bias di bawah 0 berarti BMKG memprakirakan terlalu dingin pada jam itu.

</Id>

{#key $lang}
<BarChart data={by_hour.map((r) => ({ ...r, hour: r.hour.slice(0, 2) }))} x=hour y=bias_c yAxisTitle="Bias (°C)" xAxisTitle={$tr('Local hour', 'Jam setempat')} yFmt="+0.0;-0.0" sort=false echartsOptions={chart} seriesOptions={barsSigned} />

<Heatmap data={by_hour_city} x=hour y=city value=bias_c xSort=hour_sort ySort=city ySortOrder=asc valueFmt="+0.0;-0.0" min=-3 max=3 colorPalette={BIAS} echartsOptions={chart} title={$tr('Bias by place and local hour (°C) · blue = too cool, amber = too warm', 'Bias per tempat dan jam setempat (°C) · biru = terlalu dingin, kuning = terlalu hangat')} />
{/key}

<En>

Blank cells are hours with no scored forecast yet.

## By place

You can only compare two places fairly when both have enough hours behind them. Each figure
shows a **95% range** (±), and places are **only ranked once they have 100 scored hours**.

</En>
<Id>

Sel kosong berarti jam itu belum punya forecast yang dinilai.

## Per tempat

Dua tempat baru bisa dibandingkan dengan adil kalau keduanya punya cukup banyak jam. Setiap angka
menyertakan **rentang 95%** (±), dan tempat **baru masuk ranking setelah punya 100 jam dinilai**.

</Id>

{#if ranking_status[0].ranked == 0}

<Alert status=info>
<En><b>No ranking yet.</b> The place with the fewest scored hours has
{ranking_status[0].min_hours}; the ranking appears once every place reaches 100. Until
then the wide ± ranges below overlap, so "best" and "worst" would mostly be noise.</En><Id><b>Belum ada ranking.</b> Tempat dengan jam dinilai paling sedikit baru punya
{ranking_status[0].min_hours}; ranking muncul setelah semua tempat mencapai 100. Sampai saat itu,
rentang ± yang lebar di bawah masih saling tumpang-tindih, jadi "terbaik" dan "terburuk" sebagian
besar cuma noise.</Id>
</Alert>

{/if}

{#key $lang}
<DataTable data={cityL(by_city)} rows=30 wrapTitles=true>
  <Column id=city title={$tr('City', 'Kota')} />
  <Column id=region title={$tr('Region', 'Wilayah')} />
  <Column id=location_set title={$tr('Group', 'Kelompok')} />
  <Column id=scored_hours title={$tr('Scored hours', 'Jam dinilai')} fmt="#,##0" />
  <Column id=mae_c title="MAE (°C)" fmt="0.00" contentType=bar barColor={SERIES.blue[0] + '40'} />
  <Column id=ci95_c title="± (95%)" fmt="0.00" />
  <Column id=bias_c title="Bias (°C)" fmt="+0.00;-0.00" contentType=colorscale colorScale={BIAS} colorMin={-1.5} colorMid={0} colorMax={1.5} />
  <Column id=ranked_label title={$tr('Ranked', 'Masuk ranking')} />
</DataTable>
{/key}

<En>

### On the map

Each place is coloured by its bias: blue where BMKG forecast too cool, amber where it forecast too warm.

</En>
<Id>

### Di peta

Setiap tempat diberi warna sesuai bias-nya: biru kalau BMKG memprakirakan terlalu dingin, kuning
kalau terlalu hangat.

</Id>

<PointMap data={error_map} lat=lat long=lon value="Bias (°C)" valueFmt="+0.00;-0.00" min=-2 max=2 pointName=city height=380
  colorPalette={BIAS}
  basemap={'https://tile.openstreetmap.org/{z}/{x}/{y}.png'}
  attribution="© OpenStreetMap contributors" />

<En>

### Is the cool bias an elevation effect?

A cool bias in hill towns could come from a height mismatch rather than from BMKG. But
Open-Meteo already adjusts its temperatures to each village’s own height (using a 90 m terrain
model), and across {elev_corr[0].places} places the correlation between
elevation and bias is {signed(elev_corr[0].r)} (−1 to +1; near 0
means no link). If low-lying places run as cool as hill towns, height isn’t the explanation.

</En>
<Id>

### Apakah bias dingin karena ketinggian?

Bias dingin di kota perbukitan bisa saja karena selisih ketinggian, bukan karena BMKG. Tapi
Open-Meteo sudah menyesuaikan suhunya dengan ketinggian tiap kelurahan/desa (memakai model medan
90 m), dan di {elev_corr[0].places} tempat, korelasi antara ketinggian dan bias adalah
{signed(elev_corr[0].r)} (−1 sampai +1; mendekati 0 berarti tidak ada hubungan). Kalau tempat
di dataran rendah sama dinginnya dengan kota perbukitan, ketinggian bukan penyebabnya.

</Id>

{#key $lang}
<ScatterPlot data={elevation} x=elevation_m y=bias_c xMin=0 xAxisTitle={$tr('Elevation (m)', 'Ketinggian (m)')} yAxisTitle="Bias (°C)" yFmt="+0.0;-0.0" tooltipTitle=city pointSize=11 echartsOptions={chart} />
{/key}

<En>

## Humidity, wind and cloud (0–24 h ahead)

Mean absolute error and bias for BMKG’s other forecast values against reanalysis. Bias above 0
means BMKG forecast more (more humid, windier, cloudier) than the reanalysis.

</En>
<Id>

## Kelembapan, angin, dan awan (0–24 jam ke depan)

Mean absolute error dan bias untuk nilai forecast BMKG lainnya terhadap reanalysis. Bias di atas 0
berarti BMKG memprakirakan lebih tinggi (lebih lembap, lebih berangin, lebih berawan) daripada
reanalysis.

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

Cloud cover sits near 100% on both sides in the rainy season, so its small error doesn’t tell us much yet.

## Rain

Forecast rain = BMKG’s rain, thunder or drizzle category. Actual rain = at least 0.2 mm in the 3
hours ending at the forecast time. If either side is unknown, the hour is **counted as unknown and
left out** of the scores. It’s never treated as dry.

</En>
<Id>

Tutupan awan ada di sekitar 100% di kedua sisi selama musim hujan, jadi error-nya yang kecil belum
banyak berarti.

## Hujan

Hujan di forecast = kategori hujan, badai petir, atau gerimis dari BMKG. Hujan sebenarnya = minimal
0.2 mm dalam 3 jam yang berakhir pada jam forecast. Kalau salah satu sisinya tidak diketahui, jam itu
**dihitung sebagai tidak diketahui dan tidak dimasukkan** ke skor. Jam itu tidak pernah dianggap kering.

</Id>

{#key $lang}
<DataTable data={lead(rain)} wrapTitles=true>
  <Column id=lead_bucket title={$tr('Lead time', 'Lead time')} />
  <Column id=scored title={$tr('Scored', 'Dinilai')} fmt="#,##0" />
  <Column id=unknown title={$tr('Unknown (excluded)', 'Tidak diketahui (dikecualikan)')} fmt="#,##0" />
  <Column id=hits title={$tr('Hits', 'Tepat')} />
  <Column id=misses title={$tr('Misses', 'Terlewat')} />
  <Column id=false_alarms title={$tr('False alarms', 'False alarm')} />
  <Column id=correct_no_rain title={$tr('Correct dry', 'Kering, tepat')} />
  <Column id=hit_rate title={$tr('Hit rate', 'Hit rate')} fmt="0%" />
  <Column id=false_alarm_ratio title={$tr('False-alarm ratio', 'Rasio false alarm')} fmt="0%" />
</DataTable>
{/key}

<En>

### What each BMKG weather category meant (0–24 h ahead)

When BMKG said "light rain" or "mostly cloudy", how often did it actually rain? "Counted as
rain" shows which categories the scores above treat as a rain forecast.

</En>
<Id>

### Arti tiap kategori cuaca BMKG (0–24 jam ke depan)

Saat BMKG bilang "hujan ringan" atau "berawan", seberapa sering benar-benar hujan? Kolom "Dihitung
hujan" menunjukkan kategori mana yang dianggap forecast hujan dalam skor di atas.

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

Small categories (just a handful of hours) can swing from 0% to 100%; give them time to collect
more hours.

## Does BMKG's forecast improve as the hour gets closer?

BMKG issues a new forecast about every 12 hours, so the same hour gets forecast several times.
For hours forecast more than once (with reanalysis), here’s the oldest forecast compared with the newest:

</En>
<Id>

Kategori kecil (cuma beberapa jam) bisa berayun dari 0% ke 100%; tunggu sampai jamnya lebih banyak.

## Apakah forecast BMKG membaik saat jamnya makin dekat?

BMKG merilis forecast baru kira-kira tiap 12 jam, jadi jam yang sama diprakirakan beberapa kali. Untuk
jam yang diprakirakan lebih dari sekali (dan sudah punya reanalysis), berikut perbandingan forecast
terlama dan terbaru:

</Id>

{#if revisions[0].hours > 0}

{#key $lang}
<BigValue data={revisions} value=hours title={$tr('Hours forecast 2+ times', 'Jam diprakirakan 2+ kali')} fmt="#,##0" />
<BigValue data={revisions} value=share_changed title={$tr('BMKG changed its forecast', 'BMKG mengubah prakiraannya')} fmt="0%" />
<BigValue data={revisions} value=oldest_mae_c title={$tr('Oldest forecast error (°C)', 'Error forecast terlama (°C)')} fmt="0.00" />
<BigValue data={revisions} value=newest_mae_c title={$tr('Newest forecast error (°C)', 'Error forecast terbaru (°C)')} fmt="0.00" />
{/key}

<En>

If the newest forecast has a lower error, the update helped. So far there are up to {revisions[0].max_issues} issues per hour; that grows to about six once 3-day forecasts overlap.

</En>
<Id>

Kalau error forecast terbaru lebih rendah, berarti update-nya membantu. Sejauh ini paling banyak {revisions[0].max_issues} rilis per jam; jumlahnya akan naik ke sekitar enam setelah forecast 3 hari saling tumpang-tindih.

</Id>

{:else}

<Alert status=info><En inline>No hour has been forecast twice with reanalysis yet.</En><Id inline>Belum ada jam yang diprakirakan dua kali dan sudah punya reanalysis.</Id></Alert>

{/if}

{/if}

<Attribution accessDate={status[0].access_label} derived={true} />
