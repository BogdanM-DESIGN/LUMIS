// The house at dusk: the page works first as HTML over a rendered picture; the live 3D scene loads after and takes over.
import { initRooms } from './rooms.js';
import { initCord } from './cord.js';
import { initWalk } from './walk.js';
import { initDimmer } from './dimmer.js';
import { createStills } from './stills.js';

const doc = document.documentElement;
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const q = new URLSearchParams(location.search);
const house = { current: null };            // filled when the 3D scene is ready; everything else works without it
const small = Math.min(innerWidth, innerHeight) < 600 || (navigator.deviceMemory || 8) <= 4;

const setStage = (on) => document.getElementById('stage').classList.toggle('dim', !on);
let cord = null, current = null, idle = 0;

const rooms = initRooms({
  house, reduce,
  onChange(id, on) {
    if (id === 'salon') { cord?.sayState(on); doc.classList.toggle('salon-lit', on); }
    count();
  }
});
const count = () => {
  const n = rooms.lit().length, el = document.getElementById('litCount'), all = document.getElementById('lightAll');
  el.textContent = n === 4 ? 'Toate cele patru camere sunt aprinse.' : n === 0 ? 'Casa e stinsă. Aprinde o cameră sau toate patru.' : `Ai aprins ${n === 1 ? 'o cameră' : `${n} camere`} din patru.`;
  all.hidden = n === 4;
  rooms.measure();
};
count();

const dimmer = initDimmer({ onChange: (b, w) => { house.current?.setDimmer(b, w); rooms.touch(); } });
cord = initCord({ house, rooms, reduce });

const walk = initWalk({
  house, rooms, reduce, setStage,
  onRoom(id) {
    if (id === current) return;
    current = id;
    clearTimeout(idle);
    // stay in a room for a moment without touching the switch and its lamp comes on; once lit it stays lit
    if (id && id !== 'salon' && id !== 'afara' && !rooms.isOn(id) && !rooms.rooms.get(id).chosen) {
      idle = setTimeout(() => { if (!rooms.rooms.get(id).chosen) rooms.set(id, true, { from: 'auto' }); }, 1300);
    }
  }
});
document.getElementById('lightAll').addEventListener('click', () => {
  ['salon', 'masa', 'pat', 'citit'].forEach((id, i) => setTimeout(() => rooms.set(id, true, { from: 'button' }), reduce ? 0 : i * 260));
});

const idleTime = () => new Promise((r) => (window.requestIdleCallback ? requestIdleCallback(r, { timeout: 1500 }) : setTimeout(r, 300)));

// no WebGL (or it failed): the same walk with rendered pictures
async function startStills() {
  doc.classList.remove('has-3d');
  doc.classList.add('no-3d');
  house.current = await createStills(document.getElementById('stage'), { asset: (u) => globalThis.LUMIS_FILES?.[u] || u });
  house.current.moveTo(walk.u);
  house.current.setDimmer(dimmer.bright, 0);
  rooms.sync();
  cord.wait();
}
async function start3d() {
  if (q.has('no3d') || !canRender()) { startStills(); return; }
  try {
    const { createHouse, asset } = await import('./house.js');
    const [manifest, cameras] = await Promise.all(['scene/house.json', 'data/scenes.json'].map((u) => fetch(asset(u)).then((r) => r.json())));
    const h = await createHouse(document.getElementById('house'), { manifest, cameras, reduce, lite: small, forceWebGL: q.has('webgl') });
    doc.dataset.backend = h.backend;
    await h.addRoom('salon');
    h.setDimmer(dimmer.bright, -dimmer.warm);
    h.moveTo(walk.u);
    house.current = h;
    h.onFrame(rooms.touch);
    rooms.sync();
    h.invalidate(3);
    await new Promise((r) => { let n = 0; h.tickers.add(function f() { if (++n < 4) return true; h.tickers.delete(f); r(); return false; }); });
    doc.classList.add('has-3d');
    cord.wait();
    rooms.touch();
    window.LUMIS = { house: h, rooms, walk };
    h.enableRays();
    await h.addGarden().catch(() => {});
    const { initLab } = await import('./lab.js');
    initLab({ house: h, reduce, setStage });
    for (const id of ['masa', 'pat', 'citit', 'afara']) {
      await idleTime();
      await h.addRoom(id).catch((e) => console.warn('LUMIS: camera nu s-a încărcat', id, e));
    }
    doc.classList.add('house-ready');
  } catch (e) {
    console.warn('LUMIS: scena 3D nu a pornit, rămân imaginile randate.', e);
    startStills();
  }
}
function canRender() {
  if (navigator.gpu) return true;
  try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; }
}
start3d();
addEventListener('scroll', () => doc.classList.toggle('scrolled', scrollY > innerHeight * 0.3), { passive: true });
