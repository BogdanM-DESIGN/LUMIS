// Colour of a black body at K kelvin, linear sRGB, brightest channel = 1.
// Tanner Helland's fit, linearised; good enough for 1500-6500 K.
export function kelvin(k) {
  const t = k / 100;
  const r = t <= 66 ? 255 : 329.698727446 * (t - 60) ** -0.1332047592;
  const g = t <= 66 ? 99.4708025861 * Math.log(t) - 161.1195681661 : 288.1221695283 * (t - 60) ** -0.0755148492;
  const b = t >= 66 ? 255 : t <= 19 ? 0 : 138.5177312231 * Math.log(t - 10) - 305.0447927307;
  const lin = [r, g, b].map((v) => {
    const c = Math.min(255, Math.max(0, v)) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  const m = Math.max(...lin);
  return lin.map((v) => v / m);
}

// The same colour as a CSS rgb() string, for the page.
export function kelvinCss(k, a = 1) {
  const s = kelvin(k).map((v) => Math.round(255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055)));
  return `rgb(${s[0]} ${s[1]} ${s[2]} / ${a})`;
}

// The same light as a camera balanced for the evening sees it (white at 4600 K): warm, not orange.
const WHITE = kelvin(4600);
export function lampColour(k) {
  const c = kelvin(k).map((v, i) => v / WHITE[i]);
  const m = Math.max(...c);
  return c.map((v) => v / m);
}
export function lampCss(k, a = 1) {
  const s = lampColour(k).map((v) => Math.round(255 * (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055)));
  return `rgb(${s[0]} ${s[1]} ${s[2]} / ${a})`;
}
