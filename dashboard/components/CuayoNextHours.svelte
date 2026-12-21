<!-- "Next hours": BMKG's newest forecast for the chosen place, one tile per hour.
     The site is rebuilt daily, so hours already past in the visitor's clock are dropped here.
     The droplet figure is relative humidity (BMKG publishes no rain probability). Rainfall
     BMKG omitted is never shown as 0 mm. -->
<script>
	import { onMount } from 'svelte';
	import CuayoIcon from './CuayoIcon.svelte';
	import { PLACES, shortCity } from './places.js';
	import { place, startPlace, setScope } from './place-store.js';
	import { weatherKind, splitLocal } from './weather.js';
	import { lang, tr } from './i18n.js';

	export let data = []; // rows: city, location_name, local_time, valid_at_utc, weather, weather_id, temperature_c, humidity
	export let hours = 12;

	let now = Date.now();
	let strip;
	onMount(() => {
		startPlace();
		now = Date.now();
		const t = setInterval(() => (now = Date.now()), 60_000);
		return => clearInterval(t);
	});

	const ts = (v) => (v instanceof Date ? v.getTime() : new Date(v).getTime());
	$: forPlace = data.filter((r) => r.city === $place).sort((a, b) => ts(a.valid_at_utc) - ts(b.valid_at_utc));
	// keep the current hour (valid within the last 59 minutes) and everything after it
	$: upcoming = forPlace.filter((r) => ts(r.valid_at_utc) > now - 59 * 60_000).slice(0, hours);
	$: current = PLACES.find((p) => p.city === $place);
	$: stale = forPlace.length > 0 && upcoming.length === 0;

	const scroll = (dir) => strip?.scrollBy({ left: dir * strip.clientWidth * 0.8, behavior: 'smooth' });
</script>

<div class="nh cuayo-reveal" id="next-hours">
	<div class="head">
		<h2 class="h"><span class="pin"><CuayoIcon name="pin" size={20} /></span> {$tr('Next hours', 'Jam berikutnya')} <span class="dot">·</span>
			<span class="place">{current ? `${current.location}, ${shortCity(current.city)}` : shortCity($place)}</span></h2>
		<label class="pick">
			<span class="sr-only">{$tr('Change location', 'Ganti lokasi')}</span>
			<select value={$place} on:change={(e) => setScope(e.currentTarget.value)}>
				{#each PLACES as p}<option value={p.city}>{p.location} · {shortCity(p.city)}</option>{/each}
			</select>
			<span class="pick-label">{$tr('Change location', 'Ganti lokasi')}</span>
			<CuayoIcon name="chevdown" size={15} />
		</label>
	</div>

	{#if upcoming.length}
		<div class="wrap">
			<div class="strip" bind:this={strip} data-fade>
				{#each upcoming as h, i (h.valid_at_utc)}
					{@const t = splitLocal(h.local_time)}
					{@const k = weatherKind(h.weather)}
					<div class="tile" class:first={i === 0} style="animation-delay: {i * 45}ms">
						<div class="time">{#if i === 0}<b>{$tr('Next', 'Berikutnya')}</b><br />{/if}{t.hm}{i === 0 ? ' ' + t.zone : ''}</div>
						<svg viewBox="0 0 24 24" width="30" height="30" aria-hidden="true" class="ic" class:sun={k === 'sun'}>
							{#if k === 'sun'}
								<circle cx="12" cy="12" r="4.5" fill="none" stroke="currentColor" stroke-width="1.7"/><path d="M12 2v2.5M12 19.5V22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M2 12h2.5M19.5 12H22M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>
							{:else}
								<path d="M7 16h10a4 4 0 0 0 .5-7.97A5.5 5.5 0 0 0 7 9a3.5 3.5 0 0 0 0 7z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/>
								{#if ['rain', 'moderate', 'heavy', 'storm'].includes(k)}<path d="M9 19l-.8 1.8M13 19l-.8 1.8M17 19l-.8 1.8" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>{/if}
								{#if k === 'storm'}<path d="M12.5 11l-2 3h3l-2 3" fill="none" stroke="var(--warning)" stroke-width="1.6" stroke-linejoin="round"/>{/if}
								{#if k === 'mist'}<path d="M5 19.5h14M7 22h10" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>{/if}
								{#if k === 'partly'}<circle cx="17" cy="5.5" r="2.5" fill="none" stroke="var(--warning)" stroke-width="1.6"/>{/if}
							{/if}
						</svg>
						<div class="temp">{h.temperature_c == null ? '–' : Math.round(h.temperature_c) + '°'}</div>
						<div class="cond">{($lang === 'id' ? h.weather_id : null) ?? h.weather ?? '–'}</div>
						<div class="hum" title={$tr('Relative humidity', 'Kelembapan relatif')}><CuayoIcon name="drop" size={13} /> {h.humidity == null ? '–' : Math.round(h.humidity) + '%'}</div>
					</div>
				{/each}
			</div>
			<button type="button" class="more" aria-label={$tr('Later hours', 'Jam berikutnya')} on:click={() => scroll(1)}><CuayoIcon name="chevron" size={18} /></button>
		</div>
		<p class="note">{$tr('BMKG’s newest forecast in local time', 'Prakiraan BMKG terbaru, waktu setempat')} · <CuayoIcon name="drop" size={12} /> {$tr('relative humidity', 'kelembapan relatif')} · {$tr('every hour on', 'semua jam di')} <a href="/forecast">{$tr('Latest forecast', 'Prakiraan terbaru')}</a></p>
	{:else if stale}
		<div class="empty">{$tr(`This build’s forecast hours for ${current?.location ?? 'this place'} have passed. The site refreshes daily; see`, `Jam prakiraan untuk ${current?.location ?? 'tempat ini'} di versi situs ini sudah lewat. Situs diperbarui setiap hari; lihat`)} <a href="/forecast">{$tr('Latest forecast', 'Prakiraan terbaru')}</a>.</div>
	{:else}
		<div class="empty">{$tr('No forecast for this place in this build.', 'Belum ada prakiraan untuk tempat ini di versi situs ini.')}</div>
	{/if}
</div>

<style>
	.nh { min-width: 0; }
	.head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 12px; }
	.h {
		display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin: 0 !important;
		font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-size: 20px !important; font-weight: 700; color: var(--base-heading);
	}
	.pin { color: var(--primary); display: flex; }
	.dot { color: var(--base-content-muted); }
	.place { font-weight: 600; }
	.pick {
		position: relative; display: flex; align-items: center; gap: 8px; height: 34px; padding: 0 12px;
		border-radius: 9px; border: 1px solid var(--glass-border); background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); color: var(--base-content);
		font-size: 13.5px; cursor: pointer;
	}
	.pick:focus-within { border-color: var(--primary); }
	.pick select { position: absolute; inset: 0; opacity: 0; cursor: pointer; width: 100%; }
	.wrap { position: relative; }
	.strip {
		display: grid; grid-auto-flow: column; grid-auto-columns: minmax(112px, 1fr); gap: 10px;
		overflow-x: auto; scroll-snap-type: x mandatory; scrollbar-width: none; padding: 2px 44px 4px 2px;
		overscroll-behavior-x: contain;
	}
	.strip::-webkit-scrollbar { display: none; }
	.tile {
		scroll-snap-align: start; display: flex; flex-direction: column; gap: 4px; padding: 12px 14px; min-height: 168px;
		border-radius: 14px; border: 1px solid var(--glass-border); background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
		animation: rise 420ms cubic-bezier(0.2, 0, 0, 1) both;
	}
	.tile.first {
		border-color: color-mix(in srgb, var(--primary) 60%, var(--base-300));
		background: color-mix(in srgb, var(--primary) 12%, var(--card));
		box-shadow: 0 0 0 1px color-mix(in srgb, var(--primary) 30%, transparent) inset;
	}
	.time { font-size: 13px; color: var(--base-content-muted); font-variant-numeric: tabular-nums; line-height: 1.3; min-height: 34px; }
	.time b { color: var(--base-heading); font-weight: 700; }
	.ic { color: var(--primary); }
	.ic.sun { color: var(--warning); }
	.temp { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 700; font-size: 24px; color: var(--base-heading); line-height: 1.15; }
	.cond { font-size: 13px; color: var(--base-content); line-height: 1.3; }
	.hum { margin-top: auto; display: flex; align-items: center; gap: 4px; font-size: 12.5px; color: var(--base-content-muted); font-variant-numeric: tabular-nums; }
	.more {
		position: absolute; right: 0; top: 50%; transform: translateY(-50%); display: grid; place-items: center;
		width: 34px; height: 34px; border-radius: 9999px; border: 1px solid var(--glass-border);
		background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); color: var(--base-heading); box-shadow: 0 4px 14px -6px rgb(0 0 0 / 0.4);
	}
	.note { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; margin: 10px 0 0; font-size: 13px; color: var(--base-content-muted); }
	.empty { padding: 18px; border: 1px dashed var(--base-300); border-radius: 14px; color: var(--base-content-muted); }
	@keyframes rise { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
	@media (max-width: 640px) { .pick-label { display: none; } .pick { width: 38px; justify-content: center; padding: 0; } }
	@media (prefers-reduced-motion: reduce) { .tile { animation: none; } .strip { scroll-behavior: auto; } }
</style>
