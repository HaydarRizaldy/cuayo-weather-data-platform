<!-- BMKG Terms of Use §9.1 (attribution): "Sumber: BMKG", source title, access date and a
     direct link, on every page that shows BMKG data. See docs/compliance/BMKG.md. -->
<script>
	export let accessDate = '';
	export let title = 'Prakiraan Cuaca';
	export let link = 'https://www.bmkg.go.id/publik/cuaca/';
	export let reanalysis = true;
	export let derived = false;
</script>

<div class="mt-12 border-t border-base-300 pt-4 text-sm text-base-content-muted">
	<p>
		<strong>Sumber: BMKG</strong> — <em>{title}</em>, Badan Meteorologi, Klimatologi, dan
		Geofisika, diakses {accessDate},
		<a href={link} target="_blank" rel="noopener">{link}</a>.
	</p>
	{#if derived}
		<p class="mt-2">
			Analysis on this page is by CUAYO, derived from BMKG data; it is not an official BMKG
			product.
		</p>
	{/if}
	{#if reanalysis}
		<p class="mt-2">
			Historical weather: reanalysis from
			<a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a> (CC BY 4.0) —
			a weather model's best estimate of what happened, not weather-station readings.
		</p>
	{/if}
</div>
