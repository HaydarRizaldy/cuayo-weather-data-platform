---
title: Latest forecast
sidebar_position: 2
---

```sql status
select * from cuayo.data_status
```

```sql cities
select distinct city from cuayo.latest_forecast where not _placeholder order by city
```

<DataLabel kind=original />

<Dropdown data={cities} name=city value=city defaultValue="Kota Adm. Jakarta Pusat" />

```sql forecast
select local_time, location_name, weather, temperature_c, humidity, wind_speed_kmh, rainfall, lead_h
from cuayo.latest_forecast
where not _placeholder and city = '${inputs.city.value}'
order by valid_at_utc, location_name
```

The newest BMKG forecast for each upcoming hour. **"not reported"** means BMKG left rainfall out
of the forecast — it is not the same as 0 mm.

<DataTable data={forecast} rows=40>
  <Column id=local_time title="Local time" />
  <Column id=location_name title="Village" />
  <Column id=weather />
  <Column id=temperature_c title="Temp (°C)" />
  <Column id=humidity title="Humidity (%)" />
  <Column id=wind_speed_kmh title="Wind (km/h)" />
  <Column id=rainfall title="Rainfall" />
  <Column id=lead_h title="Lead (h, CUAYO)" />
</DataTable>

<Attribution accessDate={status[0].access_label} reanalysis={false} />
