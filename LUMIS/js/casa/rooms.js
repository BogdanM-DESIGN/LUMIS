// The lamps light the page. Every room section has one LUMIS lamp; when it comes on, light travels from where the
// lamp hangs in the picture, over the headline. The text is ordinary HTML; only its colour follows the light.
import { gsap, SplitText } from '../../vendor/motion.min.js';
import { lampCss } from './kelvin.js';

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const WARM = 2700, COLD_START = 1800;

export function initRooms({ house, reduce, onChange = () => {} }) {
  const doc = document.documentElement;
  const rooms = new Map();
  let dirty = true;
  const touch = () => { dirty = true; };

  for (const root of document.querySelectorAll('.scene[data-room]')) {
    const id = root.dataset.room, title = root.querySelector('[data-lit-title]');
    const split = new SplitText(title, { type: 'words,chars', charsClass: 'ch', wordsClass: 'wd', aria: 'auto' });
    rooms.set(id, {
      id, root, k: Number(root.dataset.k), chars: split.chars, lines: [...root.querySelectorAll('[data-lit-line]')],
      button: root.querySelector('[data-switch]'), label: root.querySelector('[data-switch-label]'),
      st: { level: 0, K: COLD_START, reveal: 0 }, on: false, chosen: false, tl: null, boxes: [], lineBoxes: [], last: []
    });
  }
  for (const r of rooms.values()) if (r.label) r.offText = r.label.textContent;

  /* ---------- switching ---------- */
  function push(r) { house.current?.setLamp(r.id, { level: r.st.level, K: r.st.K }); touch(); }
  function set(id, on, { from = 'auto', quick = false } = {}) {
    const r = rooms.get(id);
    if (!r || r.on === on) return;
    r.on = on;
    if (r.button) {
      r.button.setAttribute('aria-pressed', String(on));
      r.label.textContent = on ? 'Stinge lampa' : r.offText;
    }
    r.tl?.kill();
    const upd = () => push(r);
    if (reduce || quick) { Object.assign(r.st, on ? { level: 1, K: WARM, reveal: 1 } : { level: 0, K: COLD_START, reveal: 0 }); push(r); }
    else if (on) {
      // a filament warming up: dim and orange first, then up to 2700 K in about a second
      r.tl = gsap.timeline({ onUpdate: upd })
        .to(r.st, { level: 0.16, duration: 0.22, ease: 'power2.out' }, 0)
        .to(r.st, { level: 1, duration: 0.95, ease: 'power2.inOut' }, 0.2)
        .fromTo(r.st, { K: COLD_START }, { K: WARM, duration: 1.1, ease: 'power1.inOut' }, 0.1)
        .fromTo(r.st, { reveal: 0 }, { reveal: 1, duration: 1.75, ease: 'power2.out' }, 0.12);
    } else {
      r.tl = gsap.timeline({ onUpdate: upd })
        .to(r.st, { level: 0, K: COLD_START, duration: 0.55, ease: 'power2.in' }, 0)
        .set(r.st, { reveal: 0 });
    }
    onChange(id, on, from);
    touch();
  }
  for (const r of rooms.values()) {
    r.button?.addEventListener('click', () => { r.chosen = true; set(r.id, !r.on, { from: 'button' }); });
  }

  /* ---------- where the letters are ---------- */
  function measure() {
    for (const r of rooms.values()) {
      const y = window.scrollY;
      const box = (el) => { const b = el.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2, b.width / 2]; };
      r.boxes = r.chars.map(box); r.lineBoxes = r.lines.map(box); r.at = y;
    }
    touch();
  }
  let queued = false;
  const later = () => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; measure(); }); } };
  addEventListener('resize', later);
  addEventListener('scroll', later, { passive: true });
  document.fonts?.ready.then(measure);
  measure();

  /* ---------- light on the page ---------- */
  const FALLBACK = { salon: [0.66, 0.25], masa: [0.69, 0.27], pat: [0.77, 0.7], citit: [0.75, 0.7], noapte: [0.7, 0.45] };
  function lampAt(id) {
    const h = house.current;
    if (id !== 'noapte' && h) { const p = h.lampScreen(id); if (p && p.ahead) return [p.x, p.y]; }
    const [x, y] = FALLBACK[id];
    return [innerWidth * x, innerHeight * y];
  }
  let where = 0;
  function paint() {
    if (!dirty) return;
    dirty = false;
    const diag = Math.hypot(innerWidth, innerHeight);
    // the page itself takes the light of the room we are in
    let best = null, near = 0;
    for (const r of rooms.values()) {
      const n = Math.max(0, 1 - Math.abs(where - r.k) * 1.8);
      if (n > near) { near = n; best = r; }
    }
    const lit4 = ['salon', 'masa', 'pat', 'citit'].filter((id) => rooms.get(id)?.on).length;
    if (best) {
      const [x, y] = lampAt(best.id);
      const level = best.id === 'noapte' ? lit4 / 4 : best.st.level;
      doc.style.setProperty('--lamp-x', `${x.toFixed(0)}px`);
      doc.style.setProperty('--lamp-y', `${y.toFixed(0)}px`);
      doc.style.setProperty('--lamp', (level * near).toFixed(3));
      doc.style.setProperty('--lamp-c', lampCss(best.st.K));
    }
    for (const r of rooms.values()) {
      const b = r.root.getBoundingClientRect();
      if (b.bottom < -80 || b.top > innerHeight + 80) continue;
      const [lx, ly] = lampAt(r.id);
      const level = r.id === 'noapte' ? Math.min(1, lit4 / 3) : r.st.level, reveal = r.id === 'noapte' ? 1 : r.st.reveal;
      const reach = reveal * diag * 1.12, band = Math.max(180, diag * 0.17), r0 = Math.max(320, Math.min(innerWidth, innerHeight) * 0.62);
      const light = (x, y) => {
        const d = Math.hypot(x - lx, y - ly);
        return level * smooth(-band, 0, reach - d - band) * (0.60 + 0.40 * (r0 * r0) / (r0 * r0 + d * d));
      };
      r.chars.forEach((c, i) => {
        const v = r.boxes[i] ? light(r.boxes[i][0], r.boxes[i][1]) : 0, s = v.toFixed(2);
        if (r.last[i] !== s) { r.last[i] = s; c.style.setProperty('--l', s); }
      });
      r.lines.forEach((el, i) => { const p = r.lineBoxes[i]; if (p) el.style.setProperty('--l', Math.min(1, light(p[0], p[1]) * 1.15).toFixed(2)); });
    }
  }
  gsap.ticker.add(paint);

  return {
    rooms, set, touch, measure,
    isOn: (id) => !!rooms.get(id)?.on,
    lit: () => ['salon', 'masa', 'pat', 'citit'].filter((id) => rooms.get(id)?.on),
    setWhere(u) { where = u; touch(); },
    sync() { for (const r of rooms.values()) if (r.id !== 'noapte') push(r); }
  };
}
