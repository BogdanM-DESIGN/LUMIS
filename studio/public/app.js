const $ = (s) => document.querySelector(s);
const dialog = $('dialog'),
  form = $('form'),
  f = form.elements;
let data,
  current,
  filter = 'all';
const money = new Intl.NumberFormat('ro-RO', { style: 'currency', currency: 'RON' });
function element(tag, text, cls) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
function draw() {
  const { products, types } = data;
  $('#summary').textContent =
    products.length +
    ' modele  ·  ' +
    products.reduce((sum, p) => sum + p.variants.length, 0) +
    ' variante';
  const query = $('#search').value.toLowerCase().trim();
  const grid = $('#grid');
  grid.replaceChildren();
  for (const p of products) {
    if (filter !== 'all' && filter !== (p.type === 'lamp' ? 'lamp' : 'pendants')) continue;
    if ($('#status').value && p.status !== $('#status').value) continue;
    if (
      ![p.name, p.sku, ...p.variants.map((v) => v.sku)].some((s) => s.toLowerCase().includes(query))
    )
      continue;
    const card = element('button', '', 'card');
    const photo = element('div', '', 'photo');
    if (p.image) {
      const img = new Image();
      img.src = '/' + p.image;
      img.alt = '';
      photo.append(img);
    } else photo.append(element('strong', 'LUMIS'));
    photo.append(element('span', p.status, 'badge state' + data.statuses.indexOf(p.status)));
    const info = element('div', '', 'info');
    const line = element('div', '', 'row');
    line.append(element('h2', p.name), element('code', p.sku));
    const details = element('div', '', 'row details');
    const n = p.variants.length;
    details.append(
      element('span', types[p.type].label + ' · ' + n + (n === 1 ? ' variantă' : ' variante')),
      element('span', p.price_bani === null ? 'Preț nestabilit' : money.format(p.price_bani / 100)),
    );
    info.append(line, details);
    card.append(photo, info);
    card.onclick = () => openEditor(p);
    grid.append(card);
  }
  if (!grid.children.length) grid.append(element('p', 'Niciun produs găsit.'));
}
function options() {
  const box = $('#options');
  box.replaceChildren();
  for (const [key, choices] of Object.entries(data.types[f.type.value].fields)) {
    const label = element('label', key);
    const select = document.createElement('select');
    select.dataset.key = key;
    for (const c of choices) select.add(new Option(c.name, c.id));
    if (current) select.value = current.variants[0].options[key];
    label.append(select);
    box.append(label);
  }
}
function openEditor(product) {
  current = product;
  form.reset();
  $('h2').textContent = product ? 'Editează produsul' : 'Produs nou';
  $('p[role]').textContent = '';
  for (const k of ['name', 'sku', 'notes', 'type', 'status']) if (product) f[k].value = product[k];
  f.price.value = product?.price_bani == null ? '' : product.price_bani / 100;
  f.sku.readOnly = f.type.disabled = !!product;
  $('#variants').replaceChildren();
  $('#variant').hidden = !product;
  $('#variant').textContent = '＋ Adaugă variantă';
  $('#options').replaceChildren();
  if (product) {
    for (const v of product.variants) {
      const row = element('div', '', 'variant');
      const labels = Object.entries(v.options).map(
        ([k, id]) => k + ': ' + data.types[product.type].fields[k].find((c) => c.id === id).name,
      );
      row.append(element('code', v.sku), element('div', labels.join(' · ')));
      $('#variants').append(row);
    }
  } else options();
  dialog.showModal();
  dialog.scrollTop = 0;
}
$('#variant').onclick = () => {
  const active = $('#options').childElementCount;
  if (active) $('#options').replaceChildren();
  else options();
  $('#variant').textContent = active ? '＋ Adaugă variantă' : 'Renunță la variantă';
};
f.type.onchange = options;
$('#cancel').onclick = $('#close').onclick = () => dialog.close();
$('#add').onclick = () => openEditor(null);
$('#search').oninput = $('#status').onchange = draw;
for (const btn of document.querySelectorAll('nav button')) {
  btn.onclick = () => {
    filter = btn.dataset.filter;
    document
      .querySelectorAll('nav button')
      .forEach((b) => b.setAttribute('aria-pressed', b === btn));
    draw();
  };
}
async function request(payload) {
  const response = await fetch(
    '/api/products',
    payload
      ? {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        }
      : {},
  );
  const body = await response.json();
  if (!response.ok) throw Error(body.error || 'Conexiune refuzată.');
  data = body;
}
form.onsubmit = async (event) => {
  event.preventDefault();
  const payload = {
    id: current?.id,
    revision: current?.revision,
    price_bani: f.price.value === '' ? null : Math.round(f.price.valueAsNumber * 100),
  };
  for (const k of ['name', 'sku', 'notes', 'type', 'status']) payload[k] = f[k].value;
  if ($('#options').childElementCount)
    payload.options = Object.fromEntries(
      [...document.querySelectorAll('#options select')].map((s) => [s.dataset.key, s.value]),
    );
  $('#save').disabled = true;
  try {
    await request(payload);
    dialog.close();
    $('#search').value = $('#status').value = '';
    $('nav button').click();
  } catch (e) {
    $('p[role]').textContent = e.message;
  } finally {
    $('#save').disabled = false;
  }
};
try {
  await request();
  for (const [key, t] of Object.entries(data.types)) f.type.add(new Option(t.label, key));
  for (const s of data.statuses) {
    f.status.add(new Option(s, s));
    $('#status').add(new Option(s, s));
  }
  $('#add').disabled = false;
  $('nav button').click();
  $('#connection').textContent = 'Bază de date locală';
  $('#connection').className = 'online';
} catch (e) {
  $('#connection').textContent = 'Eroare de conectare';
  $('#grid').textContent = e.message;
}
