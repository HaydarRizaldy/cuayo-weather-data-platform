<!-- Rain map: BMKG's forecast weather for each monitored place, hour by hour, with a
     play/scrub timeline. It shows BMKG's forecast category per place, not radar. OSM tiles;
     darkened with a CSS filter in dark mode. Clicking a place selects it for Next hours. -->
<script>
	import 'leaflet/dist/leaflet.css';
	import { onMount, onDestroy } from 'svelte';
	import CuayoIcon from './CuayoIcon.svelte';
	import { place, startPlace, setScope as focusPlace } from './place-store.js';
	import { RAIN_CLASSES, rainClass } from './weather.js';
	import { shortCity } from './places.js';
	import { lang, tr } from './i18n.js';

	export let data = []; // rows: city, location_name, lat, lon, valid_at_utc, weather, weather_id, temperature_c
	export let maxHours = 24;

	const SCOPES = {
		jabodetabek: { label: 'Jabodetabek', bounds: [[-6.68, 106.55], [-6.05, 107.22]] },
		indonesia: { label: 'Indonesia', bounds: [[4.2, 96.5], [-9.6, 121.5]] }
	};
	let scope = 'jabodetabek';
	let el, map, L, layer;
	let markers = {};
	let idx = 0;
	let playing = false;
	let timer;
	let now = Date.now();

	const ts = (v) => (v instanceof Date ? v.getTime() : new Date(v).getTime());
	$: hoursAll = [...new Set(data.map((r) => ts(r.valid_at_utc)))].sort((a, b) => a - b);
	$: hours = hoursAll.filter((t) => t > now - 59 * 60_000).slice(0, maxHours);
	$: if (idx >= hours.length) idx = 0;
	$: at = hours[idx];
	$: rowsAt = data.filter((r) => ts(r.valid_at_utc) === at && r.lat != null);
	const opts = { timeZone: 'Asia/Jakarta', weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' };
	$: fmt = new Intl.DateTimeFormat($lang === 'id' ? 'id-ID' : 'en-GB', opts);
	$: label = at ? fmt.format(new Date(at)).replace(/,/g, '').replace(/(\d{2})\.(\d{2})$/, '$1:$2') + ' WIB' : '';
	$: wx = (r) => ($lang === 'id' ? r.weather_id : null) ?? r.weather ?? '–';
	$: color = (w) => RAIN_CLASSES.find((c) => c.key === rainClass(w))?.color;

	onMount(async () => {
		startPlace();
		now = Date.now();
		L = (await import('leaflet')).default;
		map = L.map(el, { zoomControl: false, attributionControl: true, scrollWheelZoom: false, minZoom: 4, maxZoom: 12 });
		L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '© OpenStreetMap contributors', maxZoom: 19 }).addTo(map);
		layer = L.layerGroup().addTo(map);
		map.fitBounds(SCOPES[scope].bounds);
		draw(rowsAt, $place, $lang);
	});
	onDestroy(() => { clearInterval(timer); map?.remove(); });

	function draw(rows, sel, _lang) {
		if (!map) return;
		layer.clearLayers();
		markers = {};
		for (const r of rows) {
			const isSel = r.city === sel;
			const m = L.circleMarker([r.lat, r.lon], {
				radius: isSel ? 11 : 8, color: isSel ? '#ffffff' : 'rgba(8,20,37,0.55)', weight: isSel ? 3 : 1.5,
				className: isSel ? 'cuayo-map-sel' : 'cuayo-map-dot',
				fillColor: color(r.weather), fillOpacity: 0.95
			})
				.bindTooltip(`<b>${r.location_name}</b> · ${shortCity(r.city)}<br>${wx(r)}${r.temperature_c == null ? '' : ' · ' + Math.round(r.temperature_c) + '°'}`, { direction: 'top', offset: [0, -6] })
				.on('click', () => focusPlace(r.city))
				.addTo(layer);
			markers[r.city] = m;
		}
	}
	$: draw(rowsAt, $place, $lang);

	function setScope(s) {
		scope = s;
		map?.flyToBounds(SCOPES[s].bounds, { duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 0.6 });
	}
	function toggle() {
		playing = !playing;
		clearInterval(timer);
		if (playing) timer = setInterval(() => (idx = (idx + 1) % Math.max(1, hours.length)), 900);
	}
	$: counts = RAIN_CLASSES.map((c) => ({ ...c, n: rowsAt.filter((r) => rainClass(r.weather) === c.key).length }));
</script>

<div class="cuayo-card rm">
	<div class="head">
		<div class="t"><CuayoIcon name="mappin" size={19} /> <span>{$tr('Rain (BMKG forecast)', 'Hujan (forecast BMKG)')}</span></div>
		<div class="seg" role="group" aria-label={$tr('Map area', 'Area peta')}>
			{#each Object.entries(SCOPES) as [k, s]}
				<button type="button" class:on={scope === k} aria-pressed={scope === k} on:click={() => setScope(k)}>{s.label}</button>
			{/each}
		</div>
	</div>
	<div class="mapwrap">
		<div class="map" bind:this={el} aria-label={$tr('Map of BMKG’s forecast weather by place', 'Peta forecast cuaca BMKG per tempat')}></div>
		<div class="zoom">
			<button type="button" aria-label={$tr('Zoom in', 'Perbesar')} on:click={() => map?.zoomIn()}><CuayoIcon name="plus" size={16} /></button>
			<button type="button" aria-label={$tr('Zoom out', 'Perkecil')} on:click={() => map?.zoomOut()}><CuayoIcon name="minus" size={16} /></button>
		</div>
	</div>
	<div class="legend">
		{#each counts as c}<span><i style="background:{c.color}"></i>{$lang === 'id' ? c.label_id : c.label} <b>{c.n}</b></span>{/each}
	</div>
	{#if hours.length > 1}
		<div class="timeline">
			<button type="button" class="play" aria-label={playing ? $tr('Pause', 'Jeda') : $tr('Play the coming hours', 'Putar jam-jam berikutnya')} on:click={toggle}>
				<CuayoIcon name={playing ? 'pause' : 'play'} size={15} />
			</button>
			<input type="range" min="0" max={hours.length - 1} step="1" bind:value={idx} aria-label={$tr('Forecast hour', 'Jam forecast')} aria-valuetext={label}
				style="--p: {(idx / Math.max(1, hours.length - 1)) * 100}%" />
			<span class="when">{label}</span>
		</div>
	{:else}
		<p class="none">{$tr('No upcoming forecast hours in this build.', 'Tidak ada jam forecast mendatang di versi ini.')}</p>
	{/if}
</div>

<style>
	.rm { display: flex; flex-direction: column; gap: 10px; padding: 16px; min-width: 0; }
	.rm:hover { transform: none; }
	.head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; }
	.t { display: flex; align-items: center; gap: 8px; color: var(--primary); }
	.t span { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 700; font-size: 16px; color: var(--base-heading); }
	.seg { display: flex; gap: 2px; padding: 3px; border-radius: 9999px; border: 1px solid var(--glass-border); background: var(--base-200); }
	.seg button { font-size: 12.5px; padding: 3px 10px; border-radius: 9999px; color: var(--base-content-muted); }
	.seg button.on { background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); color: var(--base-heading); font-weight: 600; box-shadow: 0 1px 3px rgb(0 0 0 / 0.2); }
	.mapwrap { position: relative; border-radius: 12px; overflow: hidden; border: 1px solid var(--glass-border); }
	.map { height: 214px; background: var(--base-200); z-index: 0; }
	:global(html[data-theme='dark']) .map :global(.leaflet-tile-pane) { filter: invert(1) hue-rotate(195deg) brightness(0.78) contrast(0.92) saturate(0.55); }
	.map :global(.leaflet-control-attribution) { font-size: 11px; background: color-mix(in srgb, var(--card) 80%, transparent); color: var(--base-content-muted); }
	.map :global(.leaflet-control-attribution a) { color: var(--base-content-muted); }
	.zoom { position: absolute; right: 8px; top: 8px; z-index: 500; display: flex; flex-direction: column; border-radius: 8px; overflow: hidden; border: 1px solid var(--glass-border); }
	.zoom button { display: grid; place-items: center; width: 28px; height: 28px; background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); color: var(--base-heading); }
	.zoom button + button { border-top: 1px solid var(--glass-border); }
	.map :global(.cuayo-map-sel) { animation: cuayo-map-pulse 1.8s ease-in-out infinite; }
	@keyframes cuayo-map-pulse { 0%, 100% { stroke-width: 3px; stroke-opacity: 1; } 50% { stroke-width: 8px; stroke-opacity: 0.45; } }
	@media (prefers-reduced-motion: reduce) { .map :global(.cuayo-map-sel) { animation: none; } }
	.legend { display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 12px; color: var(--base-content-muted); }
	.legend span { display: flex; align-items: center; gap: 5px; }
	.legend i { width: 9px; height: 9px; border-radius: 9999px; display: inline-block; }
	.legend b { color: var(--base-heading); font-weight: 600; font-variant-numeric: tabular-nums; }
	.timeline { display: grid; grid-template-columns: 32px 1fr auto; align-items: center; gap: 10px; }
	.play { display: grid; place-items: center; width: 32px; height: 32px; border-radius: 9999px; background: var(--primary); color: var(--primary-content); }
	input[type='range'] {
		-webkit-appearance: none; appearance: none; min-width: 0; width: 100%; height: 4px; border-radius: 9999px; cursor: pointer;
		background: linear-gradient(to right, var(--primary) var(--p), var(--base-300) var(--p));
	}
	input[type='range']::-webkit-slider-thumb { -webkit-appearance: none; width: 14px; height: 14px; border-radius: 9999px; background: var(--primary); border: 2px solid var(--card); }
	input[type='range']::-moz-range-thumb { width: 12px; height: 12px; border-radius: 9999px; background: var(--primary); border: 2px solid var(--card); }
	.when { font-size: 12.5px; color: var(--base-content); white-space: nowrap; font-variant-numeric: tabular-nums; padding: 3px 8px; border-radius: 6px; background: var(--base-200); }
	.none { margin: 0; font-size: 13px; color: var(--base-content-muted); }
</style>
