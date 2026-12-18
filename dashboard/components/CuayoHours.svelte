<!-- "Next hours" strip: one tile per forecast hour. Rainfall BMKG omitted is shown
     as "not reported", never 0 mm. -->
<script>
	export let data = []; // rows: { hour_label, weather, temperature_c, humidity, rainfall }
	const icon = (w = '') => {
		w = w.toLowerCase();
		if (w.includes('thunder')) return 'storm';
		if (w.includes('rain') || w.includes('drizzle')) return 'rain';
		if (w.includes('mist') || w.includes('haze') || w.includes('fog') || w.includes('smoke')) return 'mist';
		if (w.includes('clear') || w.includes('sunny')) return 'sun';
		if (w.includes('partly')) return 'partly';
		return 'cloud';
	};
</script>

<div class="cuayo-hours">
	{#each data as h, i}
		<div class="cuayo-card tile" style="animation-delay: {i * 60}ms">
			<div class="time">{h.hour_label}</div>
			<svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" class="ic">
				{#if icon(h.weather) === 'sun'}
					<circle cx="12" cy="12" r="4.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M12 2v2.5M12 19.5V22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M2 12h2.5M19.5 12H22M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>
				{:else}
					<path d="M7 18h10a4 4 0 0 0 .5-7.97A5.5 5.5 0 0 0 7 11a3.5 3.5 0 0 0 0 7z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>
					{#if icon(h.weather) === 'rain' || icon(h.weather) === 'storm'}<path d="M9 20.5l-.8 1.5M13 20.5l-.8 1.5M17 20.5l-.8 1.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>{/if}
					{#if icon(h.weather) === 'storm'}<path d="M12.5 13l-2 3h3l-2 3" fill="none" stroke="var(--warning)" stroke-width="1.6" stroke-linejoin="round"/>{/if}
					{#if icon(h.weather) === 'mist'}<path d="M5 21h14M7 23h10" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>{/if}
					{#if icon(h.weather) === 'partly'}<circle cx="16.5" cy="6.5" r="2.5" fill="none" stroke="var(--warning)" stroke-width="1.6"/>{/if}
				{/if}
			</svg>
			<div class="temp">{h.temperature_c == null ? '—' : Math.round(h.temperature_c) + '°'}</div>
			<div class="cond">{h.weather ?? '—'}</div>
			<div class="meta">Humidity {h.humidity ?? '—'}%</div>
			<div class="meta">Rain: {h.rainfall ?? 'not reported'}</div>
		</div>
	{/each}
</div>

<style>
	.cuayo-hours { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 12px; }
	.tile { padding: 14px 16px; display: flex; flex-direction: column; gap: 4px; animation: rise 420ms cubic-bezier(0.2, 0, 0, 1) both; }
	.time { font-size: 13px; color: var(--base-content-muted); font-variant-numeric: tabular-nums; }
	.ic { color: var(--primary); margin: 4px 0; }
	.temp { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 700; font-size: 26px; color: var(--base-heading); }
	.cond { font-size: 14px; color: var(--base-content); }
	.meta { font-size: 12.5px; color: var(--base-content-muted); }
	@keyframes rise { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
	@media (prefers-reduced-motion: reduce) { .tile { animation: none; } }
</style>
