<!-- Sticky top bar: CUAYO logo top-left, section menu, light/dark toggle.
     The toggle sets <html data-theme>; Evidence watches that attribute and switches its own
     theme (charts, tables) and remembers the choice. -->
<script>
	import { page } from '$app/stores';
	import { onMount } from 'svelte';

	const links = [
		{ href: '/', label: 'Overview' },
		{ href: '/accuracy', label: 'Accuracy' },
		{ href: '/forecast', label: 'Latest forecast' },
		{ href: '/earthquakes', label: 'Earthquakes' },
		{ href: '/data-quality', label: 'About the data' }
	];

	let theme = 'light';
	onMount(() => {
		const html = document.documentElement;
		const read = => (theme = html.getAttribute('data-theme') === 'dark' ? 'dark' : 'light');
		read();
		const obs = new MutationObserver(read);
		obs.observe(html, { attributeFilter: ['data-theme'] });
		return => obs.disconnect();
	});
	const setTheme = (t) => document.documentElement.setAttribute('data-theme', t);

	$: path = ($page.url.pathname.replace(/\/+$/, '') || '/');
	const isActive = (href, p) => (href === '/' ? p === '/' : p === href || p.startsWith(href + '/'));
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

		<nav class="cuayo-nav" aria-label="Sections">
			{#each links as l}
				<a href={l.href} class:active={isActive(l.href, path)} aria-current={isActive(l.href, path) ? 'page' : undefined}>{l.label}</a>
			{/each}
		</nav>

		<div class="cuayo-toggle" role="group" aria-label="Colour theme">
			<button type="button" class:on={theme === 'light'} aria-pressed={theme === 'light'} title="Light mode" on:click={() => setTheme('light')}>
				<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
				<span class="sr-only">Light</span>
			</button>
			<button type="button" class:on={theme === 'dark'} aria-pressed={theme === 'dark'} title="Dark mode" on:click={() => setTheme('dark')}>
				<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>
				<span class="sr-only">Dark</span>
			</button>
		</div>
	</div>
</header>

<style>
	.cuayo-topbar {
		position: sticky; top: 0; z-index: 40;
		background: color-mix(in srgb, var(--base-100) 88%, transparent);
		backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
		border-bottom: 1px solid var(--base-300);
	}
	.cuayo-topbar-inner {
		max-width: 1200px; margin: 0 auto; height: 64px;
		display: flex; align-items: center; gap: 28px; padding: 0 24px;
	}
	.cuayo-brand {
		display: flex; align-items: center; gap: 10px; flex: none; text-decoration: none;
		font-family: 'Plus Jakarta Sans', Inter, system-ui, sans-serif; font-weight: 800;
		font-size: 19px; letter-spacing: 0.02em; color: var(--base-heading);
	}
	.cuayo-nav {
		display: flex; gap: 4px; height: 100%; align-items: stretch; flex: 1; min-width: 0;
		overflow-x: auto; scrollbar-width: none;
	}
	.cuayo-nav::-webkit-scrollbar { display: none; }
	.cuayo-nav a {
		display: flex; align-items: center; padding: 0 12px; white-space: nowrap;
		font-size: 15px; font-weight: 500; color: var(--base-content-muted); text-decoration: none;
		border-bottom: 2px solid transparent; transition: color 120ms ease-out, border-color 220ms ease-out;
	}
	.cuayo-nav a:hover { color: var(--base-heading); }
	.cuayo-nav a.active { color: var(--base-heading); font-weight: 700; border-bottom-color: var(--primary); }
	.cuayo-toggle {
		display: flex; flex: none; gap: 2px; padding: 3px; border-radius: 9999px;
		border: 1px solid var(--base-300); background: var(--card);
	}
	.cuayo-toggle button {
		display: grid; place-items: center; width: 32px; height: 28px; border-radius: 9999px;
		color: var(--base-content-muted); transition: background 120ms ease-out, color 120ms ease-out;
	}
	.cuayo-toggle button.on { background: var(--primary); color: var(--primary-content); }
	@media (max-width: 720px) {
		.cuayo-topbar-inner { gap: 12px; padding: 0 16px; }
		.cuayo-brand span { display: none; }
		.cuayo-nav a { padding: 0 8px; font-size: 14px; }
	}
	@media (prefers-reduced-motion: reduce) {
		.cuayo-nav a, .cuayo-toggle button { transition: none; }
	}
</style>
