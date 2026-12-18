<!-- Marks what a page shows (BMKG Terms of Use §9.4, data integrity): BMKG's original data
     as published, or CUAYO's own analysis derived from it. -->
<script>
	export let kind = 'original'; // 'original' | 'derived'
</script>

{#if kind === 'original'}
	<p class="cuayo-label mb-6 rounded-xl border border-blue-200 bg-blue-50 px-4 py-2.5 text-sm text-blue-900 dark:border-sky-800/60 dark:bg-sky-950/40 dark:text-sky-100">
		<strong>BMKG original data.</strong> Values are shown as BMKG published them — not rounded,
		corrected or filled in. Missing values stay missing. Times are converted from UTC for display
		only.
	</p>
{:else}
	<p class="cuayo-label mb-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-sm text-amber-900 dark:border-amber-700/50 dark:bg-amber-950/30 dark:text-amber-100">
		<strong>CUAYO analysis — derived from BMKG data.</strong> These figures are calculated by
		CUAYO (comparisons with Open-Meteo reanalysis, counts and rates). They are not BMKG
		figures and not an official BMKG product.
	</p>
{/if}
