<!-- Marks what a page shows (BMKG Terms of Use §9.4, data integrity): BMKG's original data
     as published, or CUAYO's own analysis derived from it. -->
<script>
	export let kind = 'original'; // 'original' | 'derived'
</script>

{#if kind === 'original'}
	<p class="mb-4 rounded border border-blue-200 bg-blue-50 px-3 py-2 text-sm text-blue-900">
		<strong>BMKG original data.</strong> Values are shown as BMKG published them — not rounded,
		corrected or filled in. Missing values stay missing. Times are converted from UTC for display
		only.
	</p>
{:else}
	<p class="mb-4 rounded border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900">
		<strong>CUAYO analysis — derived from BMKG data.</strong> These figures are calculated by
		CUAYO (comparisons with Open-Meteo reanalysis, counts and rates). They are not BMKG
		figures and not an official BMKG product.
	</p>
{/if}
