<!-- Marks what a page shows (BMKG Terms of Use §9.4, data integrity): BMKG's original data
     as published, or CUAYO's own analysis derived from it. Both languages (i18n.js). -->
<script>
	import En from './En.svelte';
	import Id from './Id.svelte';
	export let kind = 'original'; // 'original' | 'derived'
</script>

{#if kind === 'original'}
	<p class="cuayo-label mb-6 rounded-xl border border-blue-200 bg-blue-50 px-4 py-2.5 text-sm text-blue-900 dark:border-sky-800/60 dark:bg-sky-950/40 dark:text-sky-100">
		<En inline><strong>BMKG original data.</strong> Values are shown as BMKG published them — not rounded,
		corrected or filled in. Missing values stay missing. Times are converted from UTC for display
		only.</En><Id inline><strong>Data asli BMKG.</strong> Nilai ditampilkan seperti yang dipublikasikan BMKG —
		tidak dibulatkan, dikoreksi, atau diisi. Nilai yang kosong tetap kosong. Waktu hanya dikonversi
		dari UTC untuk tampilan. Label kolom dan keterangan diterjemahkan oleh CUAYO.</Id>
	</p>
{:else}
	<p class="cuayo-label mb-6 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-sm text-amber-900 dark:border-amber-700/50 dark:bg-amber-950/30 dark:text-amber-100">
		<En inline><strong>CUAYO analysis — derived from BMKG data.</strong> These figures are calculated by
		CUAYO (comparisons with Open-Meteo reanalysis, counts and rates). They are not BMKG
		figures and not an official BMKG product.</En><Id inline><strong>Analisis CUAYO — diturunkan dari data BMKG.</strong>
		Angka-angka ini dihitung oleh CUAYO (perbandingan dengan reanalisis Open-Meteo, jumlah, dan
		rasio). Ini bukan angka BMKG dan bukan produk resmi BMKG.</Id>
	</p>
{/if}
