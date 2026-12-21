// Two related choices:
// - `place`: whose Next hours / map dot to show (always a place; remembered in this browser).
// - `scope`: the place the whole Overview is focused on, or null for all places. It lives in
//   the URL (/?place=<city>), so reloads and shared links keep it; TopBar syncs it after every
//   navigation. Choosing a scope also sets `place`.
import { writable, get } from 'svelte/store';
import { goto } from '$app/navigation';
import { DEFAULT_CITY, PLACES } from './places.js';

const KEY = 'cuayo.place';
const valid = (v) => PLACES.some((p) => p.city === v);
const read = () => {
	try {
		const v = typeof localStorage !== 'undefined' ? localStorage.getItem(KEY) : null;
		return valid(v) ? v : DEFAULT_CITY;
	} catch {
		return DEFAULT_CITY;
	}
};

// Evidence loads auto-imported components from dashboard/components and pages/layout from
// its template copy, so this module can be instantiated twice: keep ONE set of stores.
const G = (globalThis.__cuayoPlace ??= { place: writable(DEFAULT_CITY), scope: writable(null), ambient: writable(null), started: false });
export const place = G.place;
export const scope = G.scope;
// The background follows the last place focused on the Overview, across pages; null = all places.
export const ambient = G.ambient;
export function startPlace() {
	if (G.started) return;
	G.started = true;
	place.set(read());
	place.subscribe((v) => {
		try { localStorage.setItem(KEY, v); } catch { /* private mode: keep it for this visit */ }
	});
}

// Read ?place= from the current URL (call after navigation).
export function syncScopeFromUrl() {
	if (typeof location === 'undefined') return;
	const onHome = location.pathname.replace(/\/+$/, '') === '';
	const v = onHome ? new URLSearchParams(location.search).get('place') : null;
	const s = valid(v) ? v : null;
	if (get(scope) !== s) scope.set(s);
	if (s) place.set(s);
	if (onHome) ambient.set(s);
}

// Focus the Overview on a place (or null = all places). From another page this navigates to
// the Overview top; on the Overview it just updates the URL in place.
export function setScope(city) {
	city = valid(city) ? city : null;
	scope.set(city);
	ambient.set(city);
	if (city) place.set(city);
	const url = city ? `/?place=${encodeURIComponent(city)}` : '/';
	const onHome = location.pathname.replace(/\/+$/, '') === '';
	return onHome ? goto(url, { replaceState: true, noScroll: true, keepFocus: true }) : goto(url);
}
