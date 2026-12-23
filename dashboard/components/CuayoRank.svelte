<!-- "Which place does BMKG forecast best?": places by temperature MAE, best first:
     top 3, then the worst. Until every place has `minHours` scored hours the list is marked
     provisional, because small samples make the order mostly noise. -->
<script>
	import CuayoIcon from './CuayoIcon.svelte';
	import { onMount } from 'svelte';
	import { shortCity } from './places.js';
	import { tr } from './i18n.js';
	export let data = []; // rows: city, mae_c, n
	export let minHours = 100;
	export let top = 3;
	export let selected = null; // city to highlight (Overview place focus)
	let ready = false;
	onMount(() => requestAnimationFrame(() => (ready = true)));
	$: rows = [...data].filter((r) => r.mae_c != null).sort((a, b) => a.mae_c - b.mae_c).map((r, i) => ({ ...r, rank: i + 1 }));
	// top 3 … worst; a focused place outside those is shown in place of the gap
	$: shown = (() => {
		if (rows.length <= top + 1) return rows;
		const sel = rows.find((r) => r.city === selected);
		const head = rows.slice(0, top), last = rows[rows.length - 1];
		if (!sel || sel.rank <= top || sel === last) return [...head, null, last];
		return [...head, ...(sel.rank > top + 1 ? [null] : []), sel, ...(sel.rank < rows.length - 1 ? [null] : []), last];
	})();
	$: max = Math.max(0.5, ...rows.map((r) => r.mae_c)) * 1.1;
	$: minN = rows.length ? Math.min(...rows.map((r) => r.n)) : 0;
	$: provisional = minN < minHours;
</script>

<div class="cuayo-card rk">
	<div class="head">
		<span class="title">{$tr('Where is BMKG most accurate?', 'Di mana forecast BMKG paling akurat?')}</span>
		<a href="{$tr('/accuracy#by-place', '/accuracy#per-tempat')}">{$tr('View ranking', 'Lihat peringkat')} <CuayoIcon name="arrow" size={14} /></a>
	</div>
	{#if rows.length}
		{#if provisional}<span class="cuayo-pill-warn">{$tr(`Provisional · lowest is ${minN} of ${minHours} hours`, `Sementara · paling sedikit ${minN} dari ${minHours} jam`)}</span>{/if}
		<ol>
			{#each shown as r}
				{#if r}
					<li class:sel={r.city === selected}>
						<span class="n">{r.rank}</span>
						<span class="c" title={r.city}>{shortCity(r.city)}</span>
						<span class="track"><span class="bar" style="width: {ready ? (r.mae_c / max) * 100 : 0}%"></span></span>
						<span class="v">{r.mae_c.toFixed(2)} °C</span>
					</li>
				{:else}
					<li class="gap" aria-hidden="true"><span class="n">⋯</span></li>
				{/if}
			{/each}
		</ol>
		<p class="foot">{$tr('Average temperature error (MAE), all lead times · lower is better', 'Rata-rata error suhu (MAE), semua lead time · makin rendah makin bagus')}{provisional ? $tr(' · differences under ~0.2 °C are just noise', ' · selisih di bawah ~0.2 °C masih noise') : ''}</p>
	{:else}
		<p class="foot">{$tr('No scored hours yet.', 'Belum ada jam yang dinilai.')}</p>
	{/if}
</div>

<style>
	.rk { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
	.rk:hover { transform: none; }
	.head { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; flex-wrap: wrap; }
	.title { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 700; font-size: 17px; color: var(--base-heading); }
	.head a { font-size: 13.5px; font-weight: 600; display: inline-flex; align-items: center; gap: 4px; }
	.rk :global(.cuayo-pill-warn) { align-self: flex-start; }
	ol { list-style: none; margin: 4px 0 0; padding: 0; display: flex; flex-direction: column; gap: 12px; }
	li { display: grid; grid-template-columns: 26px minmax(96px, 150px) 1fr 64px; align-items: center; gap: 12px; font-size: 14px; }
	.n {
		display: grid; place-items: center; width: 24px; height: 24px; border-radius: 9999px; font-size: 12px; font-weight: 600;
		background: var(--base-200); color: var(--base-content); font-variant-numeric: tabular-nums;
	}
	li.gap .n { background: none; color: var(--base-content-muted); }
	li.sel { margin: -5px -8px; padding: 5px 8px; border-radius: 10px; background: color-mix(in srgb, var(--primary) 12%, transparent); }
	li.sel .n { background: var(--primary); color: var(--primary-content); }
	li.sel .c { font-weight: 700; }
	li.gap { margin: -6px 0; }
	.c { color: var(--base-heading); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
	.track { height: 14px; border-radius: 6px; background: var(--base-200); overflow: hidden; }
	.bar { display: block; height: 100%; border-radius: 6px; background: var(--primary); transition: width 900ms cubic-bezier(0.2, 0, 0, 1); }
	.v { text-align: right; font-weight: 600; color: var(--base-heading); font-variant-numeric: tabular-nums; }
	.foot { margin: auto 0 0; font-size: 12.5px; color: var(--base-content-muted); }
	@media (max-width: 480px) { li { grid-template-columns: 26px 118px 1fr 58px; gap: 8px; font-size: 13.5px; } }
	@media (prefers-reduced-motion: reduce) { .bar { transition: none; } }
</style>
