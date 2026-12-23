// The light lab: a photographed plaster wall and six LUMIS lamps, each cut out from its own photograph, each with a
// picture of the light it throws on that wall (rendered from the real shade, tools/blender/strat.py). Move the lamp and
// its light moves with it; dim it, warm it. Same film curve as the room photographs.
import { gsap, ScrollTrigger } from '../../vendor/motion.min.js';
import { lampCss, lampColour } from './kelvin.js';

const linear = (h) => [1, 3, 5].map((i) => { const c = parseInt(h.slice(i, i + 2), 16) / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
const GREEN = '#36554A', OCHRE = '#9C7A43', OXBLOOD = '#5E3833', BLUE = '#2F4A6B';
export const LAMPS = [
  { id: 'twist', name: 'Sfera Twist', wall: GREEN, open: { pendant: 'sfera', shades: 'twist' } },
  { id: 'ribbed', name: 'Sfera Ribbed', wall: OXBLOOD, open: { pendant: 'sfera', shades: 'ribbed' } },
  { id: 'wave', name: 'Sfera Wave', wall: BLUE, open: { pendant: 'sfera', shades: 'wave' } },
  { id: 'trio', name: 'Trio', wall: OCHRE, open: { pendant: 'trio', shades: 'ribbed,twist,wave' } },
  { id: 'm-twist', name: 'Lampa Twist', wall: OXBLOOD, open: { lamp: 'twist' }, table: true },
  { id: 'm-ribbed', name: 'Lampa Ribbed', wall: GREEN, open: { lamp: 'ribbed' }, table: true }
];

const VERT = `#version 300 es
in vec2 a; out vec2 p; void main(){ p = a; gl_Position = vec4(a, 0., 1.); }`;
const FRAG = `#version 300 es
precision highp float;
in vec2 p; out vec4 o;
uniform sampler2D wallT, lightT, sOff, sOn;
uniform vec2 view, at, size;      // metres: the window, the lamp, the picture of its light
uniform vec3 box, wall, L;        // cut-out: width, height, part below the lamp's origin; paint; lamp light
uniform float peak, table, evening;
const mat3 IN = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
const mat3 BACK = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
const vec3 Y = vec3(.2126, .7152, .0722), WARM = vec3(1., .67, .37);   // WARM: a 2700 K lamp, as in foto.py
vec3 film(vec3 x){                // the same curve as developare.py
  x = max(IN * x, 1e-10);
  x = clamp((log2(x) + 12.47393) / 16.5, 0., 1.);
  vec3 x2 = x * x, x4 = x2 * x2;
  vec3 y = 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232;
  y = pow(max(y, 0.), vec3(1.12));
  y = mix(vec3(dot(y, Y)), y, 1.16);
  y = pow(max(BACK * y, 0.), vec3(2.2));
  float s = pow(clamp(1. - dot(y, Y) / .18, 0., 1.), 2.);
  return clamp(y * (1. + s * vec3(-.05, 0., .05)) + s * vec3(.0006, .0010, .0017), 0., 1.);
}
void main(){
  vec2 m = p * .5 * view;
  float rel = texture(wallT, m / vec2(3.2, -1.8) + .5).r * 2.;
  vec2 q = (m - at) / size; q.y = -q.y;
  float e = texture(lightT, clamp(q + .5, .002, .998)).r; e *= e * peak;
  vec3 dusk = vec3(.055, .090, .190) * evening * (.35 + .75 * smoothstep(-1.9, 1.7, -m.x + m.y * .5));
  vec3 c = wall * rel * (dusk * 1.5 + L * WARM * e * 7.);
  float r = length(m - at - vec2(0., table > .5 ? .12 : .085));
  c += L * WARM * (.022 * exp(-r * 5.5) + .050 * exp(-r * 20.));             // glare in the lens
  c *= 1. / pow(1. + .30 * dot(p, p), 2.);
  c = film(c);
  vec2 s = vec2((m.x - at.x) / box.x + .5, 1. - (m.y - at.y + box.z) / box.y);
  if (table < .5) s.y = max(s.y, .012);                                // the cord goes on up to the ceiling
  if (s.x > 0. && s.x < 1. && s.y > 0. && s.y < 1.) {
    vec4 a = texture(sOff, s, -.8), b = texture(sOn, s, -.8);
    vec3 d = b.rgb - a.rgb;
    vec3 k = max(a.rgb * (.6 + .4 * evening) + min(d, 0.) * min(L.r, 1.) + max(d, 0.) * L, 0.);
    c = mix(c, min(k, 1.), a.a);
  }
  c = mix(c * 12.92, 1.055 * pow(max(c, 1e-6), vec3(1. / 2.4)) - .055, step(.0031308, c));
  o = vec4(c + (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - .5) / 150., 1.);
}`;

export async function initLab({ house, reduce, setStage }) {
  const section = document.getElementById('lumina'), box = document.getElementById('labView');
  const $ = (id) => document.getElementById(id);
  const gl = house.gl, info = house.manifest.lab;
  if (!gl || !info) return null;
  const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); return x; };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG)); gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  const U = new Proxy({}, { get: (c, k) => (c[k] ??= gl.getUniformLocation(prog, k)) });
  const quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);

  const loaded = {};
  const plaster = house.load('foto/lab-perete.webp', { srgb: false });
  const need = (id) => (loaded[id] ||= Promise.all([
    house.load(`foto/lab-${id}-stins.webp`), house.load(`foto/lab-${id}-aprins.webp`), house.load(`foto/lab-${id}-lumina.webp`, { srgb: false, mips: false })]));

  let lamp = LAMPS[0], tex = null, wallT = null, K = 2700, drag = null, inView = false, shiftX = 0, view = [3, 2];
  const paint = linear(lamp.wall);
  const st = { y: 0.58, level: 1 };
  const wide = () => innerWidth / innerHeight > 0.85;
  function frame() {
    const a = innerWidth / innerHeight;
    view = a > 0.85 ? [Math.max(2.5, 1.55 * a), Math.max(2.5, 1.55 * a) / a] : [2.15 * a, 2.15];
    shiftX = a > 0.85 ? view[0] * 0.17 : 0;                    // leave room for the controls
  }
  const span = () => {
    const h = view[1] / 2, low = wide() ? -h + 0.24 : -h * 0.30, b = info[lamp.id].box;
    return [low, lamp.table ? h - 0.45 : lamp.id === 'trio' ? h - 0.80 : h - 0.34, b];
  };
  const pos = () => { const [a, b] = span(); return [shiftX, a + (b - a) * st.y]; };

  function draw() {
    if (!tex || !wallT) return;
    const m = info[lamp.id], [x, y] = pos(), c = lampColour(Math.min(6500, Math.max(1500, K))), w = house.warmed(K), ref = lampColour(2700);
    const lum = (v) => 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2], k = (lum(ref) / lum(w)) * st.level * house.bright;
    gl.useProgram(prog); gl.viewport(0, 0, house.canvas.width, house.canvas.height);
    [wallT, tex[2], tex[0], tex[1]].forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); });
    gl.uniform1i(U.wallT, 0); gl.uniform1i(U.lightT, 1); gl.uniform1i(U.sOff, 2); gl.uniform1i(U.sOn, 3);
    gl.uniform2f(U.view, ...view); gl.uniform2f(U.at, x, y); gl.uniform2f(U.size, ...m.light);
    gl.uniform3f(U.box, ...m.box); gl.uniform3f(U.wall, ...paint);
    gl.uniform3f(U.L, ...w.map((v, i) => (v / ref[i]) * k));
    gl.uniform1f(U.peak, m.peak); gl.uniform1f(U.table, lamp.table ? 1 : 0); gl.uniform1f(U.evening, 0.72 + 0.28 * Math.min(1.1, house.bright));
    const loc = gl.getAttribLocation(prog, 'a');
    gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    return c;
  }
  const again = () => { if (inView) house.invalidate(1); };
  function light() {
    document.documentElement.style.setProperty('--lab-c', lampCss(K));
    document.documentElement.style.setProperty('--lab', st.level.toFixed(2));
    again();
  }

  async function choose(id, animate = true) {
    lamp = LAMPS.find((l) => l.id === id) || LAMPS[0];
    const mine = lamp;
    $('labOpen').textContent = lamp.table ? `Personalizează ${lamp.name.replace('Lampa', 'lampa')}` : `Configurează ${lamp.id === 'trio' ? 'lustra Trio' : lamp.name}`;
    $('labPick').querySelectorAll('input').forEach((i) => { i.checked = i.value === lamp.id; });
    const to = linear(lamp.wall), level = Number($('labLevel').value) / 100;
    const ready = need(id);
    if (animate && !reduce) {
      await Promise.all([ready, new Promise((r) => gsap.to(st, { level: 0, duration: 0.18, ease: 'power2.in', overwrite: true, onUpdate: light, onComplete: r }))]);
      if (mine !== lamp) return;
      tex = await ready;
      gsap.to(st, { level, duration: 0.75, ease: 'power2.out', overwrite: true, onUpdate: light });
      gsap.to(paint, { 0: to[0], 1: to[1], 2: to[2], duration: 0.6, onUpdate: again });
    } else {
      tex = await ready;
      if (mine !== lamp) return;
      to.forEach((v, i) => { paint[i] = v; });
      st.level = level; light();
    }
  }

  /* controls */
  $('labPick').innerHTML = LAMPS.map((l, i) => `<label><input type="radio" name="lab" value="${l.id}"${i ? '' : ' checked'}><span>${l.name}</span></label>`).join('');
  $('labPick').addEventListener('change', (e) => choose(e.target.value));
  const bind = (id, f) => $(id).addEventListener('input', () => f(Number($(id).value)));
  bind('labLevel', (x) => { gsap.killTweensOf(st); st.level = x / 100; $('labLevelOut').textContent = `${x}%`; light(); });
  bind('labK', (x) => { K = x; $('labKOut').textContent = `${x} K`; light(); });
  bind('labY', (x) => { st.y = x / 100; again(); });
  $('labOpen').addEventListener('click', (e) => {
    const b = document.createElement('button');
    if (lamp.open.pendant) { b.dataset.pendant = lamp.open.pendant; b.dataset.shades = lamp.open.shades; } else b.dataset.open = lamp.open.lamp;
    b.hidden = true; e.currentTarget.after(b); b.click(); b.remove(); e.currentTarget.focus();
  });
  // drag the lamp: only a drag that starts on it; anything else still scrolls the page
  const perMetre = () => innerHeight / view[1];
  const lampPx = () => { const [x, y] = pos(); return [innerWidth / 2 + x * perMetre(), innerHeight / 2 - (y + 0.1) * perMetre()]; };
  const near = (e) => { const [x, y] = lampPx(), r = Math.max(56, 0.17 * perMetre()); return Math.abs(e.clientX - x) < r && e.clientY > y - r * (lamp.id === 'trio' ? 4 : 1.2) && e.clientY < y + r * 1.2; };
  box.addEventListener('touchstart', (e) => { if (near(e.touches[0])) e.preventDefault(); }, { passive: false });
  box.addEventListener('pointerdown', (e) => { if (near(e)) { drag = { y: e.clientY, at: st.y }; box.setPointerCapture(e.pointerId); box.style.cursor = 'grabbing'; } });
  box.addEventListener('pointermove', (e) => {
    if (!drag) { box.style.cursor = near(e) ? 'grab' : ''; return; }
    const [a, b] = span();
    st.y = Math.min(1, Math.max(0, drag.at - (e.clientY - drag.y) / perMetre() / (b - a)));
    $('labY').value = Math.round(st.y * 100);
    again();
  });
  const drop = () => { drag = null; box.style.cursor = ''; };
  box.addEventListener('pointerup', drop); box.addEventListener('pointercancel', drop);

  /* the wall takes the stage while this section fills the window; a short fade hides the change */
  function stage(on) {
    if (on === inView) return;
    inView = on;
    setStage(false);
    setTimeout(() => { house.show(inView ? draw : null); if (inView) light(); setStage(true); }, reduce ? 0 : 200);
  }
  frame();
  addEventListener('resize', () => { frame(); again(); });
  [wallT] = await Promise.all([plaster, choose('twist', false)]);
  ScrollTrigger.create({ trigger: section, start: 'top 55%', end: 'bottom 45%', onToggle: (self) => stage(self.isActive) });
  ScrollTrigger.refresh();
  section.classList.add('ready');
  // the others in the background, so that a change is immediate
  (async () => { for (const l of LAMPS.slice(1)) await need(l.id).catch(() => {}); })();
  return { choose, state: st };
}
