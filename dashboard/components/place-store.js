// The place a visitor picked (top-bar search or "Change location"). Shared by the Overview's
// Next hours and rain map; remembered in this browser only (a per-viewer convenience).
import { writable } from 'svelte/store';
import { DEFAULT_CITY, PLACES } from './places.js';

const KEY = 'cuayo.place';
const read = () => {
	try {
		const v = typeof localStorage !== 'undefined' ? localStorage.getItem(KEY) : null;
		return PLACES.some((p) => p.city === v) ? v : DEFAULT_CITY;
	} catch {
		return DEFAULT_CITY;
	}
};

export const place = writable(DEFAULT_CITY);
let started = false;
export function startPlace() {
	if (started) return;
	started = true;
	place.set(read());
	place.subscribe((v) => {
		try { localStorage.setItem(KEY, v); } catch { /* private mode: keep it for this visit */ }
	});
}
