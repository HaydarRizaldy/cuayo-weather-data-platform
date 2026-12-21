<!-- BMKG Terms of Use §9.1 (attribution): "Sumber: BMKG", source title, access date and a
     direct link, on every page that shows BMKG data. See docs/compliance/BMKG.md.
     Follows the ID / EN switch; the English line keeps "(Sumber: BMKG)" and the Indonesian
     source title, so the required wording is always on the page.
     Layout : BMKG credit left, reanalysis credit right. -->
<script>
	export let accessDate = '';
	export let title = 'Prakiraan Cuaca';
	export let link = 'https://www.bmkg.go.id/publik/cuaca/';
	export let reanalysis = true;
	export let derived = false;
	import En from './En.svelte';
	import Id from './Id.svelte';
	import { idDate } from './i18n.js';
	// English names for BMKG's source titles (the Indonesian title stays alongside it)
	const TITLE_EN = { 'Prakiraan Cuaca': 'Weather Forecast', Gempabumi: 'Earthquakes' };
	$: titleEn = TITLE_EN[title] ?? title;
</script>

<footer class="cuayo-attr">
	<div>
		<p>
			<En inline><strong>Source: BMKG</strong> (Sumber: BMKG), <em>{titleEn}</em> (<em>{title}</em>),
			Meteorology, Climatology, and Geophysical Agency, accessed {accessDate},
			<a href={link} target="_blank" rel="noopener">{link}</a>.</En><Id inline><strong>Sumber: BMKG</strong>,
			<em>{title}</em>, Badan Meteorologi, Klimatologi, dan Geofisika, diakses {idDate(accessDate)},
			<a href={link} target="_blank" rel="noopener">{link}</a>.</Id>
		</p>
		{#if derived}
			<p><En inline>Analysis on this page is by CUAYO, derived from BMKG data; it is not an official BMKG product.</En><Id inline>Analisis di halaman ini dibuat oleh CUAYO dari data BMKG; bukan produk resmi BMKG.</Id></p>
		{/if}
	</div>
	{#if reanalysis}
		<div>
			<p>
				<En inline>Historical weather: reanalysis from
				<a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a> (CC BY 4.0). This is
				a weather model's best estimate of what happened, not weather-station readings.</En><Id inline>Cuaca historis: reanalisis dari
				<a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a> (CC BY 4.0). Ini adalah
				perkiraan terbaik model cuaca tentang apa yang terjadi, bukan pembacaan stasiun cuaca.</Id>
			</p>
		</div>
	{/if}
</footer>

<style>
	.cuayo-attr {
		display: grid; grid-template-columns: 1.15fr 1fr; gap: 12px 40px; margin-top: 18px; padding-top: 16px;
		border-top: 1px solid var(--glass-border); font-size: 13px; line-height: 1.55; color: var(--base-content-muted);
	}
	.cuayo-attr p { margin: 0 0 6px; }
	.cuayo-attr strong { color: var(--base-heading); }
	.cuayo-attr > div:nth-child(2) { text-align: right; }
	@media (max-width: 820px) {
		.cuayo-attr { grid-template-columns: 1fr; }
		.cuayo-attr > div:nth-child(2) { text-align: left; }
	}
</style>
