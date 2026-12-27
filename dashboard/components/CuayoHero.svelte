<!-- Overview hero: eyebrow, title, intro, two actions, a decorative weather map
     and the latest-earthquake card. The map takes the page's weather colours (sky.js); its shapes are
     made up (scripts/make_contours.py), not BMKG data. -->
<script>
	import CuayoIcon from './CuayoIcon.svelte';
	import En from './En.svelte';
	import Id from './Id.svelte';
	import { lang, tr } from './i18n.js';
	export let quake = null; // { magnitude, region, time_wib, depth_km, events }
	const MON = { en: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], id: ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'] };
	$: when = (t = '') => {
		const m = t.match(/^(\d{4})-(\d{2})-(\d{2}) (\d{2}:\d{2}) (\w+)$/);
		if (!m) return t;
		const mon = MON[$lang][+m[2] - 1];
		return `${+m[3]} ${mon} ${m[1]} · ${m[4]} ${m[5]}`;
	};
</script>

<section class="hero cuayo-reveal">
	<div class="map" aria-hidden="true"></div>

	<div class="copy">
		<div class="eyebrow"><CuayoIcon name="check" size={15} /> <En inline>BMKG forecast check</En><Id inline>Cek akurasi forecast BMKG</Id></div>
		<h1 class="title"><En inline>How accurate are BMKG’s forecasts, really?</En><Id inline>Seberapa akurat forecast BMKG?</Id></h1>
		<p class="intro"><En inline>Every hour, CUAYO saves BMKG’s public forecasts for 20 places (12 in Jabodetabek and 8 big cities), then checks them against what the weather actually did.</En><Id inline>Setiap jam, CUAYO menyimpan forecast publik BMKG untuk 20 tempat (12 di Jabodetabek dan 8 kota besar), lalu membandingkannya dengan cuaca yang benar-benar terjadi.</Id></p>
		<div class="actions">
			<a class="btn primary" href="/accuracy"><En inline>See the accuracy</En><Id inline>Lihat akurasi</Id> <CuayoIcon name="arrow" size={16} /></a>
			<a class="btn" href="/forecast"><En inline>Latest forecast</En><Id inline>Forecast terbaru</Id></a>
		</div>
	</div>

	{#if quake}
		<a class="quake" href="/earthquakes">
			<div class="qhead"><CuayoIcon name="pulse" size={18} /> <span><En inline>Latest earthquake</En><Id inline>Gempa terbaru</Id></span></div>
			<div class="qrow">
				<div class="mag">M{Number(quake.magnitude).toFixed(1)}</div>
				<span class="go"><CuayoIcon name="chevron" size={16} /></span>
			</div>
			<div class="region">{quake.region}</div>
			<div class="meta">{when(quake.time_wib)} · {$tr(`${quake.depth_km} km deep`, `kedalaman ${quake.depth_km} km`)}</div>
		</a>
	{/if}
</section>

<style>
	.hero {
		--hero-line: rgb(255 255 255 / 0.95);
		position: relative; overflow: hidden; isolation: isolate;
		display: grid; grid-template-columns: minmax(0, 1fr) 260px; gap: 24px; align-items: end;
		min-height: 300px; margin: 8px 0 18px; padding: 28px 28px 28px 26px; border-radius: 22px;
		background:
			radial-gradient(90% 120% at 80% 10%, color-mix(in srgb, var(--primary) 16%, transparent), transparent 60%),
			var(--glass);
		backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
		border: 1px solid var(--glass-border);
		box-shadow: var(--glass-shadow);
	}
	:global(html[data-theme='dark']) .hero {
		--hero-line: rgb(200 228 255 / 0.42);
		background:
			radial-gradient(90% 120% at 70% 0%, rgb(59 130 246 / 0.22), transparent 60%),
			var(--glass);
	}
	/* Same 1000 x 420 frame for colour and lines, so each colour spot sits on a high of the map */
	.map {
		position: absolute; z-index: -1; right: 0; top: 0; width: 1000px; height: 420px; pointer-events: none;
		background:
			radial-gradient(250px 210px at 640px 60px, var(--glow-3), transparent), radial-gradient(360px 300px at 640px 60px, var(--glow-1), transparent),
			radial-gradient(320px 260px at 900px 350px, var(--glow-2), transparent), radial-gradient(200px 170px at 900px 350px, var(--glow-1), transparent),
			radial-gradient(280px 230px at 440px 330px, var(--glow-1), transparent);
		-webkit-mask: linear-gradient(90deg, transparent 18%, #000 55%); mask: linear-gradient(90deg, transparent 18%, #000 55%);
	}
	.map::after {
		content: ''; position: absolute; inset: 0; background: var(--hero-line);
		-webkit-mask: url('/map/hero.svg') 0 0 / 100% 100%; mask: url('/map/hero.svg') 0 0 / 100% 100%;
	}

	.copy { max-width: 560px; align-self: center; }
	.eyebrow { display: flex; align-items: center; gap: 6px; font-size: 13.5px; font-weight: 500; color: var(--primary); }
	.title {
		margin: 8px 0 12px; font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 800;
		font-size: clamp(32px, 4.4vw, 46px); line-height: 1.08; letter-spacing: -0.02em; color: var(--base-heading);
	}
	.intro { margin: 0; font-size: 16.5px; line-height: 1.55; color: var(--base-content); max-width: 470px; }
	.actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 22px; }
	.btn {
		display: inline-flex; align-items: center; gap: 8px; height: 42px; padding: 0 18px; border-radius: 10px;
		font-size: 14.5px; font-weight: 600; text-decoration: none !important; color: var(--base-heading) !important;
		border: 1px solid color-mix(in srgb, var(--primary) 45%, var(--base-300));
		background: color-mix(in srgb, var(--card) 70%, transparent);
		transition: transform 140ms ease-out, background 140ms ease-out;
	}
	.btn:hover { transform: translateY(-1px); background: color-mix(in srgb, var(--primary) 10%, var(--card)); }
	.btn.primary { background: var(--primary); color: var(--primary-content) !important; border-color: var(--primary); }
	.btn.primary:hover { background: color-mix(in srgb, var(--primary) 88%, white); }

	.quake {
		display: block; padding: 18px 20px; border-radius: 16px; text-decoration: none !important;
		background: var(--glass); border: 1px solid var(--glass-border); box-shadow: var(--glass-shadow);
		backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
		transition: transform 160ms ease-out, border-color 160ms ease-out;
	}
	.quake:hover { transform: translateY(-2px); border-color: color-mix(in srgb, var(--primary) 45%, var(--base-300)); }
	.qhead { display: flex; align-items: center; gap: 8px; color: var(--primary); font-weight: 600; font-size: 15px; }
	.qhead span { color: var(--base-heading); font-family: 'Plus Jakarta Sans', Inter, sans-serif; }
	.qrow { display: flex; justify-content: space-between; align-items: center; margin-top: 6px; }
	.mag { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 800; font-size: 38px; color: var(--base-heading); }
	.go { display: grid; place-items: center; width: 30px; height: 30px; border-radius: 9999px; color: var(--base-content); background: var(--base-200); }
	.region { color: var(--base-content); font-size: 14.5px; }
	.meta { color: var(--base-content-muted); font-size: 13px; margin-top: 4px; font-variant-numeric: tabular-nums; }

	@media (max-width: 1080px) { .map { -webkit-mask: linear-gradient(90deg, transparent 35%, #000 80%); mask: linear-gradient(90deg, transparent 35%, #000 80%); } }
	@media (max-width: 820px) {
		.hero { grid-template-columns: 1fr; padding: 22px 18px; }
		.map { right: -60px; opacity: 0.6; -webkit-mask: linear-gradient(#000, transparent 96%); mask: linear-gradient(#000, transparent 96%); }
	}
	@media (prefers-reduced-motion: reduce) {
		.btn, .quake { transition: none; }
	}
</style>
