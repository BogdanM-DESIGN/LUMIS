// Cart state: pure functions plus a defensive localStorage adapter.
// A table-lamp line is { product, base, color, ring, qty }; a pendant line is { product, shades, collar, qty }.
// Photos and file names are never part of a line.
import { PRODUCTS, BASES, COLORS, RINGS, PENDANTS, SHADES, COLLARS, PSIZES, PCOLORS, CORDS, CANOPIES, LENGTHS, PENDANT_DEFAULTS, MAX_QTY, byId } from '../data/catalog.js';

export const STORAGE_KEY = 'lumis.cart.v1';

const pendantOf = (l) => byId(PENDANTS, l?.product);

// Pendant lines saved before the extra options existed get the defaults.
const withDefaults = (l) => ({ ...PENDANT_DEFAULTS, ...l });
const PENDANT_OPTS = [['size', PSIZES], ['color', PCOLORS], ['cord', CORDS], ['canopy', CANOPIES], ['length', LENGTHS]];

export const lineKey = (l) => (pendantOf(l)
  ? [l.product, l.shades.join('+'), l.collar, ...PENDANT_OPTS.map(([k]) => withDefaults(l)[k])].join('|')
  : [l.product, l.base, l.color, l.ring].join('|'));

// Name and price of whatever the line holds, table lamp or pendant.
export const productOf = (l) => byId(PRODUCTS, l.product) || pendantOf(l);

const clampQty = (q) => Math.min(MAX_QTY, Math.max(1, Math.floor(Number(q)) || 1));

export function isValidLine(l) {
  const pd = pendantOf(l);
  if (pd) {
    const d = withDefaults(l);
    return Array.isArray(l.shades) && l.shades.length === pd.lamps && l.shades.every((s) => !!byId(SHADES, s))
      && !!byId(COLLARS, l.collar) && PENDANT_OPTS.every(([k, list]) => !!byId(list, d[k]))
      && Number.isFinite(Number(l.qty)) && Number(l.qty) >= 1;
  }
  return !!l && typeof l === 'object'
    && !!byId(PRODUCTS, l.product) && !!byId(BASES, l.base)
    && !!byId(COLORS, l.color) && !!byId(RINGS, l.ring)
    && Number.isFinite(Number(l.qty)) && Number(l.qty) >= 1;
}

const clean = (l) => (pendantOf(l)
  ? { product: l.product, shades: [...l.shades], collar: l.collar, ...Object.fromEntries(PENDANT_OPTS.map(([k]) => [k, withDefaults(l)[k]])), qty: clampQty(l.qty) }
  : { product: l.product, base: l.base, color: l.color, ring: l.ring, qty: clampQty(l.qty) });

// Identical configurations merge into one line; the total per line never exceeds MAX_QTY.
export function addLine(lines, item, qty = 1) {
  const next = lines.map((l) => ({ ...l }));
  const k = lineKey(item);
  const hit = next.find((l) => lineKey(l) === k);
  if (hit) hit.qty = clampQty(hit.qty + qty);
  else next.push(clean({ ...item, qty }));
  return next;
}

export function setQty(lines, key, qty) {
  return lines.map((l) => (lineKey(l) === key ? { ...l, qty: clampQty(qty) } : { ...l }));
}

export const removeLine = (lines, key) => lines.filter((l) => lineKey(l) !== key);

export const count = (lines) => lines.reduce((n, l) => n + l.qty, 0);

// Prices may be unknown (null). Report what is known and how many items lack a price.
export function subtotal(lines) {
  let known = 0, unpriced = 0;
  for (const l of lines) {
    const p = productOf(l)?.price;
    if (typeof p === 'number') known += p * l.qty; else unpriced += l.qty;
  }
  return { known, unpriced };
}

export function restore(storage) {
  try {
    const raw = storage?.getItem(STORAGE_KEY);
    if (!raw) return [];
    const data = JSON.parse(raw);
    if (!Array.isArray(data)) return [];
    let lines = [];
    for (const l of data) if (isValidLine(l)) lines = addLine(lines, l, clampQty(l.qty));
    return lines;
  } catch {
    return [];
  }
}

export function persist(storage, lines) {
  try {
    storage?.setItem(STORAGE_KEY, JSON.stringify(lines.map(clean)));
    return true;
  } catch {
    return false;
  }
}

// Human-readable selection the owner can receive by e-mail or message. No photo, no file name.
export function exportSelection(lines, now = new Date()) {
  return JSON.stringify({
    format: 'lumis-selectie',
    versiune: 1,
    creat: now.toISOString(),
    produse: lines.map((l) => (pendantOf(l) ? {
      model: `Lustră ${pendantOf(l).name}`,
      abajururi: l.shades.map((s) => byId(SHADES, s).name),
      marime: byId(PSIZES, withDefaults(l).size).name,
      culoare: byId(PCOLORS, withDefaults(l).color).name,
      inel: byId(COLLARS, l.collar).name,
      cablu: `${byId(CORDS, withDefaults(l).cord).name}, ${byId(LENGTHS, withDefaults(l).length).name}`,
      rozeta: byId(CANOPIES, withDefaults(l).canopy).name,
      cantitate: l.qty
    } : {
      model: byId(PRODUCTS, l.product).name,
      soclu: byId(BASES, l.base).name,
      culoare: byId(COLORS, l.color).name,
      inel: byId(RINGS, l.ring).name,
      cantitate: l.qty,
      fotografie: byId(PRODUCTS, l.product).personal ? 'se trimite separat, după confirmare' : undefined
    }))
  }, null, 2);
}
