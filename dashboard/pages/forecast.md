---
title: Latest forecast
sidebar_position: 2
hide_title: true
og:
  image: https://cuayo.vercel.app/og.png
---

<script>
	import { tr, lang, localDate } from '../../components/i18n.js';
</script>

```sql status
select * from cuayo.data_status
```

```sql cities
select distinct city from cuayo.latest_forecast where not _placeholder order by city
```

<h1 class="cuayo-page-title"><En inline>Latest forecast</En><Id inline>Forecast terbaru</Id></h1>

<DataLabel kind=original />

<Dropdown data={cities} name=city value=city defaultValue="Kota Adm. Jakarta Pusat" />

```sql forecast
select local_time, location_name, weather, weather_id, temperature_c, humidity, wind_speed_kmh, rainfall, lead_h
from cuayo.latest_forecast
where not _placeholder and city = '${inputs.city.value}'
order by valid_at_utc, location_name
```

<En>

BMKG’s newest forecast for every upcoming hour. **"not reported"** means BMKG left rainfall out of the forecast, which is different from 0 mm.

</En>
<Id>

Forecast BMKG terbaru untuk setiap jam ke depan, dengan keterangan cuaca asli dari BMKG.
**"tidak dilaporkan"** berarti BMKG tidak menyertakan curah hujan di forecast, bukan berarti
0 mm.

</Id>

{#key $lang}
<DataTable data={$lang === 'id' ? forecast.map(r => ({ ...r, local_time: $localDate(r.local_time), weather: r.weather_id ?? r.weather, rainfall: r.rainfall === 'not reported' ? 'tidak dilaporkan' : r.rainfall })) : forecast} rows=40>
  <Column id=local_time title={$tr('Local time', 'Waktu setempat')} />
  <Column id=location_name title={$tr('Village', 'Kelurahan/desa')} />
  <Column id=weather title={$tr('Weather', 'Cuaca')} />
  <Column id=temperature_c title={$tr('Temp (°C)', 'Suhu (°C)')} />
  <Column id=humidity title={$tr('Humidity (%)', 'Kelembapan (%)')} />
  <Column id=wind_speed_kmh title={$tr('Wind (km/h)', 'Angin (km/jam)')} />
  <Column id=rainfall title={$tr('Rainfall', 'Curah hujan')} />
  <Column id=lead_h title={$tr('Lead (h, CUAYO)', 'Lead time (jam, CUAYO)')} />
</DataTable>
{/key}

<Attribution accessDate={status[0].access_label} reanalysis={false} />
