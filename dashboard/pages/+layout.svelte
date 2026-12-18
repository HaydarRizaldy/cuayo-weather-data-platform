<!-- CUAYO shell (PRD §12f): own sticky top bar instead of Evidence's header
     and sidebar; Plus Jakarta Sans headings, Inter text; 1200 px content column; light/dark
     theme from evidence.config.yaml. -->
<script>
	import '@evidence-dev/tailwind/fonts.css';
	import '../app.css';
	import { EvidenceDefaultLayout } from '@evidence-dev/core-components';
	import TopBar from '../components/TopBar.svelte';
	export let data;
</script>

<svelte:head>
	<link rel="preconnect" href="https://fonts.googleapis.com" />
	<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="anonymous" />
	<link
		href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap"
		rel="stylesheet"
	/>
	<meta name="description" content="How accurate are BMKG's weather forecasts? CUAYO scores every forecast for 20 Indonesian places against what happened." />
</svelte:head>

<EvidenceDefaultLayout
	{data}
	homePageName="Overview"
	builtWithEvidence={false}
	neverShowQueries={true}
	hideHeader={true}
	hideSidebar={true}
	hideTOC={true}
	hideBreadcrumbs={true}
	maxWidth={1200}
>
	<TopBar />
	<slot slot="content" />
</EvidenceDefaultLayout>

<style>
	:global(html) { transition: background-color 220ms ease-out, color 220ms ease-out; }
	:global(body) {
		background: var(--base-100);
		color: var(--base-content);
		font-family: Inter, ui-sans-serif, system-ui, sans-serif;
		font-feature-settings: 'tnum' 1, 'cv11' 1;
	}
	:global(#evidence-main-article) { font-size: 15.5px; line-height: 1.6; }
	:global(#evidence-main-article.markdown h1),
	:global(#evidence-main-article.markdown h2),
	:global(#evidence-main-article.markdown h3) {
		font-family: 'Plus Jakarta Sans', Inter, sans-serif;
		color: var(--base-heading) !important;
		letter-spacing: -0.01em;
	}
	:global(#evidence-main-article h1) { font-size: 32px; font-weight: 800; line-height: 1.2; margin-top: 8px; }
	:global(#evidence-main-article h2) { font-size: 22px; font-weight: 700; margin-top: 44px; }
	:global(#evidence-main-article h3) { font-size: 17px; font-weight: 700; margin-top: 28px; }
	:global(#evidence-main-article a) { color: var(--primary); }
	/* Evidence wraps each heading in an anchor link: keep headings in the heading colour */
	:global(#evidence-main-article :is(h1, h2, h3, h4) a) { color: inherit !important; text-decoration: none; }

	/* Cards: tonal surface, 1px outline, 16px corners, gentle hover lift */
	:global(.cuayo-card) {
		background: var(--card);
		border: 1px solid var(--base-300);
		border-radius: 16px;
		padding: 20px;
		transition: transform 160ms ease-out, box-shadow 160ms ease-out, border-color 160ms ease-out;
	}
	:global(.cuayo-card:hover) {
		transform: translateY(-2px);
		border-color: color-mix(in srgb, var(--primary) 40%, var(--base-300));
		box-shadow: 0 6px 18px -10px color-mix(in srgb, var(--primary) 45%, transparent);
	}
	:global(.cuayo-hero) {
		background:
			radial-gradient(120% 140% at 0% 0%, color-mix(in srgb, var(--primary) 16%, transparent), transparent 60%),
			var(--card);
		border-color: color-mix(in srgb, var(--primary) 30%, var(--base-300));
	}
	:global(.cuayo-grid) { display: grid; gap: 16px; }
	:global(.cuayo-grid.two) { grid-template-columns: 5fr 7fr; }
	:global(.cuayo-grid.six) { grid-template-columns: repeat(6, minmax(0, 1fr)); }
	:global(.cuayo-grid.three) { grid-template-columns: repeat(3, minmax(0, 1fr)); }
	:global(.cuayo-grid.split) { grid-template-columns: 7fr 5fr; }
	@media (max-width: 1100px) { :global(.cuayo-grid.six) { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
	@media (max-width: 820px) {
		:global(.cuayo-grid.two), :global(.cuayo-grid.split), :global(.cuayo-grid.three) { grid-template-columns: 1fr; }
		:global(.cuayo-grid.six) { grid-template-columns: repeat(2, minmax(0, 1fr)); }
	}
	:global(.cuayo-chips) { display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 24px; }
	:global(.cuayo-chip) {
		font-size: 13px; padding: 4px 12px; border-radius: 9999px; border: 1px solid var(--base-300);
		background: var(--card); color: var(--base-content-muted); font-variant-numeric: tabular-nums;
	}
	:global(.cuayo-chip.accent) { color: var(--primary); border-color: color-mix(in srgb, var(--primary) 40%, var(--base-300)); }
	:global(.cuayo-subtitle) { font-size: 17px; color: var(--base-content-muted); margin: -4px 0 12px; max-width: 760px; }
	:global(.cuayo-pill-warn) {
		font-size: 12px; font-weight: 600; padding: 2px 10px; border-radius: 9999px;
		color: var(--warning); background: color-mix(in srgb, var(--warning) 14%, transparent);
	}

	@media (prefers-reduced-motion: reduce) {
		:global(html), :global(.cuayo-card) { transition: none; }
		:global(.cuayo-card:hover) { transform: none; }
	}
</style>
