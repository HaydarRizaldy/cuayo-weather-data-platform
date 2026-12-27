// Background mood from BMKG's forecast for the focused place's current hour (a forecast, not an
// observation). The layout sets <html data-sky="…">; the CSS maps each mood to the glow tokens.
import { writable } from 'svelte/store';
import { weatherKind, isNight } from './weather.js';

// Same shared-store trick as place-store.js: Evidence can load this module twice.
const G = (globalThis.__cuayoSky ??= { sky: writable(null), forecast: writable([]) });
export const sky = G.sky;
// Every place's forecast hours, handed over by Next hours: they ship inside the Overview page, so
// the colours don't wait for the browser database. Only the Overview can focus a place.
export const forecast = G.forecast;

const DAY = { sun: 'clear', partly: 'partly', cloud: 'cloud', mist: 'cloud', rain: 'rain', moderate: 'storm', heavy: 'storm', storm: 'storm' };
const NIGHT = { clear: 'clear-night', partly: 'cloud-night', cloud: 'cloud-night', rain: 'rain-night', storm: 'rain-night' };
const STALE_MS = 90 * 60_000; // no forecast row within 90 min of now: fall back to the brand glows

// rows: one place's forecast hours (valid_at_utc, local_time 'Mon 21 Dec 13:00 WIB', weather).
export function skyFor(rows, now = Date.now()) {
	let best = null;
	for (const r of rows ?? []) {
		const d = Math.abs(+new Date(r.valid_at_utc) - now);
		if (d <= STALE_MS && (!best || d < best.d)) best = { r, d };
	}
	if (!best?.r.weather) return null;
	const day = DAY[weatherKind(best.r.weather)];
	return { mood: isNight(best.r.local_time) ? NIGHT[day] : day, weather: best.r.weather, local_time: best.r.local_time, location: best.r.location_name };
}

// Registers the glow tokens as colours so the background can fade between moods (CSS @property).
export const SKY_PROPERTIES =
	'<style>' + [1, 2, 3, 4].map((i) => `@property --glow-${i} { syntax: "<color>"; inherits: true; initial-value: transparent; }`).join(' ') + '</style>';
