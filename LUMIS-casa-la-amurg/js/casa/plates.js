// The rooms are photographs (rendered, see tools/blender/casa.py). Each one exists as two moments from the same camera:
// the evening before the lamp, and later, by lamplight, when life has moved a few things. The difference between the
// lit and the unlit picture IS the light of the lamp, so it can be dimmed and warmed for real, and the lit moment
// arrives with the light. The big headlines are painted on the back wall inside this programme: they take the wall's own
// light and shadow, and the lamp, its cord and the furniture stay in front of them.
// Between the street and the green room the camera moves for real, through frames rendered along its way (flight.js).
// WebGL 2, no library, and nothing is drawn while nothing changes.
import { lampColour } from './kelvin.js';
import { createFlight } from './flight.js';

export const STOPS = ['noapte', 'salon', 'masa', 'pat', 'citit', 'acasa'];       // the street, four rooms, the whole house from across the street
export const LAMPS = ['salon', 'masa', 'pat', 'citit'];
const LAST = STOPS.length - 1;
const outside = (id) => id === 'noapte' || id === 'acasa';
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
uniform sampler2D aOff, aOn, aHalf, aMap, aLet, aInk, bOff, bOn, bHalf, bMap, bLet, bInk, sway;
uniform vec4 aWin, bWin;          // screen -> picture: scale, offset
uniform vec4 aCam, bCam;          // zoom, centre x, centre y, depth
uniform vec2 aTr, bTr;            // how far near things slide over the wall
uniform vec4 aL, bL[4];           // lamp light (level x colour); w of aL: 1 for the street picture with its four rooms
uniform vec4 aFr, bFr;            // where the later moment has arrived: centre, radius, softness (picture heights)
uniform vec2 ink;                 // how much of the headline is there
uniform float mixAB, evening, seed, time;
uniform vec2 night;               // 1 if the picture is the street
uniform vec4 swing;               // angle, on/off, pivot x, pivot y
uniform vec4 reg;                 // the region around the hanging lamp: x0, y0, w, h
uniform vec4 iris;                // the window the last picture is seen through: centre, half size
uniform vec4 pane;                // the room behind it: its point in the middle, its scale, how far it has faded
uniform vec4 way;                 // 0 fade, 1 printed in layers, 2 out through the window; screen shape; layers on the screen; ribs across it
uniform vec4 steam[2];            // x, y, height, amount
uniform vec3 glow;                // light of the lamp that is coming
uniform float aspect;             // picture shape

vec3 light(vec3 off, vec3 on, vec3 L){
  vec3 d = on - off;
  return max(off * evening + min(d, 0.) * min(L.r, 1.) + max(d, 0.) * L, 0.);
}
float hash(vec2 q){ return fract(sin(dot(q, vec2(41.3, 289.1))) * 43758.5453); }
float noise(vec2 q){ vec2 i = floor(q), f = fract(q); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1., 0.)), f.x), mix(hash(i + vec2(0., 1.)), hash(i + vec2(1.)), f.x), f.y); }
float wisp(vec2 u, vec4 s){
  vec2 q = (u - s.xy) * vec2(aspect, 1.) / s.z; q.y = -q.y;
  if (s.w <= 0. || q.y < 0. || q.y > 1. || abs(q.x) > .5) return 0.;
  float r = 0.;
  for (int k = 0; k < 2; k++) {                                          // two thin veils that curl past each other
    float h = float(k) * 5.7 + s.x * 9.;
    float a = (noise(vec2(q.y * 2.6 - time * .30, 3. + h)) - .5) * .50 * q.y + (noise(vec2(q.y * 6. - time * .46, 7. + h)) - .5) * .16 * q.y + (float(k) - .5) * .05;
    float w = .022 + .085 * q.y, d = (q.x - a) / w;
    float n = noise(vec2(q.x * 16. + a * 22., q.y * 2.0 - time * .42 + h)) * .6 + noise(vec2(q.x * 34. + a * 30., q.y * 3.4 - time * .6)) * .4;
    r += exp(-d * d) * smoothstep(.12, .85, n);
  }
  return s.w * r * smoothstep(0., .16, q.y) * (1. - smoothstep(.25, 1., q.y));
}
// one moment of one room, headline included. v: the point on the screen
vec3 room(sampler2D Off, sampler2D On, sampler2D Half, sampler2D Map, sampler2D Let, sampler2D Ink, vec2 v, vec4 W, vec4 C, vec2 T, vec3 L, vec4 fr, float k, bool hang){
  vec2 q = v * W.xy + W.zw, w = C.yz + (q - C.yz) / C.x, u = w;                                   // w: on the wall itself
  for (int i = 0; i < 3; i++) {                                                                   // near things move more than the wall
    float d = texture(Map, vec2(u.x, clamp(u.y, .004, .996) / 3.)).r;
    u = C.yz + (q - C.yz) / (C.x * (1. + C.w * d)) - T * d;
  }
  float s = 1. - smoothstep(fr.z - fr.w, fr.z, length((w - fr.xy) * vec2(aspect, 1.)));
  vec3 a = texture(Off, u, -.5).rgb, b = texture(Half, u).rgb, n = texture(On, u, -.5).rgb;
  float y = clamp(u.y, .004, .996), wall = mix(texture(Map, vec2(u.x, (1. + y) / 3.)).r, texture(Map, vec2(u.x, (2. + y) / 3.)).r, s);
  vec4 cut = vec4(0.), cutOn = vec4(0.);
  if (hang) {                                                                                     // the lamp hangs as its own cut-out over the same picture photographed without it
    vec2 r = (u - reg.xy) / reg.zw, e = smoothstep(vec2(0.), vec2(.06), r) * smoothstep(vec2(0.), vec2(.06), 1. - r);
    float in_ = r.y < .5 ? e.x * step(0., r.x) * step(r.x, 1.) : e.x * e.y;
    vec2 rc = clamp(r, vec2(.003), vec2(.997));
    vec3 bo = texture(sway, vec2(rc.x, rc.y / 5.)).rgb;
    a = mix(a, bo, in_); b = mix(b, bo, in_); n = mix(n, texture(sway, vec2(rc.x, (rc.y + 1.) / 5.)).rgb, in_);
    wall = max(wall, in_ * texture(sway, vec2(rc.x, (rc.y + 4.) / 5.)).g);
    vec2 z = (u - swing.zw) * vec2(aspect, 1.);
    float sn = sin(-swing.x), cs = cos(swing.x);
    z = vec2(z.x * cs - z.y * sn, z.x * sn + z.y * cs) / vec2(aspect, 1.) + swing.zw;
    vec2 t = (z - reg.xy) / reg.zw;
    if (all(greaterThan(t, vec2(.003))) && all(lessThan(t, vec2(.997)))) {
      cut = vec4(texture(sway, vec2(t.x, (t.y + 2.) / 5.)).rgb, texture(sway, vec2(t.x, (t.y + 4.) / 5.)).g);
      cutOn = texture(sway, vec2(t.x, (t.y + 3.) / 5.));
    }
  }
  vec3 Lh = hang ? L * (1. + swing.x * 2.2 * (u.x - swing.z)) : L;
  vec3 c = mix(a * evening, light(b, n, Lh), s);
  float t = k * texture(Ink, (w - W.zw) / W.xy).r * wall;
  if (t > 0.) {
    float yl = clamp(w.y, .004, .996);
    vec3 e = texture(Let, vec2(w.x, yl / 2.)).rgb, l = texture(Let, vec2(w.x, (1. + yl) / 2.)).rgb;
    vec3 paint = mix(e * evening, light(e, l, Lh), s);
    c = mix(c, paint * 2.1 / (1. + 1.1 * paint), t);                                              // a brighter coat than the one in the render: words have to be read first
  }
  if (hang) c = mix(c, mix(cut.rgb * evening, light(cut.rgb, cutOn.rgb, L), s), cut.a);
  float st = (wisp(u, steam[0]) + wisp(u, steam[1])) * s;
  return c + st * (vec3(.010, .012, .018) * evening + vec3(.16, .115, .070) * L);
}
vec3 street(sampler2D Off, sampler2D On, sampler2D Map, vec2 v, vec4 W, vec4 C){
  vec2 q = v * W.xy + W.zw, u = C.yz + (q - C.yz) / C.x;
  vec3 m = texture(Map, u).rgb;
  vec4 w = vec4(m, max(0., 1. - m.r - m.g - m.b)); w /= max(dot(w, vec4(1.)), .001);
  return light(texture(Off, u, -.5).rgb, texture(On, u, -.5).rgb, bL[0].rgb * w.x + bL[1].rgb * w.y + bL[2].rgb * w.z + bL[3].rgb * w.w);
}
void main(){
  vec2 pa = way.x > 1.5 ? pane.xy + (p - iris.xy) / pane.z : p;
  vec3 c = night.x > .5 ? street(aOff, aOn, aMap, pa, aWin, aCam) : room(aOff, aOn, aHalf, aMap, aLet, aInk, pa, aWin, aCam, aTr, aL.rgb, aFr, ink.x, swing.y > .5);
  if (mixAB > 0.) {
    vec3 d = night.y > .5 ? street(bOff, bOn, bMap, p, bWin, bCam) : room(bOff, bOn, bHalf, bMap, bLet, bInk, p, bWin, bCam, bTr, bL[0].rgb, bFr, ink.y, false);
    float m = mixAB;
    if (way.x > 1.5) {                // the reading room stays behind its window while the house closes in around it
      vec2 e = smoothstep(iris.zw + .0025, iris.zw - .0025, abs(p - iris.xy));
      m = 1. - e.x * e.y * (1. - pane.w);
    } else if (way.x > .5) {          // the next room is printed over this one, from the floor up: thin layers that grow until they close
      float rib = sin(6.28318 * (p.x * way.w + (p.y - .5) * 1.6)), y = 1. - p.y + rib * .0042 * (1. + .6 * sin(p.x * 9. + mixAB * 5.));
      float n = way.z, i = floor(y * n), f = abs(fract(y * n) - .5) * 2.;
      float th = clamp((mixAB * 1.62 - .02 - (i + .5) / n) / .60, 0., 1.);
      th = th * th * (3. - 2. * th);
      float aa = 2.4 * n / 900.;
      m = th >= 1. ? 1. : smoothstep(f - aa, f + aa, th * (1. + aa));
      float hot = th * (1. - th) * 4.;
      d += glow * m * hot * hot * .42;                                       // a fresh layer is still warm
      c *= 1. - .35 * hot * (1. - m);
    }
    c = mix(c, d, m);
  }
  c = min(c, 1.);
  c = mix(c * 12.92, 1.055 * pow(max(c, 1e-6), vec3(1. / 2.4)) - .055, step(.0031308, c));
  float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233)) + seed) * 43758.5453) - .5;
  o = vec4(c + n / 170., 1.);
}`;

/** One WebGL programme from its two sources. */
export function programme(gl, vert, frag) {
  const sh = (type, src) => {
    const s = gl.createShader(type);
    gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  const p = gl.createProgram();
  gl.attachShader(p, sh(gl.VERTEX_SHADER, vert)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, frag));
  gl.bindAttribLocation(p, 0, 'a');
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  return { p, u: new Proxy({}, { get: (c, k) => (c[k] ??= gl.getUniformLocation(p, k)) }) };
}

export async function createPlates(canvas, { manifest, reduce = false, lite = false } = {}) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'default' });
  if (!gl) throw new Error('WebGL 2 unavailable');
  const ext = (await canAvif()) ? 'avif' : 'webp';
  const { p: prog, u } = programme(gl, VERT, FRAG);
  const quad = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, quad);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  const UNITS = ['aOff', 'aOn', 'aHalf', 'aMap', 'aLet', 'aInk', 'bOff', 'bOn', 'bHalf', 'bMap', 'bLet', 'bInk', 'sway'];
  const triangle = () => { gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLES, 0, 3); };

  function texture(img, { srgb = true, mips = true, one = false } = {}, t = gl.createTexture()) {
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    if (one) gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, img);
    else gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    if (mips) gl.generateMipmap(gl.TEXTURE_2D);
    return t;
  }
  const blank = texture(new ImageData(new Uint8ClampedArray([0, 0, 0, 0]), 1, 1), { mips: false });
  // decoded off the main thread, then sent to the graphics card one picture per frame, so the scroll never waits for it
  const nextFrame = () => new Promise((r) => { const t = setTimeout(r, 60); requestAnimationFrame(() => { clearTimeout(t); r(); }); });
  let turn = Promise.resolve();
  const inTurn = (f) => (turn = turn.then(nextFrame, nextFrame).then(f));
  async function decode(url) {
    if (typeof createImageBitmap === 'function') {
      try { const r = await fetch(url); if (r.ok) return await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }); } catch { /* a page opened from a file: the ordinary way below */ }
    }
    const img = new Image();
    img.decoding = 'async'; img.src = url;
    await img.decode();
    return img;
  }
  async function load(url, o) {
    const img = await decode(asset(url));
    return inTurn(() => { const t = texture(img, o); img.close?.(); return t; });
  }

  /* ---------- pictures ---------- */
  let shape = shapeOf(), where = 0, epoch = 0;
  const plates = {};                                   // id -> its textures for the current shape
  const pending = {};
  const file = (id, state, w, e = ext) => `foto/${id}-${shape}-${state}${w ? `-${w}` : ''}.${e}`;
  const DATA = { srgb: false, mips: false };
  function need(id) {
    if (plates[id] || pending[id]) return pending[id] || Promise.resolve(plates[id]);
    const e = manifest[id][shape], w = pick(e), mine = epoch, night = id === 'acasa';
    return (pending[id] = (async () => {
      if (id === 'noapte') {                             // one picture: the evening with the green window lit
        const t = await load(file(id, 'intrare', w));
        delete pending[id];
        if (mine !== epoch) { gl.deleteTexture(t); return null; }
        invalidate(2);
        return (plates[id] = { id, e, w, off: t, on: t });
      }
      const [off, on, map, half, let_] = await Promise.all([
        load(file(id, 'stins', w)), load(file(id, 'aprins', w)), load(file(id, 'harta', 0, 'webp'), DATA),
        night ? null : load(file(id, 'seara', 0)), night ? null : load(file(id, 'litere', 0), { mips: false })]);
      delete pending[id];
      if (mine !== epoch) { [off, on, map, half, let_].forEach((t) => t && gl.deleteTexture(t)); return null; }
      plates[id] = { id, e, w, off, on, map, half, let_ };
      invalidate(2);
      return plates[id];
    })().catch((err) => { delete pending[id]; throw err; }));
  }
  /** The cut-out lamp of the green room, so it can sway when the cord is pulled. */
  async function needSwing() {
    const s = manifest.salon[shape].swing, p = plates.salon;
    if (!s || !p || p.swing || reduce) return;
    const mine = epoch, t = await load(file('salon', 'lampa', 0), { mips: false });
    if (mine === epoch && plates.salon === p) p.swing = { reg: s.region, pivot: s.pivot, t }; else gl.deleteTexture(t);
  }
  function drop(id) {
    const p = plates[id];
    if (!p) return;
    new Set([p.off, p.on, p.map, p.half, p.let_, p.swing?.t]).forEach((t) => t && gl.deleteTexture(t));
    delete plates[id];
  }

  /* ---------- headlines on the wall: headline.js draws them, here they become paint ---------- */
  const inks = {};
  function setInk(id, cv) { inks[id] = texture(cv, { one: true, mips: true }, inks[id] || gl.createTexture()); invalidate(1); }

  /* ---------- window -> picture, like object-fit: cover, keeping the lamp in view ---------- */
  function win(e) {
    const a = innerWidth / innerHeight, b = e.w / e.h, f = e.focus || [0.6, 0.35];
    return a > b ? [1, b / a, 0, (1 - b / a) * f[1]] : [a / b, 1, (1 - a / b) * f[0], 0];
  }
  // Back out of the reading room: its window in the last picture starts as large as the screen and ends where it is.
  // W: the window's middle in the picture; Z: enlargement; T: where W is now; all in picture coordinates.
  function out(p) {
    const e = manifest.acasa[shape], r = e.window || [0.8, 0.6, 0.9, 0.86], w = win(e), s = smooth(1 + p);
    const W = [(r[0] + r[2]) / 2, (r[1] + r[3]) / 2], H = [(r[2] - r[0]) / 2, (r[3] - r[1]) / 2];
    const Z = Math.exp(Math.log(Math.max(w[0] / H[0], w[1] / H[1]) * 0.515) * (1 - s));
    const T = [0, 1].map((i) => {
      const lo = w[2 + i], hi = lo + w[i], t = (lo + hi) / 2 + (W[i] - (lo + hi) / 2) * s;   // never past the edge of the picture
      return Math.min(lo + W[i] * Z, Math.max(hi - (1 - W[i]) * Z, t));
    });
    return { s, W, Z, T, H, w };
  }
  const smooth = (x) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
  // p: -1 .. 0 while the picture arrives, 0 at rest, 0 .. 1 while it is left; push: how far the visitor is through its stretch.
  // Zoom and centre, then how much near things grow (z) and slide (t) against the wall.
  function camera(id, p, push) {
    const e = manifest[id][shape], c = e.camera || [0.5, 0.42];
    if (reduce) return { c: [1, 0.5, 0.5, 0], t: [0, 0] };
    if (id === 'noapte') return { c: [1, 0.5, 0.5, 0], t: [0, 0] };
    if (id === 'acasa') {
      const o = out(p), z = o.Z * (1 + 0.02 * push);
      return { c: z < 1.0005 ? [1, 0.5, 0.5, 0] : [z, (o.W[0] * z - o.T[0]) / (z - 1), (o.W[1] * z - o.T[1]) / (z - 1), 0], t: [0, 0] };
    }
    const q = p < 0 ? 0 : push, a = p < 0 ? smooth(1 + p) : 1, z = 1 + 0.030 * q + 0.10 * smooth(p) + (id === 'salon' ? 0 : 0.03 * (1 - a));
    return { c: [z, c[0], c[1], 0.05 * q + 0.10 * smooth(p)], t: [0, (e.rise ?? 0.020) * (q - (id === 'salon' ? 0 : 0.5) * a - (id === 'salon' ? 0 : 0.5) * (1 - a))] };
  }

  /* ---------- light ---------- */
  const lamps = Object.fromEntries(LAMPS.map((id) => [id, { level: 0, K: WARM, reach: 0 }]));
  let bright = 1, warmth = 0, push = 0, inkOf = () => 1;
  function lit(id) {
    const s = lamps[id], c = lampColour(Math.min(6500, Math.max(1500, s.K + warmth)));
    const lum = (v) => 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2], k = lum(REF) / lum(c);
    return [...c.map((v, i) => (v / REF[i]) * Math.min(1.25, k) * s.level * bright), 1];
  }
  // the later moment arrives with the light: a circle that grows from the lamp
  function front(id) {
    const e = manifest[id][shape], l = e.spots.lamp, a = e.w / e.h, soft = 0.42;
    const far = Math.hypot(Math.max(l[0], 1 - l[0]) * a, Math.max(l[1], 1 - l[1])) + soft + 0.02;
    return [l[0], l[1], reduce ? (lamps[id].reach > 0.5 ? 99 : 0) : lamps[id].reach * far, soft];
  }

  /* ---------- one picture ---------- */
  let seed = 0, clock = 0;
  const bind = (unit, t) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t || blank); };
  const near = () => {
    const i = Math.min(LAST, Math.max(0, Math.floor(where + 1.2e-3))), t = Math.max(0, where - i);      // the weight of the camera never quite arrives: call it there
    return t < 1.2e-3 || i === LAST ? [i, -1, 0] : [i, i + 1, t];
  };
  const flight = createFlight({ gl, manifest, shape: () => shape, texture, triangle, invalidate: (n) => invalidate(n), reduce, lite, ext, win, asset });
  function render() {
    let [i, j, t] = near();
    if (i === 0 && j === 1 && flight.ready && !reduce) {
      const k = flight.edge(t);                                       // near both ends the frames melt into the large pictures
      if (k < 1) { if (!rooms(k < 0 ? 1 : 0, -1, 0)) return false; }
      flight.draw(t, { alpha: Math.abs(k), bright: 1, seed });
      return true;
    }
    return rooms(i, j, t);
  }
  function rooms(i, j, t) {
    let a = STOPS[i], b = j < 0 ? null : STOPS[j];
    if (b && !plates[b]) b = null;                                     // not here yet: stay where we are
    if (!plates[a]) { if (b) { a = b; i = j; b = null; t = 0; } else return false; }
    const A = plates[a], B = b ? plates[b] : null;
    gl.useProgram(prog);
    gl.disable(gl.BLEND);
    gl.viewport(0, 0, canvas.width, canvas.height);
    const set = (P, n, p) => {
      const c = camera(P.id, p, push);
      gl.uniform4fv(u[`${n}Win`], win(P.e)); gl.uniform4fv(u[`${n}Cam`], c.c); gl.uniform2fv(u[`${n}Tr`], c.t);
      if (!outside(P.id)) gl.uniform4fv(u[`${n}Fr`], front(P.id));
    };
    const textures = (P, at) => [P.off, P.on, P.half, P.map, P.let_, inks[P.id]].forEach((x, k) => bind(at + k, x));
    set(A, 'a', b ? t : 0); textures(A, 0);
    const all = LAMPS.flatMap(lit);
    let m = 0;
    gl.uniform4f(u.way, 0, 1, 60, 14);
    gl.uniform2f(u.night, outside(A.id) ? 1 : 0, B?.id === 'acasa' ? 1 : 0);
    gl.uniform4fv(u.aL, outside(A.id) ? [0, 0, 0, 1] : lit(A.id));
    if (outside(A.id) || B?.id === 'acasa') gl.uniform4fv(u.bL, all);
    gl.uniform2f(u.ink, inks[A.id] ? inkOf(A.id) : 0, B && inks[B.id] ? inkOf(B.id) : 0);
    gl.uniform1f(u.aspect, A.e.w / A.e.h);
    if (B) {
      set(B, 'b', t - 1); textures(B, 6);
      if (B.id !== 'acasa') gl.uniform4fv(u.bL, [...lit(B.id), ...Array(12).fill(0)]);
      m = Math.min(0.999, Math.max(0, (t - 0.10) / 0.80));
      const as = innerWidth / innerHeight;
      if (reduce) m = t;
      else if (B.id === 'acasa') {
        const o = out(t - 1), half = [o.Z * o.H[0] / o.w[0], o.Z * o.H[1] / o.w[1]], mid = [(o.T[0] - o.w[2]) / o.w[0], (o.T[1] - o.w[3]) / o.w[1]];
        const full = Math.max(2 * half[0], 2 * half[1]), S = Math.min(1, full / 1.03), l = manifest.citit[shape].spots.lamp, wa = win(A.e);
        const at = [0, 1].map((i) => { const h = Math.min(0.5, half[i] / S), x = (l[i] - wa[2 + i]) / wa[i]; return Math.min(1 - h, Math.max(h, x)); });
        const c = camera('citit', 0, 1);
        gl.uniform4fv(u.aCam, c.c); gl.uniform2fv(u.aTr, c.t);
        m = Math.max(1e-4, m);
        gl.uniform4f(u.iris, ...mid, ...half); gl.uniform4f(u.pane, ...at, S, smooth((o.s - 0.42) / 0.4)); gl.uniform4f(u.way, 2, as, 60, 14);
      } else {
        const px = as < 0.85 ? 15 : 17;                                // a printed layer, about this many pixels tall; 14 ribs across, like the Twist shade
        gl.uniform4f(u.way, 1, as, Math.round(innerHeight / px), as < 0.85 ? 7 : 14);
        gl.uniform3fv(u.glow, lampColour(2300));
      }
    }
    const S = A.id === 'salon' && A.swing && Math.abs(sway.a) + Math.abs(sway.v) > 6e-4;
    if (S) { gl.uniform4f(u.swing, sway.a, 1, ...A.swing.pivot); gl.uniform4fv(u.reg, A.swing.reg); bind(12, A.swing.t); }
    else { gl.uniform4f(u.swing, 0, 0, 0, 0); bind(12, null); }
    const st = outside(A.id) ? [] : manifest[A.id][shape].steam || [];
    gl.uniform4fv(u.steam, [0, 1].flatMap((k) => (st[k] && !reduce ? [st[k][0], st[k][1], st[k][2], (st[k][3] ?? 1) * lamps[A.id].level] : [0, 0, 1, 0])));
    gl.uniform1f(u.time, clock);
    gl.uniform1f(u.mixAB, m);
    gl.uniform1f(u.evening, 0.72 + 0.28 * Math.min(1.1, bright));
    gl.uniform1f(u.seed, (seed = (seed + 1) % 7));
    UNITS.forEach((n, i) => gl.uniform1i(u[n], i));
    triangle();
    return true;
  }

  /* ---------- frames, only when something changes; fewer pixels if the device is slow ---------- */
  const tickers = new Set();
  let dirty = 2, last = 0, slow = 0, scale = 1, raf = 0, fit = false, onFrame = () => {}, view = null;
  const invalidate = (n = 1) => { dirty = Math.max(dirty, n); if (!raf && !document.hidden) raf = requestAnimationFrame(tick); };
  function tick(now) {
    raf = 0;
    const raw = now - last, dt = Math.min(0.05, raw / 1000); last = now;
    let go = false;
    for (const f of tickers) if (f(dt) === true) go = true;
    if (fit) { fit = false; resize(); }                    // before drawing, never after: a new size empties the canvas
    if (dirty > 0 || go) {
      dirty--;
      if (view) view(gl, now); else render();
      onFrame();
      if (raw < 200 && raw > 34) { if (++slow > 12 && scale > 0.6) { scale -= 0.15; slow = 0; fit = true; } } else slow = Math.max(0, slow - 1);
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
      new Set(STOPS).forEach(drop); flight.reset();
      around();
    }
    invalidate(2);
  }
  addEventListener('resize', resize);
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); document.dispatchEvent(new CustomEvent('lumis:lost')); });

  function around() {
    const i = Math.round(where);
    const ids = [...new Set([i, i + 1, i - 1].filter((k) => STOPS[k]).map((k) => STOPS[k]))];
    ids.reduce((q, id) => q.then(() => need(id)).catch(() => {}), Promise.resolve());
    if (lite) for (const id of new Set(STOPS)) if (!STOPS.some((s, k) => s === id && Math.abs(k - where) <= 1.6)) drop(id);     // phones keep three pictures in memory
  }
  function moveTo(x, p = push) {
    if (Math.abs(x - where) < 1e-5 && Math.abs(p - push) < 1e-4) return;
    const before = Math.round(where);
    where = x; push = p;
    if (x < 1.2) flight.move?.(Math.min(1, x));
    if (Math.round(where) !== before) around();
    invalidate(1);
  }

  /* ---------- a hanging lamp that was nudged ---------- */
  const sway = { a: 0, v: 0 };
  tickers.add((dt) => {
    if (Math.abs(sway.a) + Math.abs(sway.v) < 6e-4 || where < 0.9 || where > 1.95) {          // at rest, or out of sight
      if (sway.a) { sway.a = sway.v = 0; dirty = Math.max(dirty, 1); } return false; }
    sway.v += (-9.81 / 1.25 * Math.sin(sway.a) - 0.85 * sway.v) * dt; sway.a += sway.v * dt;
    return true;
  });
  // steam over a cup, only while its lamp is on and the room is in view
  let puff = 0;
  tickers.add((dt) => {
    const id = STOPS[Math.round(where)], st = !reduce && Math.abs(where - Math.round(where)) < 0.5 && !outside(id) && manifest[id][shape].steam;
    if (!st || lamps[id].level < 0.02 || !plates[id]) return false;
    clock += dt; puff += dt;
    if (puff < 1 / 32) { invalidate(0); return false; }                    // half the frames are enough for steam
    puff = 0; return true;
  });
  const kick = (v) => { if (!reduce && plates.salon?.swing) { sway.v += v * 0.42; invalidate(1); } };

  /* ---------- where things are on the screen ---------- */
  function spot(id, name, at) {
    const e = manifest[id]?.[shape], s = e?.spots?.[name];
    if (!s) return null;
    const k = at ?? STOPS.indexOf(id), c = camera(id, Math.min(outside(id) ? 0 : 1, Math.max(-1, where - k)), push), w = win(e);
    const z = c.c[0] * (1 + c.c[3] * 0.4), q = [(s[0] + c.t[0] * 0.4 - c.c[1]) * z + c.c[1], (s[1] + c.t[1] * 0.4 - c.c[2]) * z + c.c[2]];
    return { x: ((q[0] - w[2]) / w[0]) * innerWidth, y: ((q[1] - w[3]) / w[1]) * innerHeight, ahead: true };
  }

  resize();
  await need('noapte');
  flight.start();
  return {
    backend: 'WebGL 2', gl, ext, canvas, manifest, need, needSwing, invalidate, tickers, moveTo, kick, texture, load, setInk, flight, win,
    async preload() { await need('salon'); await needSwing().catch(() => {}); for (const id of lite ? ['masa'] : ['masa', 'pat', 'citit']) await need(id).catch(() => {}); },
    setLamp(id, { level, K, reach }) { const s = lamps[id]; if (!s) return; if (level !== undefined) s.level = level; if (K !== undefined) s.K = K; if (reach !== undefined) s.reach = reach; invalidate(1); },
    setDimmer(b, w) { bright = b; warmth = w; invalidate(1); },
    inkBy(f) { inkOf = f; },
    lampScreen: (id) => (id === 'strada' ? spot('noapte', 'salon', 0) : spot(id, 'lamp')), knobScreen: () => (where > 0.985 && where < 1.4 ? spot('salon', 'knob') : null),
    pixelsPerMetre: () => { const e = manifest.salon[shape], w = win(e); return ((e.ppm || 0.32) / w[0]) * innerWidth; },
    onFrame(f) { onFrame = f; }, show(v) { view = v; invalidate(2); },
    warmed: (k) => lampColour(Math.min(6500, Math.max(1500, k + warmth))),
    get bright() { return bright; }, get where() { return where; }, get shape() { return shape; }, get ready() { return Object.keys(plates); }, render
  };
}
