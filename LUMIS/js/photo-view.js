// The photo pane of a product sheet: the catalogue picture with the lamp off and on, exactly aligned, so the light can
// be switched and dimmed. Files: foto/<name>-card-<stins|aprins>-<width>.<avif|webp>.
import { photoSet } from '../data/catalog.js';

const asset = (u) => globalThis.LUMIS_FILES?.[u] || u;
export function pictureHtml(name, state, cls, alt, sizes, lazy = true) {
  const p = photoSet(name, state);
  return `<picture class="${cls}"><source type="image/avif" srcset="${p.avif}" sizes="${sizes}"><img src="${p.src}" srcset="${p.webp}" sizes="${sizes}" width="1200" height="1500"${lazy ? ' loading="lazy"' : ''} decoding="async" alt="${alt}"></picture>`;
}

export function photoView(pane) {
  let on = null, state = { lit: true, level: 1 };
  const paint = () => { if (on) on.style.opacity = state.lit ? String(0.12 + 0.88 * state.level) : '0'; };
  return {
    show(name, alt) {
      if (globalThis.LUMIS_FILES) pane.innerHTML = ['stins', 'aprins'].map((s) => `<picture class="ph-${s}"><img src="${asset(`foto/${name}-card-${s}-800.webp`)}" alt="${s === 'stins' ? alt : ''}"></picture>`).join('');
      else pane.innerHTML = pictureHtml(name, 'stins', 'ph-stins', alt, '(max-width: 860px) 100vw, 52vw', false) + pictureHtml(name, 'aprins', 'ph-aprins', '', '(max-width: 860px) 100vw, 52vw', false);
      on = pane.querySelector('.ph-aprins');
      paint();
    },
    set(s) { Object.assign(state, s); paint(); }
  };
}
