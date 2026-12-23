// The lamp at its real size beside a familiar object: a 0.75 l wine bottle, about 30 cm tall and 7.5 cm wide.
// Outlines come from the same geometry that is printed.
import { baseProfile, shadeRadius, LAMP } from './geometry.js';
import { PENDANT, thetaRange, texture } from './pendant-geometry.js';

const cm = (mm) => `${(mm / 10).toLocaleString('ro-RO', { maximumFractionDigits: 1 })} cm`;
const outline = (pts) => { // (radius, height up) pairs, bottom to top -> closed symmetric path around x = 0
  const r = pts.map(([x, y]) => `${x.toFixed(1)} ${(-y).toFixed(1)}`), l = [...pts].reverse().map(([x, y]) => `${(-x).toFixed(1)} ${(-y).toFixed(1)}`);
  return `M${r.join('L')}L${l.join('L')}Z`;
};
const BOTTLE = outline([[33, 0], [37, 4], [37.5, 20], [37.5, 178], [36, 194], [30, 212], [19, 230], [14.5, 246], [14, 288], [15.6, 289], [15.6, 297], [14.5, 300]]);

function sphere(kind, size) {
  const [t0, t1] = thetaRange(), R = PENDANT.sizes[size], n = 40;
  return Array.from({ length: n + 1 }, (_, i) => { const z = i / n, t = t0 + (t1 - t0) * z, r = R + Math.max(...Array.from({ length: 18 }, (_, k) => texture(kind, (k / 18) * 0.32, z))); return [r * Math.sin(t), R * Math.cos(t0) - r * Math.cos(t)]; });
}
function frame(parts, w, h, note) {
  const gap = 46, bw = 75, total = w + gap + bw + 120, H = Math.max(h, 300) + 46;
  const lx = 60 + w / 2, bx = 60 + w + gap + bw / 2, floor = H - 16;
  return `<svg viewBox="0 0 ${total.toFixed(0)} ${H.toFixed(0)}" role="img" aria-label="${note}">
    <g fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round">
      <path d="M0 ${floor}H${total}" stroke-opacity=".35"/>
      <g transform="translate(${bx} ${floor})" stroke-opacity=".6"><path d="${BOTTLE}" fill="currentColor" fill-opacity=".06"/></g>
      <g transform="translate(${lx} ${floor})">${parts}</g>
      <path d="M${lx - w / 2 - 20} ${floor - h}V${floor}m-5 0h10m-10 ${-h}h10" stroke-opacity=".7"/>
    </g>
    <text transform="translate(${lx - w / 2 - 28} ${floor - h / 2}) rotate(-90)" text-anchor="middle" font-size="17" fill="currentColor">${cm(h)}</text>
  </svg>`;
}
export function tableScale(shade, base) {
  const S = LAMP.shade, n = 48, top = S.z0 + S.height;
  const body = Array.from({ length: n + 1 }, (_, i) => { const z = i / n; let r = 0; for (let k = 0; k < 24; k++) r = Math.max(r, shadeRadius(shade, (k / 24) * Math.PI * 2, z)); return [r, S.z0 + z * S.height]; });
  const foot = baseProfile(base), w = 2 * Math.max(...body.map(([r]) => r), ...foot.map(([r]) => r));
  return frame(`<path d="${outline(foot)}" fill="currentColor" fill-opacity=".16"/><path d="${outline(body)}" fill="#FFEDD2" fill-opacity=".9" stroke="none"/><path d="${outline(body)}"/>`, w, top, `Lampa are ${cm(top)} înălțime, lângă o sticlă de vin de aproximativ 30 cm`);
}
export function pendantScale(shades, size) {
  const one = sphere(shades[0], size), h1 = one.at(-1)[1], w1 = 2 * Math.max(...one.map(([r]) => r)), step = h1 * 1.18, k = shades.length;
  const h = h1 + step * (k - 1), off = k > 1 ? w1 * 0.31 : 0, w = w1 + 2 * off;
  const parts = shades.map((s, i) => { const x = k > 1 ? [-off, off, 0][i] : 0, y = -step * i; return `<path d="M${x} ${y - h1}V${-h - 60}" stroke-opacity=".5"/><g transform="translate(${x.toFixed(1)} ${y.toFixed(1)})"><path d="${outline(sphere(s, size))}" fill="#FFEDD2" fill-opacity=".9" stroke="none"/><path d="${outline(sphere(s, size))}"/></g>`; }).join('');
  return frame(parts, w, h, `${k > 1 ? 'Cele trei sfere ocupă' : 'Sfera are'} ${cm(h)} înălțime, lângă o sticlă de vin de aproximativ 30 cm`);
}
