// Scrolling walks through the house. The page scrolls natively (Lenis only softens a mouse wheel); the camera
// follows with a little weight. Each room holds still while its text is on screen.
import { gsap, ScrollTrigger, Lenis } from '../../vendor/motion.min.js';

const ease = (t) => t * t * (3 - 2 * t);

export function initWalk({ house, rooms, reduce, onRoom = () => {}, setStage }) {
  const scenes = [...document.querySelectorAll('.scene[data-k]')].map((el) => ({ el, k: Number(el.dataset.k), id: el.dataset.room }));
  const cam = { u: 0, p: 0 };
  let stops = [];
  function layout() {
    const vh = innerHeight, y = window.scrollY;
    stops = scenes.map(({ el, k, id }) => {
      const r = el.getBoundingClientRect(), top = r.top + y;
      // the last scene keeps the reading room in view while it slides in, then leaves through the window
      return id === 'noapte' ? { k, from: top + vh * 0.75, to: top + r.height - vh, id } : { k, from: top, to: top + Math.max(0, r.height - vh), id };
    });
    update();
  }
  function goal(y) {
    if (y <= stops[0].to) return stops[0].k;
    for (let i = 0; i < stops.length; i++) {
      const s = stops[i];
      if (y >= s.from && y <= s.to) return s.k;
      const n = stops[i + 1];
      if (n && y > s.to && y < n.from) {
        if (n.id === 'noapte') { const st = n.from - innerHeight * 1.5; return s.k + ease(Math.min(1, Math.max(0, (y - st) / (n.from - st)))) * (n.k - s.k); }
        const t = (y - s.to) / (n.from - s.to);
        return s.k + (s.id === 'strada' ? t : ease(t)) * (n.k - s.k);           // the way in keeps the pace of the hand
      }
    }
    return stops[stops.length - 1].k;
  }
  // how far the visitor is through the stretch of a room: the camera keeps leaning in, very slowly
  const lean = (y) => { const s = stops.find((x) => y >= x.from - 1 && y <= x.to + 1); return s ? (y - s.from) / Math.max(1, s.to - s.from) : null; };
  let shown = -1, rest = 0;
  // standing still on the way in: come to rest on the nearest rendered picture, which is sharp
  function settle() {
    const f = house.current?.flight;
    if (f?.ready) gsap.to(cam, { u: f.rest(goal(window.scrollY)), duration: 0.7, ease: 'power2.out', overwrite: true, onUpdate: apply });
  }
  const apply = () => {
    // back on the street the first room is lit again: the frames of the way in were rendered with its lamp on
    if (cam.u < 0.5 && !rooms.isOn('salon')) rooms.set('salon', true, { quick: true });
    house.current?.moveTo(cam.u, cam.p); rooms.setWhere(cam.u);
  };
  function update() {
    if (!stops.length) return;
    const u = goal(window.scrollY);
    if (reduce) {                       // no flight: fade out, change place, fade in
      const at = Math.round(u);
      if (at !== shown) { shown = at; setStage(false); setTimeout(() => { cam.u = at; apply(); setStage(true); }, 220); }
    } else gsap.to(cam, { u, p: Math.min(1, Math.max(0, lean(window.scrollY) ?? (u > cam.u ? 1 : cam.p))), duration: 0.55, ease: 'power3.out', overwrite: true, onUpdate: apply });
    clearTimeout(rest);
    if (!reduce && u > 0 && u < 1) rest = setTimeout(settle, 240);
    const near = Math.round(u), s = scenes.find((x) => x.k === near && Math.abs(u - near) < 0.12);
    onRoom(s ? s.id : null);
  }
  ScrollTrigger.create({ trigger: document.body, start: 0, end: 'max', onUpdate: update });
  ScrollTrigger.addEventListener('refresh', layout);
  addEventListener('resize', layout);
  // filters, the light lab and late fonts change the height of the page: the rooms after them move
  new ResizeObserver(layout).observe(document.getElementById('main') || document.querySelector('main') || document.body);
  document.fonts?.ready.then(() => ScrollTrigger.refresh());
  layout();
  cam.u = goal(window.scrollY); apply();

  // a mouse wheel moves in steps; soften those. Touch, trackpad momentum, keyboard and dialogs stay native.
  let lenis = null;
  if (!reduce && matchMedia('(hover: hover) and (pointer: fine)').matches) {
    lenis = new Lenis({ lerp: 0.13, wheelMultiplier: 1, smoothWheel: true, syncTouch: false, prevent: (n) => !!n.closest?.('dialog, .menu, .dim-pop') });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add((t) => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);
    new MutationObserver(() => { if (document.querySelector('dialog[open]')) lenis.stop(); else lenis.start(); })
      .observe(document.body, { subtree: true, attributes: true, attributeFilter: ['open'] });
  }
  return { layout, get lenis() { return lenis; }, get u() { return cam.u; } };
}
