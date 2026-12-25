import { createClient } from '@supabase/supabase-js';
const client = createClient(STUDIO_URL, STUDIO_KEY, { auth: { detectSessionInUrl: false } });
const $ = (s) => document.querySelector(s);
const error = $('#auth-error'),
  login = $('#signin');
const tables = ['products', 'materials', 'simulations'];
async function rows(kind) {
  const data = [];
  for (;;) {
    const { data: batch, error } = await client
      .from('studio_' + kind)
      .select('*')
      .order('id')
      .range(data.length, data.length + 499);
    if (error) throw Error(error.message);
    data.push(...batch);
    if (batch.length < 500) return data;
  }
}
let catalog = [];
async function api(kind, payload) {
  if (!tables.includes(kind)) throw Error('Tabel necunoscut.');
  let id = payload?.id;
  if (payload) {
    const { id: existing, revision, ...item } = payload;
    if (kind === 'materials') {
      item.quoted ||= null;
      for (const k of ['brand', 'polymer', 'color', 'source']) item[k] = item[k].trim();
    }
    if (kind === 'products') {
      const prev = catalog.find((p) => p.id === id);
      item.sku = item.sku.trim().toUpperCase();
      item.name = item.name.trim();
      const variants = prev?.variants.slice() || [];
      if (item.options) {
        if (
          variants.some((v) =>
            Object.keys(item.options).every((k) => v.options[k] === item.options[k]),
          )
        )
          throw Error('Configurația există deja.');
        variants.push({
          sku: item.sku + '/' + String(variants.length + 1).padStart(2, '0'),
          options: item.options,
        });
      }
      item.variants = variants;
      delete item.options;
      if (existing) {
        delete item.sku;
        delete item.type;
      }
    }
    const table = client.from('studio_' + kind);
    const query = existing
      ? table
          .update({ ...item, revision: revision + 1 })
          .eq('id', id)
          .eq('revision', revision)
      : table.insert(item);
    const { data, error } = await query.select('id').maybeSingle();
    if (error) throw Error(error.code === '23505' ? 'Codul SKU există deja.' : error.message);
    if (!data) throw Error('Modificat în altă fereastră. Salvează o copie sau reîncarcă pagina.');
    id = data.id;
  }
  const list = await rows(kind);
  if (kind === 'products') catalog = list;
  if (kind === 'simulations') list.sort((a, b) => b.updated.localeCompare(a.updated));
  const legacy = kind === 'products' && list.some(p => p.image?.endsWith('.webp'));
  return { id, [kind]: list, types: legacy ? LEGACY_TYPES : STUDIO_TYPES, statuses: STUDIO_STATUSES };
}
function button(parent, text, action) {
  const b = document.createElement('button');
  b.textContent = text;
  b.onclick = action;
  parent.append(b);
}
async function account(member) {
  const area = document.createElement('details');
  area.className = 'wrap account';
  const summary = document.createElement('summary');
  summary.textContent = member.label + ' · Cont și activitate';
  const controls = document.createElement('div'),
    log = document.createElement('ol');
  area.append(summary, controls, log);
  $('#workspace header').after(area);
  button(controls, 'Deconectare', async () => {
    await client.auth.signOut({ scope: 'local' });
    location.reload();
  });
  const pwd = document.createElement('form');
  pwd.hidden = true;
  pwd.method = 'post';
  const field = document.createElement('input');
  field.type = 'password';
  field.minLength = 12;
  field.required = true;
  field.autocomplete = 'new-password';
  const label = document.createElement('label');
  label.textContent = 'Parolă nouă (minimum 12 caractere)';
  label.append(field);
  const submit = document.createElement('button');
  submit.textContent = 'Actualizează parola';
  pwd.append(label, submit);
  area.append(pwd);
  button(controls, 'Schimbă parola', () => {
    pwd.hidden = !pwd.hidden;
    field.value = '';
  });
  pwd.onsubmit = async (e) => {
    e.preventDefault();
    submit.disabled = true;
    try {
      const { error } = await client.auth.updateUser({ password: field.value });
      if (error) throw error;
      field.value = '';
      pwd.hidden = true;
      log.textContent = 'Parolă actualizată.';
    } catch (err) {
      log.textContent = err.message;
    } finally {
      submit.disabled = false;
    }
  };
  button(controls, 'Activitate recentă', async () => {
    const { data, error } = await client
      .from('studio_activity')
      .select('*')
      .order('id', { ascending: false })
      .limit(30);
    log.textContent = error?.message || '';
    for (const row of data || []) {
      const li = document.createElement('li');
      li.textContent = [
        new Date(row.changed).toLocaleString('ro-RO'),
        row.actor === member.id ? 'Eu' : row.actor ? 'Colegul meu' : 'Import',
        row.revision === 1 ? 'Adăugat' : 'Modificat',
        row.title,
      ].join(' · ');
      log.append(li);
    }
  });
  button(controls, 'Descarcă backup JSON', async () => {
    try {
      const backup = { exported: new Date().toISOString() };
      for (const table of [...tables, 'activity']) backup[table] = await rows(table);
      const a = document.createElement('a');
      a.download = 'studio-' + backup.exported.slice(0, 10) + '.json';
      a.href = URL.createObjectURL(
        new Blob([JSON.stringify(backup)], { type: 'application/json' }),
      );
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    } catch (e) {
      log.textContent = e.message;
    }
  });
}
async function start() {
  const {
    data: { session },
  } = await client.auth.getSession();
  if (!session) {
    login.hidden = false;
    error.textContent = '';
    return;
  }
  const { data, error: err } = await client
    .from('studio_members')
    .select('*')
    .eq('id', session.user.id)
    .maybeSingle();
  if (err || !data) {
    await client.auth.signOut({ scope: 'local' });
    login.hidden = false;
    error.textContent = 'Acces indisponibil. Verifică lista membrilor și conexiunea.';
    return;
  }
  client.auth.onAuthStateChange((event, next) => {
    if (event === 'SIGNED_OUT' || (next && next.user.id !== data.id)) location.reload();
  });
  window.studioApi = api;
  $('#gate').remove();
  $('#workspace').hidden = false;
  if ($('#simulator')) await import('./public/costs.js');
  else await import('./public/app.js');
  await account(data);
}
login.onsubmit = async (e) => {
  e.preventDefault();
  login.querySelector('button').disabled = true;
  try {
    const { error: err } = await client.auth.signInWithPassword(
      Object.fromEntries(new FormData(login)),
    );
    if (err) throw err;
    location.reload();
  } catch {
    error.textContent = 'Autentificare nereușită. Verifică datele și conexiunea.';
    login.querySelector('button').disabled = false;
  }
};
start().catch((e) => {
  error.textContent = e.message;
});
