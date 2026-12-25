import * as catalog from '../LUMIS/data/catalog.js';

const { BASES, COLORS, RINGS, SHADES, COLLARS, PSIZES, PCOLORS, CORDS, CANOPIES, LENGTHS } =
  catalog;
function pendant(count) {
  return {
    ...Object.fromEntries(Array.from({ length: count }, (_, i) => ['Abajur ' + (i + 1), SHADES])),
    Diametru: PSIZES,
    Culoare: PCOLORS,
    Inel: COLLARS,
    Cablu: CORDS,
    Rozetă: CANOPIES,
    Lungime: LENGTHS,
  };
}
export const legacyTypes = {
  lamp: { label: 'Lampă de masă', fields: { Soclu: BASES, Culoare: COLORS, Inel: RINGS } },
  single: { label: 'Lustră simplă', fields: pendant(1) },
  trio: { label: 'Lustră triplă', fields: pendant(3) },
};

// Keep existing Studio installations usable until the owner runs sql/cloud.sql.
export const legacyImages = [
  ...catalog.PENDANTS.map(p => catalog.PENDANT_IMAGES[p.lamps === 3 ? 'trio' : p.defaults.shades[0]].thumb),
  ...catalog.PRODUCTS.map(p => p.images.day.srcset.split(' ')[0]),
];
