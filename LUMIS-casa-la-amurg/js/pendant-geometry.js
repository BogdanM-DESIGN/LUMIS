// LUMIS pendants (lustre) for the website, in millimetres. Mirrors lampa/lustra.py:
// texture() and sphere_shade() line by line. tests/geometry.test.mjs checks both on samples
// written by lampa/lustra.py (tests/fixtures/pendant-samples.json).
import { LAMP } from '../data/lamp-spec.js';

const P = LAMP.pendant;
const smooth01 = (x) => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); };
const rad = (d) => d * Math.PI / 180;

export const PENDANT = P;

export function thetaRange() {
  const R = P.radius;
  return [Math.asin(P.bottom_opening_r / R), Math.PI - Math.asin(P.top_opening_r / R)];
}

// Outward offset (mm) of the outer surface at azimuth ph and normalised height zn in [0, 1].
export function texture(kind, ph, zn) {
  const s = P.shapes[kind];
  const env = smooth01(zn / s.fade) * smooth01((1 - zn) / s.fade);
  if (kind === 'twist') {
    const phi = s.ribs * (ph + rad(s.twist_deg) * zn);
    const tri = 1 - 2 * Math.acos(Math.max(-1, Math.min(1, Math.cos(phi)))) / Math.PI;
    return s.amplitude * env * (0.5 + 0.5 * (0.75 * tri + 0.25 * Math.cos(phi)));
  }
  if (kind === 'ribbed') {
    const rib = 0.5 + 0.5 * Math.cos(s.ribs * ph);
    return s.amplitude * env * rib ** 0.6;
  }
  if (kind === 'wave') {
    const sway = rad(s.meander_deg) * Math.sin(2 * Math.PI * s.periods * zn);
    const rib = 0.5 + 0.5 * Math.cos(s.ribs * (ph + sway));
    return s.amplitude * env * rib ** 0.7;
  }
  throw new Error(kind);
}

// Outer surface only (what the website shows), y up, y = 0 at the bottom opening.
// size: 'm' (Ø 20 cm) or 's' (Ø 16 cm); the openings scale with the sphere, the texture depth stays in mm.
// Returns { positions: Float32Array, indices: Uint32Array, height }.
export function shadeSurface(kind, nth = 360, nz = 120, size = 'm') {
  const R = P.sizes[size];
  const [t0, t1] = thetaRange();
  const cy = R * Math.cos(t0);
  const pos = new Float32Array(nth * nz * 3);
  let k = 0, height = 0;
  for (let i = 0; i < nz; i++) {
    const th = t0 + (t1 - t0) * i / (nz - 1), zn = i / (nz - 1);
    const st = Math.sin(th), ct = Math.cos(th);
    for (let j = 0; j < nth; j++) {
      const ph = 2 * Math.PI * j / nth;
      const r = R + texture(kind, ph, zn);
      const x = r * st * Math.cos(ph), z = r * st * Math.sin(ph), y = cy - r * ct;
      pos[k++] = x; pos[k++] = y; pos[k++] = -z;
      if (y > height) height = y;
    }
  }
  const idx = new Uint32Array((nz - 1) * nth * 6);
  k = 0;
  for (let i = 0; i < nz - 1; i++) {
    for (let j = 0; j < nth; j++) {
      const a = i * nth + j, b = i * nth + (j + 1) % nth, c = (i + 1) * nth + (j + 1) % nth, d = (i + 1) * nth + j;
      idx[k++] = a; idx[k++] = c; idx[k++] = b;
      idx[k++] = a; idx[k++] = d; idx[k++] = c;
    }
  }
  return { positions: pos, indices: idx, height };
}
