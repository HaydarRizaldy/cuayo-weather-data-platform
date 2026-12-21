// BMKG weather description -> icon kind and rain class (shared by Next hours and the rain map).
export function weatherKind(w = '') {
	w = (w || '').toLowerCase();
	if (w.includes('thunder')) return 'storm';
	if (w.includes('heavy rain')) return 'heavy';
	if (w.includes('moderate rain')) return 'moderate';
	if (w.includes('rain') || w.includes('drizzle') || w.includes('shower')) return 'rain';
	if (w.includes('mist') || w.includes('haze') || w.includes('fog') || w.includes('smoke')) return 'mist';
	if (w.includes('clear') || w.includes('sunny')) return 'sun';
	if (w.includes('partly')) return 'partly';
	return 'cloud';
}

// Map legend, driest to wettest. Colours read on both light and dark basemaps.
export const RAIN_CLASSES = [
	{ key: 'dry', label: 'No rain', label_id: 'Tidak hujan', color: '#94A3B8' },
	{ key: 'light', label: 'Light rain', label_id: 'Hujan ringan', color: '#60A5FA' },
	{ key: 'moderate', label: 'Moderate–heavy', label_id: 'Sedang–lebat', color: '#2563EB' },
	{ key: 'storm', label: 'Thunderstorm', label_id: 'Badai petir', color: '#A855F7' }
];
export function rainClass(w) {
	const k = weatherKind(w);
	if (k === 'storm') return 'storm';
	if (k === 'heavy' || k === 'moderate') return 'moderate';
	if (k === 'rain') return 'light';
	return 'dry';
}

// "Mon 21 Dec 12:00 WIB" -> { hm: "12:00", zone: "WIB", day: "Mon 21 Dec" }
export function splitLocal(t = '') {
	const m = (t || '').match(/^(.*) (\d{2}:\d{2}) ([A-Z]+)$/);
	return m ? { day: m[1], hm: m[2], zone: m[3] } : { day: '', hm: t, zone: '' };
}
