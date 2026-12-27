<!-- Sticky top bar: CUAYO logo, pill section menu, place search
     (⌘K / Ctrl+K) and the light/dark toggle. The toggle sets <html data-theme>; Evidence
     watches that attribute, switches its own theme (charts, tables) and remembers it.
     Picking a place stores it (place-store.js) and opens the Overview's Next hours. -->
<script>
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { onMount, tick } from 'svelte';
	import CuayoIcon from './CuayoIcon.svelte';
	import { PLACES, shortCity } from './places.js';
	import { startPlace, setScope, syncScopeFromUrl, ambient } from './place-store.js';
	import { lang, tr, setLang } from './i18n.js';
	import { afterNavigate } from '$app/navigation';

	const LINKS = [
		{ href: '/', en: 'Overview', id: 'Ringkasan', icon: 'grid', title: ["How accurate are BMKG's forecasts?", 'Seberapa akurat prakiraan BMKG?'] },
		{ href: '/accuracy', en: 'Accuracy', id: 'Akurasi', icon: 'target', title: ['Forecast accuracy', 'Akurasi prakiraan'] },
		{ href: '/forecast', en: 'Latest forecast', id: 'Forecast terbaru', icon: 'rain', title: ['Latest forecast', 'Prakiraan terbaru'] },
		{ href: '/earthquakes', en: 'Earthquakes', id: 'Gempa', icon: 'pulse', title: ['Earthquakes', 'Gempa bumi'] },
		{ href: '/data-quality', en: 'About the data', id: 'Tentang data', icon: 'database', title: ['About the data', 'Tentang data'] }
	];
	$: links = LINKS.map((l) => ({ ...l, label: $lang === 'id' ? l.id : l.en }));

	// Browser tab title follows the language (Evidence sets it from the English frontmatter)
	let navTick = 0;
	afterNavigate(() => { navTick += 1; syncScopeFromUrl(); });
	$: if (typeof document !== 'undefined') {
		navTick;
		const cur = LINKS.find((l) => isActive(l.href, path));
		if (cur) {
			const t = cur.title[$lang === 'id' ? 1 : 0];
			setTimeout(() => (document.title = t), 0);
		}
	}

	let theme = 'light';
	let mac = true;
	onMount(() => {
		startPlace();
		mac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
		const html = document.documentElement;
		const read = () => (theme = html.getAttribute('data-theme') === 'dark' ? 'dark' : 'light');
		read();
		const obs = new MutationObserver(read);
		obs.observe(html, { attributeFilter: ['data-theme'] });
		const onKey = (e) => {
			if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openSearch(); }
		};
		window.addEventListener('keydown', onKey);
		return () => { obs.disconnect(); window.removeEventListener('keydown', onKey); };
	});
	const setTheme = (t) => document.documentElement.setAttribute('data-theme', t);

	$: path = ($page.url.pathname.replace(/\/+$/, '') || '/');

	// Sliding pill behind the active section link
	let navEl;
	let linkEls = [];
	let ind = { x: 0, y: 0, w: 0, h: 0 };
	let indReady = false;
	async function placeIndicator() {
		await tick();
		const i = links.findIndex((l) => isActive(l.href, path));
		const el = linkEls[i];
		ind = el ? { x: el.offsetLeft, y: el.offsetTop, w: el.offsetWidth, h: el.offsetHeight } : { ...ind, w: 0 };
		if (el && !indReady) requestAnimationFrame(() => (indReady = true));
	}
	$: if (typeof window !== 'undefined') { path; $lang; placeIndicator(); }
	onMount(() => {
		const ro = new ResizeObserver(() => placeIndicator());
		if (navEl) ro.observe(navEl);
		document.fonts?.ready?.then(placeIndicator);
		return () => ro.disconnect();
	});
	const isActive = (href, p) => (href === '/' ? p === '/' : p === href || p.startsWith(href + '/'));

	// Search: places first, then pages
	let q = '';
	let open = false;
	let active = 0;
	let input;
	const norm = (s) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
	$: results = (() => {
		const t = norm(q.trim());
		const places = PLACES.filter((p) => !t || norm(p.location + ' ' + p.city).includes(t))
			.map((p) => ({ kind: 'place', key: p.city, title: p.location, sub: p.city, p }));
		const pages = links.filter((l) => t && (norm(l.en).includes(t) || norm(l.id).includes(t)))
			.map((l) => ({ kind: 'page', key: l.href, title: l.label, sub: $tr('Page', 'Halaman'), href: l.href }));
		return [...places, ...pages].slice(0, 9);
	})();
	$: if (active >= results.length) active = 0;

	async function openSearch() {
		open = true;
		await tick();
		input?.focus();
		input?.select();
	}
	function choose(r) {
		if (!r) return;
		open = false;
		q = '';
		input?.blur();
		if (r.kind === 'place') {
			// Focus the whole Overview on this place, then glide to the "Showing one place" bar
			setScope(r.p.city).then(scrollToFocus);
		} else goto(r.href);
	}
	// Wait (up to ~2 s) for the Overview's focus bar to render, then smooth-scroll to it.
	// scroll-margin-top on the bar keeps it clear of this sticky top bar.
	function scrollToFocus() {
		const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
		let tries = 0;
		const go = () => {
			const el = document.getElementById('place-focus');
			if (el) el.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
			else if (++tries < 120) requestAnimationFrame(go);
		};
		requestAnimationFrame(go);
	}
	function onInputKey(e) {
		if (e.key === 'ArrowDown') { e.preventDefault(); active = (active + 1) % Math.max(1, results.length); }
		else if (e.key === 'ArrowUp') { e.preventDefault(); active = (active - 1 + results.length) % Math.max(1, results.length); }
		else if (e.key === 'Enter') { e.preventDefault(); choose(results[active]); }
		else if (e.key === 'Escape') { open = false; input?.blur(); }
	}
</script>

<header class="cuayo-topbar">
	<div class="cuayo-topbar-inner">
		<a href="/" class="cuayo-brand" aria-label="CUAYO home">
			<svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
				<rect x="1" y="1" width="30" height="30" rx="8" fill="var(--primary)" />
				<path d="M10.5 21.5h11a4.5 4.5 0 0 0 .6-8.96A6 6 0 0 0 10.6 14a3.75 3.75 0 0 0-.1 7.5z"
					fill="none" stroke="var(--primary-content)" stroke-width="1.8" stroke-linejoin="round" />
				<path d="M13.2 17.6l2.1 2.1 4-4" fill="none" stroke="var(--primary-content)" stroke-width="1.8"
					stroke-linecap="round" stroke-linejoin="round" />
			</svg>
			<span>CUAYO</span>
		</a>

		<nav class="cuayo-nav" aria-label={$tr('Sections', 'Bagian')} bind:this={navEl} data-fade>
			<span class="ind" class:ready={indReady} aria-hidden="true"
				style="transform: translate({ind.x}px, {ind.y}px); width: {ind.w}px; height: {ind.h}px; opacity: {ind.w ? 1 : 0}"></span>
			{#each links as l, i}
				<a bind:this={linkEls[i]} href={l.href === '/' && $ambient ? `/?place=${encodeURIComponent($ambient)}` : l.href} class:active={isActive(l.href, path)} aria-current={isActive(l.href, path) ? 'page' : undefined} title={l.label}><CuayoIcon name={l.icon} size={18} /><span class="label">{l.label}</span></a>
			{/each}
		</nav>

		<div class="cuayo-search" class:open>
			<button type="button" class="search-btn" aria-label={$tr('Search places', 'Cari tempat')} on:click={openSearch}>
				<CuayoIcon name="search" size={17} />
			</button>
			<label class="search-box">
				<CuayoIcon name="search" size={17} />
				<span class="sr-only">{$tr('Search a city or place', 'Cari kota atau tempat')}</span>
				<input bind:this={input} bind:value={q} type="search" placeholder={$tr('Search a place…', 'Cari tempat…')} autocomplete="off"
					role="combobox" aria-expanded={open} aria-controls="cuayo-search-list"
					aria-activedescendant={open && results[active] ? 'cuayo-r-' + active : undefined}
					on:focus={() => (open = true)} on:blur={() => setTimeout(() => (open = false), 120)} on:keydown={onInputKey} />
				<kbd>{mac ? '⌘K' : 'Ctrl K'}</kbd>
			</label>
			{#if open}
				<ul class="results" id="cuayo-search-list" role="listbox" data-fade="y">
					{#each results as r, i (r.kind + r.key)}
						<li id={'cuayo-r-' + i} role="option" aria-selected={i === active} class:sel={i === active}
							on:mousedown|preventDefault={() => choose(r)} on:mouseenter={() => (active = i)}>
							<CuayoIcon name={r.kind === 'place' ? 'pin' : 'page'} size={16} />
							<span class="t">{r.title}</span>
							<span class="s">{r.kind === 'place' ? shortCity(r.sub) : r.sub}</span>
						</li>
					{:else}
						<li class="empty">{$tr(`Nothing matches “${q}”.`, `Tidak ada yang cocok dengan “${q}”.`)}</li>
					{/each}
				</ul>
			{/if}
		</div>

		<div class="cuayo-toggle lang" role="group" aria-label={$tr('Language', 'Bahasa')}>
			<button type="button" class:on={$lang === 'id'} aria-pressed={$lang === 'id'} title="Bahasa Indonesia" lang="id" on:click={() => setLang('id')}>ID</button>
			<button type="button" class:on={$lang === 'en'} aria-pressed={$lang === 'en'} title="English" lang="en" on:click={() => setLang('en')}>EN</button>
		</div>

		<div class="cuayo-toggle" role="group" aria-label={$tr('Colour theme', 'Tema warna')}>
			<button type="button" class:on={theme === 'light'} aria-pressed={theme === 'light'} title={$tr('Light mode', 'Mode terang')} on:click={() => setTheme('light')}>
				<CuayoIcon name="sun" size={16} />
				<span class="sr-only">{$tr('Light', 'Terang')}</span>
			</button>
			<button type="button" class:on={theme === 'dark'} aria-pressed={theme === 'dark'} title={$tr('Dark mode', 'Mode gelap')} on:click={() => setTheme('dark')}>
				<CuayoIcon name="moon" size={16} />
				<span class="sr-only">{$tr('Dark', 'Gelap')}</span>
			</button>
		</div>
	</div>
</header>

<style>
	.cuayo-topbar {
		position: sticky; top: 0; z-index: 1000;
		background: var(--glass-bar);
		backdrop-filter: blur(20px) saturate(160%); -webkit-backdrop-filter: blur(20px) saturate(160%);
		border-bottom: 1px solid var(--glass-border);
		box-shadow: 0 1px 0 var(--glass-highlight) inset;
	}
	.cuayo-topbar-inner {
		max-width: 1200px; margin: 0 auto; height: 64px;
		display: flex; align-items: center; gap: 16px; padding: 0 24px;
	}
	.cuayo-brand {
		display: flex; align-items: center; gap: 10px; flex: none; text-decoration: none;
		font-family: 'Plus Jakarta Sans', Inter, system-ui, sans-serif; font-weight: 800;
		font-size: 19px; letter-spacing: 0.02em; color: var(--base-heading);
	}
	.cuayo-nav {
		position: relative; display: flex; gap: 2px; align-items: center; flex: 1; min-width: 0;
		overflow-x: auto; scrollbar-width: none; padding: 4px 0;
	}
	.cuayo-nav::-webkit-scrollbar { display: none; }
	.cuayo-nav :global(.cuayo-icon) { display: none; }
	.cuayo-nav a {
		display: flex; align-items: center; padding: 7px 14px; white-space: nowrap; border-radius: 9999px;
		font-size: 14.5px; font-weight: 500; color: var(--base-content-muted); text-decoration: none;
		border: 1px solid transparent; transition: color 120ms ease-out, background 160ms ease-out, border-color 160ms ease-out;
	}
	.cuayo-nav a:hover { color: var(--base-heading); background: color-mix(in srgb, var(--base-300) 45%, transparent); }
	.cuayo-nav a { position: relative; z-index: 1; }
	.cuayo-nav a.active { color: var(--base-heading); font-weight: 600; }
	.cuayo-nav a.active:hover { background: transparent; }
	.ind {
		position: absolute; left: 0; top: 0; border-radius: 9999px; pointer-events: none;
		background: color-mix(in srgb, var(--primary) 16%, var(--glass));
		border: 1px solid color-mix(in srgb, var(--primary) 35%, var(--base-300));
		box-shadow: 0 4px 14px -8px color-mix(in srgb, var(--primary) 60%, transparent);
	}
	.ind.ready { transition: transform 420ms cubic-bezier(0.16, 1, 0.3, 1), width 420ms cubic-bezier(0.16, 1, 0.3, 1), opacity 200ms ease-out; }
	.results li { animation: cuayo-pop 220ms cubic-bezier(0.2, 0, 0, 1) backwards; }
	.results li:nth-child(2) { animation-delay: 20ms; } .results li:nth-child(3) { animation-delay: 40ms; }
	.results li:nth-child(4) { animation-delay: 60ms; } .results li:nth-child(n + 5) { animation-delay: 80ms; }
	.results { transform-origin: top right; animation: cuayo-drop 200ms cubic-bezier(0.2, 0, 0, 1); }
	@keyframes cuayo-drop { from { opacity: 0; transform: translateY(-6px) scale(0.98); } }
	@keyframes cuayo-pop { from { opacity: 0; transform: translateX(6px); } }

	.cuayo-search { position: relative; flex: none; }
	.search-btn { display: none; }
	.search-box {
		display: flex; align-items: center; gap: 8px; width: 228px; height: 38px; padding: 0 8px 0 12px;
		border-radius: 10px; border: 1px solid var(--glass-border); background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
		color: var(--base-content-muted); cursor: text; transition: border-color 120ms ease-out, box-shadow 120ms ease-out;
	}
	.search-box:focus-within { border-color: var(--primary); box-shadow: 0 0 0 3px color-mix(in srgb, var(--primary) 22%, transparent); }
	.search-box input {
		flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; font-size: 14px;
		color: var(--base-content); padding: 0;
	}
	.search-box input::placeholder { color: var(--base-content-muted); }
	.search-box input::-webkit-search-cancel-button { display: none; }
	kbd {
		font-family: Inter, sans-serif; font-size: 11px; padding: 2px 6px; border-radius: 6px;
		border: 1px solid var(--glass-border); color: var(--base-content-muted); background: var(--base-200);
	}
	.results {
		position: absolute; right: 0; top: 44px; width: 320px; max-height: 380px; overflow: auto; z-index: 50;
		list-style: none; margin: 0; padding: 6px; border-radius: 12px;
		background: var(--glass-strong); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); border: 1px solid var(--glass-border);
		box-shadow: 0 16px 40px -16px rgb(0 0 0 / 0.45);
	}
	.results li {
		display: grid; grid-template-columns: 16px 1fr auto; align-items: center; gap: 10px;
		padding: 8px 10px; border-radius: 8px; cursor: pointer; color: var(--base-content-muted); font-size: 14px;
	}
	.results li.sel { background: color-mix(in srgb, var(--primary) 14%, transparent); color: var(--primary); }
	.results .t { color: var(--base-heading); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
	.results .s { font-size: 12.5px; white-space: nowrap; }
	.results li.empty { display: block; cursor: default; }

	.cuayo-toggle {
		display: flex; flex: none; gap: 2px; padding: 3px; border-radius: 9999px;
		border: 1px solid var(--glass-border); background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur);
	}
	.cuayo-toggle button {
		display: grid; place-items: center; width: 32px; height: 28px; border-radius: 9999px;
		color: var(--base-content-muted); transition: background 120ms ease-out, color 120ms ease-out;
	}
	.cuayo-toggle button.on { background: var(--primary); color: var(--primary-content); }
	.cuayo-toggle.lang button { width: 34px; font-size: 12px; font-weight: 700; letter-spacing: 0.03em; }

	/* Narrower windows: the section menu becomes icons (name kept for screen readers and as a tooltip) */
	@media (max-width: 1200px) {
		.search-box kbd { display: none; }
		.cuayo-nav a { padding: 9px 11px; }
		.cuayo-nav :global(.cuayo-icon) { display: block; }
		.cuayo-nav .label { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
	}
	@media (max-width: 900px) {
		.cuayo-topbar-inner { gap: 10px; padding: 0 16px; }
		.search-btn {
			display: grid; place-items: center; width: 38px; height: 38px; border-radius: 10px;
			border: 1px solid var(--glass-border); background: var(--glass); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); color: var(--base-content-muted);
		}
		.search-box { display: none; }
		.cuayo-search.open { position: static; }
		.cuayo-search.open .search-box {
			display: flex; position: absolute; left: 16px; right: 16px; top: 13px; width: auto; z-index: 51;
		}
		.cuayo-search.open .results { left: 16px; right: 16px; width: auto; top: 58px; }
	}
	@media (max-width: 720px) {
		.cuayo-brand span { display: none; }
		.cuayo-nav a { padding: 8px 9px; }
	}
	/* Phones: the Overview icon already goes home, so the logo makes room for the menu */
	@media (max-width: 520px) {
		.cuayo-topbar-inner { gap: 6px; padding: 0 10px; }
		.cuayo-brand { display: none; }
		.cuayo-nav a { padding: 8px 7px; }
		.cuayo-toggle button { width: 27px; }
		.cuayo-toggle.lang button { width: 29px; }
	}
	@media (prefers-reduced-motion: reduce) {
		.cuayo-nav a, .cuayo-toggle button, .search-box, .ind.ready { transition: none; }
		.results, .results li { animation: none; }
	}
</style>
