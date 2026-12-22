// The pull cord. Drag it, click it, tap it or press Enter; the cord follows the hand, the lamp sways, the light comes on.
import { gsap, Draggable, InertiaPlugin } from '../../vendor/motion.min.js';

const PULL = 96, TRIGGER = 32, REST_MS = 4000;

export function initCord({ house, rooms, reduce }) {
  const cord = document.querySelector('.cord');
  if (!cord) return;
  const hint = cord.querySelector('.cord-hint');
  const proxy = document.createElement('div');
  proxy.className = 'cord-proxy';
  proxy.setAttribute('aria-hidden', 'true');
  document.body.append(proxy);
  const st = { pull: 0, used: false };
  let last = '';

  const place = () => {
    const h = house.current, k = h?.knobScreen();
    if (k) {
      const m = h.pixelsPerMetre(), y = k.y + st.pull;
      const key = `${k.x.toFixed(1)} ${y.toFixed(1)} ${m.toFixed(1)}`;
      if (key !== last) {
        last = key;
        cord.style.transform = `translate3d(${k.x.toFixed(1)}px, ${y.toFixed(1)}px, 0)`;
        cord.style.setProperty('--m', `${m.toFixed(1)}px`);          // one metre of the room, in pixels
        cord.style.setProperty('--string', `${Math.max(0, y).toFixed(1)}px`);
      }
    }
    cord.classList.toggle('placed', !!k);
    cord.hidden = h ? h.where > 0.10 : false;
  };
  gsap.ticker.add(place);
  const sync = () => {
    st.pull = Number(gsap.getProperty(proxy, 'y')) || 0;
  };
  const back = () => gsap.to(proxy, { y: 0, duration: reduce ? 0.01 : 0.95, ease: 'elastic.out(1, 0.3)', onUpdate: sync, overwrite: true });
  function toggle(v = 0.34) {
    st.used = true;
    rooms.rooms.get('salon').chosen = true;
    const on = !rooms.isOn('salon');
    rooms.set('salon', on, { from: 'cord' });
    house.current?.kick(on ? v : v * 0.7);
  }
  function tug() {
    st.used = true;
    if (reduce) { toggle(); return; }
    gsap.timeline({ onUpdate: sync, overwrite: true })
      .to(proxy, { y: TRIGGER + 14, duration: 0.17, ease: 'power2.out' })
      .add(() => toggle(0.26))
      .add(back);
  }
  Draggable.create(proxy, {
    trigger: cord, type: 'y', bounds: { minY: 0, maxY: PULL }, edgeResistance: 0.85, minimumMovement: 4, inertia: false,
    onPress() { st.used = true; gsap.killTweensOf(proxy); InertiaPlugin.track(proxy, 'y'); },
    onDrag: sync,
    onDragEnd() {
      const speed = Math.abs(InertiaPlugin.getVelocity(proxy, 'y') || 0);
      if (st.pull > TRIGGER) toggle(Math.min(0.6, 0.24 + speed / 2600 + st.pull / 420));
      back();
    },
    onClick: tug
  });
  cord.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); if (!e.repeat) tug(); } });

  const sayState = (on) => {
    cord.setAttribute('aria-pressed', String(on));
    cord.setAttribute('aria-label', on ? 'Stinge lampa' : 'Aprinde lampa');
    hint.classList.toggle('done', on || st.used);
  };
  // nobody touches the cord for four seconds: the lamp comes on by itself, once
  const wait = () => setTimeout(() => { if (!st.used && !rooms.isOn('salon') && window.scrollY < innerHeight * 0.6) { rooms.set('salon', true, { from: 'auto' }); house.current?.kick(0.10); } }, REST_MS);
  return { sayState, wait };
}
