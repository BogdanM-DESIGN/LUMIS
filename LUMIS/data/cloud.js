// IDs are persisted in left-to-right order. A set is one cart unit.
export const CLOUD_SHADES = [
  { id: 'cloud', name: 'Cloud', image: 'img/cloud-Cloud.png' },
  { id: 'bud', name: 'Bud', image: 'img/cloud-Bud.png' },
  { id: 'wave', name: 'Wave', image: 'img/cloud-Wave.png' },
  { id: 'raindrops', name: 'Raindrops', image: 'img/cloud-Raindrops.png' }
];

export const CLOUD_SETS = [
  { name: 'Cloud Solo', price: null },
  { name: 'Cloud Duo', price: null },
  { name: 'Cloud Trio', price: null }
];

export const cloudShade = id => CLOUD_SHADES.find(s => s.id === id);
export const cloudNames = line => line.shades.map(id => cloudShade(id).name);

export function cloudBundle(shades) {
  if (!Array.isArray(shades) || !CLOUD_SETS[shades.length - 1] || !Array.from(shades).every(cloudShade)) {
    throw new RangeError('Configurație Cloud invalidă');
  }
  return { product: 'cloud', shades: [...shades] };
}
