---
title: How accurate are BMKG's forecasts?
hide_title: true
---

<script>
	import { tr, idDate, lang } from '../components/i18n.js';
	const num = (x) => Number(x ?? 0).toLocaleString('en');
</script>

<!-- Overview: hero + latest quake, info strip,
     temperature error + error by lead time, highlights, next hours + rain map, accuracy over
     time + place ranking, read this first, derived-data label and attribution. -->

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

```sql lead_all
select sum(temperature_mae_c * n_pairs) / sum(n_pairs) as mae_c, sum(n_pairs) as scored_hours
from cuayo.accuracy_daily
where not _placeholder and is_active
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
            count(*) over as cnt
        from f where precipitation_null_rate is not null
    ) where rn = least(2, cnt)
)
select
    (select precipitation_null_rate from rain) as rain_missing,
    (select strftime(strptime(run_date_wib, '%Y-%m-%d'), '%-d %b') from rain) as rain_missing_day,
    (select coalesce(sum(failed), 0) from days) as failed_2d,
    (select coalesce(sum(quarantined), 0) from days) as quarantined_2d
```

```sql daily_trend
-- One point per forecast day, 0–24 h ahead. BMKG and the naive guess are compared on the
-- same hours (the skill sample), so the two lines are like for like.
select
    strftime(strptime(valid_date, '%Y-%m-%d'), '%-d %b') as day_label,
    valid_date,
    sum(skill_bmkg_abs_error_sum_c) / nullif(sum(skill_n), 0) as bmkg_mae,
    sum(skill_persistence_abs_error_sum_c) / nullif(sum(skill_n), 0) as naive_mae,
    sum(rain_hits)::double / nullif(sum(rain_hits) + sum(rain_misses), 0) as hit_rate,
    sum(rain_false_alarms)::double / nullif(sum(rain_hits) + sum(rain_false_alarms), 0) as false_alarm_ratio,
    sum(n_pairs) as n
from cuayo.accuracy_daily
where not _placeholder and is_active and lead_bucket = '0-24h'
group by valid_date
order by valid_date
```

```sql place_rank
select city, sum(temperature_mae_c * n_pairs) / sum(n_pairs) as mae_c, sum(n_pairs) as n
from cuayo.accuracy_daily
where not _placeholder and is_active
group by city
```

```sql hours
-- Every upcoming hour for every place, with coordinates for the rain map. The components
-- drop hours already past in the visitor's clock (the site is rebuilt daily).
select f.city, f.location_name, f.local_time, f.valid_at_utc, f.weather, f.weather_id, f.temperature_c,
    f.humidity, l.lat, l.lon
from cuayo.latest_forecast f
join cuayo.locations l on l.city = f.city and l.location_name = f.location_name and l.is_active
where not f._placeholder
order by f.valid_at_utc
```

```sql quake
select magnitude, region, time_wib, depth_km, felt_report,
    (select count(*) from cuayo.earthquakes where not _placeholder) as events
from cuayo.earthquakes
where not _placeholder
order by event_time desc
limit 1
```

<CuayoHero quake={quake.length > 0 ? quake[0] : null} />

<CuayoInfoStrip items={[
  { icon: 'calendar', label: $tr('Data period', 'Periode data'), value: $lang === 'id' ? idDate(status[0].period_label) : status[0].period_label },
  { icon: 'refresh', label: $tr('Last updated', 'Terakhir diperbarui'), value: $lang === 'id' ? idDate(status[0].updated_label) : status[0].updated_label },
  { icon: 'layers', label: $tr('Data sources', 'Sumber data'), value: $tr('BMKG (forecast), Open-Meteo (reanalysis)', 'BMKG (prakiraan), Open-Meteo (reanalisis)') },
  { icon: 'info', label: $tr('Collection', 'Pengumpulan'), value: $tr('Hourly · 20 places', 'Tiap jam · 20 tempat') }
]} />

{#if headline.length > 0 && headline[0].scored_hours > 0}

<div class="cuayo-grid two">
  <div class="cuayo-card cuayo-hero cuayo-temp">
    <div class="cuayo-row">
      <span class="cuayo-card-title">{$tr('Temperature error', 'Galat suhu')} <span class="cuayo-muted">· {$tr('0–24 h ahead', '0–24 jam ke depan')}</span></span>
      <span class="cuayo-pill-warn">{$tr('Early results', 'Hasil awal')}</span>
    </div>
    <div class="cuayo-temp-main">
      <span class="cuayo-thermo"><CuayoIcon name="thermo" size={26} /></span>
      <div>
        <div class="cuayo-bignum">{headline[0].mae_c.toFixed(2)} °C</div>
        <div class="cuayo-temp-text"><En inline>BMKG runs {Math.abs(headline[0].bias_c).toFixed(2)} °C {headline[0].bias_c < 0 ? 'cooler' : 'warmer'} than reanalysis. A naive "same as yesterday" guess is off by {headline[0].persistence_mae_c.toFixed(2)} °C, so BMKG's skill is</En><Id inline>Prakiraan BMKG {Math.abs(headline[0].bias_c).toFixed(2)} °C {headline[0].bias_c < 0 ? 'lebih dingin' : 'lebih hangat'} daripada reanalisis. Tebakan naif "sama seperti kemarin" meleset {headline[0].persistence_mae_c.toFixed(2)} °C, jadi skill BMKG</Id> <b style="color:{headline[0].skill < 0 ? 'var(--warning)' : 'var(--positive)'}">{headline[0].skill > 0 ? '+' : '−'}{Math.abs(Math.round(headline[0].skill * 100))}%</b>.</div>
      </div>
    </div>
    <svg class="cuayo-wave" viewBox="0 0 400 60" preserveAspectRatio="none" aria-hidden="true"><path d="M0 42 C60 30 110 54 170 44 S290 18 340 30 S390 40 400 36 V60 H0Z" /><path class="line" d="M0 42 C60 30 110 54 170 44 S290 18 340 30 S390 40 400 36" /></svg>
  </div>
  <div class="cuayo-card cuayo-lead">
    <div>
      <div class="cuayo-card-title" style="margin-bottom:16px">{$tr('Error by lead time', 'Galat menurut jarak waktu')}</div>
      <CuayoLeadBars data={by_lead} max={2} />
      <p class="cuayo-foot">{#if by_lead.filter(r => r.mae_c != null).length == 3 && Math.max(...by_lead.map(r => r.mae_c)) - Math.min(...by_lead.map(r => r.mae_c)) < 0.05}{$tr("Error usually grows the further ahead a forecast is; so far BMKG's 3-day forecasts score about the same as next-day ones.", 'Galat biasanya membesar makin jauh jarak prakiraannya; sejauh ini prakiraan 3 hari BMKG sama baiknya dengan prakiraan esok hari.')}{:else}{$tr('Error should grow the further ahead BMKG forecasts.', 'Galat semestinya membesar makin jauh BMKG memprakirakan.')}{/if}</p>
    </div>
    <div class="cuayo-lead-side">
      <div class="cuayo-muted">{$tr('Mean absolute error', 'Galat absolut rata-rata')}</div>
      <div class="cuayo-midnum">{lead_all[0].mae_c.toFixed(2)} °C</div>
      <div class="cuayo-muted" style="font-size:12.5px">{$tr(`all lead times · ${lead_all[0].scored_hours.toLocaleString('en')} hours scored`, `semua jarak waktu · ${lead_all[0].scored_hours.toLocaleString('en')} jam dinilai`)}</div>
    </div>
  </div>
</div>

<div class="cuayo-section"><h2><En inline>Highlights</En><Id inline>Sorotan</Id></h2><a href="/accuracy">{$tr('View details →', 'Lihat detail →')}</a></div>

<div class="cuayo-grid six">
  <CuayoStat icon="bars" title={$tr('Forecast hours collected', 'Jam prakiraan terkumpul')} value={status[0].forecast_hours} caption={$tr(`${status[0].forecast_issues} BMKG forecast issues`, `${status[0].forecast_issues} rilis prakiraan BMKG`)} />
  <CuayoStat icon="layers" title={$tr('Forecast hours scored', 'Jam prakiraan dinilai')} value={status[0].matched_pairs} caption={$tr('the rest await reanalysis', 'sisanya menunggu reanalisis')} />
  <CuayoStat icon="rain" title={$tr('Rain hit rate (0–24 h)', 'Hujan terdeteksi (0–24 jam)')} value={rain_headline[0].hit_rate} percent caption={$tr(`${rain_headline[0].hits} hits · ${rain_headline[0].misses} misses`, `${rain_headline[0].hits} tepat · ${rain_headline[0].misses} terlewat`)} />
  <CuayoStat icon="alert" title={$tr('Rain false alarms (0–24 h)', 'Alarm palsu hujan (0–24 jam)')} value={rain_headline[0].false_alarm_ratio} percent caption={$tr(`${rain_headline[0].false_alarms} false alarms · ${rain_headline[0].correct_dry} correct dry`, `${rain_headline[0].false_alarms} alarm palsu · ${rain_headline[0].correct_dry} kering tepat`)} />
  <CuayoStat icon="bell" title={$tr('Rainfall not reported', 'Curah hujan tidak dilaporkan')} value={health[0].rain_missing} percent tone={health[0].rain_missing > 0.6 ? 'warning' : 'default'} caption={$tr(`${health[0].rain_missing_day}; alert above 60%`, `${idDate(health[0].rain_missing_day)}; peringatan di atas 60%`)} />
  <CuayoStat icon="shield" title={$tr('Collection health', 'Kesehatan pengumpulan')} value={health[0].failed_2d} suffix={$tr(' failed', ' gagal')} caption={$tr(`${health[0].quarantined_2d} quarantined, last 2 days`, `${health[0].quarantined_2d} dikarantina, 2 hari terakhir`)} dot={health[0].failed_2d > 0 ? 'negative' : health[0].quarantined_2d > 0 ? 'warning' : 'positive'} />
</div>

{/if}

<div class="cuayo-grid split cuayo-mt">
  <CuayoNextHours data={hours} />
  <CuayoRainMap data={hours} />
</div>

<div class="cuayo-grid split cuayo-mt">
  <CuayoTrend data={daily_trend} />
  <CuayoRank data={place_rank} />
</div>

{#if status[0].matched_pairs == 0}

<Alert status=info>
<En>No forecast hours can be scored yet. A forecast is scored once Open-Meteo has reanalysis for its
hour, which runs about a day behind. Accuracy results appear here automatically as data
arrives.</En><Id>Belum ada jam prakiraan yang bisa dinilai. Prakiraan dinilai setelah Open-Meteo punya
reanalisis untuk jamnya, yang tertinggal sekitar sehari. Hasil akurasi muncul di sini otomatis
begitu data tersedia.</Id>
</Alert>

{/if}

{#if status[0].missing_actual > 0}

<Alert status=warning>
<En>{num(status[0].missing_actual)} forecast hours fall inside the reanalysis period
but have no reanalysis row. They are excluded from accuracy and listed on the About the data page.</En><Id>{num(status[0].missing_actual)} jam prakiraan berada dalam periode reanalisis
tetapi tidak punya baris reanalisis. Jam-jam ini tidak dihitung dalam akurasi dan dicantumkan di halaman Tentang data.</Id>
</Alert>

{/if}

<div class="cuayo-section"><h2><En inline>Read this first</En><Id inline>Baca ini dulu</Id></h2></div>

<div class="cuayo-grid four">
  <div class="cuayo-card cuayo-note"><CuayoIcon name="target" size={24} /><div><b><En inline>Forecast vs reanalysis</En><Id inline>Prakiraan vs reanalisis</Id></b><span><En inline>"Actual" weather is Open-Meteo's reanalysis, a model estimate. Errors are BMKG minus that estimate.</En><Id inline>Cuaca "sebenarnya" adalah reanalisis Open-Meteo, sebuah perkiraan model. Galat = BMKG dikurangi perkiraan itu.</Id></span></div></div>
  <div class="cuayo-card cuayo-note"><CuayoIcon name="layers" size={24} /><div><b><En inline>Missing stays missing</En><Id inline>Yang kosong tetap kosong</Id></b><span><En inline>Rainfall BMKG omits is shown as <i>not reported</i>, never 0 mm, and left out of rain scores.</En><Id inline>Curah hujan yang tidak diberikan BMKG ditampilkan sebagai <i>tidak dilaporkan</i>, tidak pernah 0 mm, dan tidak dihitung dalam skor hujan.</Id></span></div></div>
  <div class="cuayo-card cuayo-note"><CuayoIcon name="clock" size={24} /><div><b><En inline>Local time</En><Id inline>Waktu setempat</Id></b><span><En inline>Stored in UTC, shown in each place's local time (WIB, WITA or WIT).</En><Id inline>Disimpan dalam UTC, ditampilkan dalam waktu setempat tiap lokasi (WIB, WITA, atau WIT).</Id></span></div></div>
  <a class="cuayo-card cuayo-note cuayo-note-link" href="/data-quality"><CuayoIcon name="database" size={24} /><div><b><En inline>About the data</En><Id inline>Tentang data</Id></b><span><En inline>How the data is collected, processed, and what each metric means.</En><Id inline>Cara data dikumpulkan dan diolah, serta arti setiap ukuran.</Id></span><em><CuayoIcon name="arrow" size={18} /></em></div></a>
</div>

<div class="cuayo-mt"></div>

<DataLabel kind=derived />

<Attribution accessDate={status[0].access_label} derived={true} />
