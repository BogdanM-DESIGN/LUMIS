// The house at dusk: the page works first as HTML over a photograph; the live, relit version loads after and takes over.
import { initRooms } from './rooms.js';
import { initCord } from './cord.js';
import { initWalk } from './walk.js';
import { initDimmer } from './dimmer.js';
import { createPlates, asset } from './plates.js';

const doc = document.documentElement;
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const q = new URLSearchParams(location.search);
const house = { current: null };            // filled when the live pictures are ready; everything else works without it
const small = Math.min(innerWidth, innerHeight) < 600 || (navigator.deviceMemory || 8) <= 4 || !!navigator.connection?.saveData;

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
  el.textContent = n === 4 ? 'Toate cele patru camere sunt aprinse.' : n === 0 ? 'Casa e stinsă. Aprinde o cameră sau toate patru.' : `Ai aprins ${n === 1 ? 'o cameră' : `${n === 2 ? 'două' : 'trei'} camere`} din patru.`;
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
    if (id && id !== 'salon' && id !== 'noapte' && !rooms.isOn(id) && !rooms.rooms.get(id).chosen) {
      idle = setTimeout(() => { if (!rooms.rooms.get(id).chosen) rooms.set(id, true, { from: 'auto' }); }, 1300);
    }
  }
});
document.getElementById('lightAll').addEventListener('click', () => {
  ['salon', 'masa', 'pat', 'citit'].forEach((id, i) => setTimeout(() => rooms.set(id, true, { from: 'button' }), reduce ? 0 : i * 260));
});

const idleTime = () => new Promise((r) => (window.requestIdleCallback ? requestIdleCallback(r, { timeout: 1500 }) : setTimeout(r, 300)));

// No WebGL 2, or it failed: the same walk, with the pictures cross-fading as plain images.
async function startStills(manifest) {
  doc.classList.remove('has-3d');
  doc.classList.add('no-3d');
  const { createStills } = await import('./stills.js');
  house.current = await createStills(document.getElementById('stage'), { manifest });
  house.current.moveTo(walk.u);
  house.current.setDimmer(dimmer.bright, 0);
  rooms.sync();
  cord.wait();
  window.LUMIS = { house: house.current, rooms, walk };
}
async function start() {
  let manifest;
  try { manifest = await fetch(asset('foto/foto.json')).then((r) => r.json()); } catch (e) { console.warn('LUMIS: lipsește lista de fotografii.', e); return; }
  if (q.has('no3d')) { startStills(manifest); return; }
  try {
    const h = await createPlates(document.getElementById('house'), { manifest, reduce, lite: small });
    h.setDimmer(dimmer.bright, -dimmer.warm);
    h.moveTo(walk.u);
    house.current = h;
    h.onFrame(rooms.touch);
    rooms.sync();
    h.render();
    doc.dataset.backend = h.backend;
    doc.classList.add('has-3d');
    cord.wait();
    rooms.touch();
    window.LUMIS = { house: h, rooms, walk };
    document.addEventListener('lumis:lost', () => startStills(manifest), { once: true });
    await idleTime();
    await h.needSwing().catch(() => {});
    await h.preload();
    await idleTime();
    const { initLab } = await import('./lab.js');
    window.LUMIS.lab = await initLab({ house: h, reduce, setStage });
    doc.classList.add('house-ready');
  } catch (e) {
    console.warn('LUMIS: fotografiile vii nu au pornit, rămân imaginile simple.', e);
    startStills(manifest);
  }
}
start();
// the header is bare over the photographs and gets a ground over the text sections
const solids = [...document.querySelectorAll('.solid, .foot')];
const header = () => doc.classList.toggle('over-solid', solids.some((s) => { const r = s.getBoundingClientRect(); return r.top < 60 && r.bottom > 20; }));
addEventListener('scroll', header, { passive: true }); header();
