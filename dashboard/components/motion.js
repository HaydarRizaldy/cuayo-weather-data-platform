// Site-wide motion (started once from pages/+layout.svelte):
// - edge fades on anything that scrolls (Evidence tables' .scrollbox and [data-fade] elements),
//   shown only on the side that has more content;
// - scroll reveal: cards and sections rise in as they enter the viewport, staggered per row;
// - a light sheen that follows the pointer across glass cards;
// Everything is skipped under prefers-reduced-motion except the edge fades (not motion).

const REVEAL = '.cuayo-card, .cuayo-reveal, .cuayo-section, .cuayo-attr, .cuayo-panel h2, .cuayo-panel h3, .cuayo-panel .scrollbox';
const FADE = '.scrollbox, [data-fade]';

// Runs in <head> before first paint: marks the page so revealable elements start hidden.
// If the app never starts, a CSS failsafe shows them after 3 s (see +layout.svelte).
export const MOTION_SCRIPT = `<script>try{if(!matchMedia('(prefers-reduced-motion: reduce)').matches)document.documentElement.classList.add('cuayo-motion')}catch(e){}</script>`;

function updateFade(el) {
	const y = el.dataset.fade === 'y';
	const pos = y ? el.scrollTop : el.scrollLeft;
	const size = y ? el.clientHeight : el.clientWidth;
	const full = y ? el.scrollHeight : el.scrollWidth;
	el.style.setProperty('--fade-a', pos > 2 ? '1' : '0');
	el.style.setProperty('--fade-b', pos + size < full - 2 ? '1' : '0');
	el.classList.add('cuayo-fade-edges');
	if (y) el.classList.add('y');
}

export function startMotion() {
	if (typeof window === 'undefined' || window.__cuayoMotion) return;
	window.__cuayoMotion = true;
	const html = document.documentElement;
	const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
	html.classList.add('cuayo-motion-live');

	// Edge fades
	const faded = new WeakSet();
	const ro = new ResizeObserver((entries) => entries.forEach((e) => updateFade(e.target)));
	const attachFades = (root = document) => {
		root.querySelectorAll?.(FADE).forEach((el) => {
			if (faded.has(el)) return updateFade(el);
			faded.add(el);
			el.addEventListener('scroll', () => updateFade(el), { passive: true });
			ro.observe(el);
			updateFade(el);
		});
	};

	// Scroll reveal
	let io = null;
	const seen = new WeakSet();
	if (!reduce) {
		io = new IntersectionObserver((entries) => {
			entries.forEach((e) => {
				if (!e.isIntersecting) return;
				const el = e.target;
				const sibs = [...(el.parentElement?.children ?? [])].filter((c) => c.matches(REVEAL));
				el.style.setProperty('--rd', Math.min(Math.max(0, sibs.indexOf(el)), 6) * 70 + 'ms');
				el.classList.add('in');
				io.unobserve(el);
			});
		}, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
	}
	const attachReveal = (root = document) => {
		if (!io) return;
		root.querySelectorAll?.(REVEAL).forEach((el) => {
			if (seen.has(el)) return;
			seen.add(el);
			io.observe(el);
		});
	};

	let queued = false;
	const scan = () => {
		if (queued) return;
		queued = true;
		requestAnimationFrame(() => { queued = false; attachFades(); attachReveal(); });
	};
	new MutationObserver(scan).observe(document.body, { childList: true, subtree: true });
	scan();

	// Pointer sheen on glass cards
	if (!reduce) {
		document.addEventListener('pointermove', (e) => {
			const card = e.target?.closest?.('.cuayo-card');
			if (!card) return;
			const r = card.getBoundingClientRect();
			card.style.setProperty('--mx', ((e.clientX - r.left) / r.width) * 100 + '%');
			card.style.setProperty('--my', ((e.clientY - r.top) / r.height) * 100 + '%');
		}, { passive: true });
	}
}
