// The house at dusk: one fixed full-window canvas behind the page.
//
// Every room was lit in Blender (tools/blender/casa.py). Per room there is a dusk map and a lamp map, added here
// in linear space, the lamp map scaled by that lamp's level and colour temperature: real bounce light that dims
// and warms for almost no GPU cost. Only the salon lamp is also a live, shadowed light, because it swings.
import * as T from '../../vendor/engine.min.js';
import { lampColour } from './kelvin.js';
import { shadeArrays } from './shades.js';

const {
  texture, uv, uniform, vec2, vec3, vec4, float, mix, clamp, smoothstep, pow, abs, dot, max, min, length, sqrt, reflect, normalize, step, exp, sin, fract, luminance,
  positionWorld, normalWorld, cameraPosition, pass, renderOutput, screenUV, screenCoordinate, interleavedGradientNoise
} = T.TSL;

export const toThree = ([x, y, z]) => new T.Vector3(x, z, -y);
// The baked light is physical; a camera would expose each of these for the picture. Per room: dusk, lamp, live light, shade.
const LOOK = {
  salon: { dusk: 3.4, lamp: 5, live: 1.5, shade: 0.028 },
  masa: { dusk: 3.4, lamp: 2, shade: 0.028 },
  pat: { dusk: 3.4, lamp: 2, shade: 0.028 },
  citit: { dusk: 3.4, lamp: 2, shade: 0.028 },
  afara: { dusk: 3.4, lamp: 4 }
};
const ROOMS = ['salon', 'masa', 'pat', 'citit'];

/* ---------- blue hour, the stops of casa.py dusk_world() ---------- */
const SKY = [[0, [0.15, 0.115, 0.155]], [0.10, [0.075, 0.092, 0.21]], [0.42, [0.027, 0.048, 0.145]], [1, [0.012, 0.022, 0.075]]];
const skyColour = (y) => {
  let c = vec3(...SKY[0][1]);
  for (let i = 1; i < SKY.length; i++) c = mix(c, vec3(...SKY[i][1]), clamp(y.sub(SKY[i - 1][0]).div(SKY[i][0] - SKY[i - 1][0]), 0, 1));
  return c.mul(4);
};

/* ---------- loading ---------- */
// the one-file version of the site (tools/build_standalone.py) carries these files inside itself
export const asset = (url) => globalThis.LUMIS_FILES?.[url] || url;
const getJSON = (url) => fetch(asset(url)).then((r) => { if (!r.ok) throw new Error(`${r.status} ${url}`); return r.json(); });
const bytes = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)).buffer;
const nextFrame = () => new Promise((r) => setTimeout(r, 0));

function loadTexture(url) {
  return new Promise((res, rej) => new T.TextureLoader().load(asset(url), (t) => {
    t.flipY = false;
    t.colorSpace = T.SRGBColorSpace;
    t.anisotropy = 4;
    res(t);
  }, undefined, () => rej(new Error(url))));
}

function geometryOf(m) {
  const g = new T.BufferGeometry();
  const qp = new Uint16Array(bytes(m.p)), pos = new Float32Array(m.n * 3);
  for (let i = 0; i < m.n; i++) for (let c = 0; c < 3; c++) pos[i * 3 + c] = m.lo[c] + (qp[i * 4 + c] / 65535) * m.span[c];
  g.setAttribute('position', new T.BufferAttribute(pos, 3));
  const nor = new Float32Array(m.n * 3);
  if (m.nr) {
    const qn = new Int8Array(bytes(m.nr));
    for (let i = 0; i < m.n; i++) for (let c = 0; c < 3; c++) nor[i * 3 + c] = qn[i * 4 + c] / 127;
  } else for (let i = 0; i < m.n; i++) nor[i * 3 + 1] = 1;
  g.setAttribute('normal', new T.BufferAttribute(nor, 3));
  if (m.uv) {
    const qu = new Uint16Array(bytes(m.uv)), u = new Float32Array(m.n * 2);
    for (let i = 0; i < m.n * 2; i++) u[i] = qu[i] / 65535;
    g.setAttribute('uv', new T.BufferAttribute(u, 2));
  }
  const ib = bytes(m.i);
  g.setIndex(new T.BufferAttribute(m.big ? new Uint32Array(ib) : new Uint16Array(ib), 1));
  return g;
}

/* ---------- the house ---------- */
export async function createHouse(canvas, { manifest, cameras, reduce = false, forceWebGL = false, lite = false, onFrame = () => {} }) {
  const renderer = new T.WebGPURenderer({ canvas, antialias: true, powerPreference: 'high-performance', alpha: false, forceWebGL });
  await renderer.init();
  const backend = renderer.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL 2';
  renderer.toneMapping = T.AgXToneMapping;
  renderer.toneMappingExposure = 2.6;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  const maxDpr = Math.min(window.devicePixelRatio || 1, lite ? 1.5 : 2);
  let dpr = Math.min(maxDpr, 1.5);
  renderer.setPixelRatio(dpr);

  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(45, 1, 0.05, 90);
  const bright = uniform(1), skyGain = uniform(0.30), contrast = uniform(1.08), saturation = uniform(1.08);
  const gain = Object.fromEntries(Object.entries(LOOK).map(([id, l]) => [id, Object.fromEntries(Object.entries(l).map(([k, v]) => [k, uniform(v)]))]));
  let warmth = 0;
  const dir = normalize(positionWorld.sub(cameraPosition));
  scene.backgroundNode = skyColour(max(T.TSL.positionWorldDirection.y, 0)).mul(skyGain);

  // one state per room, usable before the room is loaded
  const beam = { from: uniform(new T.Vector3()), axis: uniform(new T.Vector3(0, -1, 0)) };
  const state = {};
  for (const id of ROOMS) state[id] = { level: 0, K: 2700, I: uniform(0), tint: uniform(new T.Color(...lampColour(2700))) };
  const rooms = {};

  /* ---------- live reflections: varnished wood, brass and the window panes mirror the lamps and the windows ---------- */
  function lampsSeen(entry, id, P, R, rough) {
    let sum = float(0);
    for (const l of entry.lamps || []) {
      const sphere = l.type === 'sfera';
      const centre = toThree([l.pos[0], l.pos[1], l.pos[2] + (sphere ? l.h * 0.5 : 0.122)]);
      const rad = sphere ? 0.098 : 0.062;
      const L = vec3(centre).sub(P), along = dot(L, R);
      const off = L.sub(R.mul(along));
      const d = sphere ? length(off) : length(off.mul(vec3(1, 0.68, 1)));
      const blur = along.mul(rough * rough * 1.4).add(0.012);
      const edge = float(rad);
      const m = smoothstep(edge.add(blur), max(edge.sub(blur), 0), d).mul(step(0.05, along));
      sum = sum.add(m.mul(edge.mul(edge).div(edge.add(blur.mul(0.7)).pow(2))).mul((l.glow ?? 20)).mul(gain[id].shade));
    }
    return vec3(sum).mul(state[id].tint).mul(state[id].I).mul(bright);
  }
  function windowsSeen(entry, P, R, rough) {
    let sum = vec3(0);
    for (const [side, a, b, c, d] of entry.windows || []) {
      const along = side === 'left' ? 'x' : 'z', plane = side === 'back' ? -entry.d : side === 'front' ? -entry.front : 0;
      const r = R[along], k = float(plane).sub(P[along]).div(r);
      const hit = P.add(R.mul(k));
      const h = side === 'left' ? hit.z.negate() : hit.x;
      const blur = clamp(k, 0, 12).mul(rough * rough * 1.1).add(0.015);
      const box = (x, lo, hi) => smoothstep(float(lo).sub(blur), float(lo).add(blur), x).mul(smoothstep(float(hi).add(blur), float(hi).sub(blur), x));
      sum = sum.add(skyColour(max(R.y, 0)).mul(box(h, a, b)).mul(box(hit.y, c, d)).mul(step(0, k)));
    }
    return sum;
  }
  const glossNode = (entry, id, rough) => {
    // boards are never perfectly flat: a slow ripple breaks up the mirror image
    const P = positionWorld;
    const wob = vec3(sin(P.x.mul(5.1).add(P.z.mul(37))).mul(0.006), 0, sin(P.z.mul(9.3).add(P.x.mul(2.2))).mul(0.005));
    const N = normalize(normalWorld.add(wob));
    const R = reflect(dir, N);
    const f = pow(float(1).sub(clamp(dot(N, dir.negate()), 0, 1)), 5).mul(0.62).add(0.035);
    return lampsSeen(entry, id, P, R, rough).add(windowsSeen(entry, P, R, rough)).mul(f);
  };
  const metalNode = (entry, id, colour, rough) => {
    const R = reflect(dir, normalWorld), base = vec3(...colour);
    const ambient = mix(vec3(0.010, 0.010, 0.013), vec3(0.055, 0.066, 0.11), smoothstep(-0.5, 0.9, R.y));
    const lamp = lampsNear(entry, id, positionWorld, normalWorld, 0.35);
    return base.mul(ambient.add(windowsSeen(entry, positionWorld, R, rough).mul(0.8)).add(lampsSeen(entry, id, positionWorld, R, rough + 0.12).mul(1.2)).add(lamp.mul(0.9)));
  };
  // soft direct light for leaves and other live things
  function lampsNear(entry, id, P, N, wrap) {
    let sum = float(0);
    for (const l of entry.lamps || []) {
      const L = vec3(toThree(l.light)).sub(P), d2 = max(dot(L, L), 0.02);
      const nl = clamp(dot(N, L.div(sqrt(d2))).mul(1 - wrap).add(wrap), 0, 1);
      sum = sum.add(nl.div(d2).mul((l.watts / (4 * Math.PI * Math.PI)) * 0.16));
    }
    return vec3(sum).mul(state[id].tint).mul(state[id].I).mul(bright);
  }

  /* ---------- rooms ---------- */
  const mapUrl = (m) => (lite && m.small) || m.src;
  async function addRoom(id) {
    if (rooms[id]) return rooms[id];
    const entry = manifest.rooms[id], M = entry.maps, live = id === 'salon';
    const need = [getJSON(entry.geometry), loadTexture(mapUrl(M.dusk))];
    if (id === 'afara') need.push(...ROOMS.map((r) => loadTexture(M[`lamp-${r}`].src)));
    else need.push(loadTexture(mapUrl(M.lamp)), loadTexture(M['shade-dusk'].src), loadTexture(M['shade-lamp'].src), live ? loadTexture(mapUrl(M.albedo)) : null);
    const [geo, dusk, ...rest] = await Promise.all(need);
    const group = new T.Group();
    const G = gain[id];
    const st = state[id];
    let light = texture(dusk, uv()).rgb.mul(M.dusk.scale).mul(G.dusk);
    if (id === 'afara') ROOMS.forEach((r, i) => { light = light.add(texture(rest[i], uv()).rgb.mul(M[`lamp-${r}`].scale).mul(G.lamp).mul(state[r].tint).mul(state[r].I).mul(bright)); });
    else light = light.add(texture(rest[0], uv()).rgb.mul(M.lamp.scale).mul(G.lamp).mul(st.tint).mul(st.I).mul(bright));

    for (const m of geo.meshes) {
      const g = geometryOf(m);
      let mt;
      if (m.kind === 'bake' || m.kind === 'gloss') {
        const extra = m.kind === 'gloss' && id !== 'afara' ? glossNode(entry, id, m.rough ?? 0.35) : null;
        if (live) {
          mt = new T.MeshLambertNodeMaterial();
          // direct light leaves the shade through the bottom opening; a 6 cm bulb makes its edge very soft
          const away = normalize(positionWorld.sub(beam.from));
          mt.colorNode = texture(rest[3], uv()).rgb.mul(M.albedo.scale).mul(smoothstep(0.70, 0.955, dot(away, beam.axis)));
          mt.emissiveNode = extra ? light.add(extra) : light;
        } else {
          mt = new T.MeshBasicNodeMaterial();
          mt.colorNode = extra ? light.add(extra) : light;
        }
        if (/voal|perdea/.test(m.name)) mt.side = T.DoubleSide;
      } else if (m.kind === 'metal') {
        mt = new T.MeshBasicNodeMaterial();
        mt.colorNode = metalNode(entry, id, m.color, m.rough ?? 0.3);
      } else if (m.kind === 'glass') {
        if (id === 'afara') continue;
        mt = new T.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide });
        const N = normalWorld, R = reflect(dir, N);
        const f = pow(float(1).sub(clamp(abs(dot(N, dir)), 0, 1)), 5).mul(0.9).add(0.045);
        mt.colorNode = lampsSeen(entry, id, positionWorld, R, 0.04).mul(f);
      } else {
        mt = new T.MeshBasicNodeMaterial({ side: T.DoubleSide });
        const c = vec3(...(m.color || [0.02, 0.02, 0.02]));
        const N = normalWorld.mul(T.TSL.faceDirection);
        mt.colorNode = c.mul(vec3(0.10, 0.125, 0.21).mul(N.y.mul(0.35).add(0.65)).add(id === 'afara' ? vec3(0) : lampsNear(entry, id, positionWorld, N, 0.45)));
      }
      const mesh = new T.Mesh(g, mt);
      if (live && m.kind !== 'glass') { mesh.castShadow = m.name !== 'tavan'; mesh.receiveShadow = m.kind !== 'live' && m.kind !== 'metal'; }
      mesh.matrixAutoUpdate = false;
      group.add(mesh);
      await nextFrame();
    }

    // the LUMIS lamps
    const R = { id, entry, group, lamps: [], light: null, pivot: null };
    if (id !== 'afara') {
      // ribs: a touch darker in the grooves, on top of the baked light
      const rib = T.TSL.attribute('rib', 'float');
      const sd = texture(rest[1], uv()).rgb.mul(M['shade-dusk'].scale).mul(G.dusk).mul(rib.mul(0.45).add(0.72));
      const sl = texture(rest[2], uv()).rgb.mul(M['shade-lamp'].scale).mul(G.shade).mul(rib.mul(0.5).add(0.68));
      const shadeMat = new T.MeshBasicNodeMaterial({ side: T.DoubleSide });
      shadeMat.colorNode = sd.add(sl.mul(st.tint).mul(st.I).mul(bright));
      const bulbMat = new T.MeshBasicNodeMaterial();
      bulbMat.colorNode = vec3(0.03, 0.032, 0.04).add(vec3(st.tint).mul(st.I).mul(bright).mul(9));
      const brass = new T.MeshBasicNodeMaterial();
      brass.colorNode = metalNode(entry, id, [0.80, 0.58, 0.29], 0.28);
      const dark = new T.MeshBasicNodeMaterial();
      dark.colorNode = vec3(0.018, 0.017, 0.016).mul(vec3(0.16, 0.19, 0.3).add(lampsNear(entry, id, positionWorld, normalWorld, 0.4)));
      entry.lamps.forEach((l, i) => {
        const pos = toThree(l.pos), pivot = new T.Group();
        const top = l.type === 'sfera' ? l.ceiling : l.pos[2];
        pivot.position.set(pos.x, top, pos.z);
        const a = shadeArrays(l, entry.shade, i);
        const g = new T.BufferGeometry();
        g.setAttribute('position', new T.BufferAttribute(a.position, 3));
        g.setAttribute('normal', new T.BufferAttribute(a.normal, 3));
        g.setAttribute('uv', new T.BufferAttribute(a.uv, 2));
        g.setAttribute('rib', new T.BufferAttribute(a.rib, 1));
        g.setIndex(new T.BufferAttribute(a.index, 1));
        const shade = new T.Mesh(g, shadeMat);
        shade.position.y = l.pos[2] - top;
        shade.rotation.y = l.spin;
        shade.castShadow = false;
        pivot.add(shade);
        if (l.type === 'sfera') {
          const put = (geom, mat, y) => { const m = new T.Mesh(geom, mat); m.position.y = l.pos[2] + l.h + y - top; pivot.add(m); return m; };
          const lathe = (pts, n) => new T.LatheGeometry(pts.map(([x, y]) => new T.Vector2(x, y)), n);
          put(lathe([[0.021, 0], [l.r, 0], [l.r, 0.0038], [l.r - 0.0012, 0.005], [0.021, 0.005]], 96), brass, 0);
          put(lathe([[0, -0.055], [0.0205, -0.055], [0.0205, 0.040], [0.0165, 0.045], [0, 0.045]], 40), dark, 0.012);
          const L = top - (l.pos[2] + l.h + 0.055);
          put(new T.CylinderGeometry(0.0031, 0.0031, L, 10), dark, 0.055 + L / 2);
          const bulb = new T.Mesh(new T.SphereGeometry(0.03, 24, 16), bulbMat);
          bulb.position.y = l.light[2] - top - 0.004;
          pivot.add(bulb);
        }
        group.add(pivot);
        R.lamps.push({ item: l, pivot, centre: toThree([l.pos[0], l.pos[1], l.pos[2] + (l.type === 'sfera' ? l.h * 0.5 : 0.122)]) });
      });
      R.pivot = R.lamps[0].pivot;
      if (live) {
        const l = entry.lamps[0];
        const pl = new T.PointLight(0xffffff, 0, 0, 2);
        pl.position.y = l.light[2] - l.ceiling;
        pl.castShadow = true;
        pl.shadow.mapSize.set(1024, 1024);
        pl.shadow.camera.near = 0.012;
        pl.shadow.camera.far = 9;
        pl.shadow.bias = -0.002;
        pl.shadow.normalBias = 0.012;
        pl.shadow.radius = 7;
        pl.shadow.autoUpdate = false;
        pl.shadow.needsUpdate = true;
        R.pivot.add(pl);
        R.light = pl;
        beam.from.value.copy(toThree(l.light));
        // the pull cord, drawn live because it stretches
        const p = entry.info.pull, topP = toThree(p.top);
        const cord = new T.Mesh(new T.CylinderGeometry(0.0012, 0.0012, 1, 8), dark);
        const wood = new T.MeshBasicNodeMaterial();
        wood.colorNode = vec3(0.50, 0.27, 0.12).mul(vec3(0.16, 0.19, 0.30).add(lampsNear(entry, id, positionWorld, normalWorld, 0.3).mul(1.4)));
        const knob = new T.Mesh(new T.LatheGeometry([[0, -0.052], [0.007, -0.050], [0.0125, -0.040], [0.0135, -0.030], [0.0105, -0.012], [0.005, -0.002], [0.0022, 0], [0, 0]].map(([x, y]) => new T.Vector2(x, y)), 40), wood);
        const pull = new T.Group();
        pull.position.copy(topP);
        pull.add(cord, knob);
        group.add(pull);
        R.pull = { group: pull, cord, knob, rest: p.top[2] - p.end };
        stretch(R.pull, 0);
      }
    }
    scene.add(group);
    rooms[id] = R;
    setLamp(id, {});
    invalidate(4);
    return R;
  }
  async function addGarden() {
    const geo = await getJSON(manifest.rooms.afara.garden);
    for (const m of geo.meshes) {
      const mt = new T.MeshBasicNodeMaterial({ side: T.DoubleSide });
      mt.colorNode = vec3(...m.color).mul(vec3(0.16, 0.2, 0.36)).mul(smoothstep(-1, 9, positionWorld.y).mul(0.6).add(0.55));
      const mesh = new T.Mesh(geometryOf(m), mt);
      mesh.matrixAutoUpdate = false;
      scene.add(mesh);
      await nextFrame();
    }
    invalidate(3);
  }

  /* ---------- picture: restrained bloom, faint rays round the live lamp, vignette, dither ---------- */
  const pipeline = new T.RenderPipeline(renderer);
  pipeline.outputColorTransform = false;
  const scenePass = pass(scene, camera);
  const colour = scenePass.getTextureNode('output');
  const rays = uniform(0);
  function compose(raysNode, from = colour) {
    let c = from.rgb.add(T.bloom(from, 0.16, 0.55, 1.1).rgb);
    if (raysNode) c = c.add(raysNode);
    // a little contrast and saturation before AgX, which is gentle by design
    c = pow(max(c, 0).div(0.18), vec3(contrast)).mul(0.18);
    c = max(mix(vec3(luminance(c)), c, saturation), 0);
    const q = screenUV.sub(0.5);
    c = c.mul(float(1).sub(dot(q, q).mul(0.62)));
    const out = renderOutput(vec4(c, 1));
    return vec4(out.rgb.add(interleavedGradientNoise(screenCoordinate).sub(0.5).div(170)), 1);
  }
  pipeline.outputNode = compose(null);
  let raysOn = false;
  function enableRays() {
    const l = rooms.salon?.light;
    if (raysOn || !l || lite || reduce) return;
    raysOn = true;
    try {
      const g = T.godrays(scenePass.getTextureNode('depth'), camera, l);
      g.raymarchSteps.value = 36;
      g.density.value = 0.35;
      g.maxDensity.value = 0.28;
      g.distanceAttenuation.value = 2.4;
      pipeline.outputNode = compose(vec3(g.getTextureNode().r).mul(state.salon.tint).mul(rays));
      pipeline.needsUpdate = true;
      invalidate(3);
    } catch (e) { console.info('LUMIS: light rays unavailable', e.message); }
  }

  /* ---------- another stage on the same canvas (the light lab) ---------- */
  let view = null;
  function makeView({ scene: s, camera: c, resize: fit, update }) {
    const p = new T.RenderPipeline(renderer);
    p.outputColorTransform = false;
    p.outputNode = compose(null, pass(s, c).getTextureNode('output'));
    return { pipeline: p, camera: c, fit, update };
  }
  function show(v) { view = v; if (v) { v.camera.aspect = innerWidth / innerHeight; v.fit?.(); v.camera.updateProjectionMatrix(); } invalidate(3); }

  /* ---------- camera ---------- */
  const aspectKey = () => { const a = innerWidth / innerHeight; return a < 0.85 ? 'portrait' : a > 2.0 ? 'ultrawide' : 'landscape'; };
  let path = null, where = 0, key = '';
  function buildPath() {
    key = aspectKey();
    const k = cameras[key];
    path = {
      at: k.map((s) => s.k),
      pos: new T.CatmullRomCurve3(k.map((s) => toThree(s.pos)), false, 'centripetal'),
      look: new T.CatmullRomCurve3(k.map((s) => toThree(s.look)), false, 'centripetal'),
      fov: k.map((s) => s.fov)
    };
  }
  const p0 = new T.Vector3(), l0 = new T.Vector3();
  const sway = { x: 0, y: 0 };
  function placeCamera() {
    const { at, pos, look, fov } = path, n = at.length - 1;
    let i = 0;
    while (i < n - 1 && where > at[i + 1]) i++;
    const w = Math.min(1, Math.max(0, (where - at[i]) / (at[i + 1] - at[i])));
    const t = (i + w) / n;
    pos.getPoint(t, p0); look.getPoint(t, l0);
    camera.position.copy(p0);
    camera.lookAt(l0);
    camera.translateX(sway.x); camera.translateY(sway.y);
    camera.fov = fov[i] + (fov[i + 1] - fov[i]) * w;
    camera.updateProjectionMatrix();
    // draw only what can be seen from here
    for (const id of ROOMS) {
      const s = ROOMS.indexOf(id);
      if (rooms[id]) rooms[id].group.visible = where > 3.25 || Math.abs(where - s) < 1.02;
    }
    if (rooms.afara) rooms.afara.group.visible = where > 3.05 || where < 1.2;
  }
  function moveTo(u) { if (Math.abs(u - where) < 1e-5) return; where = u; placeCamera(); invalidate(1); }
  function resize() {
    renderer.setSize(innerWidth, innerHeight, false);
    camera.aspect = innerWidth / innerHeight;
    if (aspectKey() !== key) buildPath();
    placeCamera();
    if (view) show(view);
    invalidate(2);
  }
  addEventListener('resize', resize);

  /* ---------- frames only when something changes; resolution follows the frame time ---------- */
  let dirty = 0, last = performance.now(), slow = 0, fast = 0, streak = 0;
  const invalidate = (n = 1) => { dirty = Math.max(dirty, n); };
  const tickers = new Set();
  function tick(now) {
    const raw = now - last, dt = Math.min(0.05, raw / 1000); last = now;
    for (const f of tickers) if (f(dt) === true) invalidate(1);
    if (dirty <= 0) { streak = 0; return; }
    dirty--;
    (view ? view.pipeline : pipeline).render();
    onFrame();
    if (++streak > 4 && raw < 200) {                // only while frames follow each other
      if (raw > 25) { slow++; fast = 0; } else if (raw < 14) { fast++; slow = 0; }
      if (slow > 14 && dpr > 0.7) { dpr = Math.max(0.7, dpr - 0.2); renderer.setPixelRatio(dpr); slow = 0; invalidate(1); }
      if (fast > 140 && dpr < maxDpr) { dpr = Math.min(maxDpr, dpr + 0.2); renderer.setPixelRatio(dpr); fast = 0; invalidate(1); }
    }
  }
  const run = (on) => renderer.setAnimationLoop(on ? tick : null);
  document.addEventListener('visibilitychange', () => { last = performance.now(); run(!document.hidden); if (!document.hidden) invalidate(2); });

  /* ---------- lamps ---------- */
  function setLamp(id, { level, K }) {
    const s = state[id];
    if (!s) return;
    if (level !== undefined) s.level = level;
    if (K !== undefined) s.K = K;
    const c = lampColour(Math.min(6500, Math.max(1500, s.K + warmth)));
    s.tint.value.setRGB(...c);
    s.I.value = s.level;
    const l = rooms[id]?.light;
    if (l) {
      l.color.setRGB(...c);
      l.intensity = (manifest.rooms[id].lamps[0].watts / (4 * Math.PI)) * s.level * bright.value * gain[id].live.value;
      rays.value = s.level * bright.value * 0.5;
    }
    invalidate(2);
  }
  function setDimmer(b, w) { bright.value = b; warmth = w; ROOMS.forEach((id) => setLamp(id, {})); }

  // a damped pendulum, nudged when the cord is pulled: the shadows sweep across the room
  const swing = { a: 0, v: 0, b: 0, w: 0 };
  tickers.add((dt) => {
    const r = rooms.salon;
    if (!r || (Math.abs(swing.a) + Math.abs(swing.v) + Math.abs(swing.b) + Math.abs(swing.w) < 4e-4)) return false;
    const L = r.entry.lamps[0].ceiling - r.entry.lamps[0].light[2], g = 9.81 / L;
    swing.v += (-g * Math.sin(swing.a) - 0.75 * swing.v) * dt; swing.a += swing.v * dt;
    swing.w += (-g * Math.sin(swing.b) - 0.75 * swing.w) * dt; swing.b += swing.w * dt;
    r.pivot.rotation.set(swing.b, 0, swing.a);
    if (r.light) {
      r.light.shadow.needsUpdate = true;
      r.light.getWorldPosition(beam.from.value);
      beam.axis.value.set(0, -1, 0).applyQuaternion(r.pivot.quaternion);
    }
    return true;
  });
  const kick = (v) => { if (!reduce) { swing.v += v; swing.w -= v * 0.45; invalidate(1); } };

  function stretch(p, d) {
    const L = p.rest + d;
    p.cord.scale.y = L; p.cord.position.y = -L / 2; p.knob.position.y = -L;
  }
  function pullCord(d) { const p = rooms.salon?.pull; if (p) { stretch(p, d); invalidate(1); } }

  const v = new T.Vector3();
  function project(p) {
    v.copy(p).project(camera);
    return { x: (v.x * 0.5 + 0.5) * innerWidth, y: (0.5 - v.y * 0.5) * innerHeight, ahead: v.z < 1 };
  }
  const lampScreen = (id) => { const r = rooms[id]; if (!r) return null; r.pivot.updateWorldMatrix(true, false); return project(r.light ? r.light.getWorldPosition(new T.Vector3()) : r.lamps[0].centre); };
  const knobScreen = () => { const p = rooms.salon?.pull; return p ? project(p.knob.getWorldPosition(new T.Vector3())) : null; };
  const metresPerPixel = () => {
    const p = rooms.salon?.pull;
    if (!p) return 0.002;
    const d = p.knob.getWorldPosition(new T.Vector3()).distanceTo(camera.position);
    return (2 * d * Math.tan((camera.fov * Math.PI) / 360)) / innerHeight;
  };

  buildPath();
  resize();
  run(true);
  return {
    backend, renderer, scene, camera, rooms, state, manifest, addRoom, addGarden, setLamp, setDimmer, kick, pullCord, moveTo, enableRays,
    lampScreen, knobScreen, metresPerPixel, invalidate, makeView, show, warmed: (k) => lampColour(Math.min(6500, Math.max(1500, k + warmth))), tickers, sway, placeCamera, get where() { return where; }, get dpr() { return dpr; },
    get onStage() { return view; }, onFrame(f) { onFrame = f; },
    tune: { bright, skyGain, contrast, saturation, gain, renderer }, draw: () => { placeCamera(); pipeline.render(); }
  };
}
