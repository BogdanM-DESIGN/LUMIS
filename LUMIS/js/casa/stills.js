// The rooms without WebGL: the same photographs, one unlit and one lit, cross-faded by the same switches.
// Offers the few calls of plates.js that the page uses, so the cord, the rooms and the dimmer need no special cases.
import { ROOMS, asset, shapeOf } from './plates.js';

export async function createStills(stage, { manifest }) {
  const rooms = {}, level = { salon: 0, masa: 0, pat: 0, citit: 0 };
  let where = 0, now = null;

  const picture = (id, state) => {
    const p = document.createElement('picture');
    p.className = `poster still still-${state}`;
    const set = (shape, ext) => manifest[id][shape].widths.map((w) => `${asset(`foto/${id}-${shape}-${state}-${w}.${ext}`)} ${w}w`).join(', ');
    if (!globalThis.LUMIS_FILES) for (const [shape, ext] of [['portrait', 'avif'], ['portrait', 'webp'], ['landscape', 'avif']]) {
      const s = document.createElement('source');
      if (shape === 'portrait') s.media = '(max-aspect-ratio: 17/20)';
      s.type = `image/${ext}`; s.sizes = '100vw'; s.srcset = set(shape, ext);
      p.append(s);
    }
    const img = document.createElement('img');
    const f = (manifest[id][shapeOf()].focus || [0.6, 0.35]).map((v) => `${v * 100}%`);
    img.alt = ''; img.decoding = 'async'; img.style.objectPosition = f.join(' ');
    img.src = asset(`foto/${id}-landscape-${state}-1280.webp`);
    p.append(img);
    return p;
  };
  function room(id) {
    if (rooms[id]) return rooms[id];
    const el = document.createElement('div');
    el.className = 'still-room';
    const on = picture(id, 'aprins');
    el.append(picture(id, 'stins'), on);
    stage.querySelector('.house').before(el);
    return (rooms[id] = { el, on });
  }
  function light() {
    for (const id in rooms) {
      const v = id === 'noapte' ? Object.values(level).reduce((a, b) => a + b, 0) / 4 : level[id];
      rooms[id].on.style.opacity = v.toFixed(3);
    }
  }
  function moveTo(u) {
    where = u;
    const i = Math.min(4, Math.max(0, Math.round(u))), id = ROOMS[i];
    if (id === now) return;
    now = id;
    room(id); light();
    for (const r in rooms) rooms[r].el.classList.toggle('now', r === id);
    if (ROOMS[i + 1]) setTimeout(() => { room(ROOMS[i + 1]); light(); }, 600);     // so the next picture is there in time
  }
  // the pictures cover the window; find the same point after the crop
  const at = (name, id) => {
    const e = manifest[id]?.[shapeOf()], p = e?.spots?.[name];
    if (!p) return null;
    const s = Math.max(innerWidth / e.w, innerHeight / e.h), f = e.focus || [0.6, 0.35];
    return { x: p[0] * e.w * s + (innerWidth - e.w * s) * f[0], y: p[1] * e.h * s + (innerHeight - e.h * s) * f[1], ahead: true };
  };
  moveTo(0);
  return {
    get where() { return where; }, moveTo,
    setLamp(id, { level: v = 0 } = {}) { if (id in level) { level[id] = v; light(); } },
    setDimmer(b) { stage.style.setProperty('--stills', Math.min(1.12, 0.55 + 0.45 * b).toFixed(3)); },
    lampScreen: (id) => at('lamp', id),
    knobScreen: () => (where < 0.5 ? at('knob', 'salon') : null),
    pixelsPerMetre: () => { const e = manifest.salon[shapeOf()]; return (e.ppm || 0.5) * e.w * Math.max(innerWidth / e.w, innerHeight / e.h); },
    kick() {}
  };
}
