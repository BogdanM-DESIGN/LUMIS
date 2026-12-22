// Pendant configurator (lustre): composition, a shade per lamp, heights (preview only), collar colour.
// The 3D preview loads only when the dialog opens. Nothing here is sent anywhere: the selection goes to
// the same local cart as the table lamps.
import { pendantScale } from './scale.js';
import { PENDANTS, SHADES, COLLARS, PSIZES, PCOLORS, CORDS, CANOPIES, LENGTHS, PENDANT_DEFAULTS, PENDANT_SPECS, CURRENCY, MAX_QTY, byId, PENDANT_PHOTOS } from '../data/catalog.js';
import { photoView } from './photo-view.js';

export function initPendants({ $, $$, esc, openDialog, addToCart, attachDrop, reduce, island }) {
  const dlg = $('#lustraDlg');
  if (!dlg) return { open() {} };
  const form = $('#lconfig', dlg);
  const sel = { product: 'trio', shades: ['ribbed', 'twist', 'wave'], collar: 'champagne', ...PENDANT_DEFAULTS, layout: 'trepte', lit: true, level: 1, qty: 1 };
  let studio = null, studioMod = null;

  const priceText = (p) => (typeof p === 'number' ? `${p.toLocaleString('ro-RO')} ${CURRENCY}` : 'Preț la lansare');
  const seg = (name, list) => list.map((o) => `
    <label><input type="radio" name="${name}" value="${o.id}" id="${name}-${o.id}"><span>${esc(o.name)}</span></label>`).join('');

  $('#lOptComp', dlg).innerHTML = seg('lcomp', PENDANTS.map((p) => ({ id: p.id, name: `${p.name} · ${p.lamps === 1 ? '1 lampă' : `${p.lamps} lămpi`}` })));
  $('#lOptLayout', dlg).innerHTML = seg('llayout', [{ id: 'trepte', name: 'În trepte' }, { id: 'cascada', name: 'Cascadă' }]);
  const swatch = (name, list) => list.map((o) => `
    <label><input type="radio" name="${name}" value="${o.id}" id="${name}-${o.id}" aria-label="${esc(o.name)}"><span data-hex="${o.hex}"></span></label>`).join('');
  $('#lOptCollar', dlg).innerHTML = swatch('lcollar', COLLARS);
  $('#lOptColor', dlg).innerHTML = swatch('lcolor', PCOLORS);
  $('#lOptCord', dlg).innerHTML = swatch('lcord', CORDS);
  $('#lOptCanopy', dlg).innerHTML = swatch('lcanopy', CANOPIES);
  $('#lOptSize', dlg).innerHTML = seg('lsize', PSIZES);
  $('#lOptLength', dlg).innerHTML = seg('llength', LENGTHS);
  $$('[data-hex]', dlg).forEach((s) => { s.style.background = s.dataset.hex; });
  $('#lSpecs', dlg).innerHTML = PENDANT_SPECS.map(([t, d]) => `<details><summary>${t}</summary><p>${d}</p></details>`).join('');
  const placeComp = attachDrop($('#lOptComp', dlg), () => $('input:checked', $('#lOptComp', dlg))?.parentElement);
  const placeLayout = attachDrop($('#lOptLayout', dlg), () => $('input:checked', $('#lOptLayout', dlg))?.parentElement);
  const placeSize = attachDrop($('#lOptSize', dlg), () => $('input:checked', $('#lOptSize', dlg))?.parentElement);
  const placeLength = attachDrop($('#lOptLength', dlg), () => $('input:checked', $('#lOptLength', dlg))?.parentElement);
  const OPTS = { size: PSIZES, color: PCOLORS, cord: CORDS, canopy: CANOPIES, length: LENGTHS };
  const litSeg = $('#lLitSeg', dlg);
  const placeLit = attachDrop(litSeg, () => $('[aria-pressed="true"]', litSeg));

  function renderShades() {
    const p = byId(PENDANTS, sel.product);
    $('#lShades', dlg).innerHTML = sel.shades.map((s, i) => `
      <div class="shade-row">
        <span class="shade-n">${p.lamps === 1 ? 'Abajur' : `Lampa ${i + 1}`}</span>
        <div class="seg opts" data-lamp="${i}">${SHADES.map((o) => `
          <label><input type="radio" name="lshade${i}" value="${o.id}"${o.id === s ? ' checked' : ''}><span>${esc(o.name)}</span></label>`).join('')}
        </div>
      </div>`).join('');
    $$('#lShades .seg', dlg).forEach((g) => {
      const place = attachDrop(g, () => $('input:checked', g)?.parentElement);
      requestAnimationFrame(() => place(false));
      g.addEventListener('place', () => place(false));
      g.addEventListener('change', (e) => { sel.shades[Number(g.dataset.lamp)] = e.target.value; place(true); sync(); });
    });
  }

  function summary() {
    const p = byId(PENDANTS, sel.product);
    return [
      `${p.name} ${byId(PSIZES, sel.size).name}`,
      sel.shades.map((s) => byId(SHADES, s).name).join(', '),
      `abajur ${byId(PCOLORS, sel.color).name.toLowerCase()}`,
      `inel ${byId(COLLARS, sel.collar).name.toLowerCase()}`,
      `cablu ${byId(CORDS, sel.cord).name.toLowerCase()} ${byId(LENGTHS, sel.length).name}`,
      `rozetă ${byId(CANOPIES, sel.canopy).name.toLowerCase()}`
    ].join(' · ');
  }

  function sync(animate = true) {
    const p = byId(PENDANTS, sel.product);
    $(`#lcomp-${sel.product}`, dlg).checked = true;
    $(`#llayout-${sel.layout}`, dlg).checked = true;
    $(`#lcollar-${sel.collar}`, dlg).checked = true;
    for (const k of ['size', 'color', 'cord', 'canopy', 'length']) $(`#l${k}-${sel[k]}`, dlg).checked = true;
    $('#lVColor', dlg).textContent = byId(PCOLORS, sel.color).name;
    $('#lVCord', dlg).textContent = byId(CORDS, sel.cord).name;
    $('#lVCanopy', dlg).textContent = byId(CANOPIES, sel.canopy).name;
    $('#lSizeNote', dlg).textContent = byId(PSIZES, sel.size).note;
    $('#lLengthNote', dlg).textContent = byId(LENGTHS, sel.length).note;
    $('#lName', dlg).textContent = p.lamps === 1 ? `Sfera ${byId(SHADES, sel.shades[0]).name}` : 'Lustra Trio';
    $('#lMeta', dlg).textContent = `${p.lamps === 1 ? '1 sferă' : `${p.lamps} sfere`} · ${byId(PSIZES, sel.size).name}`;
    $('#lPrice', dlg).textContent = priceText(p.price);
    $('#lLong', dlg).textContent = p.long;
    $('#lLayoutField', dlg).hidden = p.lamps === 1;
    $('#lVCollar', dlg).textContent = byId(COLLARS, sel.collar).name;
    $('#lSummary', dlg).textContent = summary();
    $('#lScale', dlg).innerHTML = pendantScale(sel.shades, sel.size);
    $('.buy-price', dlg).textContent = priceText(p.price);
    $('#lTotal', dlg).textContent = sel.qty > 1 ? `${priceText(p.price)} · ${sel.qty} buc.` : priceText(p.price);
    $('#lQty', dlg).textContent = sel.qty;
    $('#lQtyMinus', dlg).disabled = sel.qty <= 1;
    $('#lQtyPlus', dlg).disabled = sel.qty >= MAX_QTY;
    placeComp(animate); placeLayout(animate); placeSize(animate); placeLength(animate);
    studio?.set({ shades: [...sel.shades], collar: byId(COLLARS, sel.collar).hex, lit: sel.lit, level: sel.level, layout: sel.layout,
      size: sel.size, color: byId(PCOLORS, sel.color).hex, cord: byId(CORDS, sel.cord).hex, canopy: byId(CANOPIES, sel.canopy).hex });
  }

  $('#lOptComp', dlg).addEventListener('change', (e) => {
    const p = byId(PENDANTS, e.target.value);
    const keep = sel.shades;
    sel.product = p.id;
    sel.shades = p.lamps === 1 ? [keep[0] || 'twist'] : [...(keep.length === 3 ? keep : p.defaults.shades)];
    if (p.lamps === 3 && keep.length === 1) sel.shades = [...p.defaults.shades];
    renderShades();
    sync();
  });
  $('#lOptLayout', dlg).addEventListener('change', (e) => { sel.layout = e.target.value; sync(); });
  $('#lOptCollar', dlg).addEventListener('change', (e) => { sel.collar = e.target.value; sync(); });
  for (const k of ['size', 'color', 'cord', 'canopy', 'length']) {
    $(`#lOpt${k[0].toUpperCase()}${k.slice(1)}`, dlg).addEventListener('change', (e) => { if (byId(OPTS[k], e.target.value)) { sel[k] = e.target.value; sync(); } });
  }
  $$('button', litSeg).forEach((b) => b.addEventListener('click', () => {
    sel.lit = b.dataset.lit === 'on';
    $$('button', litSeg).forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    placeLit(true);
    photos.set({ lit: sel.lit });
    sync(false);
  }));
  $('#lReset', dlg).addEventListener('click', () => studio?.reset());
  $('#lLevel', dlg).addEventListener('input', (e) => {
    sel.level = Number(e.target.value) / 100;
    if (!sel.lit) $('[data-lit="on"]', litSeg).click(); else studio?.set({ level: sel.level });
    photos.set({ level: sel.level });
  });
  $('#lQtyMinus', dlg).addEventListener('click', () => { sel.qty = Math.max(1, sel.qty - 1); sync(false); });
  $('#lQtyPlus', dlg).addEventListener('click', () => { sel.qty = Math.min(MAX_QTY, sel.qty + 1); sync(false); });
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    addToCart({ product: sel.product, shades: [...sel.shades], collar: sel.collar, size: sel.size, color: sel.color, cord: sel.cord, canopy: sel.canopy, length: sel.length }, sel.qty, $('#lAdd', dlg));
    const btn = $('#lAdd', dlg);
    btn.textContent = 'Adăugată în coș';
    clearTimeout(btn._t); btn._t = setTimeout(() => { btn.textContent = 'Adaugă în coș'; }, 1800);
  });

  // the photo of the standard configuration first; any choice shows your own lamp, in 3D
  const photos = photoView($('#lPanePhoto', dlg)), views = $('.view-tabs', dlg);
  const placeView = attachDrop(views, () => $('[aria-selected="true"]', views));
  function showView(photo) {
    $('#lView3d', dlg).setAttribute('aria-selected', String(!photo)); $('#lViewPhoto', dlg).setAttribute('aria-selected', String(photo));
    $('#lPane3d', dlg).classList.toggle('behind', photo); $('#lPanePhoto', dlg).hidden = !photo;
    $('#lReset', dlg).hidden = photo; $('#lNote3d', dlg).hidden = photo; $('#lNotePhoto', dlg).hidden = !photo;
    placeView(true);
  }
  $('#lView3d', dlg).addEventListener('click', () => showView(false));
  $('#lViewPhoto', dlg).addEventListener('click', () => showView(true));
  views.addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    const photo = $('#lPanePhoto', dlg).hidden;
    showView(photo); $(photo ? '#lViewPhoto' : '#lView3d', dlg).focus();
  });
  form.addEventListener('change', () => { if (!$('#lPanePhoto', dlg).hidden) showView(false); });

  // tabs, like steps: composition, shades, collar
  const tabs = $$('[role="tab"]', $('.ltabs', dlg));
  function showTab(id) {
    tabs.forEach((t) => {
      const on = t.id === id;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      $(`#${t.getAttribute('aria-controls')}`, dlg).hidden = !on;
    });
    requestAnimationFrame(() => { placeComp(false); placeLayout(false); placeSize(false); placeLength(false); $$('#lShades .seg', dlg).forEach((g) => g.dispatchEvent(new Event('place'))); });
  }
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => showTab(t.id));
    t.addEventListener('keydown', (e) => {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      const n = tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
      showTab(n.id); n.focus();
    });
  });

  async function ensureStudio() {
    if (studio) return;
    const canvas = $('#lStudio', dlg), note = $('#lLoading', dlg);
    try {
      const probe = document.createElement('canvas');
      if (!(probe.getContext('webgl2') || probe.getContext('webgl'))) throw new Error('no webgl');
      studioMod = studioMod || await import('./pendant-studio.js');
      studio = studioMod.createPendantStudio(canvas, { reduceMotion: reduce() });
      note.hidden = true;
    } catch {
      note.hidden = true;
      canvas.hidden = true;
      const img = $('#lFallback', dlg);
      img.src = `foto/${PENDANT_PHOTOS[sel.product === 'trio' ? 'trio' : sel.shades[0]]}-card-aprins-800.webp`;
      img.alt = 'Randare: lustra aprinsă';
      img.hidden = false;
    }
  }

  async function open(product, shades, opener) {
    const p = byId(PENDANTS, product) || PENDANTS[0];
    sel.product = p.id;
    sel.shades = shades && shades.length === p.lamps ? [...shades] : [...p.defaults.shades];
    sel.qty = 1;
    renderShades();
    showTab('ltab-comp');
    openDialog(dlg, opener);
    const preset = p.lamps === 3 ? 'trio' : sel.shades[0];
    photos.show(PENDANT_PHOTOS[preset], `Randare: ${p.lamps === 3 ? 'lustra Trio' : `lustra Sfera ${byId(SHADES, preset).name}`}, în configurația standard`);
    showView(true); placeView(false);
    sync(false);
    await ensureStudio();
    sync(false);
  }

  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-pendant]');
    if (!b) return;
    e.preventDefault();
    open(b.dataset.pendant, b.dataset.shades ? b.dataset.shades.split(',') : null, b);
  });

  return { open, summary };
}
