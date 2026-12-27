<!-- BMKG Terms of Use §9.1 (attribution): "Sumber: BMKG", source title, access date and a
     direct link, on every page that shows BMKG data. See docs/compliance/BMKG.md.
     Follows the ID / EN switch: "Source: BMKG" with English titles, or "Sumber: BMKG" with
     BMKG's own titles.
     Layout: BMKG credit left, reanalysis credit right. -->
<script>
	export let accessDate = '';
	export let title = 'Prakiraan Cuaca';
	export let link = 'https://www.bmkg.go.id/publik/cuaca/';
	export let reanalysis = true;
	export let derived = false;
	import En from './En.svelte';
	import Id from './Id.svelte';
	import { idDate } from './i18n.js';
	import { sky } from './sky.js';
	// English names for BMKG's source titles
	const TITLE_EN = { 'Prakiraan Cuaca': 'Weather Forecast', Gempabumi: 'Earthquakes' };
	$: titleEn = TITLE_EN[title] ?? title;
</script>

<footer class="cuayo-attr">
	<div>
		<p>
			<En inline><strong>Source: BMKG</strong>, <em>{titleEn}</em>,
			Meteorology, Climatology, and Geophysical Agency, accessed {accessDate},
			<a href={link} target="_blank" rel="noopener">{link}</a>.</En><Id inline><strong>Sumber: BMKG</strong>,
			<em>{title}</em>, Badan Meteorologi, Klimatologi, dan Geofisika, diakses {idDate(accessDate)},
			<a href={link} target="_blank" rel="noopener">{link}</a>.</Id>
		</p>
		<p class="map-note"><En inline>The map lines in the background are decorative, not weather data.</En><Id inline>Garis peta di latar belakang hanya hiasan, bukan data cuaca.</Id></p>
		{#if $sky}
			<p class="sky"><En inline>The background colours follow BMKG’s forecast for {$sky.location} at {$sky.local_time} ({$sky.weather}), not live observations.</En><Id inline>Warna latar mengikuti forecast BMKG untuk {$sky.location} pada {idDate($sky.local_time)}, bukan pengamatan langsung.</Id></p>
		{/if}
		{#if derived}
			<p><En inline>CUAYO did the analysis on this page using BMKG data. It’s not an official BMKG product.</En><Id inline>Analisis di halaman ini dibuat oleh CUAYO dari data BMKG, dan bukan produk resmi BMKG.</Id></p>
		{/if}
	</div>
	{#if reanalysis}
		<div>
			<p>
				<En inline>Historical weather comes from
<a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a> (CC BY 4.0) reanalysis: a weather model’s
best estimate of what happened, not readings from weather stations.</En><Id inline>Data cuaca historis berasal dari reanalysis
<a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a> (CC BY 4.0), yaitu estimasi terbaik
model cuaca tentang apa yang terjadi, bukan hasil pengukuran stasiun cuaca.</Id>
			</p>
		</div>
	{/if}
	<p class="author">
		<En inline>Built by Haydar Rizaldy</En><Id inline>Dibuat oleh Haydar Rizaldy</Id> ·
		<a href="https://github.com/HaydarRizaldy/cuayo-weather-data-platform" target="_blank" rel="noopener"><En inline>Source code</En><Id inline>Kode sumber</Id></a> ·
		<a href="https://www.linkedin.com/in/haydar-rizaldy/" target="_blank" rel="noopener">LinkedIn</a>
	</p>
</footer>

<style>
	.cuayo-attr {
		display: grid; grid-template-columns: 1.15fr 1fr; gap: 12px 40px; margin-top: 18px; padding-top: 16px;
		border-top: 1px solid var(--glass-border); font-size: 13px; line-height: 1.55; color: var(--base-content-muted);
	}
	.cuayo-attr p { margin: 0 0 6px; }
	.cuayo-attr strong { color: var(--base-heading); }
	.cuayo-attr > div:nth-child(2) { text-align: right; }
	.cuayo-attr .author { grid-column: 1 / -1; margin: 0; }
	@media (max-width: 820px) {
		.cuayo-attr { grid-template-columns: 1fr; }
		.cuayo-attr > div:nth-child(2) { text-align: left; }
	}
</style>
