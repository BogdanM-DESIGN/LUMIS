// The house without WebGL: the same rooms as rendered pictures, one unlit and one lit, cross-faded by the same
// switches. Offers the few calls of house.js that the page uses, so the cord, the rooms and the dimmer need no
// special cases. The lamp and cord positions were noted when the pictures were made (scene/posters.json).
const K = { salon: 0, masa: 1, pat: 2, citit: 3, afara: 4 };
const SIZE = { landscape: [1920, 1200], portrait: [1080, 2340], ultrawide: [2560, 1080] };
const shape = () => { const a = innerWidth / innerHeight; return a <= 17 / 20 ? 'portrait' : a >= 2 ? 'ultrawide' : 'landscape'; };

export async function createStills(stage, { asset = (u) => u } = {}) {
  const spots = await fetch(asset('scene/posters.json')).then((r) => r.json()).catch(() => ({}));
  const rooms = {}, level = { salon: 0, masa: 0, pat: 0, citit: 0 };
  let where = 0, now = null;

  const picture = (id, state) => {
    const p = document.createElement('picture');
    p.className = `poster still still-${state}`;
    for (const [name, media] of [['portrait', '(max-aspect-ratio: 17/20)'], ['ultrawide', '(min-aspect-ratio: 2/1)']]) {
      const s = document.createElement('source');
      s.media = media; s.srcset = asset(`scene/poster-${id}-${name}-${state}.webp`);
      p.append(s);
    }
    const img = document.createElement('img');
    img.alt = ''; img.decoding = 'async'; img.src = asset(`scene/poster-${id}-landscape-${state}.webp`);
    p.append(img);
    return p;
  };
  function room(id) {
    if (rooms[id]) return rooms[id];
    const el = document.createElement('div');
    el.className = 'still-room';
    const on = picture(id, 'on');
    el.append(picture(id, 'off'), on);
    stage.querySelector('.house').before(el);
    return (rooms[id] = { el, on });
  }
  function light() {
    for (const id in rooms) {
      const v = id === 'afara' ? Object.values(level).reduce((a, b) => a + b, 0) / 4 : level[id];
      rooms[id].on.style.opacity = v.toFixed(3);
    }
  }
  function moveTo(u) {
    where = u;
    const id = Object.keys(K)[Math.min(4, Math.max(0, Math.round(u)))];
    if (id !== now) {
      now = id;
      room(id); light();
      for (const r in rooms) rooms[r].el.classList.toggle('now', r === id);
      const next = Object.keys(K)[K[id] + 1];
      if (next) setTimeout(() => { room(next); light(); }, 600);     // so the next picture is there in time
    }
  }
  // the pictures cover the window; find the same point after the crop
  const at = (kind, id) => {
    const name = shape(), p = spots[id]?.[name]?.[kind], [w, h] = SIZE[name];
    if (!p) return null;
    const s = Math.max(innerWidth / w, innerHeight / h);
    return { x: innerWidth / 2 + (p[0] - 0.5) * w * s, y: innerHeight / 2 + (p[1] - 0.5) * h * s, ahead: true };
  };
  moveTo(0);
  return {
    get where() { return where; },
    moveTo,
    setLamp(id, { level: v = 0 } = {}) { if (id in level) { level[id] = v; light(); } },
    setDimmer(b) { stage.style.setProperty('--stills', Math.min(1.15, 0.55 + 0.45 * b).toFixed(3)); },
    lampScreen: (id) => at('lamp', id),
    knobScreen: () => (where < 0.5 ? at('knob', 'salon') : null),
    pullCord() {}, kick() {}, metresPerPixel: () => 0.002
  };
}
