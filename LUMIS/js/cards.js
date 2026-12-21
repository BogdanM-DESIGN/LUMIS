// One product card, used twice: by tools/prerender.mjs, which writes the collection into index.html (so it is
// there without JavaScript and before it loads), and by js/main.js if the page ever arrives without them.
import { CARDS, PRODUCTS, PENDANTS, CURRENCY, byId } from '../data/catalog.js';

export const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
export const priceText = (p) => (typeof p === 'number' ? `${p.toLocaleString('ro-RO')} ${CURRENCY}` : 'Preț la lansare');
export const cardId = (c) => (c.kind === 'pendant' ? `${c.product}-${c.shades.join('-')}` : c.product);

const heart = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg>';
const SIZES = '(max-width: 640px) 46vw, (max-width: 1100px) 31vw, 24vw';
const pic = (im, cls, alt) => `<img class="${cls}" src="${im.src}" srcset="${im.srcset}" sizes="${SIZES}" width="960" height="1200" loading="lazy" decoding="async" alt="${alt}">`;

export function cardHtml(c) {
  const item = byId(c.kind === 'pendant' ? PENDANTS : PRODUCTS, c.product);
  const open = c.kind === 'pendant' ? `data-pendant="${c.product}" data-shades="${c.shades.join(',')}"` : `data-open="${c.product}"`;
  const tags = [c.kind, ...(item.personal ? ['foto'] : []), ...c.rooms].join(' ');
  return `<li class="card" data-tags="${tags}" data-fav-id="${cardId(c)}">
  <button class="card-open" type="button" ${open} aria-label="${esc(c.name)}, ${esc(c.sub)}. Deschide și personalizează">
    <span class="card-media">${pic(c.off, 'is-off', `Randare: ${esc(c.alt)}, stinsă`)}${pic(c.on, 'is-on', '')}</span>
  </button>
  <button class="heart" type="button" aria-pressed="false" aria-label="Adaugă ${esc(c.name)} la favorite">${heart}</button>
  <h3 class="card-name">${esc(c.name)}</h3>
  <p class="card-sub">${esc(c.sub)}</p>
  <p class="card-price">${priceText(item.price)}</p>
</li>`;
}

export const cardsHtml = () => CARDS.map(cardHtml).join('\n');
