<!-- Overview hero: eyebrow, title, intro, two actions, drawn cloud artwork and the
     latest-earthquake card. The cloud is inline SVG (no photo), so it themes with the page. -->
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
	<svg class="cloud" viewBox="0 0 640 360" aria-hidden="true" preserveAspectRatio="xMidYMid slice">
		<defs>
			<radialGradient id="cuayo-glow" cx="50%" cy="50%" r="50%">
				<stop offset="0%" stop-color="var(--hero-glow)" stop-opacity="0.55" />
				<stop offset="100%" stop-color="var(--hero-glow)" stop-opacity="0" />
			</radialGradient>
			<linearGradient id="cuayo-cloud" x1="0" y1="0" x2="0" y2="1">
				<stop offset="0%" stop-color="var(--hero-cloud-top)" />
				<stop offset="100%" stop-color="var(--hero-cloud-bottom)" />
			</linearGradient>
			<filter id="cuayo-soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="7" /></filter>
			<filter id="cuayo-softer" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="18" /></filter>
		</defs>
		<ellipse cx="330" cy="170" rx="300" ry="170" fill="url(#cuayo-glow)" />
		<g filter="url(#cuayo-softer)" opacity="0.55" fill="url(#cuayo-cloud)">
			<ellipse cx="200" cy="230" rx="150" ry="50" /><ellipse cx="470" cy="225" rx="140" ry="48" />
		</g>
		<g filter="url(#cuayo-soft)" fill="url(#cuayo-cloud)" class="drift">
			<circle cx="250" cy="190" r="62" /><circle cx="320" cy="150" r="84" /><circle cx="405" cy="170" r="70" />
			<circle cx="460" cy="205" r="48" /><circle cx="190" cy="215" r="44" />
			<rect x="170" y="200" width="320" height="58" rx="29" />
		</g>
		<g filter="url(#cuayo-soft)" opacity="0.7" fill="var(--hero-cloud-top)" class="drift slow">
			<circle cx="300" cy="128" r="40" /><circle cx="355" cy="118" r="34" />
		</g>
	</svg>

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
		--hero-glow: #3b82f6;
		--hero-cloud-top: #ffffff;
		--hero-cloud-bottom: #cfdcec;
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
		--hero-glow: #60a5fa;
		--hero-cloud-top: #c7d7ee;
		--hero-cloud-bottom: #34486a;
		background:
			radial-gradient(90% 120% at 70% 0%, rgb(59 130 246 / 0.22), transparent 60%),
			var(--glass);
	}
	/* overflow: visible, or the svg frame crops the art in a hard line on tall cards (.hero still clips it) */
	.cloud { position: absolute; z-index: -1; right: 6%; top: -6%; width: 62%; height: 115%; opacity: 0.95; overflow: visible; }
	:global(html[data-theme='dark']) .cloud { opacity: 0.8; }
	.drift { animation: drift 18s ease-in-out infinite alternate; }
	.drift.slow { animation-duration: 26s; }
	@keyframes drift { from { transform: translateX(-10px); } to { transform: translateX(12px); } }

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

	/* The text reaches the cloud from here down, so dim it in both themes */
	@media (max-width: 1080px) { .cloud, :global(html[data-theme='dark']) .cloud { opacity: 0.4; } }
	@media (max-width: 820px) {
		.hero { grid-template-columns: 1fr; padding: 22px 18px; }
		.cloud, :global(html[data-theme='dark']) .cloud { width: 420px; height: 236px; right: -120px; top: -40px; }
	}
	@media (prefers-reduced-motion: reduce) {
		.drift { animation: none; }
		.btn, .quake { transition: none; }
	}
</style>
