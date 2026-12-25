export const rate = (m) => (m.bani === null ? null : (m.bani * 10) / m.grams);
export const fields = {
  hours: 'Durată print (ore)',
  machine: 'Imprimantă (lei/oră)',
  reject: 'Rebuturi (%)',
  parts: 'Componente (lei)',
  minutes: 'Asamblare (min)',
  labor: 'Manoperă (lei/oră)',
  packaging: 'Ambalaj (lei)',
  shipping: 'Transport suportat (lei)',
  fee: 'Comision (%)',
  sale: 'Venit net înainte de comision (lei)',
};
export function estimate(lines, v) {
  const known = (x) => Number.isFinite(x) && x >= 0;
  const missing = Object.keys(fields).filter(
    (k) => !known(v[k]) || (k === 'reject' && v[k] >= 100) || (k === 'fee' && v[k] > 100),
  );
  const available = (...keys) => keys.every((k) => !missing.includes(k));
  const amounts = lines.map((l) =>
    known(l.grams) && known(l.kg) ? (l.grams * l.kg) / 1000 : null,
  );
  const filament = amounts.length && amounts.every(known) ? amounts.reduce((a, b) => a + b) : null;
  if (filament === null) missing.unshift('filament');
  const machine = available('machine', 'hours') ? v.machine * v.hours : null;
  const attempt = filament !== null && machine !== null ? filament + machine : null;
  const printed = attempt !== null && available('reject') ? attempt / (1 - v.reject / 100) : null;
  const assembly = available('minutes', 'labor') ? (v.minutes * v.labor) / 60 : null;
  const production =
    printed !== null && assembly !== null && available('parts', 'packaging')
      ? printed + assembly + v.parts + v.packaging
      : null;
  const commission = available('sale', 'fee') ? (v.sale * v.fee) / 100 : null;
  const contribution =
    production !== null && commission !== null && available('shipping')
      ? v.sale - production - v.shipping - commission
      : null;
  return {
    missing,
    amounts,
    filament,
    machine,
    attempt,
    printed,
    assembly,
    production,
    commission,
    contribution,
    margin:
      production !== null && available('sale') && v.sale > 0
        ? ((v.sale - production) / v.sale) * 100
        : null,
  };
}

// A bundle stores unit production quotes, not retail prices. Keep unrounded
// amounts until display and never treat a missing quote as a free lamp.
export function bundleCost(lines, { parts, packaging }) {
  const valid = n => Number.isFinite(n) && n >= 0;
  if (!lines.length || lines.length > 3 || !lines.every(l => valid(l.unit)) ||
      !valid(parts) || !valid(packaging)) return null;
  return lines.reduce((sum, l) => sum + l.unit, parts + packaging);
}

// Prices are net amounts for a complete set. Margin uses revenue, not cost.
export function bundleProfit(lines, values) {
  const cost = bundleCost(lines, values);
  const price = values.prices?.[lines.length - 1];
  const sale = Number.isFinite(price) && price >= 0 ? price : null;
  const profit = sale === null || cost === null ? null : sale - cost;
  const margin = profit !== null && sale > 0 ? profit / sale * 100 : null;
  return { cost, sale, profit, margin };
}
