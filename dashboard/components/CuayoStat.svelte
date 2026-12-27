<!-- Stat card: title, big number (counts up once on load), one caption line, optional
     gauge or status dot. Numbers use tabular figures. -->
<script>
	import { onMount } from 'svelte';
	import { tweened } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	import CuayoGauge from './CuayoGauge.svelte';
	import CuayoIcon from './CuayoIcon.svelte';

	export let title = '';
	export let value = null;     // number
	export let decimals = 0;
	export let suffix = '';
	export let percent = false;  // value is 0..1, shown as %
	export let signed = false;
	export let caption = '';
	export let tone = 'default'; // default | warning | positive | negative
	export let gauge = null;     // 0..1 to draw a gauge
	export let gaugeTone = 'primary';
	export let threshold = null;
	export let dot = null;       // 'positive' | 'warning' | 'negative'
	export let big = false;
	export let icon = null;      // CuayoIcon name, shown left of the title

	const n = tweened(0, { duration: 900, easing: cubicOut });
	let mounted = false;
	let reduce = false;
	onMount(() => {
		reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
		mounted = true;
	});
	$: target = Number(value ?? 0) * (percent ? 100 : 1);
	$: if (mounted) n.set(target, { duration: reduce ? 0 : 700 });
	$: fmt = (x) => {
		const s = Math.abs(x).toLocaleString('en', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
		const sign = x < 0 ? '−' : signed && x > 0 ? '+' : '';
		return sign + s + (percent ? '%' : '') + suffix;
	};
</script>

<div class="cuayo-card cuayo-stat" class:big>
	<div class="top">
		{#if icon}<span class="ic"><CuayoIcon name={icon} size={22} /></span>{/if}
		<span class="title">{title}</span>
		{#if gauge != null}<CuayoGauge value={gauge} tone={gaugeTone} {threshold} />{/if}
		{#if dot}<span class="dot" style="background: var(--{dot})"></span>{/if}
	</div>
	<div class="value tone-{tone}">{value == null ? '–' : fmt(mounted ? $n : target)}</div>
	{#if caption}<div class="caption">{caption}</div>{/if}
	<slot />
</div>

<style>
	.cuayo-stat { display: flex; flex-direction: column; gap: 6px; min-height: 150px; padding: 18px; }
	.top { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
	.ic { color: var(--primary); display: flex; margin-top: 1px; }
	.title { flex: 1; font-size: 13.5px; font-weight: 500; color: var(--base-content); line-height: 1.35; }
	.value {
		margin-top: auto; font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 700;
		font-size: 30px; line-height: 1.1; color: var(--base-heading); font-variant-numeric: tabular-nums;
	}
	.big .value { font-size: 52px; }
	.tone-warning { color: var(--warning); }
	.tone-positive { color: var(--positive); }
	.tone-negative { color: var(--negative); }
	.caption { font-size: 13px; color: var(--base-content-muted); line-height: 1.4; }
	.dot { position: relative; width: 10px; height: 10px; border-radius: 9999px; margin-top: 4px; flex: none; }
	.dot::after { content: ''; position: absolute; inset: 0; border-radius: inherit; background: inherit; animation: cuayo-ping 2.2s cubic-bezier(0, 0, 0.2, 1) infinite; }
	@keyframes cuayo-ping { 0% { transform: scale(1); opacity: 0.6; } 80%, 100% { transform: scale(2.6); opacity: 0; } }
	@media (prefers-reduced-motion: reduce) { .dot::after { animation: none; display: none; } }
</style>
