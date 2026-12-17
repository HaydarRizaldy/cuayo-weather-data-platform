<!-- Required on every page that shows BMKG data (PRD §3a): "Sumber: BMKG", source title,
     access date, direct link. Open-Meteo credit only on pages that use reanalysis. -->
<script>
	export let accessDate = '';
	export let title = 'Prakiraan Cuaca';
	export let link = 'https://www.bmkg.go.id/publik/cuaca/';
	export let reanalysis = true;
</script>

<div class="mt-10 border-t pt-4 text-sm text-gray-600">
	<p>
		<strong>Sumber: BMKG</strong> — <em>{title}</em>, Badan Meteorologi, Klimatologi, dan
		Geofisika, diakses {accessDate},
		<a href={link} target="_blank" rel="noopener">{link}</a>.
		Used non-commercially; public republication awaits BMKG's written permission.
	</p>
	{#if reanalysis}
		<p class="mt-2">
			Historical weather: reanalysis from
			<a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a> (CC BY 4.0) —
			a weather model's best estimate of what happened, not weather-station readings.
		</p>
	{/if}
</div>
