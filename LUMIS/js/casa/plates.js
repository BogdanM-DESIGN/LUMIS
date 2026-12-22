// The rooms are photographs (rendered, see tools/blender/foto.py): each one twice from the same camera, lamp off and
// lamp on. This small WebGL 2 programme relights them: the difference between the two pictures IS the light of the
// lamp, so it can be dimmed and warmed for real. A depth map lets the camera lean into the room while you scroll.
// No library, one draw call, and nothing is drawn while nothing changes.
import { lampColour } from './kelvin.js';

export const ROOMS = ['salon', 'masa', 'pat', 'citit', 'noapte'];
const LAMPS = ROOMS.slice(0, 4);
const WARM = 2700, REF = lampColour(WARM);

export const shapeOf = (a = innerWidth / innerHeight) => (a <= 17 / 20 ? 'portrait' : 'landscape');
export const asset = (url) => globalThis.LUMIS_FILES?.[url] || url;

/** Which file fits this window: never larger than needed, never enlarged on purpose. */
export function pick(entry, dpr = Math.min(devicePixelRatio || 1, 2)) {
  const s = Math.max(innerWidth / entry.w, innerHeight / entry.h) * entry.w * dpr;
  return [...entry.widths].sort((a, b) => a - b).find((w) => w >= s * 0.92) || Math.max(...entry.widths);
}
let avif = null;
export const canAvif = () => (avif ||= new Promise((r) => {
  const i = new Image();
  i.onload = () => r(i.width > 0); i.onerror = () => r(false);
  i.src = 'data:image/avif;base64,AAAAIGZ0eXBhdmlmAAAAAGF2aWZtaWYxbWlhZk1BMUIAAADybWV0YQAAAAAAAAAoaGRscgAAAAAAAAAAcGljdAAAAAAAAAAAAAAAAGxpYmF2aWYAAAAADnBpdG0AAAAAAAEAAAAeaWxvYwAAAABEAAABAAEAAAABAAABGgAAAB0AAAAoaWluZgAAAAAAAQAAABppbmZlAgAAAAABAABhdjAxQ29sb3IAAAAAamlwcnAAAABLaXBjbwAAABRpc3BlAAAAAAAAAAIAAAACAAAAEHBpeGkAAAAAAwgICAAAAAxhdjFDgQ0MAAAAABNjb2xybmNseAACAAIAAYAAAAAXaXBtYQAAAAAAAAABAAEEAQKDBAAAACVtZGF0EgAKCBgANogQEAwgMg8f8D///8WfhwB8+ErK42A=';
}));

const VERT = `#version 300 es
in vec2 a; out vec2 p; void main(){ p = a * .5 + .5; p.y = 1. - p.y; gl_Position = vec4(a, 0., 1.); }`;

const FRAG = `#version 300 es
precision highp float;
in vec2 p; out vec4 o;
uniform sampler2D aOff, aOn, aDep, bOff, bOn, bDep, m1, m2, pOff, pOn, sOff, sOn, halo;
uniform vec4 aWin, bWin;          // screen -> picture: scale, offset
uniform vec4 aCam, bCam;          // zoom, centre x, centre y, depth
uniform vec3 aL, bL[4];           // lamp light: level x colour
uniform float bMask, mixAB, evening, seed;
uniform vec4 swing;               // angle, on/off, pivot x, pivot y
uniform vec4 reg;                 // the region around the hanging lamp: x0, y0, w, h
uniform float aspect;
uniform vec4 iris;                // how one room gives way to the next, on the screen: centre, then radius and softness, or half a window
uniform vec4 pane;                // the room seen through that window: its point in the middle, its scale, how far it has faded
uniform vec2 way;                 // 0 fade, 1 the next lamp uncovers its room, 2 out through the window; width / height of the screen

vec2 cam(vec2 q, vec4 c, sampler2D dep){
  vec2 u = c.yz + (q - c.yz) / c.x;
  // nearer things move more than the wall behind them: two steps are enough for such small moves
  float d = texture(dep, u).r;
  u = c.yz + (q - c.yz) / (c.x * (1. + c.w * (d - .35)));
  d = texture(dep, u).r;
  return c.yz + (q - c.yz) / (c.x * (1. + c.w * (d - .35)));
}
vec3 light(vec3 off, vec3 on, vec3 L){
  vec3 d = on - off;
  return max(off * evening + min(d, 0.) * min(L.r, 1.) + max(d, 0.) * L, 0.);
}
void main(){
  vec2 pa = way.x > 1.5 ? pane.xy + (p - iris.xy) / pane.z : p;
  vec2 qa = pa * aWin.xy + aWin.zw, ua = cam(qa, aCam, aDep);
  vec3 off = texture(aOff, ua, -.5).rgb, on = texture(aOn, ua, -.5).rgb;
  vec3 c;
  if (swing.y > .5) {
    // the lamp hangs as its own cut-out over the same picture photographed without it
    vec2 r = (ua - reg.xy) / reg.zw;
    vec2 e = smoothstep(vec2(0.), vec2(.06), r) * smoothstep(vec2(0.), vec2(.06), 1. - r);
    float in_ = r.y < .5 ? e.x * step(0., r.x) * step(r.x, 1.) : e.x * e.y;
    off = mix(off, texture(pOff, r).rgb, in_); on = mix(on, texture(pOn, r).rgb, in_);
    c = light(off, on, aL * (1. + swing.x * 2.2 * (ua.x - swing.z)));
    vec2 v = (ua - swing.zw) * vec2(aspect, 1.);
    float s = sin(-swing.x), k = cos(swing.x);
    v = vec2(v.x * k - v.y * s, v.x * s + v.y * k) / vec2(aspect, 1.) + swing.zw;
    vec2 t = (v - reg.xy) / reg.zw;
    if (all(greaterThan(t, vec2(0.))) && all(lessThan(t, vec2(1.)))) {
      c += texture(halo, t).rgb * aL;                       // its glare in the lens moves with it
      vec4 a = texture(sOff, t), b = texture(sOn, t);
      c = mix(c, light(a.rgb, b.rgb, aL), a.a);
    }
  } else c = light(off, on, aL);
  if (mixAB > 0.) {
    vec2 ub = cam(p * bWin.xy + bWin.zw, bCam, bDep);
    vec3 bo = texture(bOff, ub, -.5).rgb, bn = texture(bOn, ub, -.5).rgb, L = bL[0];
    if (bMask > .5) {
      vec2 x = texture(m1, ub).rg, y = texture(m2, ub).rg;
      vec4 w = vec4(x, y); w /= max(dot(w, vec4(1.)), .001);
      L = bL[0] * w.x + bL[1] * w.y + bL[2] * w.z + bL[3] * w.w;
    }
    vec3 d = light(bo, bn, L);
    float m = mixAB;
    if (way.x > 1.5) {                // the reading room stays behind its window while the house closes in around it
      vec2 e = smoothstep(iris.zw + .0025, iris.zw - .0025, abs(p - iris.xy));
      m = 1. - e.x * e.y * (1. - pane.w);
    } else if (way.x > .5) m = smoothstep(0., 1., clamp((iris.z - length((p - iris.xy) * vec2(way.y, 1.))) / iris.w, 0., 1.));
    c = mix(c, d, m);
  }
  c = min(c, 1.);
  c = mix(c * 12.92, 1.055 * pow(max(c, 1e-6), vec3(1. / 2.4)) - .055, step(.0031308, c));
  float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233)) + seed) * 43758.5453) - .5;
  o = vec4(c + n / 170., 1.);
}`;

export async function createPlates(canvas, { manifest, reduce = false, lite = false } = {}) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'default' });
  if (!gl) throw new Error('WebGL 2 unavailable');
  const ext = (await canAvif()) ? 'avif' : 'webp';

  /* ---------- programme ---------- */
  const sh = (type, src) => {
    const s = gl.createShader(type);
    gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  const prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
  const u = new Proxy({}, { get: (c, k) => (c[k] ??= gl.getUniformLocation(prog, k)) });
  const quad = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, quad);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const UNITS = ['aOff', 'aOn', 'aDep', 'bOff', 'bOn', 'bDep', 'm1', 'm2', 'pOff', 'pOn', 'sOff', 'sOn', 'halo'];

  function texture(img, { srgb = true, mips = true } = {}) {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    if (mips) gl.generateMipmap(gl.TEXTURE_2D);
    return t;
  }
  const blank = texture(new ImageData(new Uint8ClampedArray([0, 0, 0, 0]), 1, 1), { mips: false });
  const nextFrame = () => new Promise((r) => setTimeout(r, 0));
  async function load(url, o) {
    const img = new Image();
    img.decoding = 'async'; img.src = asset(url);
    await img.decode();
    await nextFrame();
    return texture(img, o);
  }

  /* ---------- pictures ---------- */
  let shape = shapeOf(), where = 0, epoch = 0;
  const plates = {};                                   // id -> { off, on, dep, ... } for the current shape
  const pending = {};
  const file = (id, state, w, e = ext) => `foto/${id}-${shape}-${state}${w ? `-${w}` : ''}.${e}`;
  function need(id) {
    if (plates[id] || pending[id]) return pending[id] || Promise.resolve(plates[id]);
    const e = manifest[id][shape], w = pick(e), mine = epoch;
    return (pending[id] = (async () => {
      const [off, on, dep, m1, m2] = await Promise.all([
        load(file(id, 'stins', w)), load(file(id, 'aprins', w)), load(file(id, 'adancime', 0, 'webp'), { srgb: false, mips: false }),
        id === 'noapte' ? load(file(id, 'camere1', 0, 'webp'), { srgb: false, mips: false }) : null,
        id === 'noapte' ? load(file(id, 'camere2', 0, 'webp'), { srgb: false, mips: false }) : null]);
      delete pending[id];
      if (mine !== epoch) { [off, on, dep, m1, m2].forEach((t) => t && gl.deleteTexture(t)); return null; }
      plates[id] = { id, e, w, off, on, dep, m1, m2 };
      invalidate(2);
      return plates[id];
    })().catch((err) => { delete pending[id]; throw err; }));
  }
  /** The cut-out lamp of the first room, so it can sway when the cord is pulled. */
  async function needSwing() {
    const s = manifest.salon[shape].swing, p = plates.salon;
    if (!s || !p || p.swing || reduce) return;
    const mine = epoch, t = await Promise.all(['fara-stins', 'fara-aprins', 'lampa-stins', 'lampa-aprins', 'halou'].map((k) => load(file('salon', k, 0, 'webp'), { mips: k !== 'halou' })));
    if (mine === epoch) p.swing = { reg: s.region, pivot: s.pivot, t };
  }
  function drop(id) {
    const p = plates[id];
    if (!p) return;
    [p.off, p.on, p.dep, p.m1, p.m2, ...(p.swing?.t || [])].forEach((t) => t && gl.deleteTexture(t));
    delete plates[id];
  }

  /* ---------- window -> picture, like object-fit: cover, keeping the lamp in view ---------- */
  function win(e) {
    const a = innerWidth / innerHeight, b = e.w / e.h, f = e.focus || [0.6, 0.35];
    return a > b ? [1, b / a, 0, (1 - b / a) * f[1]] : [a / b, 1, (1 - a / b) * f[0], 0];
  }
  // Back out of the reading room: its window in the last picture starts as large as the screen and ends where it is.
  // W: the window's middle in the picture; Z: enlargement; T: where W is now; all in picture coordinates.
  function out(p) {
    const e = manifest.noapte[shape], r = e.window || [0.8, 0.6, 0.9, 0.86], w = win(e), s = smooth(1 + p);
    const W = [(r[0] + r[2]) / 2, (r[1] + r[3]) / 2], H = [(r[2] - r[0]) / 2, (r[3] - r[1]) / 2];
    const Z = Math.exp(Math.log(Math.max(w[0] / H[0], w[1] / H[1]) * 0.515) * (1 - s));
    const T = [0, 1].map((i) => {
      const lo = w[2 + i], hi = lo + w[i], t = (lo + hi) / 2 + (W[i] - (lo + hi) / 2) * s;   // never past the edge of the picture
      return Math.min(lo + W[i] * Z, Math.max(hi - (1 - W[i]) * Z, t));
    });
    return { s, W, Z, T, H, w };
  }
  const smooth = (x) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
  // p: -1 .. 0 while the room arrives, 0 at rest, 0 .. 1 while it is left. Lean in; the last picture pulls back.
  function camera(id, p, push) {
    const e = manifest[id][shape], c = e.camera || [0.55, 0.5];
    if (reduce) return [1, 0.5, 0.5, 0];
    if (id === 'noapte') {
      const o = out(p), z = o.Z * (1 + 0.02 * push);
      return z < 1.0005 ? [1, 0.5, 0.5, 0] : [z, (o.W[0] * z - o.T[0]) / (z - 1), (o.W[1] * z - o.T[1]) / (z - 1), 0];
    }
    const z = p < 0 ? 1.0 + 0.035 * smooth(1 + p) : 1.035 + 0.02 * push + 0.30 * smooth(p) ** 1.3;
    // at rest the picture is exactly the photograph; depth only bends it while the camera is moving through
    return [z, c[0], c[1], 0.5 * Math.max(0, z - 1.06)];
  }

  /* ---------- light ---------- */
  const lamps = Object.fromEntries(LAMPS.map((id) => [id, { level: 0, K: WARM }]));
  let bright = 1, warmth = 0, push = 0;
  function lit(id) {
    const s = lamps[id], c = lampColour(Math.min(6500, Math.max(1500, s.K + warmth)));
    const lum = (v) => 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2], k = lum(REF) / lum(c);
    return c.map((v, i) => (v / REF[i]) * Math.min(1.25, k) * s.level * bright);
  }

  /* ---------- one picture ---------- */
  let seed = 0;
  const bind = (unit, t) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t || blank); };
  const near = () => {
    const i = Math.min(4, Math.max(0, Math.floor(where + 1e-6))), t = where - i;
    return t < 1e-4 || i === 4 ? [ROOMS[i], null, 0, t] : [ROOMS[i], ROOMS[i + 1], t, t];
  };
  function render() {
    let [a, b, t] = near();
    if (b && !plates[b]) b = null;                                     // not here yet: stay where we are
    if (!plates[a]) { if (b) { a = b; b = null; t = 0; } else return false; }
    const A = plates[a], B = b ? plates[b] : null;
    gl.useProgram(prog);
    gl.viewport(0, 0, canvas.width, canvas.height);
    const set = (P, n, p) => { gl.uniform4fv(u[`${n}Win`], win(P.e)); gl.uniform4fv(u[`${n}Cam`], camera(P.id, p, push)); };
    set(A, 'a', b ? t : 0);
    bind(0, A.off); bind(1, A.on); bind(2, A.dep);
    const all = LAMPS.flatMap(lit);
    let mixAB = 0;
    gl.uniform2f(u.way, 0, 1);
    if (A.id === 'noapte' || (B && B.id === 'noapte')) {
      const N = A.id === 'noapte' ? A : B;
      gl.uniform1f(u.bMask, 1); gl.uniform3fv(u.bL, all); bind(6, N.m1); bind(7, N.m2);
    } else gl.uniform1f(u.bMask, 0);
    if (A.id === 'noapte') { set(A, 'b', 0); bind(3, A.off); bind(4, A.on); bind(5, A.dep); mixAB = 1; gl.uniform3f(u.aL, 0, 0, 0); }
    else {
      gl.uniform3fv(u.aL, lit(A.id));
      if (B) {
        set(B, 'b', t - 1); bind(3, B.off); bind(4, B.on); bind(5, B.dep);
        if (B.id !== 'noapte') gl.uniform3fv(u.bL, [...lit(B.id), 0, 0, 0, 0, 0, 0, 0, 0, 0]);
        mixAB = Math.min(0.999, Math.max(0, (t - 0.18) / 0.64));
        const a = innerWidth / innerHeight;
        if (reduce) mixAB = t;
        else if (B.id === 'noapte') {
          const o = out(t - 1), half = [o.Z * o.H[0] / o.w[0], o.Z * o.H[1] / o.w[1]], mid = [(o.T[0] - o.w[2]) / o.w[0], (o.T[1] - o.w[3]) / o.w[1]];
          const full = Math.max(2 * half[0], 2 * half[1]), S = Math.min(1, full / 1.03), l = manifest.citit[shape].spots.lamp, wa = win(A.e);
          const at = [0, 1].map((i) => { const h = Math.min(0.5, half[i] / S), x = (l[i] - wa[2 + i]) / wa[i]; return Math.min(1 - h, Math.max(h, x)); });
          gl.uniform4fv(u.aCam, camera('citit', 0, 1));
          mixAB = Math.max(1e-4, mixAB);
          gl.uniform4f(u.iris, ...mid, ...half); gl.uniform4f(u.pane, ...at, S, smooth((o.s - 0.42) / 0.4)); gl.uniform2f(u.way, 2, a);
        } else {
          const l = spot(B.id, 'lamp'), x = l ? l.x / innerWidth : 0.6, y = l ? l.y / innerHeight : 0.4, soft = 0.42;
          const far = Math.hypot(Math.max(x, 1 - x) * a, Math.max(y, 1 - y));
          gl.uniform4f(u.iris, x, y, mixAB * (far + soft), soft); gl.uniform2f(u.way, 1, a);
        }
      }
    }
    const S = A.id === 'salon' && A.swing;
    if (S && Math.abs(sway.a) + Math.abs(sway.v) > 6e-4) {
      gl.uniform4f(u.swing, sway.a, 1, ...S.pivot); gl.uniform4fv(u.reg, S.reg); gl.uniform1f(u.aspect, A.e.w / A.e.h);
      S.t.forEach((x, i) => bind(8 + i, x));
    } else gl.uniform4f(u.swing, 0, 0, 0, 0);
    gl.uniform1f(u.mixAB, mixAB);
    gl.uniform1f(u.evening, 0.72 + 0.28 * Math.min(1.1, bright));
    gl.uniform1f(u.seed, (seed = (seed + 1) % 7));
    UNITS.forEach((n, i) => gl.uniform1i(u[n], i));
    const loc = gl.getAttribLocation(prog, 'a');
    gl.bindBuffer(gl.ARRAY_BUFFER, quad);
    gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    return true;
  }

  /* ---------- frames, only when something changes; fewer pixels if the device is slow ---------- */
  const tickers = new Set();
  let dirty = 2, last = 0, slow = 0, scale = 1, raf = 0, onFrame = () => {}, view = null;
  const invalidate = (n = 1) => { dirty = Math.max(dirty, n); if (!raf && !document.hidden) raf = requestAnimationFrame(tick); };
  function tick(now) {
    raf = 0;
    const raw = now - last, dt = Math.min(0.05, raw / 1000); last = now;
    let go = false;
    for (const f of tickers) if (f(dt) === true) go = true;
    if (dirty > 0 || go) {
      dirty--;
      if (view) view(gl, now); else render();
      onFrame();
      if (raw < 200 && raw > 34) { if (++slow > 12 && scale > 0.6) { scale -= 0.15; slow = 0; resize(); } } else slow = Math.max(0, slow - 1);
    }
    if (dirty > 0 || go) invalidate(0);
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { last = performance.now(); invalidate(2); } });

  function resize() {
    const cap = shape === 'portrait' ? 1200 : 2560, d = Math.min(devicePixelRatio || 1, lite ? 1.75 : 2) * scale;
    const k = Math.min(1, cap / (innerWidth * d));
    const w = Math.round(innerWidth * d * k), h = Math.round(innerHeight * d * k);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    if (shapeOf() !== shape) {                          // turned the phone: the other set of pictures
      shape = shapeOf(); epoch++;
      ROOMS.forEach(drop);
      around();
    }
    invalidate(2);
  }
  addEventListener('resize', resize);
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); document.dispatchEvent(new CustomEvent('lumis:lost')); });

  function around() {
    const i = Math.round(where);
    const ids = [i, i + 1, i - 1].filter((k) => ROOMS[k]).map((k) => ROOMS[k]);
    ids.reduce((q, id) => q.then(() => need(id)).catch(() => {}), Promise.resolve());
    if (lite) ROOMS.forEach((id, k) => { if (Math.abs(k - where) > 1.6) drop(id); });     // phones keep three rooms in memory
  }
  function moveTo(x, p = push) {
    if (Math.abs(x - where) < 1e-5 && Math.abs(p - push) < 1e-4) return;
    const before = Math.round(where);
    where = x; push = p;
    if (Math.round(where) !== before) around();
    invalidate(1);
  }

  /* ---------- a hanging lamp that was nudged ---------- */
  const sway = { a: 0, v: 0 };
  tickers.add((dt) => {
    if (Math.abs(sway.a) + Math.abs(sway.v) < 6e-4 || where > 0.95) {          // at rest, or out of sight
      if (sway.a) { sway.a = sway.v = 0; dirty = Math.max(dirty, 1); } return false; }
    sway.v += (-9.81 / 1.25 * Math.sin(sway.a) - 0.85 * sway.v) * dt; sway.a += sway.v * dt;
    return true;
  });
  const kick = (v) => { if (!reduce && plates.salon?.swing) { sway.v += v * 0.42; invalidate(1); } };

  /* ---------- where things are on the screen ---------- */
  function spot(id, name) {
    const e = manifest[id]?.[shape], s = e?.spots?.[name];
    if (!s) return null;
    const c = camera(id, id === 'noapte' ? Math.min(0, where - 4) : Math.min(1, Math.max(-1, where - ROOMS.indexOf(id))), push), w = win(e);
    const q = [(s[0] - c[1]) * c[0] + c[1], (s[1] - c[2]) * c[0] + c[2]];
    return { x: ((q[0] - w[2]) / w[0]) * innerWidth, y: ((q[1] - w[3]) / w[1]) * innerHeight, ahead: true };
  }

  resize();
  await need('salon');
  return {
    backend: 'WebGL 2', gl, ext, canvas, manifest, need, needSwing, invalidate, tickers, moveTo, kick, texture, load,
    async preload() { for (const id of lite ? ['masa'] : ROOMS.slice(1)) await need(id).catch(() => {}); await needSwing().catch(() => {}); },
    setLamp(id, { level, K }) { const s = lamps[id]; if (!s) return; if (level !== undefined) s.level = level; if (K !== undefined) s.K = K; invalidate(1); },
    setDimmer(b, w) { bright = b; warmth = w; invalidate(1); },
    lampScreen: (id) => spot(id, 'lamp'), knobScreen: () => (where < 0.4 ? spot('salon', 'knob') : null),
    pixelsPerMetre: () => { const e = manifest.salon[shape], w = win(e); return ((e.ppm || 0.32) / w[0]) * innerWidth; },
    pullCord() {}, onFrame(f) { onFrame = f; }, show(v) { view = v; invalidate(2); },
    warmed: (k) => lampColour(Math.min(6500, Math.max(1500, k + warmth))),
    get bright() { return bright; }, get where() { return where; }, get shape() { return shape; }, get ready() { return Object.keys(plates); }, render
  };
}
