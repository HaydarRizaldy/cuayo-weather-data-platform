// ID / EN language switch. The choice lives on <html lang> (set before first paint by the
// inline script in pages/+layout.svelte) and in this browser's localStorage. Page prose is
// written twice in <En>/<Id> blocks that CSS shows by <html lang>, so prerendered pages
// never flash the wrong language; short UI strings use `$tr(en, id)`.
import { writable, derived } from 'svelte/store';

const KEY = 'cuayo.lang';
const initial = typeof document !== 'undefined' && document.documentElement.lang === 'id' ? 'id' : 'en';

// One store even if this module is loaded twice (Evidence loads auto-imported components
// from dashboard/components, pages/layout from its template copy).
const G = (globalThis.__cuayoLang ??= { lang: writable(initial) });
G.tr ??= derived(G.lang, (l) => (en, id) => (l === 'id' ? id : en));
export const lang = G.lang;
export const tr = G.tr;

export function setLang(l) {
	l = l === 'id' ? 'id' : 'en';
	lang.set(l);
	document.documentElement.lang = l;
	try { localStorage.setItem(KEY, l); } catch { /* private mode: this visit only */ }
}

// Runs in <head> before the body renders: stored choice, else the browser's language.
export const EARLY_SCRIPT = `<script>try{var l=localStorage.getItem('${KEY}');if(l!=='id'&&l!=='en'){l=/^id\\b|^in\\b/i.test(navigator.language||'')?'id':'en'}document.documentElement.lang=l}catch(e){}</script>`;

// English day/month abbreviations from SQL labels -> Indonesian ("Mon 21 Dec" -> "Sen 21 Des").
const DAYS = { Mon: 'Sen', Tue: 'Sel', Wed: 'Rab', Thu: 'Kam', Fri: 'Jum', Sat: 'Sab', Sun: 'Min' };
const MONTHS = { May: 'Mei', Aug: 'Agu', Oct: 'Okt', Dec: 'Des', December: 'Desember', January: 'Januari', February: 'Februari', March: 'Maret', April: 'April', June: 'Juni', July: 'Juli', August: 'Agustus', September: 'September', October: 'Oktober', November: 'November' };
export function idDate(s) {
	if (s == null) return s;
	return String(s)
		.replace(/\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\b/g, (m) => DAYS[m])
		.replace(/\b(January|February|March|April|June|July|August|September|October|November|December|May|Aug|Oct|Dec)\b/g, (m) => MONTHS[m]);
}
G.localDate ??= derived(G.lang, (l) => (s) => (l === 'id' ? idDate(s) : s));
export const localDate = G.localDate;
