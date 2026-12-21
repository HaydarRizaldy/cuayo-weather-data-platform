<!-- A number that counts up to its value (and re-counts when the value changes). -->
<script>
	import { onMount } from 'svelte';
	import { tweened } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';
	export let value = null;
	export let decimals = 0;
	export let suffix = '';
	const n = tweened(0, { easing: cubicOut });
	let mounted = false, reduce = false;
	onMount(() => { reduce = matchMedia('(prefers-reduced-motion: reduce)').matches; mounted = true; });
	$: if (mounted && value != null) n.set(Number(value), { duration: reduce ? 0 : 1000 });
	$: shown = value == null ? '–' : (mounted ? $n : Number(value)).toFixed(decimals) + suffix;
</script>

<span class="cuayo-count">{shown}</span>

<style>
	.cuayo-count { font-variant-numeric: tabular-nums; }
</style>
