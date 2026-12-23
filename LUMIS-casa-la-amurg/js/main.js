import { PRODUCTS, BASES, COLORS, RINGS, SPECS, ATELIER, MAX_QTY, CURRENCY, PENDANTS, SHADES, COLLARS, PENDANT_PHOTOS, thumb, byId } from '../data/catalog.js';
import { gsap, Flip } from '../vendor/motion.min.js';
import { photoView } from './photo-view.js';
import { cardsHtml, esc, priceText } from './cards.js';
import { tableScale } from './scale.js';
import { initPendants } from './lustra.js';
import * as Cart from './cart.js';
import { linkHash, parseLink } from './links.js';
import { lithoMap, readPhoto, PLACEMENTS, suggestPlacement } from './litho.js';

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const reduceMQ = matchMedia('(prefers-reduced-motion: reduce)');
const reduce = () => reduceMQ.matches;

let storage = null;
try { storage = window.localStorage; storage.getItem('x'); } catch { storage = null; }

/* ---------- water drop that slides to the active option ---------- */
function attachDrop(seg, getActive) {
  const drop = document.createElement('span');
  drop.className = 'drop';
  drop.setAttribute('aria-hidden', 'true');
  seg.prepend(drop);
  let last = null;
  const place = (animate) => {
    const t = getActive();
    if (!t || !t.offsetWidth) return;
    const box = { x: t.offsetLeft, y: t.offsetTop, w: t.offsetWidth, h: t.offsetHeight };
    const css = (b) => ({ transform: `translate(${b.x}px, ${b.y}px)`, width: `${b.w}px`, height: `${b.h}px` });
    if (animate && last && !reduce() && (last.x !== box.x || last.y !== box.y)) {
      const left = Math.min(last.x, box.x), right = Math.max(last.x + last.w, box.x + box.w);
      const mid = last.y === box.y
        ? { transform: `translate(${left}px, ${box.y + box.h * 0.1}px)`, width: `${(right - left) * 0.9}px`, height: `${box.h * 0.8}px`, offset: 0.45 }
        : { ...css({ x: (last.x + box.x) / 2, y: (last.y + box.y) / 2, w: box.w * 0.8, h: box.h * 0.8 }), offset: 0.45 };
      drop.animate([css(last), mid, css(box)], { duration: 540, easing: 'cubic-bezier(.3, 1.3, .5, 1)' });
    }
    Object.assign(drop.style, css(box));
    last = box;
  };
  new ResizeObserver(() => place(false)).observe(seg);
  return place;
}

/* ---------- links inside the page ---------- */
function goTo(id) {
  const t = document.getElementById(id);
  const inRoom = t?.classList.contains('scene') || t?.classList.contains('lab');
  const below = id === 'top' || inRoom ? 0 : ($('.bar')?.offsetHeight || 0) - 20;       // the header covers the top
  const y = id === 'top' || !t ? 0 : t.getBoundingClientRect().top + window.scrollY - below;
  // far jumps cut instead of flying through every room
  const far = Math.abs(y - window.scrollY) > innerHeight * 3;
  window.scrollTo({ top: y, behavior: reduce() || far ? 'auto' : 'smooth' });
}
document.addEventListener('click', (e) => {
  const a = e.target.closest('[data-go]');
  if (!a) return;
  e.preventDefault();
  if (a.dataset.filterGo) applyFilter(a.dataset.filterGo, false);
  goTo(a.dataset.go);
});

/* ---------- atelier: text now, real photos when they exist ---------- */
$('#atelierList').innerHTML = ATELIER.map((a) => `<li>
  ${a.photo ? `<img src="${a.photo.src}" srcset="${a.photo.srcset}" sizes="(max-width: 640px) 92vw, 30vw" width="${a.photo.width}" height="${a.photo.height}" loading="lazy" decoding="async" alt="${esc(a.photo.alt)}">` : ''}
  <h3>${esc(a.title)}</h3><p>${esc(a.text)}</p></li>`).join('');

/* ---------- collection: the cards are already in the page (tools/prerender.mjs) ---------- */
const grid = $('#grid');
if (!$('.card', grid)) grid.innerHTML = cardsHtml();
const filters = $('#filters');
function applyFilter(f, animate = true) {
  const items = $$('.card', grid), state = animate && !reduce() ? Flip.getState(items, { props: 'opacity' }) : null;
  $$('[data-filter]', filters).forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.filter === f)));
  let shown = 0;
  items.forEach((li) => {
    const on = f === 'toate' || (f === 'fav' ? favs.has(li.dataset.favId) : li.dataset.tags.split(' ').includes(f));
    li.hidden = !on; if (on) shown++;
  });
  $('#favEmpty').hidden = !(f === 'fav' && shown === 0);
  $('#colCount').textContent = `${shown} ${shown === 1 ? 'model' : 'modele'}`;
  if (state) Flip.from(state, { duration: 0.65, ease: 'power3.inOut', absolute: true, stagger: 0.015, prune: true,
    onEnter: (els) => gsap.fromTo(els, { opacity: 0, scale: 0.94 }, { opacity: 1, scale: 1, duration: 0.45, delay: 0.12, clearProps: 'all' }),
    onLeave: (els) => gsap.to(els, { opacity: 0, scale: 0.94, duration: 0.25 }) });
}
filters.addEventListener('click', (e) => {
  const b = e.target.closest('[data-filter]');
  if (b) applyFilter(b.dataset.filter);
});
// on a touch screen there is no hover: the lamps in the middle of the screen come on
if (matchMedia('(hover: none)').matches && 'IntersectionObserver' in window) {
  const io = new IntersectionObserver((es) => es.forEach((e) => e.target.classList.toggle('lit', e.isIntersecting)), { rootMargin: '-34% 0px -34% 0px' });
  $$('.card', grid).forEach((li) => io.observe(li));
}

/* ---------- favourites: hearts on the cards, kept only in this browser ---------- */
const FAV_KEY = 'lumis.fav.v1';
let favs = new Set();
try { favs = new Set(JSON.parse(storage?.getItem(FAV_KEY) || '[]').filter((x) => typeof x === 'string')); } catch { favs = new Set(); }
function paintFavs() {
  $$('.card', grid).forEach((li) => {
    const on = favs.has(li.dataset.favId), b = $('.heart', li);
    b.setAttribute('aria-pressed', String(on));
    b.setAttribute('aria-label', `${on ? 'Scoate' : 'Adaugă'} ${$('.card-name', li).textContent} ${on ? 'de la' : 'la'} favorite`);
  });
  const n = favs.size;
  $('#favCount').textContent = n; $('#favCount').hidden = n === 0;
  $('#favBtn').setAttribute('aria-label', `Favorite, ${n} ${n === 1 ? 'lampă' : 'lămpi'}`);
  $('#favFilter').hidden = n === 0 && $('#favFilter').getAttribute('aria-pressed') !== 'true';
  try { storage?.setItem(FAV_KEY, JSON.stringify([...favs])); } catch { /* private mode */ }
}
grid.addEventListener('click', (e) => {
  const b = e.target.closest('.heart');
  if (!b) return;
  const id = b.closest('.card').dataset.favId;
  if (favs.has(id)) favs.delete(id); else favs.add(id);
  paintFavs();
  if (!reduce()) { b.classList.remove('pop'); void b.offsetWidth; b.classList.add('pop'); }
});
$('#favBtn').addEventListener('click', () => {
  $('#favFilter').hidden = false;
  applyFilter('fav');
  goTo('colectie');
});
paintFavs();

/* ---------- menu (a drawer on small screens) ---------- */
const menuBtn = $('#menuBtn'), menu = $('#menu');
const setMenu = (open) => { menu.classList.toggle('open', open); menuBtn.setAttribute('aria-expanded', String(open)); };
menuBtn.addEventListener('click', () => setMenu(!menu.classList.contains('open')));
menu.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
document.addEventListener('click', (e) => { if (!e.target.closest('.bar-left')) setMenu(false); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && menu.classList.contains('open')) { setMenu(false); menuBtn.focus(); } });

/* ---------- lithophane compare slider ---------- */
const compare = $('#compare'), range = $('#compareRange');
range.addEventListener('input', () => compare.style.setProperty('--pos', `${range.value}%`));

/* ---------- dialogs: remember who opened them, give focus back on close ---------- */
const openers = new WeakMap();
function openDialog(dlg, opener) {
  openers.set(dlg, opener || document.activeElement);
  // the lamp travels from its card into the sheet, where the browser can animate between two views
  const from = opener?.closest?.('.card')?.querySelector('.card-media'), to = $('.viewer', dlg);
  if (!from || !to || !document.startViewTransition || reduce()) { dlg.showModal(); return null; }
  from.style.viewTransitionName = 'lamp';
  const vt = document.startViewTransition(() => { from.style.viewTransitionName = ''; dlg.showModal(); to.style.viewTransitionName = 'lamp'; });
  vt.finished.finally(() => { to.style.viewTransitionName = ''; });
  return vt.updateCallbackDone;             // the sheet opens a moment later than this call
}
$$('dialog').forEach((dlg) => {
  dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); });
  $$('[data-close]', dlg).forEach((b) => b.addEventListener('click', () => dlg.close()));
  dlg.addEventListener('close', () => { if (dlg.open) return; const o = openers.get(dlg); if (o && o.isConnected) o.focus(); });
});
$('[data-info]').addEventListener('click', (e) => openDialog($('#infoDlg'), e.currentTarget));

/* ---------- product sheet + configurator ---------- */
const dlg = $('#productDlg'), form = $('#config'), viewer = $('.viewer', dlg);
const sel = { product: null, base: null, color: null, ring: null, qty: 1, lit: true };
let studio = null, studioMod = null, photoCanvas = null, photoImg = null, placement = 'wrap';
let productSession = 0, photoRequest = 0;

const radios = (name, list, swatch) => list.map((o) => `
  <label><input type="radio" name="${name}" value="${o.id}" id="${name}-${o.id}"${swatch ? ` aria-label="${esc(o.name)}"` : ''}>
  <span${swatch ? ` data-hex="${o.hex}"` : ''}>${swatch ? '' : esc(o.name)}</span></label>`).join('');
$('#optBase').innerHTML = radios('base', BASES);
$('#optRing').innerHTML = radios('ring', RINGS);
$('#optColor').innerHTML = radios('color', COLORS, true);
$('#optPlace').innerHTML = radios('place', PLACEMENTS);
$$('[data-hex]').forEach((s) => { s.style.background = s.dataset.hex; }); // set through CSSOM so a strict CSP needs no inline styles
$('#specs').innerHTML = SPECS.map(([t, d]) => `<details><summary>${t}</summary><p>${d}</p></details>`).join('');
const placeBase = attachDrop($('#optBase'), () => $('input:checked', $('#optBase'))?.parentElement);
const placePlace = attachDrop($('#optPlace'), () => $('input:checked', $('#optPlace'))?.parentElement);
const placeRing = attachDrop($('#optRing'), () => $('input:checked', $('#optRing'))?.parentElement);
const photos = photoView($('#panePhoto'));
const litSeg = $('#litSeg');
const placeLit = attachDrop(litSeg, () => $('[aria-pressed="true"]', litSeg));
const tabs = $('.view-tabs', dlg);
const placeTab = attachDrop(tabs, () => $('[aria-selected="true"]', tabs));

function syncConfig(animate = true) {
  const p = byId(PRODUCTS, sel.product);
  $(`#base-${sel.base}`).checked = true;
  $(`#ring-${sel.ring}`).checked = true;
  $(`#color-${sel.color}`).checked = true;
  $('#vBase').textContent = byId(BASES, sel.base).name;
  $('#vColor').textContent = byId(COLORS, sel.color).name;
  $('#vRing').textContent = byId(RINGS, sel.ring).name;
  $('#qtyVal').textContent = sel.qty;
  $('#qtyMinus').disabled = sel.qty <= 1;
  $('#qtyPlus').disabled = sel.qty >= MAX_QTY;
  $('#photoField').hidden = !p.personal;
  $('#personalNote').hidden = !p.personal;
  placeBase(animate); placeRing(animate);
  $('#pScale').innerHTML = tableScale(p.shade, sel.base);
  studio?.set({ shade: p.shade, base: sel.base, color: byId(COLORS, sel.color).hex, ring: sel.ring });
  if (dlg.open) setHash(linkHash(sel));
}

$('#pLevel').addEventListener('input', () => { const v = Number($('#pLevel').value) / 100; if (!sel.lit) setLit(true); studio?.setLevel(v); photos.set({ level: v }); });
function setLit(on, animate = true) {
  sel.lit = on;
  $$('[data-lit]', litSeg).forEach((b) => b.setAttribute('aria-pressed', String((b.dataset.lit === 'on') === on)));
  viewer.classList.toggle('dark', on);
  placeLit(animate);
  studio?.setLevel(Number($('#pLevel').value) / 100);
  studio?.setLit(on);
  photos.set({ lit: on, level: Number($('#pLevel').value) / 100 });
}
$$('[data-lit]', litSeg).forEach((b) => b.addEventListener('click', () => setLit(b.dataset.lit === 'on')));

function showTab(photo) {
  $('#tab3d').setAttribute('aria-selected', String(!photo));
  $('#tabPhoto').setAttribute('aria-selected', String(photo));
  $('#pane3d').classList.toggle('behind', photo);          // the 3D model gets ready behind the photo
  $('#panePhoto').hidden = !photo;
  $('#resetView').hidden = photo;
  $('#viewerNote').hidden = photo;
  $('#photoNote').hidden = !photo;
  viewer.classList.toggle('dark', !photo && sel.lit);
  placeTab(true);
}
// any choice shows your own configuration, in 3D
$('#config').addEventListener('change', () => { if (!$('#panePhoto').hidden) showTab(false); });
$('#tab3d').addEventListener('click', () => showTab(false));
$('#tabPhoto').addEventListener('click', () => showTab(true));
tabs.addEventListener('keydown', (e) => {
  if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
  const photo = $('#tab3d').getAttribute('aria-selected') === 'true';
  showTab(photo); (photo ? $('#tabPhoto') : $('#tab3d')).focus();
});

form.addEventListener('change', (e) => {
  const { name, value } = e.target;
  if (name === 'base' || name === 'color' || name === 'ring') { sel[name] = value; syncConfig(); }
  if (name === 'place' && photoImg) { placement = value; applyPhoto(); }
});
$('#qtyMinus').addEventListener('click', () => { sel.qty = Math.max(1, sel.qty - 1); syncConfig(); });
$('#qtyPlus').addEventListener('click', () => { sel.qty = Math.min(MAX_QTY, sel.qty + 1); syncConfig(); });
$('#resetView').addEventListener('click', () => studio?.resetView());

$('#photoInput').addEventListener('change', async (e) => {
  const file = e.target.files?.[0];
  e.target.value = ''; // the file is not kept by the form either
  if (!file) return;
  const request = ++photoRequest, session = productSession;
  try {
    const image = await readPhoto(file);
    if (request !== photoRequest || session !== productSession || !dlg.open) return;
    photoImg = image;
    placement = suggestPlacement(photoImg);
    applyPhoto();
    $('#photoLabel').textContent = 'Fotografia ta e pe lampă';
    $('#photoClear').hidden = false;
    $('#placeField').hidden = false;
    if (sel.lit === false) $('#viewerNote').textContent = 'Stinsă, fotografia se vede doar ca relief. Aprinde lampa ca s-o vezi.';
  } catch {
    if (request !== photoRequest || session !== productSession || !dlg.open) return;
    $('#photoLabel').textContent = 'Alege JPG, PNG sau WebP de maximum 12 MB și 40 megapixeli.';
  }
});
function applyPhoto() {
  photoCanvas = lithoMap(photoImg, placement);
  studio?.setPhoto(photoCanvas);
  $(`#place-${placement}`).checked = true;
  $('#vPlace').textContent = PLACEMENTS.find((x) => x.id === placement).name;
  requestAnimationFrame(() => placePlace(true));
}
function clearPhoto() {
  photoRequest++;
  photoCanvas = null; photoImg = null;
  $('#placeField').hidden = true;
}
$('#photoClear').addEventListener('click', () => {
  clearPhoto(); studio?.setPhoto(null);
  $('#photoLabel').textContent = 'Încarcă o fotografie';
  $('#photoClear').hidden = true;
});

async function ensureStudio(session) {
  // a canvas whose context was released cannot host a new one, so every opening gets a fresh canvas
  const old = $('#studio'), canvas = old.cloneNode(false);
  old.replaceWith(canvas);
  const fallback = $('#studioFallback'), loading = $('#studioLoading');
  try {
    studioMod = studioMod || await import('./studio.js');
    if (session !== productSession || !dlg.open || !canvas.isConnected) return;
    if (!studioMod.webglAvailable()) throw new Error('no-webgl');
    studio = studioMod.createStudio(canvas, { reduceMotion: reduce() });
    canvas.hidden = false; fallback.hidden = true; loading.hidden = true;
    $('#litSeg').hidden = false; $('#resetView').hidden = !$('#panePhoto').hidden;
    $('#viewerNote').textContent = 'Formele pieselor printate. Trage de lampă sau folosește săgețile ca s-o rotești.';
  } catch (err) {
    if (session !== productSession || !dlg.open) return;
    console.warn('Previzualizarea 3D nu a pornit:', err?.message || err);
    studio = null; canvas.hidden = true; loading.hidden = true;
    const p = byId(PRODUCTS, sel.product);
    fallback.src = `foto/${p.photo}-card-aprins-800.webp`; fallback.alt = `Randare: ${p.photoAlt}`; fallback.hidden = false;
    $('#litSeg').hidden = true; $('#resetView').hidden = true;
    $('#viewerNote').textContent = 'Previzualizarea 3D nu e disponibilă pe acest dispozitiv. Imaginea arată configurația standard.';
  }
}

async function openProduct(id, opener, config = null) {
  const session = ++productSession;
  disposeStudio();
  clearPhoto();
  $('#photoLabel').textContent = 'Încarcă o fotografie';
  $('#photoClear').hidden = true;
  const p = byId(PRODUCTS, id);
  Object.assign(sel, { product: id, ...p.defaults, ...(config || {}), qty: 1 });
  $('#pName').textContent = p.name;
  $('#pPrice').textContent = priceText(p.price);
  $('.buy-price', dlg).textContent = priceText(p.price);
  $('#pLevel').value = 100;
  $('#pLong').textContent = p.long;
  $('#pTraits').innerHTML = [['Stinsă', p.off], ['Aprinsă', p.on], ['Se potrivește', p.use]]
    .filter(([, v]) => v).map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`).join('');
  photos.show(p.photo, `Randare: ${p.photoAlt}`);
  $('#studioLoading').hidden = false;
  if (!dlg.open) { await openDialog(dlg, opener); if (session !== productSession) return; }
  else if (opener) openers.set(dlg, opener);
  setHash(linkHash(sel));
  showTab(!config && !photoCanvas);
  await ensureStudio(session);
  if (session !== productSession || !dlg.open) return;
  if (photoCanvas && p.personal) studio?.setPhoto(photoCanvas);
  setLit(true, false);
  syncConfig(false);
  placeLit(false); placeTab(false);
  $('#pName').focus?.();
}
function disposeStudio() { studio?.dispose(); studio = null; }
dlg.addEventListener('close', () => {
  if (dlg.open) return; // ignore an older close event delivered after the sheet reopened
  productSession++;
  setHash('');
  disposeStudio();
  clearPhoto(); // the photo lives only while the sheet is open
  $('#photoLabel').textContent = 'Încarcă o fotografie';
  $('#photoClear').hidden = true;
});
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-open]');
  if (b) { e.preventDefault(); openProduct(b.dataset.open, b); }
});
// "Vezi poza ta pe lampă": open the lithophane and the file picker in the same click,
// so the visitor goes from the page to their own photo on the lamp in one step.
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-try]');
  if (!b) return;
  e.preventDefault();
  const personal = PRODUCTS.find((x) => x.personal);
  openProduct(personal.id, b);
  $('#photoInput').click();
});
$('#pName').tabIndex = -1;

/* ---------- direct links: #lampa/<model>[/<soclu>/<culoare>/<inel>] ---------- */
// replaceState, not pushState: opening a lamp should not add a step to the back button.
function setHash(h) {
  if ((location.hash || '') === h) return;
  try { history.replaceState(null, '', h || location.pathname + location.search); } catch { /* sandboxed frames */ }
}
function openFromHash() {
  const c = parseLink(location.hash);
  if (c) openProduct(c.product, $(`.card-open[data-open="${c.product}"]`), c);
}
addEventListener('hashchange', openFromHash);
$('#copyLink').addEventListener('click', async () => {
  const url = location.href.split('#')[0] + linkHash(sel);
  try { await navigator.clipboard.writeText(url); island('Linkul a fost copiat'); }
  catch { island(url); }
});

form.addEventListener('submit', (e) => {
  e.preventDefault();
  addToCart({ product: sel.product, base: sel.base, color: sel.color, ring: sel.ring }, sel.qty, $('#addBtn'));
});

/* ---------- cart ---------- */
let lines = Cart.restore(storage);
const cartBtn = $('#cartBtn'), cartDlg = $('#cartDlg');

function describe(l) {
  if (byId(PENDANTS, l.product)) return `${l.shades.map((x) => byId(SHADES, x).name).join(', ')} · inel ${byId(COLLARS, l.collar).name.toLowerCase()}`;
  return `${byId(BASES, l.base).name} · ${byId(COLORS, l.color).name} · inel ${byId(RINGS, l.ring).name.toLowerCase()}`;
}
const lineName = (l) => (byId(PENDANTS, l.product) ? `Lustra ${byId(PENDANTS, l.product).name}` : byId(PRODUCTS, l.product).name);
const lineThumb = (l) => (byId(PENDANTS, l.product)
  ? thumb(PENDANT_PHOTOS[l.shades.length === 3 ? 'trio' : l.shades[0]])
  : thumb(byId(PRODUCTS, l.product).photo));
function renderCart(focusKey) {
  const n = Cart.count(lines);
  $('#cartCount').textContent = n;
  cartBtn.setAttribute('aria-label', `Coș, ${n} ${n === 1 ? 'produs' : 'produse'}`);
  $('#cartEmpty').hidden = lines.length > 0;
  $('#cartFoot').hidden = lines.length === 0;
  $('#lines').innerHTML = lines.map((l) => {
    const p = { name: lineName(l) }, k = Cart.lineKey(l);
    return `<li class="line" data-key="${esc(k)}">
      <img src="${lineThumb(l)}" alt="" width="76" height="88" loading="lazy">
      <div>
        <h3>${esc(p.name)}</h3>
        <p class="opts-txt">${esc(describe(l))}</p>
        <div class="line-row">
          <div class="qty" role="group" aria-label="Cantitate ${esc(p.name)}">
            <button type="button" data-q="-1" aria-label="Scade cantitatea" ${l.qty <= 1 ? 'disabled' : ''}>−</button>
            <output aria-live="polite">${l.qty}</output>
            <button type="button" data-q="1" aria-label="Crește cantitatea" ${l.qty >= MAX_QTY ? 'disabled' : ''}>+</button>
          </div>
          <button class="link" type="button" data-rm>Elimină</button>
        </div>
      </div></li>`;
  }).join('');
  const s = Cart.subtotal(lines);
  $('#subtotal').textContent = s.unpriced ? (s.known ? `${s.known} ${CURRENCY} + prețuri la lansare` : 'Prețuri la lansare') : `${s.known.toLocaleString('ro-RO')} ${CURRENCY}`;
  $('#selOut').hidden = true;
  if (focusKey !== undefined) {
    const row = $$('.line').find((li) => li.dataset.key === focusKey);
    (row ? $('[data-rm]', row) : $$('.line [data-rm]')[0] || $('[data-close]', cartDlg)).focus();
  }
  if (!Cart.persist(storage, lines) && storage) console.warn('Coșul nu a putut fi salvat pe acest dispozitiv.');
}
$('#lines').addEventListener('click', (e) => {
  const li = e.target.closest('.line');
  if (!li) return;
  const k = li.dataset.key, i = $$('.line').indexOf(li);
  const q = e.target.closest('[data-q]');
  if (q) {
    const cur = lines.find((l) => Cart.lineKey(l) === k);
    lines = Cart.setQty(lines, k, cur.qty + Number(q.dataset.q));
    renderCart();
    const row = $$('.line').find((x) => x.dataset.key === k);
    const btn = $(`[data-q="${q.dataset.q}"]`, row);
    (btn.disabled ? $(`[data-q="${-q.dataset.q}"]`, row) : btn).focus();
    return;
  }
  if (e.target.closest('[data-rm]')) {
    lines = Cart.removeLine(lines, k);
    const next = lines[Math.min(i, lines.length - 1)];
    renderCart(next ? Cart.lineKey(next) : null);
  }
});
$('#clearCart').addEventListener('click', () => { lines = []; renderCart(null); });
$('#copySel').addEventListener('click', async () => {
  const text = Cart.exportSelection(lines);
  const out = $('#selOut');
  out.value = text; out.hidden = false;
  try { await navigator.clipboard.writeText(text); island('Selecția a fost copiată'); }
  catch { out.focus(); out.select(); island('Selectează textul și copiază-l'); }
});
cartBtn.addEventListener('click', () => { renderCart(); openDialog(cartDlg, cartBtn); });
addEventListener('storage', (e) => { if (e.key === Cart.STORAGE_KEY) { lines = Cart.restore(storage); renderCart(); } });

let islandTimer;
function island(msg) {
  const el = $('#island');
  $('#islandMsg').textContent = msg;
  el.classList.add('show');
  clearTimeout(islandTimer);
  islandTimer = setTimeout(() => el.classList.remove('show'), 2600);
}

function addToCart(item, qty, from) {
  const before = Cart.count(lines);
  lines = Cart.addLine(lines, item, qty);
  const added = Cart.count(lines) - before;
  const done = () => {
    renderCart();
    cartBtn.classList.remove('jelly'); void cartBtn.offsetWidth; cartBtn.classList.add('jelly');
    const name = lineName(item);
    island(added ? `${name} · adăugată în coș` : `${name} · ai atins cantitatea maximă (${MAX_QTY})`);
  };
  if (document.querySelector('#lustraDlg[open]')) { done(); return; } // the pendant sheet confirms on its own button
  if (dlg.open) { // the sheet sits above the page, so confirm on the button itself
    done();
    const btn = $('#addBtn');
    btn.textContent = added ? 'Adăugată în coș' : `Maximum ${MAX_QTY} bucăți`;
    clearTimeout(btn._t); btn._t = setTimeout(() => { btn.textContent = 'Adaugă în coș'; }, 1800);
    return;
  }
  if (reduce() || !from) { done(); return; }
  const a = from.getBoundingClientRect(), b = $('#cartCount').getBoundingClientRect();
  const x0 = a.left + a.width / 2, y0 = a.top + a.height / 2, dx = b.left + b.width / 2 - x0, dy = b.top + b.height / 2 - y0;
  const fly = document.createElement('span');
  fly.className = 'fly';
  Object.assign(fly.style, { left: `${x0}px`, top: `${y0}px` });
  document.body.append(fly);
  fly.animate([
    { transform: 'translate(0, 0) scale(.4)', opacity: 0 },
    { transform: 'translate(0, -10px) scale(1.15, .85)', opacity: 1, offset: 0.12 },
    { transform: `translate(${dx * 0.45}px, ${dy * 0.45 - 80}px) scale(.9, 1.1)`, offset: 0.55 },
    { transform: `translate(${dx}px, ${dy}px) scale(.5)`, opacity: 0.9 }
  ], { duration: 800, easing: 'cubic-bezier(.5, 0, .3, 1)' }).onfinish = () => { fly.remove(); done(); };
}

renderCart();
openFromHash();
initPendants({ $, $$, esc, openDialog, addToCart, attachDrop, reduce, island });

/* ---------- once, when the photo lamp comes into view, the slider sweeps to show it can be dragged ---------- */
if (!reduce() && 'IntersectionObserver' in window) {
  let touched = false;
  ['pointerdown', 'keydown'].forEach((ev) => range.addEventListener(ev, () => { touched = true; }, { passive: true }));
  const demo = new IntersectionObserver(([en]) => {
    if (!en.isIntersecting) return;
    demo.disconnect();
    const at = { v: 50 };
    gsap.timeline({ onUpdate() { if (touched) { this.kill(); return; } range.value = Math.round(at.v); compare.style.setProperty('--pos', `${at.v.toFixed(1)}%`); } })
      .to(at, { v: 18, duration: 0.9, ease: 'sine.inOut' }).to(at, { v: 84, duration: 1.1, ease: 'sine.inOut' }).to(at, { v: 50, duration: 0.9, ease: 'sine.inOut' });
  }, { threshold: 0.6 });
  demo.observe(compare);
}
