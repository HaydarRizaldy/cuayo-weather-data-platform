---
title: How accurate are BMKG's forecasts?
hide_title: true
og:
  image: https://cuayo.vercel.app/og.png
---

<script>
	import { tr, idDate, lang } from '../components/i18n.js';
	import { scope } from '../components/place-store.js';
	const num = (x) => Number(x ?? 0).toLocaleString('en');

	// Place focus: the queries below return per-place sums; this adds them up for the focused
	// place ($scope, from /?place=) or for all places. Weighted exactly like the old SQL.
	const sum = (rows, k) => rows.reduce((a, x) => a + Number(x[k] ?? 0), 0);
	const div = (a, b) => (b ? a / b : null);
	function view(lead, daily, cov, sel) {
		const L = sel ? lead.filter((x) => x.city === sel) : [...lead];
		const L0 = L.filter((x) => x.lead_bucket === '0-24h');
		const n0 = sum(L0, 'n');
		const headline = {
			scored_hours: n0,
			mae_c: div(sum(L0, 'abs_sum'), n0),
			bias_c: div(sum(L0, 'bias_sum'), n0),
			persistence_mae_c: div(sum(L0, 'skill_p'), sum(L0, 'skill_n')),
			skill: sum(L0, 'skill_p') ? 1 - sum(L0, 'skill_b') / sum(L0, 'skill_p') : null
		};
		const by_lead = ['0-24h', '24-48h', '48-72h'].map((b) => {
			const R = L.filter((x) => x.lead_bucket === b), n = sum(R, 'n');
			return n ? { lead_bucket: b, scored_hours: n, mae_c: sum(R, 'abs_sum') / n } : null;
		}).filter(Boolean);
		const all = { mae_c: div(sum(L, 'abs_sum'), sum(L, 'n')), scored_hours: sum(L, 'n') };
		const hits = sum(L0, 'hits'), misses = sum(L0, 'misses'), fa = sum(L0, 'fa'), cn = sum(L0, 'cn');
		const rain = { hits, misses, false_alarms: fa, correct_dry: cn, hit_rate: div(hits, hits + misses), false_alarm_ratio: div(fa, hits + fa) };
		const D = sel ? daily.filter((x) => x.city === sel) : [...daily];
		const days = [...new Set(D.map((x) => x.valid_date))].sort().map((d) => {
			const R = D.filter((x) => x.valid_date === d);
			const h = sum(R, 'hits'), m = sum(R, 'misses'), f = sum(R, 'fa');
			return { day_label: R[0].day_label, valid_date: d, bmkg_mae: div(sum(R, 'skill_b'), sum(R, 'skill_n')),
				naive_mae: div(sum(R, 'skill_p'), sum(R, 'skill_n')), hit_rate: div(h, h + m), false_alarm_ratio: div(f, h + f), n: sum(R, 'n') };
		});
		const C = sel ? cov.filter((x) => x.city === sel) : null;
		const coverage = C ? { forecast_hours: sum(C, 'forecast_hours'), matched: sum(C, 'matched'), issues: Math.max(0, ...C.map((x) => Number(x.issues))) } : null;
		return { headline, by_lead, all, rain, days, coverage };
	}
</script>

<!-- Overview: hero + latest quake, info strip,
     temperature error + error by lead time, highlights, next hours + rain map, accuracy over
     time + place ranking, read this first, derived-data label and attribution. -->

```sql status
select * from cuayo.data_status
```

```sql city_lead
-- Per place and lead bucket: sums only, so the page can add them up for one place or all.
select city, lead_bucket,
    sum(n_pairs) as n,
    sum(temperature_mae_c * n_pairs) as abs_sum,
    sum(temperature_bias_c * n_pairs) as bias_sum,
    sum(skill_n) as skill_n,
    sum(skill_bmkg_abs_error_sum_c) as skill_b,
    sum(skill_persistence_abs_error_sum_c) as skill_p,
    sum(rain_hits) as hits, sum(rain_misses) as misses,
    sum(rain_false_alarms) as fa, sum(rain_correct_negatives) as cn
from cuayo.accuracy_daily
where not _placeholder and is_active
group by 1, 2
```

```sql city_coverage
select city, sum(forecast_hours) as forecast_hours, sum(matched) as matched,
    count(distinct issued_at) as issues
from cuayo.match_coverage
where not _placeholder and is_active
group by 1
```

```sql health
-- Rainfall completeness: the latest FULL WIB day (today is still in progress; falls back to
-- today when it's the only day). Failures and quarantines: the last 2 WIB days.
with f as (
    select * from cuayo.pipeline_health
    where not _placeholder and source = 'bmkg_forecast'
),
days as (select * from f order by run_date_wib desc limit 2),
rain_gap as (
    -- First day of the current unbroken run of days with no rainfall values at all
    select min(run_date_wib) as since from f
    where run_date_wib > coalesce((select max(run_date_wib) from f where precipitation_null_rate < 1), '')
),
rain as (
    select * from (
        select run_date_wib, precipitation_null_rate,
            row_number() over (order by run_date_wib desc) as rn,
            count(*) over () as cnt
        from f where precipitation_null_rate is not null
    ) where rn = least(2, cnt)
)
select
    (select precipitation_null_rate from rain) as rain_missing,
    (select strftime(strptime(run_date_wib, '%Y-%m-%d'), '%-d %b') from rain) as rain_missing_day,
    (select strftime(strptime(since, '%Y-%m-%d'), '%-d %b') from rain_gap) as rain_none_since,
    (select coalesce(sum(failed), 0) from days) as failed_2d,
    (select coalesce(sum(quarantined), 0) from days) as quarantined_2d
```

```sql city_daily
-- Per place and forecast day, 0–24 h ahead (sums). BMKG and the naive guess are compared on
-- the same hours (the skill sample), so the two lines are like for like.
select city, valid_date,
    strftime(strptime(valid_date, '%Y-%m-%d'), '%-d %b') as day_label,
    sum(skill_n) as skill_n,
    sum(skill_bmkg_abs_error_sum_c) as skill_b,
    sum(skill_persistence_abs_error_sum_c) as skill_p,
    sum(rain_hits) as hits, sum(rain_misses) as misses, sum(rain_false_alarms) as fa,
    sum(n_pairs) as n
from cuayo.accuracy_daily
where not _placeholder and is_active and lead_bucket = '0-24h'
group by 1, 2
order by 2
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
  { icon: 'layers', label: $tr('Data sources', 'Sumber data'), value: $tr('BMKG (forecast), Open-Meteo (reanalysis)', 'BMKG (forecast), Open-Meteo (reanalysis)') },
  { icon: 'clock', label: $tr('Collection', 'Pengumpulan'), value: $tr('Hourly · 20 places', 'Tiap jam · 20 tempat') }
]} />

<CuayoScopeBar />

{#each [view(city_lead, city_daily, city_coverage, $scope)] as V}

{#if V.headline.scored_hours > 0}

<div class="cuayo-grid two">
  <div class="cuayo-card cuayo-hero cuayo-temp">
    <div class="cuayo-row">
      <span class="cuayo-card-title">{$tr('Temperature error', 'Error suhu')} <span class="cuayo-muted">· {$tr('0–24 h ahead', '0–24 jam ke depan')}</span></span>
      <span class="cuayo-pill-warn">{$tr('Early results', 'Hasil awal')}</span>
    </div>
    <div class="cuayo-temp-main">
      <span class="cuayo-thermo"><CuayoIcon name="thermo" size={26} /></span>
      <div>
        <div class="cuayo-bignum"><CuayoCount value={V.headline.mae_c} decimals={2} suffix=" °C" /></div>
        <div class="cuayo-temp-text"><En inline>BMKG runs {Math.abs(V.headline.bias_c).toFixed(2)} °C {V.headline.bias_c < 0 ? 'cooler' : 'warmer'} than reanalysis. A naive "same as yesterday" guess misses by {V.headline.persistence_mae_c.toFixed(2)} °C, so BMKG’s skill is</En><Id inline>Forecast BMKG {Math.abs(V.headline.bias_c).toFixed(2)} °C {V.headline.bias_c < 0 ? 'lebih dingin' : 'lebih hangat'} dibanding reanalysis. Tebakan naif "sama seperti kemarin" meleset {V.headline.persistence_mae_c.toFixed(2)} °C, jadi skill BMKG</Id> <b style="color:{V.headline.skill < 0 ? 'var(--warning)' : 'var(--positive)'}">{V.headline.skill > 0 ? '+' : '−'}{Math.abs(Math.round(V.headline.skill * 100))}%</b>.</div>
      </div>
    </div>
    <svg class="cuayo-wave" viewBox="0 0 400 60" preserveAspectRatio="none" aria-hidden="true"><path d="M0 42 C60 30 110 54 170 44 S290 18 340 30 S390 40 400 36 V60 H0Z" /><path class="line" d="M0 42 C60 30 110 54 170 44 S290 18 340 30 S390 40 400 36" /></svg>
  </div>
  <div class="cuayo-card cuayo-lead">
    <div>
      <div class="cuayo-card-title" style="margin-bottom:16px">{$tr('Error by lead time', 'Error per lead time')}</div>
      <CuayoLeadBars data={V.by_lead} max={2} />
      <p class="cuayo-foot">{#if V.by_lead.length == 3 && Math.max(...V.by_lead.map(r => r.mae_c)) - Math.min(...V.by_lead.map(r => r.mae_c)) < 0.05}{$tr("Error usually grows the further ahead a forecast looks. So far, BMKG’s 3-day forecasts score about the same as its next-day ones.", 'Biasanya error makin besar kalau forecast-nya makin jauh ke depan. Sejauh ini, forecast 3 hari BMKG sama bagusnya dengan forecast untuk besok.')}{:else}{$tr('Error should grow the further ahead BMKG forecasts.', 'Seharusnya error makin besar kalau forecast-nya makin jauh ke depan.')}{/if}</p>
    </div>
    <div class="cuayo-lead-side">
      <div class="cuayo-muted">{$tr('Mean absolute error', 'Mean absolute error')}</div>
      <div class="cuayo-midnum"><CuayoCount value={V.all.mae_c} decimals={2} suffix=" °C" /></div>
      <div class="cuayo-muted" style="font-size:12.5px">{$tr(`all lead times · ${V.all.scored_hours.toLocaleString('en')} hours scored`, `semua lead time · ${V.all.scored_hours.toLocaleString('en')} jam dinilai`)}</div>
    </div>
  </div>
</div>

<div class="cuayo-section"><h2><En inline>Highlights</En><Id inline>Highlight</Id></h2><a href="/accuracy">{$tr('View details', 'Lihat detail')} <CuayoIcon name="arrow" size={15} /></a></div>

<div class="cuayo-grid six">
  <CuayoStat icon="bars" title={$tr('Forecast hours collected', 'Jam forecast terkumpul')} value={V.coverage ? V.coverage.forecast_hours : status[0].forecast_hours} caption={$tr(`${V.coverage ? V.coverage.issues : status[0].forecast_issues} BMKG forecast issues`, `${V.coverage ? V.coverage.issues : status[0].forecast_issues} rilis forecast BMKG`)} />
  <CuayoStat icon="check" title={$tr('Forecast hours scored', 'Jam forecast dinilai')} value={V.coverage ? V.coverage.matched : status[0].matched_pairs} caption={$tr('the rest await reanalysis', 'sisanya menunggu reanalysis')} />
  <CuayoStat icon="rain" title={$tr('Rain hit rate (0–24 h)', 'Hit rate hujan (0–24 jam)')} value={V.rain.hit_rate} percent caption={$tr(`${V.rain.hits} hits · ${V.rain.misses} misses`, `${V.rain.hits} tepat · ${V.rain.misses} terlewat`)} />
  <CuayoStat icon="alert" title={$tr('Rain false alarms (0–24 h)', 'False alarm hujan (0–24 jam)')} value={V.rain.false_alarm_ratio} percent caption={$tr(`${V.rain.false_alarms} false alarms · ${V.rain.correct_dry} correct dry`, `${V.rain.false_alarms} false alarm · ${V.rain.correct_dry} kering tepat`)} />
  <CuayoStat icon="nodrop" title={$tr('Rainfall not reported', 'Curah hujan tidak dilaporkan')} value={health[0].rain_missing} percent tone={health[0].rain_missing > 0.6 && !health[0].rain_none_since ? 'warning' : 'default'} caption={(health[0].rain_none_since ? $tr(`BMKG has sent no rainfall amounts since ${health[0].rain_none_since}`, `BMKG tidak mengirim angka curah hujan sejak ${idDate(health[0].rain_none_since)}`) : $tr(`${health[0].rain_missing_day}; alert above 60%`, `${idDate(health[0].rain_missing_day)}; peringatan di atas 60%`)) + ($scope ? $tr(' · all places', ' · semua tempat') : '')} />
  <CuayoStat icon="shield" title={$tr('Collection health', 'Kesehatan pengumpulan')} value={health[0].failed_2d} suffix={$tr(' failed', ' gagal')} caption={$tr(`${health[0].quarantined_2d} quarantined, last 2 days`, `${health[0].quarantined_2d} dikarantina, 2 hari terakhir`) + ($scope ? $tr(' · all places', ' · semua tempat') : '')} dot={health[0].failed_2d > 0 ? 'negative' : health[0].quarantined_2d > 0 ? 'warning' : 'positive'} />
</div>

{:else}

<Alert status=info><En inline>No scored hours for this place yet. Scores show up once reanalysis covers its forecast hours.</En><Id inline>Belum ada jam yang dinilai untuk tempat ini. Skor akan muncul setelah reanalysis mencakup jam forecast-nya.</Id></Alert>

{/if}

<div class="cuayo-grid split cuayo-mt">
  <CuayoNextHours data={hours} />
  <CuayoRainMap data={hours} />
</div>

<div class="cuayo-grid split cuayo-mt">
  <CuayoTrend data={V.days} />
  <CuayoRank data={place_rank} selected={$scope} />
</div>

{/each}

{#if status[0].matched_pairs == 0}

<Alert status=info>
<En>Nothing can be scored yet. A forecast gets scored once Open-Meteo has reanalysis for its hour,
which runs about a day behind. Accuracy results show up here on their own as data comes in.</En><Id>Belum ada jam forecast yang bisa dinilai. Forecast baru dinilai setelah Open-Meteo punya reanalysis
untuk jam tersebut, yang telat sekitar sehari. Hasil akurasi akan muncul di sini otomatis begitu
datanya masuk.</Id>
</Alert>

{/if}

{#if status[0].missing_actual > 0}

<Alert status=warning>
<En>{num(status[0].missing_actual)} forecast hours fall inside the reanalysis period
but have no reanalysis row. They’re left out of the accuracy scores and listed on the About the data page.</En><Id>{num(status[0].missing_actual)} jam forecast masuk periode reanalysis
tapi tidak punya baris reanalysis. Jam-jam ini tidak dihitung dalam akurasi dan dicantumkan di halaman Tentang data.</Id>
</Alert>

{/if}

<div class="cuayo-section"><h2><En inline>Read this first</En><Id inline>Baca dulu</Id></h2></div>

<div class="cuayo-grid four">
  <div class="cuayo-card cuayo-note"><CuayoIcon name="target" size={24} /><div><b><En inline>Forecast vs reanalysis</En><Id inline>Forecast vs reanalysis</Id></b><span><En inline>The "actual" weather is Open-Meteo’s reanalysis, a model estimate. Errors are BMKG minus that estimate.</En><Id inline>Cuaca "sebenarnya" di sini adalah reanalysis Open-Meteo, yaitu estimasi model. Error = BMKG dikurangi estimasi itu.</Id></span></div></div>
  <div class="cuayo-card cuayo-note"><CuayoIcon name="unknown" size={24} /><div><b><En inline>Missing stays missing</En><Id inline>Kosong tetap kosong</Id></b><span><En inline>When BMKG leaves rainfall out, it’s shown as <i>not reported</i>, never 0 mm, and it’s left out of rain scores.</En><Id inline>Curah hujan yang tidak diberikan BMKG ditampilkan sebagai <i>tidak dilaporkan</i>, tidak pernah 0 mm, dan tidak dihitung dalam skor hujan.</Id></span></div></div>
  <div class="cuayo-card cuayo-note"><CuayoIcon name="clock" size={24} /><div><b><En inline>Local time</En><Id inline>Waktu setempat</Id></b><span><En inline>Stored in UTC and shown in each place’s local time (WIB, WITA or WIT).</En><Id inline>Disimpan dalam UTC, ditampilkan dalam waktu setempat tiap lokasi (WIB, WITA, atau WIT).</Id></span></div></div>
  <a class="cuayo-card cuayo-note cuayo-note-link" href="/data-quality"><CuayoIcon name="database" size={24} /><div><b><En inline>About the data</En><Id inline>Tentang data</Id></b><span><En inline>How the data is collected and processed, and what each metric means.</En><Id inline>Cara data dikumpulkan dan diolah, plus arti setiap metrik.</Id></span><em><CuayoIcon name="arrow" size={18} /></em></div></a>
</div>

<div class="cuayo-mt"></div>

<DataLabel kind=derived />

<Attribution accessDate={status[0].access_label} derived={true} />
