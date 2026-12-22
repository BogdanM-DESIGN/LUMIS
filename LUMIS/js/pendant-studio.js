// 3D preview of a configured pendant (lustră): one sphere or three on a round canopy.
// Shapes come from js/pendant-geometry.js (same numbers as the printed shades); the light is an
// artistic preview, not a photometric simulation.
import * as THREE from '../vendor/three.module.min.js';
import { shadeSurface, PENDANT } from './pendant-geometry.js';
import { environment } from './studio.js';

const DAY_BG = 0x2A3754, NIGHT_BG = 0x12182A; // the same dusk as the page
const LAYOUTS = {
  1: { trepte: [[0, 0, 0]], cascada: [[0, 0, 0]] },
  // cords hang from the canopy's holes (72 mm from its centre); the spheres are wider than the
  // holes are apart, so the three always hang at different heights
  3: {
    trepte: [[-62, -36, 480], [62, -36, 240], [0, 72, 0]],
    cascada: [[0, 72, 470], [-62, -36, 240], [62, -36, 0]]
  }
};
const CANOPY_R = { 1: 60, 3: 115 };
const CORD_TOP = 1150;   // mm above the lowest shade's bottom opening

export function createPendantStudio(canvas, { reduceMotion = false } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  scene.environment = environment(renderer).texture;          // something for the ring to reflect
  const cam = new THREE.PerspectiveCamera(30, 1, 10, 20000);
  const hemi = new THREE.HemisphereLight(0xFFFFFF, 0xE3D5C3, 1.1);
  const key = new THREE.DirectionalLight(0xFFF1DE, 2.2);
  key.position.set(-900, 1400, 1000);
  const fill = new THREE.DirectionalLight(0xEAF0F7, 0.5);
  fill.position.set(900, 400, 800);
  scene.add(hemi, key, fill);

  const pla = new THREE.MeshPhysicalMaterial({ color: 0xF1EDE6, roughness: 0.8, sheen: 0.5, sheenRoughness: 0.8, sheenColor: 0xffffff, side: THREE.DoubleSide, envMapIntensity: 0 });
  const glow = { value: 0 };
  const glowTint = new THREE.Color(1.0, 0.69, 0.40);
  const tintU = { value: glowTint };
  pla.onBeforeCompile = (s) => {
    s.uniforms.uGlow = glow;
    s.uniforms.uTint = tintU;
    s.fragmentShader = 'uniform float uGlow;\nuniform vec3 uTint;\n' + s.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      float facing = abs(dot(normalize(vNormal), vec3(0.0, 0.0, 1.0)));
      totalEmissiveRadiance = uTint * uGlow * mix(0.5, 1.2, pow(facing, 0.9));`);
  };
  const collarMat = new THREE.MeshStandardMaterial({ color: 0xC9AE7C, roughness: 0.42, metalness: 0.55 });
  const cordMat = new THREE.MeshStandardMaterial({ color: 0x141414, roughness: 0.55 });
  const canopyMat = new THREE.MeshStandardMaterial({ color: 0xF4F1EC, roughness: 0.9 });

  // the bought E27 lampholder of the cord set, as in the photographs
  const holderMat = new THREE.MeshStandardMaterial({ color: 0x1B1A19, roughness: 0.45, envMapIntensity: 0.5 });
  const holderGeo = new THREE.LatheGeometry([[0, 0], [20.5, 0], [20.5, 48], [19.6, 53], [16.5, 57], [8, 60], [0, 60]].map(([x, y]) => new THREE.Vector2(x, y)), 48);

  const geoCache = {};
  const shadeGeo = (kind, size = 'm') => {
    const key = `${kind}-${size}`;
    if (geoCache[key]) return geoCache[key];
    const s = shadeSurface(kind, 300, 110, size);
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(s.positions, 3));
    g.setIndex(new THREE.BufferAttribute(s.indices, 1));
    g.computeVertexNormals();
    g.userData.height = s.height;
    return (geoCache[key] = g);
  };
  const collarGeos = {};
  const collarGeo = (size) => {
    if (collarGeos[size]) return collarGeos[size];
    const r = PENDANT.top_opening_r * PENDANT.sizes[size] / PENDANT.radius + PENDANT.collar.flange;
    return (collarGeos[size] = new THREE.CylinderGeometry(r, r, PENDANT.collar.thickness, 64));
  };

  const rig = new THREE.Group();
  scene.add(rig);
  let lights = [];
  let state = { shades: ['twist'], collar: '#C9AE7C', lit: false, layout: 'trepte', size: 'm', color: '#F1EDE6', cord: '#161616', canopy: '#F3F0EB' };
  let spin = 0, target = 0, dragging = false, lastX = 0, raf = 0, frame = { ceiling: 1200, lampsTop: 700, width: 380 };

  function build() {
    rig.clear();
    lights = [];
    const n = state.shades.length;
    const slots = LAYOUTS[n][state.layout] || LAYOUTS[n].trepte;
    const top = Math.max(...slots.map((s) => s[2])) + 0;
    const ceiling = top + CORD_TOP;
    state.shades.forEach((kind, i) => {
      const [x, z, y] = slots[i];
      const g = new THREE.Group();
      const geo = shadeGeo(kind, state.size);
      const shade = new THREE.Mesh(geo, pla);
      shade.rotation.y = i * 1.7;
      g.add(shade);
      const h = geo.userData.height;
      const collar = new THREE.Mesh(collarGeo(state.size), collarMat);
      collar.position.y = h + PENDANT.collar.thickness / 2;
      g.add(collar);
      const holder = new THREE.Mesh(holderGeo, holderMat);
      holder.position.y = h;
      g.add(holder);
      const len = ceiling - (y + h + PENDANT.collar.thickness);
      const cord = new THREE.Mesh(new THREE.CylinderGeometry(2.6, 2.6, len, 12), cordMat);
      cord.position.y = h + PENDANT.collar.thickness + len / 2;
      g.add(cord);
      const bulb = new THREE.PointLight(0xFFB86E, 0, 0, 2);
      bulb.position.y = h * 0.5;
      g.add(bulb);
      lights.push(bulb);
      g.position.set(x, y, z);
      rig.add(g);
    });
    const can = new THREE.Mesh(new THREE.CylinderGeometry(CANOPY_R[n], CANOPY_R[n], 30, 96), canopyMat);
    can.position.y = ceiling - 15;
    rig.add(can);
    const sphereH = shadeGeo(state.shades[0], state.size).userData.height;
    frame = { ceiling, lampsTop: top + sphereH + 40, width: n === 3 ? 380 : 230 };
    applyLight();
  }

  function applyLight() {
    const on = state.lit, lv = state.level ?? 1;
    scene.background = new THREE.Color(on ? NIGHT_BG : DAY_BG);
    glow.value = on ? 1.05 * lv : 0;
    const shadeCol = new THREE.Color(state.color);
    pla.color.copy(on ? shadeCol.clone().multiplyScalar(0.92) : shadeCol);
    glowTint.copy(new THREE.Color(1.0, 0.69, 0.40).lerp(shadeCol, 0.45));
    cordMat.color.set(state.cord);
    canopyMat.color.set(state.canopy);
    hemi.intensity = on ? 0.22 : 1.0;
    key.intensity = on ? 0 : 2.2;
    fill.intensity = on ? 0 : 0.5;
    renderer.toneMappingExposure = on ? 1.15 : 1.0;
    lights.forEach((l) => { l.intensity = on ? 2.4e5 * lv : 0; });
    collarMat.color.set(state.collar);
    const metal = state.collar.toUpperCase() === '#C9AE7C';
    collarMat.metalness = metal ? 0.55 : 0;
    collarMat.roughness = metal ? 0.42 : 0.6;
    // lit: the ring and the rosette take their light from the opening at the top of the shade, so their colour stays readable
    [[collarMat, 0.55, 0.5], [canopyMat, 0.34, 0.35], [cordMat, 0.05, 0.4]].forEach(([m, k, e]) => {
      m.envMapIntensity = on ? e * 0.5 : e; m.emissive.copy(m.color).multiply(glowTint); m.emissiveIntensity = on ? k * lv : 0;
    });
  }

  function size() {
    const w = canvas.clientWidth || 600, h = canvas.clientHeight || 600;
    renderer.setSize(w, h, false);
    cam.aspect = w / h;
    cam.updateProjectionMatrix();
  }

  function draw() {
    raf = 0;
    spin += (target - spin) * (reduceMotion ? 1 : 0.14);
    rig.rotation.y = spin;
    // tall viewers show the whole drop up to the canopy; short ones (phones) frame the spheres
    const t = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2));
    const px = canvas.clientHeight || 600;
    const hi = px > 560 ? frame.ceiling + 20 : frame.lampsTop + 120, foot = px > 560 ? 105 : 128;       // foot: room for the controls
    const lo = -hi * Math.min(0.5, foot / Math.max(1, px - foot));
    const cy = (hi + lo) / 2;
    const d = Math.max((hi - lo) / 2 / t, frame.width / 2 / (t * cam.aspect)) * 1.08;
    cam.position.set(0, cy + 30, d);
    cam.lookAt(0, cy, 0);
    renderer.render(scene, cam);
    if (Math.abs(target - spin) > 0.001) raf = requestAnimationFrame(draw);
  }
  const queue = () => { if (!raf) raf = requestAnimationFrame(draw); };

  canvas.addEventListener('pointerdown', (e) => { dragging = true; lastX = e.clientX; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', (e) => { if (!dragging) return; target += (e.clientX - lastX) * 0.01; lastX = e.clientX; queue(); });
  canvas.addEventListener('pointerup', () => { dragging = false; });
  canvas.addEventListener('pointercancel', () => { dragging = false; });
  canvas.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') { target -= 0.3; queue(); e.preventDefault(); }
    if (e.key === 'ArrowRight') { target += 0.3; queue(); e.preventDefault(); }
  });
  const ro = new ResizeObserver(() => { size(); queue(); });
  ro.observe(canvas);

  size();
  build();
  queue();

  return {
    set(next) {
      const rebuild = (next.shades && next.shades.join() !== state.shades.join()) || (next.layout && next.layout !== state.layout) || (next.size && next.size !== state.size);
      state = { ...state, ...next };
      if (rebuild) build(); else applyLight();
      queue();
    },
    reset() { target = 0; queue(); },
    dispose() { ro.disconnect(); cancelAnimationFrame(raf); renderer.dispose(); }
  };
}
