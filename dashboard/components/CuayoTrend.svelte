<!-- "Forecast accuracy over time": one point per day (0–24 h ahead), with tabs.
     Temperature: BMKG's mean absolute error vs the naive "same as yesterday" guess.
     Rain hit rate / false alarms: share of rainy hours BMKG caught / rain calls that stayed dry. -->
<script>
	import { onMount } from 'svelte';
	import { lang, tr, idDate } from './i18n.js';
	export let data = []; // rows: day_label, bmkg_mae, naive_mae, hit_rate, false_alarm_ratio, n

	$: id = $lang === 'id';
	$: TABS = [
		{ key: 'temp', label: id ? 'Suhu' : 'Temperature', unit: '°C', series: [{ col: 'bmkg_mae', name: 'BMKG', color: 'var(--primary)' }, { col: 'naive_mae', name: id ? 'Tebakan naif' : 'Naive guess', color: '#A78BFA' }], lowerBetter: true },
		{ key: 'hit', label: id ? 'Hit rate hujan' : 'Rain hit rate', unit: '%', series: [{ col: 'hit_rate', name: id ? 'Hit rate BMKG' : 'BMKG hit rate', color: 'var(--primary)' }], pct: true },
		{ key: 'far', label: id ? 'False alarm' : 'False alarms', unit: '%', series: [{ col: 'false_alarm_ratio', name: id ? 'False alarm BMKG' : 'BMKG false alarms', color: '#F59E0B' }], pct: true, lowerBetter: true }
	];
	$: dayLabel = (r) => (id ? idDate(r.day_label) : r.day_label);
	let tab = 'temp';
	let w = 560;
	const h = 190, padL = 46, padR = 14, padT = 12, padB = 28;
	let drawn = false;
	onMount(() => requestAnimationFrame(() => (drawn = true)));

	$: T = TABS.find((t) => t.key === tab);
	$: vals = data.flatMap((r) => T.series.map((s) => r[s.col])).filter((v) => v != null).map(Number);
	$: yMax = T.pct ? 1 : niceMax(Math.max(0.5, ...vals) * 1.15);
	$: ticks = Array.from({ length: 5 }, (_, i) => (yMax * i) / 4);
	$: x = (i) => padL + (data.length <= 1 ? (w - padL - padR) / 2 : (i * (w - padL - padR)) / (data.length - 1));
	$: labelStep = Math.max(1, Math.ceil((data.length * 52) / (w - padL - padR))); // ~52px per '17 Dec'
	$: y = (v) => padT + (1 - v / yMax) * (h - padT - padB);
	$: paths = T.series.map((s) => {
		const pts = data.map((r, i) => (r[s.col] == null ? null : [x(i), y(Number(r[s.col]))])).filter(Boolean);
		return { ...s, pts, d: smooth(pts) };
	});
	$: avg = (col) => {
		const v = data.map((r) => r[col]).filter((x) => x != null).map(Number);
		return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
	};
	const f = (v, t) => (v == null ? '–' : t.pct ? Math.round(v * 100) + '%' : v.toFixed(2) + ' °C');
	const tickf = (v, t) => (t.pct ? Math.round(v * 100) + '%' : v.toFixed(1) + (v === 0 ? '' : ''));

	function niceMax(v) {
		const steps = [0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
		return steps.find((s) => s >= v) ?? Math.ceil(v);
	}
	function smooth(p) {
		if (p.length === 0) return '';
		if (p.length < 3) return 'M' + p.map((q) => q.join(',')).join('L');
		let d = `M${p[0][0]},${p[0][1]}`;
		for (let i = 0; i < p.length - 1; i++) {
			const p0 = p[i - 1] ?? p[i], p1 = p[i], p2 = p[i + 1], p3 = p[i + 2] ?? p2;
			const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
			const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
			d += `C${c1[0]},${c1[1]} ${c2[0]},${c2[1]} ${p2[0]},${p2[1]}`;
		}
		return d;
	}
	let hover = null;
	function onMove(e) {
		if (!data.length) return;
		const r = e.currentTarget.getBoundingClientRect();
		const px = ((e.clientX - r.left) / r.width) * w;
		let best = 0;
		data.forEach((_, i) => { if (Math.abs(x(i) - px) < Math.abs(x(best) - px)) best = i; });
		hover = best;
	}
</script>

<div class="cuayo-card tr">
	<div class="head">
		<span class="title">{$tr('Accuracy over time', 'Akurasi dari waktu ke waktu')}</span>
		<div class="seg" role="tablist" aria-label={$tr('Metric', 'Metrik')}>
			{#each TABS as t}
				<button type="button" role="tab" aria-selected={tab === t.key} class:on={tab === t.key} on:click={() => { tab = t.key; hover = null; }}>{t.label}</button>
			{/each}
		</div>
	</div>

	{#if data.length}
		<div class="plot" bind:clientWidth={w}>
			<svg width={w} height={h} role="img" aria-label={$tr(`${T.label} by day`, `${T.label} per hari`)} on:mousemove={onMove} on:mouseleave={() => (hover = null)}>
				{#each ticks as t}
					<line x1={padL} x2={w - padR} y1={y(t)} y2={y(t)} class="grid" />
					<text x={padL - 8} y={y(t) + 4} text-anchor="end" class="tick">{tickf(t, T)}{t === ticks[ticks.length - 1] && !T.pct ? ' °C' : ''}</text>
				{/each}
				{#each data as r, i}
					{#if i % labelStep === 0}
						<text x={x(i)} y={h - 8} text-anchor="middle" class="tick">{dayLabel(r)}</text>
					{/if}
				{/each}
				{#if hover != null}<line x1={x(hover)} x2={x(hover)} y1={padT} y2={h - padB} class="cursor" />{/if}
				{#each paths as p (p.col + tab)}
					<path d={p.d} fill="none" stroke={p.color} stroke-width="2.4" stroke-linecap="round" class="line" class:drawn pathLength="1" />
					{#each p.pts as q}<circle cx={q[0]} cy={q[1]} r="3.6" fill="var(--card)" stroke={p.color} stroke-width="2" />{/each}
				{/each}
			</svg>
			{#if hover != null}
				<div class="tip" style="left: {Math.min(Math.max(x(hover), 90), w - 90)}px">
					<b>{dayLabel(data[hover])}</b>
					{#each T.series as s}<div><i style="background:{s.color}"></i>{s.name}: {f(data[hover][s.col], T)}</div>{/each}
					<div class="n">{$tr(`${data[hover].n?.toLocaleString('en')} hours scored`, `${data[hover].n?.toLocaleString('en')} jam dinilai`)}</div>
				</div>
			{/if}
		</div>
		<div class="legend">
			{#each T.series as s}<span><i style="background:{s.color}"></i>{s.name} ({$tr('avg', 'rata-rata')} {f(avg(s.col), T)})</span>{/each}
			<span class="hint">{T.lowerBetter ? $tr('Lower is better', 'Makin rendah makin bagus') : $tr('Higher is better', 'Makin tinggi makin bagus')} · {$tr('0–24 h ahead', '0–24 jam ke depan')}</span>
		</div>
	{:else}
		<p class="empty">{$tr('Nothing scored yet. Daily points show up once reanalysis covers a forecast day.', 'Belum ada yang dinilai. Titik harian muncul setelah data reanalysis mencakup satu hari forecast.')}</p>
	{/if}
</div>

<style>
	.tr { padding: 18px 18px 14px; min-width: 0; }
	.tr:hover { transform: none; }
	.head { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; margin-bottom: 8px; }
	.title { font-family: 'Plus Jakarta Sans', Inter, sans-serif; font-weight: 700; font-size: 17px; color: var(--base-heading); }
	.seg { display: flex; gap: 2px; padding: 3px; border-radius: 9999px; border: 1px solid var(--glass-border); background: var(--base-200); }
	.seg button { font-size: 12.5px; padding: 4px 11px; border-radius: 9999px; color: var(--base-content-muted); white-space: nowrap; }
	.seg button.on { background: var(--primary); color: var(--primary-content); font-weight: 600; }
	.plot { position: relative; width: 100%; }
	svg { display: block; overflow: visible; }
	.grid { stroke: var(--base-300); stroke-width: 1; stroke-dasharray: 2 4; }
	.tick { fill: var(--base-content-muted); font-size: 11.5px; font-variant-numeric: tabular-nums; }
	.cursor { stroke: var(--base-content-muted); stroke-width: 1; stroke-dasharray: 3 3; }
	.line { stroke-dasharray: 1; stroke-dashoffset: 1; transition: stroke-dashoffset 1100ms cubic-bezier(0.2, 0, 0, 1); }
	.line.drawn { stroke-dashoffset: 0; }
	.tip {
		position: absolute; top: 0; transform: translateX(-50%); pointer-events: none; z-index: 2;
		padding: 8px 10px; border-radius: 10px; font-size: 12.5px; white-space: nowrap;
		background: var(--glass-strong); backdrop-filter: var(--glass-blur); -webkit-backdrop-filter: var(--glass-blur); border: 1px solid var(--glass-border); box-shadow: 0 10px 24px -12px rgb(0 0 0 / 0.5); color: var(--base-content);
	}
	.tip b { color: var(--base-heading); }
	.tip i, .legend i { display: inline-block; width: 9px; height: 9px; border-radius: 9999px; margin-right: 6px; }
	.tip .n { color: var(--base-content-muted); margin-top: 2px; }
	.legend { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px 18px; margin-top: 6px; font-size: 12.5px; color: var(--base-content); }
	.legend .hint { color: var(--base-content-muted); }
	.empty { color: var(--base-content-muted); margin: 12px 0; }
	@media (prefers-reduced-motion: reduce) { .line { transition: none; stroke-dashoffset: 0; } }
</style>
