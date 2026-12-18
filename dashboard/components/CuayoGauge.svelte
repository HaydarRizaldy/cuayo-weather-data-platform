<!-- Semicircle gauge ("Highlights" cards). value 0..1; optional threshold tick.
     Sweeps in on load; no motion for prefers-reduced-motion. -->
<script>
	import { onMount } from 'svelte';
	export let value = 0;
	export let threshold = null;
	export let tone = 'primary'; // primary | warning | muted
	let mounted = false;
	onMount(() => requestAnimationFrame(() => (mounted = true)));
	$: shown = mounted ? Math.max(0, Math.min(1, value ?? 0)) : 0;
	const R = 26, C = Math.PI * R;
	$: color = tone === 'warning' ? 'var(--warning)' : tone === 'muted' ? 'var(--base-content-muted)' : 'var(--primary)';
	$: tick = threshold == null ? null : { a: Math.PI * (1 - threshold) };
</script>

<svg viewBox="0 0 64 36" width="64" height="36" aria-hidden="true" class="cuayo-gauge">
	<path d="M6 32 A26 26 0 0 1 58 32" fill="none" stroke="var(--base-300)" stroke-width="6" stroke-linecap="round" />
	<path d="M6 32 A26 26 0 0 1 58 32" fill="none" stroke={color} stroke-width="6" stroke-linecap="round"
		stroke-dasharray={C} stroke-dashoffset={C * (1 - shown)} class="arc" />
	{#if tick}
		<line x1={32 + 20 * Math.cos(tick.a)} y1={32 - 20 * Math.sin(tick.a)} x2={32 + 31 * Math.cos(tick.a)} y2={32 - 31 * Math.sin(tick.a)}
			stroke="var(--base-heading)" stroke-width="1.5" />
	{/if}
</svg>

<style>
	.arc { transition: stroke-dashoffset 900ms cubic-bezier(0.2, 0, 0, 1); }
	@media (prefers-reduced-motion: reduce) { .arc { transition: none; } }
</style>
