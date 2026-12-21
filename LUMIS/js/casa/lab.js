// The light lab: one limewashed wall, one LUMIS lamp. The patch of light is computed from the lamp's real openings:
// a Sfera is closed on top by its collar, so light leaves through the bottom opening (r 55 mm) and softly through the
// wall of the shade; a table lamp is open on top. A bulb is not a point, so every edge is soft.
import * as T from '../../vendor/engine.min.js';
import { gsap, ScrollTrigger } from '../../vendor/motion.min.js';
import { shadeArrays } from './shades.js';
import { lampCss } from './kelvin.js';
import { BASE_PROFILES } from './bases.js';

const { vec2, vec3, float, uniform, uniformArray, uv, mix, clamp, smoothstep, max, min, dot, normalize, sqrt, pow, abs, positionWorld, normalWorld, cameraPosition, attribute, mx_fractal_noise_float, mx_noise_float } = T.TSL;
const GRID = { nth: 400, nz: 88, ni: 8, tiles: 1 };
const deg = Math.PI / 180;

export const LAMPS = [
  { id: 'twist', name: 'Sfera Twist', form: 'sfera', parts: [['twist', 0, 0]], wall: [0.030, 0.112, 0.074], open: { pendant: 'sfera', shades: 'twist' } },
  { id: 'ribbed', name: 'Sfera Ribbed', form: 'sfera', parts: [['ribbed', 0, 0]], wall: [0.030, 0.112, 0.074], open: { pendant: 'sfera', shades: 'ribbed' } },
  { id: 'wave', name: 'Sfera Wave', form: 'sfera', parts: [['wave', 0, 0]], wall: [0.030, 0.112, 0.074], open: { pendant: 'sfera', shades: 'wave' } },
  { id: 'trio', name: 'Trio', form: 'sfera', parts: [['ribbed', -0.066, 0], ['twist', 0.066, 0.23], ['wave', 0, 0.46]], wall: [0.44, 0.20, 0.030], open: { pendant: 'trio', shades: 'ribbed,twist,wave' } },
  { id: 'm-twist', name: 'Lampa Twist', form: 'masa', parts: [['twist', 0, 0]], wall: [0.165, 0.030, 0.026], open: { lamp: 'twist' } },
  { id: 'm-ribbed', name: 'Lampa Ribbed', form: 'masa', parts: [['ribbed', 0, 0]], wall: [0.165, 0.030, 0.026], open: { lamp: 'ribbed' } }
];

export function initLab({ house, reduce, setStage }) {
  const section = document.getElementById('lumina'), box = document.getElementById('labView');
  const $ = (id) => document.getElementById(id);
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(30, 1, 0.05, 30);
  const OFF = 0.30;                                   // the lamp hangs 30 cm in front of the wall
  const u = {
    I: uniform(1), tint: uniform(new T.Color(1, 0.8, 0.6)), wall: uniform(new T.Color(...LAMPS[0].wall)), kind: uniform(0), size: uniform(1),
    at: uniformArray([new T.Vector3(0, 0, OFF), new T.Vector3(0, 0, OFF), new T.Vector3(0, 0, OFF)]), on: uniformArray([1, 0, 0])
  };

  // light that reaches a point P with normal N from the three possible lamps
  const reach = (P, N, table) => {
    let sum = float(0);
    for (let i = 0; i < 3; i++) {
      const d = u.at.element(i).sub(P), d2 = max(dot(d, d), 0.006), dn = d.div(sqrt(d2));
      const nl = clamp(dot(N, dn), 0, 1);
      const down = smoothstep(Math.cos(46 * deg), Math.cos(16 * deg), dn.y);             // bottom opening of a Sfera
      const up = smoothstep(Math.cos(40 * deg), Math.cos(15 * deg), dn.y.negate());      // open top of a table lamp
      const beam = mix(down, up, table).mul(2.4);
      sum = sum.add(nl.div(d2.add(0.012)).mul(beam.add(0.34)).mul(u.on.element(i)));
    }
    return sum;
  };

  /* wall */
  const wallMat = new T.MeshBasicNodeMaterial();
  const P = positionWorld, sweep = mx_noise_float(P.mul(1.7)).mul(0.55), cloud = mx_fractal_noise_float(P.mul(vec3(3.1, 2.5, 1)).add(vec3(3.1, sweep, 0)), 7, 2.05, 0.62), fine = mx_noise_float(P.mul(60));
  const albedo = vec3(u.wall).mul(cloud.mul(0.30).add(1)).mul(fine.mul(0.05).add(1));
  const bumpN = normalize(vec3(mx_noise_float(P.mul(13)).mul(0.09), mx_noise_float(P.mul(13).add(17)).mul(0.09), 1));
  const dusk = vec3(0.10, 0.145, 0.33).mul(smoothstep(-2.4, 2.2, P.x.negate().add(P.y.mul(0.4))).mul(0.8).add(0.25));
  wallMat.colorNode = albedo.mul(dusk.add(vec3(u.tint).mul(u.I).mul(reach(P, bumpN, u.kind)).mul(0.42)));
  scene.add(new T.Mesh(new T.PlaneGeometry(9, 6), wallMat));

  /* a small walnut shelf for the table lamps */
  const shelfMat = new T.MeshBasicNodeMaterial();
  const grain = mx_fractal_noise_float(P.mul(vec3(1.4, 26, 26)), 4, 2, 0.5);
  shelfMat.colorNode = mix(vec3(0.075, 0.038, 0.022), vec3(0.235, 0.125, 0.066), clamp(grain.mul(0.7).add(0.5), 0, 1))
    .mul(vec3(0.09, 0.12, 0.24).add(vec3(u.tint).mul(u.I).mul(reach(P, normalWorld, u.kind)).mul(0.5)));
  const shelf = new T.Mesh(new T.BufferGeometry(), shelfMat);
  { // a plank with a softened front edge
    const w = 0.34, d = 0.46, t = 0.028, r = 0.006, pts = [[0, 0], [d - r, 0], [d - r * 0.3, -r * 0.3], [d, -r], [d, -t + r], [d - r * 0.3, -t + r * 0.3], [d - r, -t], [0, -t]];
    const pos = [], nor = [], idx = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const [z0, y0] = pts[i], [z1, y1] = pts[i + 1], l = Math.hypot(z1 - z0, y1 - y0), n = [0, (z1 - z0) / l, -(y1 - y0) / l], b = pos.length / 3;
      pos.push(-w, y0, z0, w, y0, z0, w, y1, z1, -w, y1, z1); for (let k = 0; k < 4; k++) nor.push(...n); idx.push(b, b + 2, b + 1, b, b + 3, b + 2);
    }
    shelf.geometry.setAttribute('position', new T.BufferAttribute(new Float32Array(pos), 3));
    shelf.geometry.setAttribute('normal', new T.BufferAttribute(new Float32Array(nor), 3));
    shelf.geometry.setIndex(idx); shelfMat.side = T.DoubleSide;
  }

  /* lamps */
  const rib = attribute('rib', 'float'), v = uv().y;            // v: 0 at the top of the shade, 0.75 at its bottom, then the inside
  const view = normalize(cameraPosition.sub(P)), facing = clamp(abs(dot(normalWorld, view)), 0, 1);
  const inside = smoothstep(0.752, 0.757, v);
  const profile = mix(float(0.62), float(1.25), smoothstep(0.05, 0.72, v)).mul(facing.mul(0.35).add(0.68)).mul(rib.mul(0.55).add(0.66));
  const shadeMat = new T.MeshBasicNodeMaterial({ side: T.DoubleSide });
  shadeMat.colorNode = vec3(0.86, 0.84, 0.80).mul(vec3(0.07, 0.095, 0.2).mul(normalWorld.x.negate().mul(0.45).add(0.75)).mul(rib.mul(0.5).add(0.7)))
    .add(vec3(u.tint).mul(u.I).mul(mix(profile.mul(1.15), float(3.4), inside)));
  const brass = new T.MeshBasicNodeMaterial();
  brass.colorNode = vec3(0.80, 0.58, 0.29).mul(vec3(0.05, 0.065, 0.12).add(pow(clamp(normalWorld.y.mul(0.5).add(0.6), 0, 1), 3).mul(0.12)).add(vec3(u.tint).mul(u.I).mul(facing.oneMinus().mul(0.9).add(0.25))));
  const dark = new T.MeshBasicNodeMaterial();
  dark.colorNode = vec3(0.02, 0.019, 0.018).mul(vec3(0.6, 0.75, 1.3).add(vec3(u.tint).mul(u.I).mul(facing.mul(2))));
  const clay = new T.MeshBasicNodeMaterial();
  clay.colorNode = vec3(0.07, 0.07, 0.074).mul(vec3(0.25, 0.32, 0.6).mul(normalWorld.x.negate().mul(0.4).add(0.8)).add(vec3(u.tint).mul(u.I).mul(clamp(normalWorld.y, 0, 1).mul(1.6).add(0.12))));

  const lathe = (pts, n = 96) => new T.LatheGeometry(pts.map(([x, y]) => new T.Vector2(x, y)), n);
  const rig = new T.Group(), cache = {};
  scene.add(rig);
  function build(L) {
    if (cache[L.id]) return cache[L.id];
    const g = new T.Group(); g.userData.bulbs = [];
    for (const [kind, x, y] of L.parts) {
      const item = L.form === 'sfera' ? { type: 'sfera', kind, size: 'm' } : { type: 'masa', kind };
      const a = shadeArrays(item, GRID), geo = new T.BufferGeometry();
      for (const [k, n] of [['position', 3], ['normal', 3], ['uv', 2], ['rib', 1]]) geo.setAttribute(k, new T.BufferAttribute(a[k], n));
      geo.setIndex(new T.BufferAttribute(a.index, 1));
      const m = new T.Mesh(geo, shadeMat); m.position.set(x, y, 0); m.rotation.y = 0.5; g.add(m);
      if (L.form === 'sfera') {
        const h = 0.1689;
        const collar = new T.Mesh(lathe([[0.021, 0], [0.0535, 0], [0.0535, 0.0038], [0.0523, 0.005], [0.021, 0.005]]), brass); collar.position.set(x, y + h, 0);
        const socket = new T.Mesh(lathe([[0, -0.055], [0.0205, -0.055], [0.0205, 0.040], [0.0165, 0.045], [0, 0.045]], 40), dark); socket.position.set(x, y + h + 0.012, 0);
        const cable = new T.Mesh(new T.CylinderGeometry(0.0031, 0.0031, 5, 10), dark); cable.position.set(x, y + h + 0.055 + 2.5, 0);
        g.add(collar, socket, cable);
        g.userData.bulbs.push([x, y + h * 0.5]);
      } else {
        const base = new T.Mesh(lathe(BASE_PROFILES.galet, 128), clay), ring = new T.Mesh(lathe([[0.050, 0.0354], [0.0573, 0.0354], [0.0573, 0.0391], [0.050, 0.0391]], 128), brass);
        g.add(base, ring);
        g.userData.bulbs.push([x, y + 0.12]);
      }
    }
    if (L.form === 'masa') g.add(shelf.clone());
    cache[L.id] = g;
    return g;
  }

  let lamp = LAMPS[0], K = 2700, drag = null, inView = false;
  const st = { y: 0.58, level: 1, swing: 0 };
  const span = () => (lamp.id === 'trio' ? [-0.62, 0.02] : lamp.form === 'masa' ? [-0.62, 0.42] : [-0.62, 0.50]);
  function place() {
    const [a, b] = span(), y = a + (b - a) * st.y;
    rig.position.set(shiftX, y, OFF);
    const bulbs = rig.children[0].userData.bulbs;
    for (let i = 0; i < 3; i++) {
      const p = bulbs[i];
      u.on.array[i] = p ? (bulbs.length > 1 ? 0.62 : 1) : 0;
      if (p) u.at.array[i].set(shiftX + p[0], y + p[1], OFF);
    }
    house.invalidate(1);
  }
  function light() {
    u.I.value = st.level;
    u.tint.value.setRGB(...house.warmed(K));
    document.documentElement.style.setProperty('--lab-c', lampCss(K));
    document.documentElement.style.setProperty('--lab', st.level.toFixed(2));
    house.invalidate(1);
  }
  let shiftX = 0;
  const view3 = house.makeView({
    scene, camera,
    resize() {
      const a = innerWidth / innerHeight;
      camera.fov = a < 0.85 ? 34 : 27;
      const d = a < 0.85 ? 3.4 : 3.5;
      // leave room for the controls: beside them on a wide screen, above them on a phone
      const h = 2 * d * Math.tan((camera.fov * Math.PI) / 360), w = h * a;
      shiftX = a < 0.85 ? 0 : w * 0.17;
      camera.position.set(0, a < 0.85 ? -0.30 : 0.02, d + OFF);
      camera.lookAt(0, a < 0.85 ? -0.30 : 0.02, 0);
      if (rig.children[0]) place();
    }
  });

  function choose(id, animate = true) {
    lamp = LAMPS.find((l) => l.id === id) || LAMPS[0];
    const swap = () => {
      rig.clear(); rig.add(build(lamp));
      u.kind.value = lamp.form === 'masa' ? 1 : 0;
      place(); light();
    };
    const to = new T.Color(...lamp.wall);
    if (animate && !reduce) {
      gsap.timeline({ onUpdate: light, overwrite: true }).to(st, { level: 0, duration: 0.18, ease: 'power2.in' }).add(swap)
        .to(st, { level: Number($('labLevel').value) / 100, duration: 0.75, ease: 'power2.out' });
      gsap.to(u.wall.value, { r: to.r, g: to.g, b: to.b, duration: 0.6 });
    } else { u.wall.value.copy(to); swap(); }
    $('labOpen').textContent = lamp.form === 'masa' ? `Personalizează ${lamp.name.replace('Lampa', 'lampa')}` : `Configurează ${lamp.id === 'trio' ? 'lustra Trio' : lamp.name}`;
    $('labPick').querySelectorAll('input').forEach((i) => { i.checked = i.value === lamp.id; });
  }

  /* controls */
  $('labPick').innerHTML = LAMPS.map((l, i) => `<label><input type="radio" name="lab" value="${l.id}"${i ? '' : ' checked'}><span>${l.name}</span></label>`).join('');
  $('labPick').addEventListener('change', (e) => choose(e.target.value));
  const bind = (id, f) => $(id).addEventListener('input', () => f(Number($(id).value)));
  bind('labLevel', (x) => { gsap.killTweensOf(st); st.level = x / 100; $('labLevelOut').textContent = `${x}%`; light(); });
  bind('labK', (x) => { K = x; $('labKOut').textContent = `${x} K`; light(); });
  bind('labY', (x) => { gsap.killTweensOf(st, 'y'); st.y = x / 100; place(); });
  $('labOpen').addEventListener('click', (e) => {
    const b = document.createElement('button');
    if (lamp.open.pendant) { b.dataset.pendant = lamp.open.pendant; b.dataset.shades = lamp.open.shades; } else b.dataset.open = lamp.open.lamp;
    b.hidden = true; e.currentTarget.after(b); b.click(); b.remove(); e.currentTarget.focus();
  });
  // drag the lamp: only a mostly vertical drag that starts near it; anything else still scrolls the page
  const lampPx = () => { const p = rig.children[0].userData.bulbs[0], v3 = new T.Vector3(shiftX + p[0], rig.position.y + p[1], OFF).project(camera); return [(v3.x * 0.5 + 0.5) * innerWidth, (0.5 - v3.y * 0.5) * innerHeight]; };
  const near = (e) => { const [x, y] = lampPx(), r = Math.max(70, innerHeight * 0.13); return Math.abs(e.clientX - x) < r && e.clientY > y - r * (lamp.id === 'trio' ? 3 : 1.2) && e.clientY < y + r * 1.2; };
  box.addEventListener('pointermove', (e) => { if (!drag) box.style.cursor = near(e) ? 'grab' : ''; });
  box.addEventListener('touchstart', (e) => { if (near(e.touches[0])) e.preventDefault(); }, { passive: false });
  box.addEventListener('pointerdown', (e) => {
    if (!near(e)) return;
    drag = { y: e.clientY, at: st.y }; box.setPointerCapture(e.pointerId); box.style.cursor = 'grabbing';
  });
  box.addEventListener('pointermove', (e) => {
    if (!drag) return;
    const d = camera.position.z - OFF, h = 2 * d * Math.tan((camera.fov * Math.PI) / 360), [a, b] = span();
    st.y = Math.min(1, Math.max(0, drag.at - ((e.clientY - drag.y) / innerHeight) * (h / (b - a))));
    $('labY').value = Math.round(st.y * 100);
    place();
  });
  const drop = () => { drag = null; box.style.cursor = ''; };
  box.addEventListener('pointerup', drop); box.addEventListener('pointercancel', drop);

  /* the wall takes the stage while this section fills the window; a short fade hides the change */
  function stage(on) {
    if (on === inView) return;
    inView = on;
    setStage(false);
    setTimeout(() => { house.show(inView ? view3 : null); if (inView) { place(); light(); } setStage(true); }, reduce ? 0 : 200);
  }
  view3.camera.aspect = innerWidth / innerHeight;
  view3.fit();
  choose('twist', false);
  ScrollTrigger.create({ trigger: section, start: 'top 55%', end: 'bottom 45%', onToggle: (self) => stage(self.isActive) });
  ScrollTrigger.refresh();
  section.classList.add('ready');
  return { choose, state: st, view: view3 };
}
