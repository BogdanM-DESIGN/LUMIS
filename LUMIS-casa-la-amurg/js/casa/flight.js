// The way in: from the street, through the glass, into the green room. One camera move, rendered in Blender as a row of
// pictures (tools/blender/casa.py, `way`). Between two of them the picture is not faded but moved: every frame comes with
// its depth, so each point is carried to where the camera would see it. A coarse row loads first and stays in memory;
// the rest is decoded just ahead of the visitor.
import { programme } from './plates.js';

const VERT = `#version 300 es
in vec2 a; out vec2 p; void main(){ p = a * .5 + .5; p.y = 1. - p.y; gl_Position = vec4(a, 0., 1.); }`;
const FRAG = `#version 300 es
precision highp float;
in vec2 p; out vec4 o;
uniform sampler2D f0, f1, dep;
uniform vec4 win;                 // screen -> picture
uniform vec3 c0, c1, c;           // camera place: across, along, up
uniform vec4 v0, v1, v;           // where straight ahead lies in the picture (x, y); nearest depth; tile in the depth sheet
uniform vec2 focal, grid, reach;    // reach: logarithm of farthest / nearest, for the two frames
uniform float mixF, alpha, seed;
float depth(vec2 u, vec4 w, float l){
  vec2 q = clamp(u, vec2(.004), vec2(.996)), t = vec2(mod(w.w, grid.x), floor(w.w / grid.x));
  return w.z * exp(texture(dep, (t + q) / grid).r * l);
}
vec2 where_(vec2 q, vec3 from, vec4 w, float l){                 // the same point, seen from the camera of one of the frames
  float D = depth(q, w, l) + from.y - c.y;
  vec2 u = q;
  for (int i = 0; i < 4; i++) {
    D = max(D, .12);
    vec3 X = vec3(c.x + (q.x - v.x) / focal.x * D, 0., c.z - (q.y - v.y) / focal.y * D);
    float d = max(D + c.y - from.y, .1);
    u = vec2(w.x + focal.x * (X.x - from.x) / d, w.y - focal.y * (X.z - from.z) / d);
    D = mix(D, depth(u, w, l) + from.y - c.y, .8);
  }
  return u;
}
void main(){
  vec2 q = p * win.xy + win.zw;
  vec3 a = texture(f0, where_(q, c0, v0, reach.x)).rgb, b = texture(f1, where_(q, c1, v1, reach.y)).rgb;
  vec3 k = mix(a, b, mixF);
  k = mix(k * 12.92, 1.055 * pow(max(k, 1e-6), vec3(1. / 2.4)) - .055, step(.0031308, k));
  float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233)) + seed) * 43758.5453) - .5;
  o = vec4(k + n / 170., alpha);
}`;

// at both ends the camera stands still for a moment while the frame hands over to the large, sharp picture taken from the same place
const S = 0.012, E = 0.016, along = (t) => Math.min(1, Math.max(0, (t - S) / (1 - S - E)));

export function createFlight({ gl, manifest, shape, texture, triangle, invalidate, reduce, lite, ext, win, asset }) {
  const off = { ready: false, progress: 1, start() {}, reset() {}, edge: () => 1, draw() {}, rest: (t) => t };
  if (reduce || ext !== 'avif' || !manifest.drum?.landscape || !manifest.drum?.portrait || typeof createImageBitmap !== 'function') return off;
  const { p: prog, u } = programme(gl, VERT, FRAG);
  const COARSE = 6, KEEP = lite ? 10 : 16;                       // every 6th frame always there; the others come and go
  let m, frames, sheet, run = 0, now = 0, done = 0, listeners = [];

  const name = (i) => asset(`foto/drum/${shape()}-${String(i).padStart(2, '0')}.avif`);
  function begin() {
    m = manifest.drum[shape()];
    frames = Array.from({ length: m.n }, () => ({ blob: null, tex: null, busy: null, seen: 0 }));
    sheet = null; done = 0;
  }
  async function fetchFrame(i, mine) {
    const f = frames[i];
    if (!f.blob) f.blob = fetch(name(i)).then((r) => { if (!r.ok) throw new Error(`${r.status} ${name(i)}`); return r.blob(); });
    const b = await f.blob;
    if (mine === run) { done++; listeners.forEach((l) => l(api.progress)); }
    return b;
  }
  function decode(i) {
    const f = frames[i], mine = run;
    if (f.tex || f.busy || !f.blob) return f.busy || Promise.resolve();
    return (f.busy = (async () => {
      const bmp = await createImageBitmap(await f.blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
      if (mine !== run) { bmp.close(); return; }
      f.tex = texture(bmp, { mips: false }); bmp.close(); f.seen = performance.now();
      f.busy = null;
      if (Math.abs(i - now * (m.n - 1)) < COARSE + 1) invalidate(1);
    })().catch(() => { f.busy = null; }));
  }
  const always = (i) => i % COARSE === 0 || i === m.n - 1;
  function tidy(c) {
    const extra = frames.map((f, i) => [i, f]).filter(([i, f]) => f.tex && !always(i)).sort((a, b) => Math.abs(b[0] - c) - Math.abs(a[0] - c));
    while (extra.length > KEEP) { const [, f] = extra.shift(); gl.deleteTexture(f.tex); f.tex = null; }
  }
  let decoding = 0;
  function ahead(c) {                                             // the nearest ones first, two at a time
    if (decoding >= 2) return;
    const want = frames.map((f, i) => i).filter((i) => !frames[i].tex && !frames[i].busy && frames[i].blob && Math.abs(i - c) < KEEP / 2).sort((a, b) => Math.abs(a - c) - Math.abs(b - c))[0];
    if (want === undefined) return;
    decoding++;
    decode(want).finally(() => { decoding--; tidy(now * (m.n - 1)); ahead(now * (m.n - 1)); });
  }

  const api = {
    ready: false,
    get progress() { return m ? done / m.n : 0; },
    onProgress(f) { listeners.push(f); },
    async start() {
      const mine = ++run;
      begin(); api.ready = false;
      try {
        const img = new Image(); img.src = asset(`foto/drum/${shape()}-adancime.webp`); await img.decode();
        if (mine !== run) return;
        sheet = texture(img, { srgb: false, mips: false });
        const first = frames.map((_, i) => i).filter(always), rest = frames.map((_, i) => i).filter((i) => !always(i));
        const line = async (list) => { const q = [...list]; await Promise.all([0, 1, 2, 3].map(async () => { while (q.length && mine === run) { const i = q.shift(); await fetchFrame(i, mine); if (always(i)) await decode(i); } })); };
        await line(first);
        if (mine !== run) return;
        api.ready = true; invalidate(2);
        await line(rest);
        ahead(now * (m.n - 1));
      } catch (e) { console.warn('LUMIS: drumul spre casă nu s-a încărcat; rămâne trecerea simplă.', e); }
    },
    reset() { frames?.forEach((f) => f.tex && gl.deleteTexture(f.tex)); if (sheet) gl.deleteTexture(sheet); api.start(); },
    // how much of the frame is seen over the large picture: +k near the street, -k near the room, 1 in between
    edge(t) { return t < S ? Math.max(1e-3, t / S) : t > 1 - E ? -Math.max(1e-3, (1 - t) / E) : 1; },
    // the frame nearest to a place on the way, as a place on the way: to come to rest on something sharp
    rest(t) { return S + Math.round(along(t) * (m.n - 1)) / (m.n - 1) * (1 - S - E); },
    move(t) { t = along(t); now = t; if (frames) ahead(t * (m.n - 1)); },
    draw(t, { alpha = 1, seed = 0 } = {}) {
      t = along(t); now = t;
      const f = Math.min(m.n - 1, Math.max(0, t * (m.n - 1))), has = (i) => frames[i]?.tex;
      let i = Math.floor(f), j = Math.min(m.n - 1, i + 1);
      while (i > 0 && !has(i)) i--;
      while (j < m.n - 1 && !has(j)) j++;
      if (!has(i)) i = j; if (!has(j)) j = i;
      if (!has(i)) return;
      const k = i === j ? 0 : (f - i) / (j - i), at = (n) => m.cams[n], mid = at(i).map((v, q) => v + (at(j)[q] - v) * k);
      gl.useProgram(prog);
      gl.viewport(0, 0, gl.canvas.width, gl.canvas.height);
      if (alpha < 1) { gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); } else gl.disable(gl.BLEND);
      [[0, frames[i].tex], [1, frames[j].tex], [2, sheet]].forEach(([n, x]) => { gl.activeTexture(gl.TEXTURE0 + n); gl.bindTexture(gl.TEXTURE_2D, x); });
      ['f0', 'f1', 'dep'].forEach((n, q) => gl.uniform1i(u[n], q));
      gl.uniform4fv(u.win, win(m));
      gl.uniform3f(u.c0, ...at(i).slice(0, 3)); gl.uniform3f(u.c1, ...at(j).slice(0, 3)); gl.uniform3f(u.c, ...mid.slice(0, 3));
      gl.uniform4f(u.v0, at(i)[3], at(i)[4], m.near[i], i); gl.uniform4f(u.v1, at(j)[3], at(j)[4], m.near[j], j); gl.uniform4f(u.v, mid[3], mid[4], 0, 0);
      gl.uniform2f(u.focal, ...m.focal); gl.uniform2f(u.grid, ...m.grid); gl.uniform2f(u.reach, m.reach[i], m.reach[j]);
      gl.uniform1f(u.mixF, k); gl.uniform1f(u.alpha, alpha); gl.uniform1f(u.seed, seed);
      triangle();
      gl.disable(gl.BLEND);
      ahead(f);
    }
  };
  return api;
}
