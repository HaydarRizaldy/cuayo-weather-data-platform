<!-- Overview focus bar: which place the scores below are for, a picker, and "show all". -->
<script>
	import CuayoIcon from './CuayoIcon.svelte';
	import { PLACES, shortCity } from './places.js';
	import { scope, setScope } from './place-store.js';
	import { tr } from './i18n.js';
	$: cur = PLACES.find((p) => p.city === $scope);
	// Brief glow when the focus changes (not on first render)
	let flash = false, prev, timer;
	$: { if (prev !== undefined && prev !== $scope) { flash = false; clearTimeout(timer); requestAnimationFrame(() => { flash = true; timer = setTimeout(() => (flash = false), 1100); }); } prev = $scope; }
</script>

<div class="bar cuayo-reveal" id="place-focus" class:focused={cur} class:flash>
	<span class="ic"><CuayoIcon name={cur ? 'pin' : 'layers'} size={18} /></span>
	<div class="txt">
		{#if cur}
			<span class="k">{$tr('Showing one place', 'Menampilkan satu tempat')}</span>
			<b>{cur.location}, {shortCity(cur.city)}</b>
		{:else}
			<span class="k">{$tr('Showing', 'Menampilkan')}</span>
			<b>{$tr('All 20 places', 'Semua 20 tempat')}</b>
		{/if}
	</div>
	<label class="pick">
		<span class="sr-only">{$tr('Focus on one place', 'Fokus ke satu tempat')}</span>
		<select value={$scope ?? ''} on:change={(e) => setScope(e.currentTarget.value || null)}>
			<option value="">{$tr('All 20 places', 'Semua 20 tempat')}</option>
			{#each PLACES as p}<option value={p.city}>{p.location} · {shortCity(p.city)}</option>{/each}
		</select>
		<span>{cur ? $tr('Change place', 'Ganti tempat') : $tr('Pick a place', 'Pilih tempat')}</span>
		<CuayoIcon name="chevdown" size={15} />
	</label>
	{#if cur}
		<button type="button" class="all" on:click={() => setScope(null)}>{$tr('Show all places', 'Tampilkan semua')} <CuayoIcon name="close" size={14} /></button>
	{/if}
</div>

<style>
	.bar {
		display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin: 0 0 16px; padding: 10px 14px;
		border-radius: 14px; border: 1px solid var(--glass-border); background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
		scroll-margin-top: 80px; /* clear of the 64 px sticky top bar */
		transition: border-color 160ms ease-out, background 160ms ease-out, box-shadow 400ms ease-out;
	}
	.bar.flash { animation: cuayo-flash 1.1s ease-out; }
	@keyframes cuayo-flash {
		0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--primary) 55%, transparent); }
		60% { box-shadow: 0 0 0 10px color-mix(in srgb, var(--primary) 0%, transparent); }
		100% { box-shadow: 0 0 0 0 transparent; }
	}
	.bar.focused {
		border-color: color-mix(in srgb, var(--primary) 55%, var(--base-300));
		background: color-mix(in srgb, var(--primary) 9%, var(--card));
	}
	.ic { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 10px; color: var(--primary); background: color-mix(in srgb, var(--primary) 14%, var(--base-200)); }
	.txt { display: flex; flex-direction: column; flex: 1; min-width: 160px; line-height: 1.3; }
	.k { font-size: 12.5px; color: var(--base-content-muted); }
	b { color: var(--base-heading); font-size: 15.5px; font-family: 'Plus Jakarta Sans', Inter, sans-serif; }
	.pick {
		position: relative; display: flex; align-items: center; gap: 8px; height: 34px; padding: 0 12px;
		border-radius: 9px; border: 1px solid var(--glass-border); background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); color: var(--base-content); font-size: 13.5px; cursor: pointer;
	}
	.pick:focus-within { border-color: var(--primary); }
	.pick select { position: absolute; inset: 0; opacity: 0; cursor: pointer; width: 100%; }
	.all {
		height: 34px; padding: 0 12px; border-radius: 9px; display: inline-flex; align-items: center; gap: 6px; font-size: 13.5px; font-weight: 600;
		color: var(--primary); border: 1px solid color-mix(in srgb, var(--primary) 45%, var(--base-300)); background: transparent;
	}
	.all:hover { background: color-mix(in srgb, var(--primary) 10%, transparent); }
	@media (prefers-reduced-motion: reduce) { .bar { transition: none; } .bar.flash { animation: none; } }
</style>
