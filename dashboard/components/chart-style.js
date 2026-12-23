// Shared look for Evidence charts (pass as echartsOptions / seriesOptions).
// Evidence paints each chart with the page colour, which showed as grey boxes on the glass panel.

const tooltip = { className: 'cuayo-chart-tip', backgroundColor: 'transparent', borderWidth: 0, padding: 0, extraCssText: 'box-shadow: none;' };

export const chart = { backgroundColor: 'transparent', tooltip };

// Hour of day (0-23) on a numeric axis: a label every 3 h, so phones don't cut '13' to '1'.
export const hourOfDay = {
	...chart,
	xAxis: { min: -1, max: 24, interval: 1, axisLabel: { formatter: (v) => (v >= 0 && v < 24 && v % 3 === 0 ? String(v).padStart(2, '0') : '') } }
};

// Bars: thin, with 4px rounded ends. Only for all-positive values (ECharts rounds screen corners).
export const bars = { barMaxWidth: 44, itemStyle: { borderRadius: [4, 4, 0, 0] } };
export const barsSigned = { barMaxWidth: 26 };

// Validated categorical slots (contrast and colour-blind separation checked, light on #F5F8FC, dark on #111C2D / #081425).
export const SERIES = {
	blue: ['#0B6BAF', '#3D8FE0'],
	amber: ['#D97706', '#D98A1C'],
	green: ['#047857', '#14A37A'],
	violet: ['#7C3AED', '#9580F0'],
	ink: ['#334155', '#CBD5E1']
};

// Diverging bias scale: blue = too cool, neutral grey midpoint, amber = too warm.
export const BIAS = ['#2563EB', '#CBD5E1', '#D97706'];

// '2026-12-17' -> '17 Dec' (pages pass it through idDate for Indonesian).
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const dayLabel = (s) => {
	const [, m, d] = String(s).split('-');
	return d ? `${+d} ${MON[+m - 1]}` : s;
};

// Hourly series on a numeric axis (Evidence squeezes category labels to fit, which turned
// '17 Dec 13h' into '1'). x = hours since local midnight of the first day; ticks every 24 h.
// rows need a UTC time column and `local_time` text like '17 Dec 13h'.
export function hourly(rows, { time = 'valid_at_utc', label = (s) => s, unit = ' °C', digits = 1 } = {}) {
	if (!rows?.length) return { data: [], options: chart };
	const t = (r) => +new Date(r[time]);
	const t0 = Math.min(...rows.map(t));
	const first = rows.find((r) => t(r) === t0);
	const h0 = +String(first.local_time).match(/(\d+)h$/)[1];
	const data = rows.map((r) => ({ ...r, h: Math.round((t(r) - t0) / 3.6e6) + h0 }));
	const text = new Map(data.map((r) => [r.h, label(r.local_time)]));
	const days = new Map(data.map((r) => [Math.floor(r.h / 24), label(r.local_time).replace(/ \d+h$/, '')]));
	const day = (h) => (h % 24 === 0 ? days.get(h / 24) ?? '' : '');
	const num = (v) => (v == null ? '–' : (+v).toFixed(digits) + unit);
	const options = {
		...chart,
		xAxis: { min: 0, max: (e) => e.max, interval: 24, axisLabel: { hideOverlap: true, alignMaxLabel: 'right', formatter: (v) => day(v) } },
		tooltip: {
			...chart.tooltip,
			trigger: 'axis',
			formatter: (ps) =>
				`<b>${text.get(ps[0].value[0]) ?? ''}</b><br>` + ps.map((p) => `${p.marker}${p.seriesName}: <b>${num(p.value[1])}</b>`).join('<br>')
		}
	};
	return { data, options };
}

// Daily series (valid_date 'YYYY-MM-DD') on the same axis, so crowded day labels thin out too.
export const daily = (rows, label = (s) => s) =>
	hourly(rows.map((r) => ({ ...r, local_time: `${dayLabel(r.valid_date)} 00h` })), { time: 'valid_date', digits: 2, label: (s) => label(s.replace(/ 00h$/, '')) });
