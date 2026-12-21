// The LUMIS shades as grids with a clean u (around) / v (up) map, y up, in metres.
// Exactly the grid of tools/blender/piese.py shade_grid(), so the light baked there lands on this geometry.
import { texture, thetaRange, PENDANT } from '../pendant-geometry.js';
import { shadeRadius, LAMP } from '../geometry.js';

const MM = 0.001, TAU = Math.PI * 2;

function rings(item) {
  if (item.type === 'sfera') {
    const R0 = PENDANT.sizes[item.size], [t0, t1] = thetaRange();
    return (ph, z, inner) => {
      const th = t0 + (t1 - t0) * z;
      const r = inner ? R0 - PENDANT.wall : R0 + texture(item.kind, ph, z);
      return [r * Math.sin(th) * Math.cos(ph), r * Math.sin(th) * Math.sin(ph), R0 * Math.cos(t0) - r * Math.cos(th)];
    };
  }
  const S = LAMP.shade;
  return (ph, z, inner) => {
    const r = inner ? (item.kind === 'litho' ? S.radius - 2 : S.radius * 0.9) : shadeRadius(item.kind, ph, z);
    return [r * Math.cos(ph), r * Math.sin(ph), S.z0 + z * S.height];
  };
}

export function shadeArrays(item, { nth, nz, ni, tiles }, index = 0) {
  const at = rings(item), n = nth + 1, rows = nz + ni;
  const position = new Float32Array(n * rows * 3), uv = new Float32Array(n * rows * 2), normal = new Float32Array(n * rows * 3), rib = new Float32Array(n * rows);
  for (let i = 0; i < rows; i++) {
    const inner = i >= nz, k = i - nz;
    const z = inner ? 1 - k / (ni - 1) : i / (nz - 1);
    const v = inner ? 0.245 * z : 0.25 + 0.75 * z;
    for (let j = 0; j < n; j++) {
      const q = i * n + j, ph = (TAU * j) / nth, p = at(ph, z, inner);
      rib[q] = inner ? 0.6 : Math.hypot(p[0], p[1]);
      position[q * 3] = p[0] * MM; position[q * 3 + 1] = p[2] * MM; position[q * 3 + 2] = -p[1] * MM;
      uv[q * 2] = (index + 0.004 + (j / nth) * 0.992) / tiles;
      uv[q * 2 + 1] = 1 - v;                       // images are stored top row first
    }
  }
  // how far each point stands out within its ring: 0 in a groove, 1 on a ridge (smooth rings: 0.6)
  for (let i = 0; i < nz; i++) {
    const r = rib.subarray(i * n, i * n + n), lo = Math.min(...r), hi = Math.max(...r);
    const k = Math.min(1, (hi - lo) / 1.2);
    for (let j = 0; j < n; j++) r[j] = 0.6 * (1 - k) + k * (hi > lo ? (r[j] - lo) / (hi - lo) : 0.6);
  }
  const idx = new Uint32Array((rows - 1) * nth * 6);
  let o = 0;
  for (let i = 0; i < rows - 1; i++) for (let j = 0; j < nth; j++) {
    const a = i * n + j, b = a + 1, c = a + n + 1, d = a + n;
    idx.set([a, b, c, a, c, d], o); o += 6;
  }
  // smooth normals, joined across the seam at the back
  const e = (a, b, c) => {
    const P = position, x1 = P[b * 3] - P[a * 3], y1 = P[b * 3 + 1] - P[a * 3 + 1], z1 = P[b * 3 + 2] - P[a * 3 + 2];
    const x2 = P[c * 3] - P[a * 3], y2 = P[c * 3 + 1] - P[a * 3 + 1], z2 = P[c * 3 + 2] - P[a * 3 + 2];
    return [y1 * z2 - z1 * y2, z1 * x2 - x1 * z2, x1 * y2 - y1 * x2];
  };
  for (let t = 0; t < idx.length; t += 3) {
    const f = e(idx[t], idx[t + 1], idx[t + 2]);
    for (let k = 0; k < 3; k++) for (let c = 0; c < 3; c++) normal[idx[t + k] * 3 + c] += f[c];
  }
  for (let i = 0; i < rows; i++) for (let c = 0; c < 3; c++) {
    const a = (i * n) * 3 + c, b = (i * n + nth) * 3 + c, s = normal[a] + normal[b];
    normal[a] = normal[b] = s;
  }
  for (let q = 0; q < n * rows; q++) {
    const l = Math.hypot(normal[q * 3], normal[q * 3 + 1], normal[q * 3 + 2]) || 1;
    normal[q * 3] /= l; normal[q * 3 + 1] /= l; normal[q * 3 + 2] /= l;
  }
  return { position, normal, uv, rib, index: idx };
}
