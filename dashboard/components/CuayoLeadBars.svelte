<!-- "Error by lead time": horizontal bars on a shared 0..max °C axis; buckets
     without scored hours show a dashed "awaiting reanalysis" track. -->
<script>
	import { onMount } from 'svelte';
	export let data = [];   // rows: { lead_bucket, mae_c, scored_hours }
	export let max = 2;
	import { lang, tr } from './i18n.js';
	const buckets = ['0-24h', '24-48h', '48-72h'];
	$: label = $lang === 'id'
		? { '0-24h': '0–24 jam', '24-48h': '24–48 jam', '48-72h': '48–72 jam' }
		: { '0-24h': '0–24 h', '24-48h': '24–48 h', '48-72h': '48–72 h' };
	let ready = false;
	onMount(() => requestAnimationFrame(() => (ready = true)));
	$: rows = buckets.map((b) => data.find((r) => r.lead_bucket === b) ?? { lead_bucket: b });
</script>

<div class="cuayo-leadbars">
	{#each rows as r}
		<div class="row">
			<span class="lbl">{label[r.lead_bucket]}</span>
			{#if r.mae_c != null}
				<div class="track"><div class="bar" style="width: {ready ? Math.min(100, (r.mae_c / max) * 100) : 0}%"></div></div>
				<span class="val">{r.mae_c.toFixed(2)} °C</span>
			{:else}
				<div class="track empty"><span>{$tr('Waiting for reanalysis', 'Menunggu data reanalysis')}</span></div>
				<span class="val muted">–</span>
			{/if}
		</div>
	{/each}
	<div class="axis">{#each [0, 0.25, 0.5, 0.75, 1] as f}<span>{(max * f).toFixed(1)}{f === 1 ? ' °C' : ''}</span>{/each}</div>
</div>

<style>
	.cuayo-leadbars { display: flex; flex-direction: column; gap: 14px; }
	.row { display: grid; grid-template-columns: 70px 1fr 72px; align-items: center; gap: 12px; }
	.lbl { font-size: 14px; color: var(--base-content); }
	.track { height: 18px; border-radius: 6px; background: var(--base-200); overflow: hidden; }
	.track.empty { background: transparent; border: 1px dashed var(--base-300); display: flex; align-items: center; padding-left: 10px; font-size: 13px; color: var(--base-content-muted); }
	.bar { height: 100%; border-radius: 6px; background: var(--primary); transition: width 900ms cubic-bezier(0.2, 0, 0, 1); }
	.val { text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; color: var(--base-heading); font-size: 14px; }
	.muted { color: var(--base-content-muted); }
	.axis { display: flex; justify-content: space-between; margin-left: 82px; margin-right: 84px; font-size: 12px; color: var(--base-content-muted); font-variant-numeric: tabular-nums; }
	@media (prefers-reduced-motion: reduce) { .bar { transition: none; } }
</style>
