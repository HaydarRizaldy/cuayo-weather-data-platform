<!-- Info strip under the hero: data period, last update, sources, collection. -->
<script>
	import CuayoIcon from './CuayoIcon.svelte';
	export let items = []; // [{ icon, label, value }]
</script>

<div class="strip cuayo-reveal">
	{#each items as it}
		<div class="item">
			<span class="ic"><CuayoIcon name={it.icon} size={19} /></span>
			<div><div class="lbl">{it.label}</div><div class="val">{it.value}</div></div>
		</div>
	{/each}
</div>

<style>
	.strip {
		display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin-bottom: 20px;
		border: 1px solid var(--glass-border); border-radius: 14px; background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
	}
	.item { display: flex; align-items: center; gap: 12px; padding: 12px 18px; min-width: 0; }
	.item + .item { border-left: 1px solid var(--glass-border); }
	.ic { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 10px; flex: none; color: var(--base-content); background: var(--base-200); }
	.lbl { font-size: 12.5px; color: var(--base-content-muted); }
	.val { font-size: 14px; color: var(--base-heading); font-weight: 500; font-variant-numeric: tabular-nums; }
	@media (max-width: 960px) {
		.strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
		.item:nth-child(3) { border-left: 0; }
		.item:nth-child(n + 3) { border-top: 1px solid var(--glass-border); }
	}
	@media (max-width: 520px) {
		.strip { grid-template-columns: 1fr; }
		.item + .item { border-left: 0; border-top: 1px solid var(--glass-border); }
	}
</style>
