// The lamps light the page. Every room section has one LUMIS lamp; when it comes on, light travels from where the
// lamp hangs in the picture, over the headline. The text is ordinary HTML; only its colour follows the light.
import { gsap, SplitText } from '../../vendor/motion.min.js';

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
      id, root, title, k: Number(root.dataset.k), wall: root.dataset.wall !== undefined, chars: split.chars, lines: [...root.querySelectorAll('[data-lit-line]')],
      button: root.querySelector('[data-switch]'), label: root.querySelector('[data-switch-label]'),
      st: { level: 0, K: COLD_START, reveal: 0 }, on: false, chosen: false, tl: null, boxes: [], lineBoxes: [], last: []
    });
  }
  for (const r of rooms.values()) if (r.label) r.offText = r.label.textContent;

  /* ---------- switching ---------- */
  function push(r) { house.current?.setLamp(r.id, { level: r.st.level, K: r.st.K, reach: r.st.reveal }); touch(); }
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
      // the light draws back into the lamp and leaves the evening behind, as it was before
      r.tl = gsap.timeline({ onUpdate: upd })
        .to(r.st, { reveal: 0, duration: 1.0, ease: 'power2.inOut' }, 0)
        .to(r.st, { level: 0, K: COLD_START, duration: 0.75, ease: 'power2.in' }, 0.12);
    }
    onChange(id, on, from);
    touch();
  }
  for (const r of rooms.values()) {
    r.button?.addEventListener('click', () => { r.chosen = true; set(r.id, !r.on, { from: 'button' }); });
  }

  /* ---------- where the letters are ---------- */
  // the letters never move inside their pinned block, so they are measured once; while scrolling only the block is asked
  for (const r of rooms.values()) { r.pin = r.root.querySelector('.scene-pin'); r.note = r.root.querySelector('.scene-note'); }
  function measure() {
    for (const r of rooms.values()) {
      const p = r.pin.getBoundingClientRect(), box = (el) => { const b = el.getBoundingClientRect(); return [b.left - p.left + b.width / 2, b.top - p.top + b.height / 2]; };
      r.boxes = r.chars.map(box); r.lineBoxes = r.lines.map(box);
    }
    place();
  }
  // the headline stays on the wall while the small text scrolls away: it is gone before it would cross the big letters
  function leave(r, bottom) {
    if (!r.note || !r.wall) return;
    const o = Math.min(1, Math.max(0, 1 - (innerHeight - bottom) / (innerHeight * 0.09))).toFixed(2);
    if (r.noteO === o) return;
    r.noteO = o; r.note.style.opacity = o === '1.00' ? '' : o; r.note.style.visibility = o === '0.00' ? 'hidden' : '';
  }
  function place() { for (const r of rooms.values()) { const b = r.pin.getBoundingClientRect(); r.at = [b.left, b.top]; r.seen = b.bottom > -80 && b.top < innerHeight + 80; leave(r, b.bottom); } touch(); }
  let queued = false;
  const later = () => { if (!queued) { queued = true; requestAnimationFrame(() => { queued = false; place(); }); } };
  addEventListener('resize', () => requestAnimationFrame(measure));
  addEventListener('scroll', later, { passive: true });
  document.fonts?.ready.then(measure);
  measure();

  /* ---------- light on the page ---------- */
  const FALLBACK = { strada: [0.6, 0.6], salon: [0.66, 0.25], masa: [0.69, 0.27], pat: [0.77, 0.7], citit: [0.75, 0.7], noapte: [0.7, 0.45] };
  function lampAt(id) {
    const h = house.current;
    if (id !== 'noapte' && h) { const p = h.lampScreen(id); if (p && p.ahead) return [p.x, p.y]; }
    const [x, y] = FALLBACK[id];
    return [innerWidth * x, innerHeight * y];
  }
  const bar = document.querySelector('header.bar');
  let where = 0, lampSaid = '';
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
      const level = best.id === 'noapte' ? lit4 / 4 : best.id === 'strada' ? 0.45 : best.st.level;
      const s = (level * near).toFixed(2);
      if (s !== lampSaid) { lampSaid = s; bar?.style.setProperty('--lamp', s); }
    }
    for (const r of rooms.values()) {
      if (!r.seen) continue;
      const [ax, ay] = r.at, [lx, ly] = lampAt(r.id);
      const level = r.id === 'noapte' ? Math.min(1, lit4 / 3) : r.id === 'strada' ? 1 : r.st.level, reveal = r.id === 'noapte' || r.id === 'strada' ? 1 : r.st.reveal;
      const reach = reveal * diag * 1.12, band = Math.max(180, diag * 0.17), r0 = Math.max(320, Math.min(innerWidth, innerHeight) * 0.62);
      const light = (x, y) => {
        const d = Math.hypot(x - lx, y - ly);
        return level * smooth(-band, 0, reach - d - band) * (0.60 + 0.40 * (r0 * r0) / (r0 * r0 + d * d));
      };
      if (!(r.wall && r.root.classList.contains('painted'))) r.chars.forEach((c, i) => {
        const v = r.boxes[i] ? light(ax + r.boxes[i][0], ay + r.boxes[i][1]) : 0, s = v.toFixed(2);
        if (r.last[i] !== s) { r.last[i] = s; c.style.setProperty('--l', s); }
      });
      r.lines.forEach((el, i) => { const p = r.lineBoxes[i]; const s = p ? Math.min(1, light(ax + p[0], ay + p[1]) * 1.15).toFixed(2) : ''; if (p && el.lit !== s) { el.lit = s; el.style.setProperty('--l', s); } });
    }
  }
  gsap.ticker.add(paint);

  return {
    rooms, set, touch, measure,
    isOn: (id) => !!rooms.get(id)?.on,
    lit: () => ['salon', 'masa', 'pat', 'citit'].filter((id) => rooms.get(id)?.on),
    setWhere(u) { where = u; touch(); },
    sync() { for (const r of rooms.values()) if (r.id !== 'noapte' && r.id !== 'strada') push(r); }
  };
}
