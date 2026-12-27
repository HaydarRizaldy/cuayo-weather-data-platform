<!-- CUAYO shell (PRD §12f): own sticky top bar instead of Evidence's header
     and sidebar; Plus Jakarta Sans headings, Inter text; 1200 px content column; light/dark
     theme from evidence.config.yaml. -->
<script>
	import '@evidence-dev/tailwind/fonts.css';
	import '../app.css';
	import { EvidenceDefaultLayout } from '@evidence-dev/core-components';
	import TopBar from '../components/TopBar.svelte';
	import { EARLY_SCRIPT } from '../components/i18n.js';
	import { page } from '$app/stores';
	import { onMount } from 'svelte';
	import { MOTION_SCRIPT, startMotion } from '../components/motion.js';
	export let data;
	import { ambient } from '../components/place-store.js';
	import { sky, forecast, skyFor, SKY_PROPERTIES } from '../components/sky.js';
	let now = Date.now();
	onMount(() => {
		startMotion();
		const timer = setInterval(() => (now = Date.now()), 5 * 60_000);
		return () => clearInterval(timer);
	});
	$: sky.set($ambient ? skyFor($forecast.filter((r) => r.city === $ambient), now) : null);
	$: if (typeof document !== 'undefined') {
		if ($sky) document.documentElement.dataset.sky = $sky.mood;
		else delete document.documentElement.dataset.sky;
	}
	// Inner pages (Evidence tables/charts) sit on one frosted panel; the Overview has its own cards
	$: home = ($page.url.pathname.replace(/\/+$/, '') || '/') === '/';
</script>

<svelte:head>
	{@html EARLY_SCRIPT}
	{@html SKY_PROPERTIES}
	{@html MOTION_SCRIPT}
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
	<div slot="content" class="cuayo-page" class:cuayo-panel={!home}><slot /></div>
</EvidenceDefaultLayout>

<style>
	/* Glassmorphism: translucent surfaces over soft colour glows (2026-12-21) */
	:global(html) {
		--glass: rgb(255 255 255 / 0.58);
		--glass-strong: rgb(255 255 255 / 0.86);
		--glass-bar: rgb(245 248 252 / 0.62);
		--glass-border: rgb(255 255 255 / 0.78);
		--glass-highlight: rgb(255 255 255 / 0.9);
		--glass-blur: blur(18px) saturate(150%);
		--glass-shadow: 0 1px 0 rgb(255 255 255 / 0.85) inset, 0 10px 30px -14px rgb(15 40 80 / 0.28), 0 0 0 1px rgb(15 40 80 / 0.05);
		--map-line: rgb(11 80 140 / 0.16);
		--glow-1: rgb(96 165 250 / 0.45);
		--glow-2: rgb(103 232 249 / 0.38);
		--glow-3: rgb(167 139 250 / 0.32);
		--glow-4: rgb(253 224 71 / 0.22);
		transition: background-color 220ms ease-out, color 220ms ease-out, --glow-1 1.6s ease, --glow-2 1.6s ease, --glow-3 1.6s ease, --glow-4 1.6s ease;
	}
	:global(html[data-theme='dark']) {
		--glass: rgb(20 32 54 / 0.5);
		--glass-strong: rgb(16 26 44 / 0.9);
		--glass-bar: rgb(8 20 37 / 0.55);
		--glass-border: rgb(255 255 255 / 0.1);
		--glass-highlight: rgb(255 255 255 / 0.06);
		--glass-shadow: 0 1px 0 rgb(255 255 255 / 0.07) inset, 0 14px 40px -18px rgb(0 0 0 / 0.7);
		--map-line: rgb(147 204 255 / 0.13);
		--glow-1: rgb(37 99 235 / 0.42);
		--glow-2: rgb(8 145 178 / 0.3);
		--glow-3: rgb(124 58 237 / 0.3);
		--glow-4: rgb(14 165 233 / 0.16);
	}
	/* Weather background: <html data-sky> is set from BMKG's forecast for the focused place (components/sky.js).
	   Light/dark stays the visitor's choice; only the four glows change. */
	:global(html[data-sky='clear']) { --glow-1: rgb(251 191 36 / 0.42); --glow-2: rgb(125 211 252 / 0.34); --glow-3: rgb(253 186 116 / 0.32); --glow-4: rgb(253 224 71 / 0.3); }
	:global(html[data-sky='partly']) { --glow-1: rgb(96 165 250 / 0.4); --glow-2: rgb(186 230 253 / 0.38); --glow-3: rgb(252 211 77 / 0.28); --glow-4: rgb(203 213 225 / 0.3); }
	:global(html[data-sky='cloud']) { --glow-1: rgb(148 163 184 / 0.42); --glow-2: rgb(186 200 216 / 0.38); --glow-3: rgb(165 180 252 / 0.22); --glow-4: rgb(203 213 225 / 0.32); }
	:global(html[data-sky='rain']) { --glow-1: rgb(71 105 160 / 0.4); --glow-2: rgb(100 140 180 / 0.34); --glow-3: rgb(129 140 248 / 0.24); --glow-4: rgb(148 163 184 / 0.3); }
	:global(html[data-sky='storm']) { --glow-1: rgb(51 65 110 / 0.42); --glow-2: rgb(71 85 140 / 0.34); --glow-3: rgb(109 40 217 / 0.26); --glow-4: rgb(100 116 139 / 0.32); }
	:global(html[data-sky='clear-night']) { --glow-1: rgb(99 102 241 / 0.34); --glow-2: rgb(56 189 248 / 0.22); --glow-3: rgb(129 140 248 / 0.3); --glow-4: rgb(30 58 138 / 0.18); }
	:global(html[data-sky='cloud-night']) { --glow-1: rgb(100 116 139 / 0.38); --glow-2: rgb(129 140 248 / 0.22); --glow-3: rgb(71 85 105 / 0.26); --glow-4: rgb(148 163 184 / 0.24); }
	:global(html[data-sky='rain-night']) { --glow-1: rgb(51 65 85 / 0.4); --glow-2: rgb(71 105 160 / 0.3); --glow-3: rgb(79 70 229 / 0.22); --glow-4: rgb(100 116 139 / 0.26); }
	:global(html[data-theme='dark'][data-sky='clear']) { --glow-1: rgb(217 119 6 / 0.3); --glow-2: rgb(14 165 233 / 0.26); --glow-3: rgb(234 88 12 / 0.22); --glow-4: rgb(250 204 21 / 0.14); }
	:global(html[data-theme='dark'][data-sky='partly']) { --glow-1: rgb(37 99 235 / 0.36); --glow-2: rgb(14 165 233 / 0.26); --glow-3: rgb(217 119 6 / 0.2); --glow-4: rgb(100 116 139 / 0.2); }
	:global(html[data-theme='dark'][data-sky='cloud']) { --glow-1: rgb(71 85 105 / 0.42); --glow-2: rgb(51 65 85 / 0.36); --glow-3: rgb(79 70 229 / 0.18); --glow-4: rgb(100 116 139 / 0.2); }
	:global(html[data-theme='dark'][data-sky='rain']) { --glow-1: rgb(30 64 175 / 0.36); --glow-2: rgb(14 116 144 / 0.28); --glow-3: rgb(67 56 202 / 0.22); --glow-4: rgb(71 85 105 / 0.24); }
	:global(html[data-theme='dark'][data-sky='storm']) { --glow-1: rgb(49 46 129 / 0.42); --glow-2: rgb(30 41 59 / 0.4); --glow-3: rgb(109 40 217 / 0.3); --glow-4: rgb(71 85 105 / 0.24); }
	:global(html[data-theme='dark'][data-sky='clear-night']) { --glow-1: rgb(30 58 138 / 0.42); --glow-2: rgb(67 56 202 / 0.26); --glow-3: rgb(76 29 149 / 0.26); --glow-4: rgb(14 165 233 / 0.1); }
	:global(html[data-theme='dark'][data-sky='cloud-night']) { --glow-1: rgb(51 65 85 / 0.4); --glow-2: rgb(30 41 59 / 0.36); --glow-3: rgb(55 48 163 / 0.2); --glow-4: rgb(71 85 105 / 0.16); }
	:global(html[data-theme='dark'][data-sky='rain-night']) { --glow-1: rgb(30 41 59 / 0.45); --glow-2: rgb(23 37 84 / 0.38); --glow-3: rgb(49 46 129 / 0.24); --glow-4: rgb(51 65 85 / 0.2); }
	/* Weather-map lines (decorative, scripts/make_contours.py) over the glows, tinted by the weather */
	:global(body::after) {
		content: ''; position: fixed; inset: 0; z-index: -1; pointer-events: none;
		background: linear-gradient(115deg, var(--glow-1), var(--map-line) 35%, var(--map-line) 65%, var(--glow-2));
		-webkit-mask: url('/map/page.svg') center / cover no-repeat; mask: url('/map/page.svg') center / cover no-repeat;
	}
	/* Glows on a fixed layer behind everything (works on iOS, where fixed backgrounds don't) */
	:global(body::before) {
		content: ''; position: fixed; inset: 0; z-index: -1; pointer-events: none; opacity: 0.55;
		background:
			radial-gradient(42vw 36vw at 6% 4%, var(--glow-1), transparent 70%),
			radial-gradient(38vw 32vw at 96% 14%, var(--glow-3), transparent 70%),
			radial-gradient(46vw 38vw at 78% 86%, var(--glow-2), transparent 70%),
			radial-gradient(32vw 26vw at 14% 96%, var(--glow-4), transparent 70%);
	}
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
	:global(#evidence-main-article :is(h1, h2, h3)) { text-wrap: balance; }
	:global(#evidence-main-article :is(p, li)) { text-wrap: pretty; }
	/* Prose stays at a readable measure; tables and charts keep the full panel width */
	:global(.cuayo-panel :is(p.markdown, ol.markdown, ul.markdown, .alert > div)) { max-width: 62ch; }
	/* Evidence's map legends and table search ship 10px text and a 4.3:1 placeholder */
	:global(#evidence-main-article .text-\[10px\]) { font-size: 11px; }
	:global(#evidence-main-article input::placeholder) { color: color-mix(in srgb, var(--base-content-muted) 75%, var(--base-content)); }
	:global(#evidence-main-article a) { color: var(--primary); }
	/* Evidence wraps each heading in an anchor link: keep headings in the heading colour */
	:global(#evidence-main-article :is(h1, h2, h3, h4) a) { color: inherit !important; text-decoration: none; }

	/* Cards: frosted glass, light edge, soft shadow, gentle hover lift */
	:global(.cuayo-card) {
		background: var(--glass);
		backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
		border: 1px solid var(--glass-border);
		box-shadow: var(--glass-shadow);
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
		font-size: 13px; padding: 4px 12px; border-radius: 9999px; border: 1px solid var(--glass-border);
		background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); color: var(--base-content-muted); font-variant-numeric: tabular-nums;
	}
	:global(.cuayo-chip.accent) { color: var(--primary); border-color: color-mix(in srgb, var(--primary) 40%, var(--base-300)); }
	:global(.cuayo-subtitle) { font-size: 17px; color: var(--base-content-muted); margin: -4px 0 12px; max-width: 760px; }
	:global(.cuayo-pill-warn) {
		font-size: 12px; font-weight: 600; padding: 2px 10px; border-radius: 9999px;
		color: color-mix(in srgb, var(--warning) 72%, var(--base-content)); background: color-mix(in srgb, var(--warning) 14%, transparent);
	}

	/* Evidence's own wrappers must stay transparent so the glows show through */
	:global(.antialiased), :global(#evidence-main-article), :global(main) { background: transparent !important; }
	:global(.cuayo-panel) {
		margin-top: 12px; padding: 8px 28px 28px; border-radius: 22px;
		background: var(--glass); border: 1px solid var(--glass-border); box-shadow: var(--glass-shadow);
		backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
	}
	@media (max-width: 640px) { :global(.cuayo-panel) { padding: 4px 14px 18px; border-radius: 16px; } }
	/* Data labels: tinted glass instead of solid fills */
	:global(.cuayo-label) { backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); }
	:global(.cuayo-label.bg-blue-50) { background: rgb(219 234 254 / 0.55) !important; }
	:global(.cuayo-label.bg-amber-50) { background: rgb(254 243 199 / 0.6) !important; }
	:global(html[data-theme='dark'] .cuayo-label.bg-blue-50) { background: rgb(12 74 110 / 0.3) !important; }
	:global(html[data-theme='dark'] .cuayo-label.bg-amber-50) { background: rgb(120 53 15 / 0.28) !important; }

	/* Earthquake tables become a compact list on phones; search and paging keep working */
	@media (max-width: 640px) {
		:global(.quake-cards thead) { display: none; }
		:global(.quake-cards tr:not(thead tr)) { display: grid; grid-template-columns: 44px 1fr; column-gap: 12px; padding: 10px 0; border-bottom: 1px solid color-mix(in srgb, var(--base-300) 55%, transparent); }
		:global(.cuayo-panel .quake-cards .table-container td) { grid-column: 2; padding: 1px 0 !important; border: 0; text-align: left !important; white-space: normal; color: var(--base-content-muted); }
		:global(.cuayo-panel .quake-cards .table-container td:nth-child(2)) { grid-column: 1; grid-row: 1 / span 6; font-size: 18px; font-weight: 700; color: var(--base-heading); }
		:global(.cuayo-panel .quake-cards.all td:nth-child(4)), :global(.cuayo-panel .quake-cards.live td:nth-child(3)) { order: -1; font-size: 14px; color: var(--base-heading) !important; }
		:global(.quake-cards.all td:nth-child(3)::before) { content: 'Depth (km): '; }
		:global(.quake-cards.all td:nth-child(5)::before) { content: 'Felt (MMI): '; }
		:global(.quake-cards.all td:nth-child(6)::before) { content: 'Potensi: '; }
		:global(.quake-cards.live td:nth-child(4)::before) { content: 'First seen after (min): '; }
		:global(html[lang='id'] .quake-cards.all td:nth-child(3)::before) { content: 'Kedalaman (km): '; }
		:global(html[lang='id'] .quake-cards.all td:nth-child(5)::before) { content: 'Dirasakan (MMI): '; }
		:global(html[lang='id'] .quake-cards.live td:nth-child(4)::before) { content: 'Pertama terlihat setelah (menit): '; }
		:global(.quake-cards.all td:nth-child(7)::before), :global(.quake-cards.live td:nth-child(5)::before) { content: 'Feeds: '; }
		:global(.quake-cards.all td:nth-child(8)::before) { content: 'Possible duplicate: '; }
		:global(html[lang='id'] .quake-cards.all td:nth-child(8)::before) { content: 'Kemungkinan duplikat: '; }
	}
	/* Chart tooltips: glass card (ECharts writes inline styles, hence !important) */
	:global(.cuayo-chart-tip) {
		background: var(--glass-strong) !important; color: var(--base-content) !important;
		border: 1px solid var(--glass-border) !important; border-radius: 10px !important; padding: 8px 11px !important;
		box-shadow: 0 10px 28px -14px rgb(15 40 80 / 0.45) !important;
		backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
		font: 12.5px/1.45 Inter, sans-serif !important; font-variant-numeric: tabular-nums;
	}
	:global(.cuayo-chart-tip:empty) { display: none !important; }
	/* Markdown tables (the glossary): left-aligned reading text, not centred cells */
	:global(.cuayo-panel table.markdown) { width: 100%; border-collapse: collapse; }
	:global(.cuayo-panel table.markdown :is(th, td)) { text-align: left !important; vertical-align: top; padding: 9px 16px 9px 0; border-bottom: 1px solid color-mix(in srgb, var(--base-300) 55%, transparent); }
	:global(.cuayo-panel table.markdown th) { font-size: 12px; font-weight: 600; color: var(--base-content-muted); border-bottom-color: var(--base-300); }
	:global(.cuayo-panel table.markdown td:first-child) { white-space: nowrap; color: var(--base-heading); }
	/* Tables: quiet header, tabular figures, row lines and a hover tint so long rows stay trackable */
	:global(.cuayo-panel .table-container table) { font-variant-numeric: tabular-nums; border-collapse: separate; border-spacing: 0; }
	:global(.cuayo-panel .table-container th) {
		font-size: 12px; font-weight: 600; color: var(--base-content-muted); letter-spacing: 0.01em;
		padding-top: 6px; padding-bottom: 8px; border-bottom: 1px solid var(--base-300) !important;
	}
	:global(.cuayo-panel .table-container td) { padding-top: 7px !important; padding-bottom: 7px !important; border-bottom: 1px solid color-mix(in srgb, var(--base-300) 55%, transparent); }
	:global(.cuayo-panel .table-container tr:last-child td) { border-bottom: 0; }
	:global(.cuayo-panel .table-container tr) { transition: background-color 120ms ease-out; }
	:global(.cuayo-panel .table-container tr:not(thead tr):hover) { background: color-mix(in srgb, var(--primary) 7%, transparent); }
	@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
		:global(html) { --glass: rgb(255 255 255 / 0.92); }
		:global(html[data-theme='dark']) { --glass: rgb(17 28 45 / 0.95); }
	}

	/* ID / EN switch: prose is rendered in both languages, CSS shows one (i18n.js) */
	:global(html[lang='id'] .lang-en), :global(html:not([lang='id']) .lang-id) { display: none !important; }

	:global(#evidence-main-article h1.cuayo-page-title) { margin: 8px 0 18px; }

	/* Overview */
	:global(.cuayo-grid.four) { grid-template-columns: repeat(4, minmax(0, 1fr)); }
	@media (max-width: 1000px) { :global(.cuayo-grid.four) { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
	@media (max-width: 560px) { :global(.cuayo-grid.four) { grid-template-columns: 1fr; } }
	:global(.cuayo-mt) { margin-top: 28px; }
	:global(.cuayo-row) { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
	:global(.cuayo-card-title) { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 700; font-size: 17px; color: var(--base-heading); }
	:global(.cuayo-muted) { color: var(--base-content-muted); font-weight: 400; font-size: 14px; }
	:global(.cuayo-foot) { margin: 14px 0 0; font-size: 13px; color: var(--base-content-muted); }
	:global(.cuayo-section) { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; margin: 34px 0 14px; }
	:global(#evidence-main-article .cuayo-section h2) { margin: 0; }
	:global(.cuayo-section a) { font-size: 14px; font-weight: 600; text-decoration: none; display: inline-flex; align-items: center; gap: 4px; }
	:global(.cuayo-temp) { position: relative; overflow: hidden; padding-bottom: 54px; }
	:global(.cuayo-temp-main) { display: flex; gap: 18px; align-items: flex-start; margin-top: 16px; position: relative; z-index: 1; }
	:global(.cuayo-thermo) {
		display: grid; place-items: center; flex: none; width: 54px; height: 54px; border-radius: 9999px; margin-top: 8px;
		color: var(--primary); background: color-mix(in srgb, var(--primary) 16%, var(--base-200));
	}
	:global(.cuayo-bignum) {
		font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 800; font-size: 56px; line-height: 1.05;
		color: var(--base-heading); font-variant-numeric: tabular-nums; letter-spacing: -0.02em;
	}
	:global(.cuayo-temp-text) { margin-top: 8px; font-size: 15px; color: var(--base-content); line-height: 1.5; }
	:global(.cuayo-wave) { position: absolute; left: 0; right: 0; bottom: 0; width: 100%; height: 56px; }
	:global(.cuayo-wave path) { fill: color-mix(in srgb, var(--primary) 12%, transparent); }
	:global(.cuayo-wave path.line) { fill: none; stroke: var(--primary); stroke-width: 2; opacity: 0.8; vector-effect: non-scaling-stroke; }
	:global(.cuayo-lead) { display: grid; grid-template-columns: minmax(0, 1fr) 170px; gap: 22px; }
	:global(.cuayo-lead:hover), :global(.cuayo-temp:hover) { transform: none; }
	:global(.cuayo-lead-side) { border-left: 1px solid var(--base-300); padding-left: 20px; display: flex; flex-direction: column; justify-content: center; gap: 2px; }
	:global(.cuayo-midnum) { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 700; font-size: 28px; color: var(--base-heading); font-variant-numeric: tabular-nums; }
	@media (max-width: 640px) {
		:global(.cuayo-lead) { grid-template-columns: 1fr; }
		:global(.cuayo-lead-side) { border-left: 0; border-top: 1px solid var(--base-300); padding: 12px 0 0; }
		:global(.cuayo-bignum) { font-size: 44px; }
	}
	:global(.cuayo-note) { display: flex; gap: 14px; align-items: flex-start; color: var(--primary); }
	:global(.cuayo-note > div) { display: flex; flex-direction: column; gap: 4px; flex: 1; }
	:global(.cuayo-note b) { color: var(--base-heading); font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-size: 15px; }
	:global(.cuayo-note span) { color: var(--base-content-muted); font-size: 13.5px; line-height: 1.5; }
	:global(.cuayo-note em) { align-self: flex-end; color: var(--primary); margin-top: auto; }
	:global(a.cuayo-note-link) { text-decoration: none !important; }

	/* ---- Motion (components/motion.js) ---- */
	/* Scroll reveal: hidden until in view; rises in, staggered (--rd). The failsafe shows
	   everything after 3 s if the app never starts (no .cuayo-motion-live). */
	:global(html.cuayo-motion :is(.cuayo-card, .cuayo-reveal, .cuayo-section, .cuayo-attr, .cuayo-panel h2, .cuayo-panel h3, .cuayo-panel .scrollbox):not(.in)) {
		opacity: 0; transform: translateY(16px);
	}
	:global(html.cuayo-motion:not(.cuayo-motion-live) :is(.cuayo-card, .cuayo-reveal, .cuayo-section, .cuayo-attr, .cuayo-panel h2, .cuayo-panel h3, .cuayo-panel .scrollbox):not(.in)) {
		animation: cuayo-unhide 1ms linear 3s forwards;
	}
	:global(html.cuayo-motion .in) { animation: cuayo-rise 620ms cubic-bezier(0.2, 0, 0, 1) backwards; animation-delay: var(--rd, 0ms); }
	@keyframes -global-cuayo-rise { from { opacity: 0; transform: translateY(16px) scale(0.985); } to { opacity: 1; transform: none; } }
	@keyframes -global-cuayo-unhide { to { opacity: 1; transform: none; } }

	/* Page fade-in: Evidence mounts a new content container on every navigation */
	:global(html.cuayo-motion .cuayo-page) { animation: cuayo-page 420ms cubic-bezier(0.2, 0, 0, 1); }
	@keyframes -global-cuayo-page { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

	/* Edge fades on scrollable areas: only the side with more content fades */
	:global(.cuayo-fade-edges) {
		--fade-size: 36px;
		-webkit-mask-image: linear-gradient(to right, transparent 0, #000 calc(var(--fade-a, 0) * var(--fade-size)), #000 calc(100% - var(--fade-b, 0) * var(--fade-size)), transparent 100%);
		mask-image: linear-gradient(to right, transparent 0, #000 calc(var(--fade-a, 0) * var(--fade-size)), #000 calc(100% - var(--fade-b, 0) * var(--fade-size)), transparent 100%);
	}
	:global(.cuayo-fade-edges.y) {
		--fade-size: 28px;
		-webkit-mask-image: linear-gradient(to bottom, transparent 0, #000 calc(var(--fade-a, 0) * var(--fade-size)), #000 calc(100% - var(--fade-b, 0) * var(--fade-size)), transparent 100%);
		mask-image: linear-gradient(to bottom, transparent 0, #000 calc(var(--fade-a, 0) * var(--fade-size)), #000 calc(100% - var(--fade-b, 0) * var(--fade-size)), transparent 100%);
	}

	/* Pointer sheen across glass cards */
	:global(.cuayo-card) { position: relative; }
	:global(.cuayo-card::after) {
		content: ''; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; opacity: 0;
		background: radial-gradient(240px circle at var(--mx, 50%) var(--my, 0%), rgb(255 255 255 / 0.14), transparent 60%);
		transition: opacity 260ms ease-out;
	}
	:global(html:not([data-theme='dark']) .cuayo-card::after) { background: radial-gradient(240px circle at var(--mx, 50%) var(--my, 0%), rgb(255 255 255 / 0.55), transparent 60%); }
	:global(.cuayo-card:hover::after) { opacity: 1; }

	/* Background glows drift slowly */
	:global(body::before) { animation: cuayo-drift 38s ease-in-out infinite alternate; will-change: transform; }
	@keyframes -global-cuayo-drift {
		0% { transform: translate3d(0, 0, 0) scale(1); }
		50% { transform: translate3d(2.5vw, -2vh, 0) scale(1.06); }
		100% { transform: translate3d(-2vw, 2.5vh, 0) scale(1.03); }
	}

	@media (prefers-reduced-motion: reduce) {
		:global(html), :global(.cuayo-card) { transition: none; }
		:global(.cuayo-card:hover) { transform: none; }
		:global(body::before), :global(.cuayo-page) { animation: none; }
		:global(.cuayo-card::after) { display: none; }
	}
</style>
