import { CLOUD_SETS, CLOUD_SHADES, cloudShade } from '../../LUMIS/data/cloud.js';
import { cloudPreview } from '../../LUMIS/js/cloud.js';
import { estimate, bundleProfit } from './estimate.mjs';

const get = id => document.getElementById(id);
const read = input => input.validity.valid && input.value !== '' ? input.valueAsNumber : null;
const percent = n => n === null ? '—' : n.toLocaleString('ro-RO', {
  minimumFractionDigits: 2, maximumFractionDigits: 2,
}) + '%';
const names = lines => lines.map(l => cloudShade(l.shade).name).join(' · ');
function node(tag, text = '') {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}
function button(group, text, click) {
  const b = node('button', text);
  b.onclick = click;
  group.append(b);
  return b;
}

export function initBundles({ api, money, setLibrary }) {
  const defaults = ['cloud', 'bud', 'wave'];
  let choices = [...defaults], count = 3, slot = 0, lit = true;
  let current = null, baseline, quotes = [], busy = false;
  const status = get('set-status'), name = get('set-name');
  const controls = new Map();
  const counts = CLOUD_SETS.map((set, i) => button(get('counts'), '', () => {
    count = i + 1;
    slot = Math.min(slot, i);
    render();
  }));
  const positions = defaults.map((_, i) => button(get('positions'), '', () => {
    slot = i;
    render();
  }));
  const shapes = CLOUD_SHADES.map(s => {
    const b = button(get('shapes'), '', () => {
      choices[slot] = s.id;
      render();
    });
    b.innerHTML = cloudPreview([s.id], false);
    b.append(s.name);
    return b;
  });

  const prices = CLOUD_SETS.map((set, i) => {
    const card = node('div'), label = node('label', 'Preț de vânzare (lei)');
    const input = node('input'), models = node('p');
    input.type = 'number';
    input.min = 0;
    input.max = 1e8;
    input.step = '0.01';
    input.placeholder = '—';
    input.setAttribute('aria-label', set.name + ' · preț de vânzare (lei)');
    input.oninput = calculate;
    label.append(input);
    card.append(node('h3', set.name), models, label);
    const outputs = ['Cost de producție', 'Profit brut', 'Marjă brută'].map(title => {
      const row = node('div'), value = node('output');
      row.className = 'row';
      row.append(node('span', title), value);
      card.append(row);
      return value;
    });
    get('price-grid').append(card);
    return { card, input, models, outputs };
  });
  get('to-prices').onclick = () => {
    get('prices').scrollIntoView({ block: 'center' });
    prices[count - 1].input.focus({ preventScroll: true });
  };

  function fill(c) {
    c.select.replaceChildren(new Option('Cost manual', ''));
    if (c.source) c.select.add(new Option('Salvat · ' + c.source, 'snapshot'));
    for (const q of quotes) c.select.add(new Option(q.source, String(q.id)));
    c.select.value = c.source ? 'snapshot' : '';
    c.input.readOnly = !!c.source;
  }
  for (const s of CLOUD_SHADES) {
    const row = node('div'), select = node('select'), input = node('input');
    const c = { row, select, input, source: '' };
    controls.set(s.id, c);
    row.className = 'unit';
    select.setAttribute('aria-label', 'Sursă cost ' + s.name);
    input.type = 'number';
    input.min = 0;
    input.max = 1e8;
    input.step = 'any';
    input.placeholder = '—';
    input.setAttribute('aria-label', s.name + ' · lei pe lampă');
    fill(c);
    select.onchange = () => {
      if (select.value === 'snapshot') return;
      const quote = quotes.find(q => String(q.id) === select.value);
      c.source = quote?.source ?? '';
      input.value = quote?.unit ?? '';
      fill(c);
      calculate();
    };
    row.append(node('b', s.name), select, input, node('span', 'lei'));
    get('units').append(row);
    input.oninput = calculate;
  }
  function line(shade) {
    const c = controls.get(shade);
    return { shade, unit: read(c.input), source: c.source };
  }
  function draft() {
    return {
      name: name.value.trim(),
      lines: choices.slice(0, count).map(line),
      values: {
        cloud: true, parts: read(get('kit')), packaging: read(get('box')),
        prices: prices.map(p => read(p.input)),
        extra: choices.slice(count).map(line),
      },
    };
  }
  function calculate() {
    const { lines, values } = draft();
    counts.forEach((b, i) => {
      const prefix = choices.slice(0, i + 1).map(line);
      const { cost, profit, margin } = bundleProfit(prefix, values);
      const { card, models, outputs } = prices[i];
      card.classList.toggle('selected', count === i + 1);
      card.classList.toggle('loss', profit < 0);
      models.textContent = names(prefix);
      outputs[0].textContent = money(cost);
      outputs[1].textContent = money(profit);
      outputs[2].textContent = percent(margin);
      b.replaceChildren(node('span', (i + 1) + ' · ' + CLOUD_SETS[i].name.split(' ')[1]), node('small', money(cost)));
    });
    get('set-title').textContent = CLOUD_SETS[count - 1].name;
    const { cost, sale, profit, margin } = bundleProfit(lines, values);
    get('set-cost').textContent = money(cost);
    const summary = get('selected-profit');
    summary.classList.toggle('loss', profit < 0);
    summary.textContent = sale === null ? '' :
      'Preț ' + money(sale) + ' · Profit brut ' + money(profit) + ' · Marjă ' + percent(margin);
    const box = get('detail'), missing = [];
    box.replaceChildren();
    function item(label, amount) {
      const row = node('div');
      row.className = 'row';
      row.append(node('span', label), node('span', money(amount)));
      box.append(row);
      if (amount === null) missing.push(label);
    }
    for (const id of new Set(choices.slice(0, count))) {
      const quantity = lines.filter(l => l.shade === id).length;
      const { unit } = line(id);
      item(quantity + ' × ' + cloudShade(id).name, unit === null ? null : quantity * unit);
    }
    item('Kit și montaj', values.parts);
    item('Ambalaj', values.packaging);
    get('set-missing').textContent = missing.length ? 'De completat: ' + missing.join(', ') : '';
    name.placeholder = CLOUD_SETS[count - 1].name + ' · ' + names(lines);
  }
  function render() {
    const active = choices.slice(0, count);
    get('preview').innerHTML = cloudPreview(active, lit);
    get('preview').setAttribute('role', 'img');
    get('preview').setAttribute('aria-label', names(active.map(line)));
    get('light').textContent = lit ? 'Stinge lumina' : 'Aprinde lumina';
    get('light').setAttribute('aria-pressed', lit);
    positions.forEach((b, i) => {
      b.hidden = i >= count;
      b.textContent = (i + 1) + '. ' + cloudShade(choices[i]).name;
      b.setAttribute('aria-pressed', slot === i);
      counts[i].setAttribute('aria-pressed', count === i + 1);
    });
    shapes.forEach((b, i) => b.setAttribute('aria-pressed', choices[slot] === CLOUD_SHADES[i].id));
    for (const [id, c] of controls) c.row.hidden = !active.includes(id);
    calculate();
  }
  get('light').onclick = () => { lit = !lit; render(); };
  get('kit').oninput = get('box').oninput = calculate;

  function open(s) {
    if (busy || (baseline && baseline !== JSON.stringify(draft()) &&
        !confirm('Renunți la modificările nesalvate ale setului?'))) return;
    current = s;
    choices = [...defaults];
    count = s?.lines.length ?? 3;
    slot = 0;
    name.value = s?.name ?? '';
    get('kit').value = s?.values.parts ?? '';
    get('box').value = s?.values.packaging ?? '';
    prices.forEach((p, i) => { p.input.value = s?.values.prices?.[i] ?? ''; });
    const all = [...(s?.lines ?? []), ...(Array.isArray(s?.values.extra) ? s.values.extra : [])]
      .slice(0, 3).filter(l => cloudShade(l?.shade));
    for (const [id, c] of controls) {
      const saved = all.find(l => l.shade === id);
      c.source = saved?.source ?? '';
      c.input.value = saved?.unit ?? '';
      fill(c);
    }
    all.forEach((l, i) => { choices[i] = l.shade; });
    get('copy-set').hidden = !s;
    get('save-set').textContent = s ? 'Actualizează setul' : 'Salvează setul';
    status.textContent = s ? 'Set deschis · ' + s.name : '';
    render();
    baseline = JSON.stringify(draft());
    if (get('cloud').hidden === false) window.scrollTo(0, 0);
  }
  function library(sets, simulations) {
    quotes = simulations.map(s => ({
      id: s.id, source: s.name + ' #' + s.id, unit: estimate(s.lines, s.values).production,
    })).filter(q => q.unit !== null && q.unit <= 1e8);
    for (const c of controls.values()) fill(c);
    const list = get('sets');
    list.replaceChildren();
    if (!sets.length) list.append(node('p', 'Nu ai seturi salvate.'));
    for (const s of sets) {
      if (!s.lines.length || s.lines.length > 3 || !s.lines.every(l => cloudShade(l?.shade))) continue;
      const row = node('div'), desc = node('div', s.name);
      desc.append(node('p', names(s.lines)));
      const { cost, sale, profit, margin } = bundleProfit(s.lines, s.values);
      if (sale !== null) {
        const info = node('p', 'Preț ' + money(sale) + ' · Profit brut ' + money(profit) + ' · Marjă ' + percent(margin));
        info.classList.toggle('loss', profit < 0);
        desc.append(info);
      }
      row.append(desc, node('b', 'Cost ' + money(cost)));
      button(row, 'Deschide', () => open(s));
      list.append(row);
    }
  }
  async function save(copy) {
    if (busy) return;
    for (const input of get('cloud').querySelectorAll('input[type=number]'))
      if (!input.closest('[hidden]') && !input.reportValidity()) return;
    const payload = draft(), before = JSON.stringify(payload);
    payload.name ||= name.placeholder;
    if (current && !copy) Object.assign(payload, { id: current.id, revision: current.revision });
    if (copy && payload.name === current.name) payload.name = payload.name.slice(0, 90) + ' (copie)';
    busy = get('save-set').disabled = get('copy-set').disabled = true;
    try {
      const result = await api('simulations', payload);
      setLibrary(result.simulations);
      current = result.simulations.find(s => s.id === result.id);
      if (before === JSON.stringify(draft())) {
        name.value = current.name;
        baseline = JSON.stringify(draft());
      }
      get('copy-set').hidden = false;
      get('save-set').textContent = 'Actualizează setul';
      status.textContent = 'Salvat · ' + current.name;
    } catch (e) {
      status.textContent = e.message;
    } finally {
      busy = get('save-set').disabled = get('copy-set').disabled = false;
    }
  }
  get('new-set').onclick = () => open(null);
  get('save-set').onclick = () => save(false);
  get('copy-set').onclick = () => save(true);
  get('reload-sets').onclick = async () => {
    try {
      setLibrary((await api('simulations')).simulations);
      status.textContent = 'Lista a fost actualizată.';
    } catch (e) { status.textContent = e.message; }
  };
  open(null);
  return { library };
}
