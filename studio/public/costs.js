import { initBundles } from './bundles.js';
import { api, connection } from './api.js';
import { estimate, fields, rate } from './estimate.mjs';
const $ = (s) => document.querySelector(s),
  form = $('dialog form'),
  dialog = $('dialog');
const format = (n) =>
  n === null
    ? '—'
    : n.toLocaleString('ro-RO', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const money = (n) => (n === null ? '—' : format(n) + ' lei');
function el(tag, text = '') {
  const e = document.createElement(tag);
  e.textContent = text;
  return e;
}
function label(text, input) {
  const l = el('label', text);
  l.append(input);
  return l;
}
function page() {
  const active = location.hash === '#cloud' ? 'cloud' : location.hash === '#simulator' ? 'simulator' : 'materials';
  for (const key of ['materials', 'simulator', 'cloud']) {
    $('#' + key).hidden = key !== active;
    const link = $('a[href="#' + key + '"]');
    if (key === active) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  window.scrollTo(0, 0);
}
window.onhashchange = page;
let materials = [],
  editing;
const title = (m) => [m.brand, m.polymer, m.color].join(' · ');
function display() {
  const list = $('#list');
  list.replaceChildren();
  for (const m of materials) {
    if (
      String(m.archived) !== $('#filter').value ||
      !(title(m) + ' ' + m.source).toLowerCase().includes($('#search').value.toLowerCase().trim())
    )
      continue;
    const row = el('article'),
      desc = el('div'),
      cost = el('div'),
      edit = el('button', 'Editează'),
      use = el('button', 'Simulează');
    desc.append(
      el('h3', title(m)),
      el('p', [m.source, m.quoted, m.vat].filter(Boolean).join(' · ')),
    );
    cost.append(
      el('b', m.bani === null ? 'Preț necunoscut' : money(rate(m)) + '/kg'),
      el('p', m.grams + ' g · ' + money(m.bani === null ? null : m.bani / 100)),
    );
    edit.onclick = () => editor(m);
    use.disabled = m.bani === null || !!m.archived;
    use.onclick = () => {
      const empty = lines.find((l) => !l.select.value && !l.kg.value && !l.grams.value);
      const line = empty || addLine();
      line.select.value = m.id;
      calculate();
      location.hash = 'simulator';
      line.grams.focus();
    };
    row.append(desc, cost, edit, use);
    list.append(row);
  }
  if (!list.children.length) {
    const box = el('div');
    box.className = 'panel empty';
    box.append(el('h2', materials.length ? 'Niciun rezultat' : 'Adaugă prima rolă de filament'));
    if (!materials.length)
      box.append(
        el('p', 'Salvează prețul și greutatea rolei pentru a calcula automat costul pe kilogram.'),
      );
    const a = el('a', 'Deschide simulatorul →');
    a.href = '#simulator';
    box.append(a);
    list.append(box);
  }
}
function editor(m) {
  editing = m;
  form.reset();
  $('dialog h2').textContent = m ? 'Editează materialul' : 'Material nou';
  $('p[role]').textContent = '';
  if (m) {
    for (const k of ['brand', 'polymer', 'color', 'grams', 'source', 'vat', 'quoted', 'archived'])
      form.elements[k].value = m[k];
    form.elements.price.value = m.bani === null ? '' : m.bani / 100;
  }
  dialog.showModal();
}
async function request(m) {
  const data = await api('materials', m);
  materials = data.materials;
  for (const line of lines) fill(line.select, line.snapshot);
  calculate();
  display();
}
$('#add').onclick = () => editor();
$('#close').onclick = $('#cancel').onclick = () => dialog.close();
$('#search').oninput = $('#filter').onchange = display;
form.onsubmit = async (e) => {
  e.preventDefault();
  const { price, ...m } = Object.fromEntries(new FormData(form));
  m.grams = Number(m.grams);
  m.archived = Number(m.archived);
  m.bani = price === '' ? null : Math.round(Number(price) * 100);
  $('#save').disabled = true;
  try {
    await request({ ...m, id: editing?.id, revision: editing?.revision });
    $('#filter').value = m.archived;
    $('#search').value = '';
    display();
    dialog.close();
  } catch (err) {
    $('p[role]').textContent = err.message;
  } finally {
    $('#save').disabled = false;
  }
};
const lines = [],
  inputs = {};
function number(max = 1e8) {
  const input = el('input');
  input.type = 'number';
  input.min = 0;
  input.max = max;
  input.step = 'any';
  input.placeholder = '—';
  return input;
}
function read(input) {
  return input.validity.valid && input.value !== '' ? input.valueAsNumber : null;
}
function fill(select, snapshot) {
  const value = select.value;
  select.replaceChildren(new Option('Preț manual', ''));
  if (snapshot) select.add(new Option('Salvat · ' + title(snapshot), 'saved'));
  for (const m of materials)
    if (!m.archived || String(m.id) === value)
      select.add(
        new Option(
          title(m) + ' · ' + m.grams + ' g' + (m.archived ? ' (arhivat)' : '') + ' #' + m.id,
          m.id,
        ),
      );
  select.value = value;
}
function addLine() {
  const row = el('div'),
    select = el('select'),
    kg = number(),
    grams = number(),
    remove = el('button', '×'),
    note = el('p');
  row.className = 'line';
  fill(select);
  const line = { row, select, kg, grams, remove, note };
  lines.push(line);
  remove.setAttribute('aria-label', 'Elimină filamentul');
  remove.onclick = () => {
    lines.splice(lines.indexOf(line), 1);
    row.remove();
    calculate();
  };
  row.append(
    label('Material', select),
    label('Lei/kg', kg),
    label('Masă (g)', grams),
    remove,
    note,
  );
  $('#lines').append(row);
  calculate();
  return line;
}
$('#more').onclick = () => addLine();
for (const [i, [key, text]] of Object.entries(fields).entries()) {
  const input = number(key === 'reject' ? 99.9999 : key === 'fee' ? 100 : 1e8);
  inputs[key] = input;
  $(i < 3 ? '#print' : i < 7 ? '#finish' : '#selling').append(label(text, input));
}
const labels = {
  filament: 'Filament',
  machine: 'Imprimantă',
  attempt: 'O încercare',
  printed: 'Print cu rebuturi',
  assembly: 'Manoperă',
  parts: 'Componente',
  packaging: 'Ambalaj',
  production: 'Cost de producție',
  margin: 'Marjă brută (%)',
  shipping: 'Transport',
  commission: 'Comision',
  contribution: 'Contribuție înainte de reclame',
};
let csv, draft;
function calculate() {
  csv = [
    ['Scenariu LUMIS', new Date().toISOString(), 'RON', $('#scenario').value],
    ['Material', 'Masă (g)', 'Lei/kg', 'Sursă', 'Data prețului', 'TVA', 'Lei/rolă', 'Rolă (g)'],
  ];
  const usage = lines.map((l) => {
    const m =
      l.select.value === 'saved'
        ? l.snapshot
        : materials.find((m) => String(m.id) === l.select.value);
    l.kg.readOnly = !!m;
    if (m) l.kg.value = rate(m) === null ? '' : Number(rate(m).toFixed(6));
    else if (l.previous) l.kg.value = '';
    l.previous = m;
    l.remove.disabled = lines.length === 1;
    const kg = m ? rate(m) : read(l.kg),
      grams = read(l.grams);
    csv.push([
      m ? title(m) : 'Manual',
      grams,
      kg,
      m?.source,
      m?.quoted,
      m?.vat,
      m?.bani == null ? null : m.bani / 100,
      m?.grams,
    ]);
    return { grams, kg, material: m ?? null };
  });
  const v = Object.fromEntries(Object.entries(inputs).map(([k, input]) => [k, read(input)]));
  const r = estimate(usage, v);
  draft = { lines: usage, values: v, name: $('#scenario').value.trim() };
  lines.forEach((l, i) => {
    l.note.textContent = [
      l.previous?.vat === 'Necunoscut' ? 'TVA necunoscut' : l.previous?.vat,
      l.previous?.bani === null ? 'Completează prețul rolei în Materiale' : money(r.amounts[i]),
    ]
      .filter(Boolean)
      .join(' · ');
  });
  $('#total').textContent = money(r.production);
  $('#breakdown').replaceChildren();
  csv.push(
    [],
    ['Intrări', 'Valoare'],
    ...Object.entries(fields).map(([k, label]) => [label, v[k]]),
    [],
    ['Rezultate', 'Valoare'],
  );
  for (const [key, name] of Object.entries(labels)) {
    const n = Object.hasOwn(r, key) ? r[key] : v[key];
    const row = el('div');
    row.className = 'row';
    row.append(el('span', name), el('b', key === 'margin' ? format(n) : money(n)));
    $('#breakdown').append(row);
    csv.push([name, n]);
  }
  const selling = Object.keys(fields).slice(7);
  const missing = r.missing
    .filter((k) => !selling.includes(k) || selling.some((k) => v[k] !== null))
    .map((k) => fields[k] || 'preț și masă filament');
  $('#missing').textContent = missing.length ? 'De completat: ' + missing.join(', ') + '.' : '';
  const bases = new Set(lines.map((l) => l.previous?.vat).filter(Boolean));
  if (bases.has('Cu TVA') && bases.has('Fără TVA'))
    $('#missing').textContent += ' Atenție, ai combinat prețuri cu și fără TVA.';
  csv.push([], ['Date lipsă', ...missing]);
}
$('#simulator').oninput = calculate;
let saved = [],
  current = null,
  baseline,
  selection = new Set();
const notice = $('#notice');
function load(s) {
  if (baseline !== JSON.stringify(draft) && !confirm('Renunți la modificările nesalvate?')) return;
  current = s;
  $('#scenario').value = s?.name ?? '';
  $('#store').textContent = s ? 'Actualizează' : 'Salvează';
  $('#copy').hidden = !s;
  for (const [key, input] of Object.entries(inputs)) input.value = s?.values[key] ?? '';
  lines.length = 0;
  $('#lines').replaceChildren();
  for (const entry of s?.lines ?? [{}]) {
    const l = addLine();
    l.grams.value = entry.grams ?? '';
    if (entry.material) {
      l.snapshot = entry.material;
      fill(l.select, l.snapshot);
      l.select.value = 'saved';
    } else l.kg.value = entry.kg ?? '';
  }
  calculate();
  baseline = JSON.stringify(draft);
  notice.textContent = s ? 'Simulare deschisă · ' + s.name : '';
  $('#library').open = false;
}
$('#fresh').onclick = $('#reset').onclick = () => load(null);
function compare() {
  const chosen = saved.filter((s) => selection.has(s.id));
  const box = $('#compare');
  box.replaceChildren();
  if (chosen.length < 2) return;
  const table = el('table');
  function row(title, cells) {
    const tr = el('tr');
    tr.append(el('th', title), ...cells.map((c) => el('td', c)));
    table.append(tr);
  }
  row(
    'Simulare',
    chosen.map((s) => s.name + ' #' + s.id),
  );
  const results = chosen.map((s) => estimate(s.lines, s.values));
  for (const k of [
    'production',
    'contribution',
    'margin',
    'filament',
    'machine',
    'printed',
    'assembly',
    'commission',
  ]) {
    row(
      labels[k],
      results.map((r) => (k === 'margin' ? format(r[k]) : money(r[k]))),
    );
  }
  row(
    'Materiale',
    chosen.map((s) =>
      s.lines
        .map(
          (l) =>
            (l.material ? title(l.material) : 'Manual') +
            ' · ' +
            format(l.grams) +
            ' g × ' +
            format(l.kg) +
            ' lei/kg',
        )
        .join(' / '),
    ),
  );
  for (const [key, name] of Object.entries(fields))
    row(
      name,
      chosen.map((s) => format(s.values[key])),
    );
  box.append(table);
}
function setLibrary(all) {
  saved = all.filter(s => !s.values.cloud);
  bundles.library(all.filter(s => s.values.cloud), saved);
  renderSaved();
}
function renderSaved() {
  $('#library summary').textContent = 'Simulări salvate (' + saved.length + ')';
  const list = $('#saved');
  list.replaceChildren();
  for (const s of saved) {
    const row = el('div'),
      pick = el('input'),
      open = el('button', 'Deschide');
    pick.type = 'checkbox';
    pick.checked = selection.has(s.id);
    pick.onchange = () => {
      if (pick.checked) selection.add(s.id);
      else selection.delete(s.id);
      compare();
    };
    const name = el('label');
    name.append(pick, el('span', s.name + ' #' + s.id));
    open.onclick = () => load(s);
    row.append(
      name,
      el('small', new Date(s.updated).toLocaleString('ro-RO')),
      el('b', money(estimate(s.lines, s.values).production)),
      open,
    );
    list.append(row);
  }
  compare();
}
async function refresh() {
  try {
    setLibrary((await api('simulations')).simulations);
  } catch (e) {
    notice.textContent = e.message;
  }
}
$('#reload').onclick = refresh;
async function persist(copy) {
  calculate();
  for (const i of document.querySelectorAll('#simulator input[type=number]'))
    if (!i.reportValidity()) return;
  if (!draft.name) {
    notice.textContent = 'Completează numele simulării.';
    $('#scenario').focus();
    return;
  }
  const payload = { ...draft };
  const previous = JSON.stringify(draft);
  if (current && !copy) {
    payload.id = current.id;
    payload.revision = current.revision;
  }
  if (copy && payload.name === current.name) payload.name = payload.name.slice(0, 90) + ' (copie)';
  $('#store').disabled = $('#copy').disabled = true;
  try {
    const result = await api('simulations', payload);
    setLibrary(result.simulations);
    const s = saved.find((item) => item.id === result.id);
    if (previous === JSON.stringify(draft)) {
      baseline = previous;
      load(s);
    } else if (current?.id === s.id) current = s;
    notice.textContent = 'Salvat · ' + s.name + ' #' + s.id;
  } catch (e) {
    notice.textContent = e.message;
  } finally {
    $('#store').disabled = $('#copy').disabled = false;
  }
}
$('#store').onclick = () => persist(false);
$('#copy').onclick = () => persist(true);

$('#export').onclick = () => {
  calculate();
  const cell = (x) => {
    if (typeof x === 'number') return String(x).replace('.', ',');
    const s = String(x ?? '');
    return '"' + (/^\s*[=+@-]/.test(s) ? "'" : '') + s.replaceAll('"', '""') + '"';
  };
  const url = URL.createObjectURL(
    new Blob(['\ufeff' + csv.map((row) => row.map(cell).join(';')).join('\r\n')], {
      type: 'text/csv;charset=utf-8',
    }),
  );
  const a = el('a');
  a.href = url;
  a.download = 'lumis-simulare.csv';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
};
const bundles = initBundles({ api, money, setLibrary });
page();
addLine();
try {
  await request();
  baseline = JSON.stringify(draft);
  await refresh();
  $('#connection').textContent = connection;
  $('#connection').className = 'online';
  $('#add').disabled = false;
} catch {
  $('#connection').textContent = 'Eroare de conectare';
  $('#list').textContent = 'Materialele nu au putut fi încărcate.';
}
