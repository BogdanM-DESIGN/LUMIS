import { fields, rate } from './public/estimate.mjs';
import { DatabaseSync } from 'node:sqlite';
import { CLOUD_SHADES } from '../LUMIS/data/cloud.js';

const shades = CLOUD_SHADES.map(({ id, name }) => ({ id, name }));
const tables = [{ id: 'pillow', name: 'Pillow' }, { id: 'drift', name: 'Drift' }];
function pendant(count, choices = shades) {
  return Object.fromEntries(Array.from({ length: count }, (_, i) => ['Abajur ' + (i + 1), choices]));
}
const initialTypes = {
  single: { label: 'Lustră simplă', fields: pendant(1) },
  duo: { label: 'Lustră dublă', fields: pendant(2, [...shades, { id: 'twin', name: 'Twin original' }]) },
  trio: { label: 'Lustră triplă', fields: pendant(3) },
  lamp: { label: 'Lampă de masă', fields: { Model: tables } },
};
const models = [
  ...shades.map(s => [s.name, 'single', [s.id]]),
  ['Cloud Trio', 'trio', ['cloud', 'cloud', 'cloud']],
  ['Twin', 'duo', ['twin', 'twin']],
  ...tables.map(s => [s.name, 'lamp', [s.id]]),
];
export const statuses = ['Prototip', 'Activ', 'Arhivat'];
export class Invalid extends Error {}
function check(ok, message) {
  if (!ok) throw new Invalid(message);
}
function clean(value, max, required = false) {
  check(
    typeof value === 'string' && value.trim().length <= max && (!required || value.trim()),
    'Verifică lungimea câmpurilor.',
  );
  return value.trim();
}
function config(types, type, options) {
  const fields = Object.entries(types[type].fields);
  check(
    options &&
      Object.keys(options).length === fields.length &&
      fields.every(([key, choices]) => choices.some((c) => c.id === options[key])),
    'Configurație invalidă.',
  );
  return JSON.stringify(Object.fromEntries(fields.map(([key]) => [key, options[key]])));
}

export function openStore(file, { replaceLegacy = false } = {}) {
  const db = new DatabaseSync(file);
  db.exec(`
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS simulations (
      id INTEGER PRIMARY KEY, name TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1,
      updated TEXT NOT NULL, snapshot TEXT NOT NULL CHECK(json_valid(snapshot))
    ) STRICT;
    CREATE TABLE IF NOT EXISTS materials (
      id INTEGER PRIMARY KEY, revision INTEGER NOT NULL DEFAULT 1,
      brand TEXT NOT NULL, polymer TEXT NOT NULL, color TEXT NOT NULL,
      grams INTEGER NOT NULL CHECK(grams>0), bani INTEGER CHECK(bani>=0),
      source TEXT NOT NULL, quoted TEXT NOT NULL, vat TEXT NOT NULL,
      archived INTEGER NOT NULL CHECK(archived IN (0,1))
    ) STRICT;
  `);
  function transaction(fn) {
    db.exec('BEGIN IMMEDIATE');
    try {
      const result = fn();
      db.exec('COMMIT');
      return result;
    } catch (e) {
      db.exec('ROLLBACK');
      if (e.errcode === 2067) throw new Invalid('Codul SKU sau configurația există deja.');
      throw e;
    }
  }
  let types;
  function insert(p, source = null, image = null) {
    const id = db
      .prepare(
        'INSERT INTO products(source,sku,name,type,status,price_bani,notes,image) VALUES(?,?,?,?,?,?,?,?)',
      )
      .run(source, p.sku, p.name, p.type, p.status, p.price_bani, p.notes, image).lastInsertRowid;
    db.prepare('INSERT INTO variants(product,number,options) VALUES(?,1,?)').run(
      id,
      config(types, p.type, p.options),
    );
    return id;
  }
  transaction(() => {
    const version = db.prepare('PRAGMA user_version').get().user_version;
    if (version === 2) {
      types = JSON.parse(db.prepare('SELECT types FROM definitions').get().types);
      return;
    }
    if (version === 1 && replaceLegacy) {
      db.exec('DROP TABLE variants; DROP TABLE products; DROP TABLE definitions;');
    } else if (version !== 0) {
      throw Error('Back up the existing Studio database before migrating to Cloud. See README.md.');
    }
    db.exec(`
    CREATE TABLE IF NOT EXISTS definitions (id INTEGER PRIMARY KEY CHECK(id=1), types TEXT NOT NULL) STRICT;
    CREATE TABLE IF NOT EXISTS products (
      id INTEGER PRIMARY KEY, source TEXT UNIQUE, sku TEXT UNIQUE NOT NULL COLLATE NOCASE,
      name TEXT NOT NULL, type TEXT NOT NULL CHECK(type IN ('lamp','single','duo','trio')),
      status TEXT NOT NULL CHECK(status IN ('Prototip','Activ','Arhivat')),
      price_bani INTEGER CHECK(price_bani >= 0), notes TEXT NOT NULL,
      image TEXT, revision INTEGER NOT NULL DEFAULT 1
    ) STRICT;
    CREATE TABLE IF NOT EXISTS variants (
      id INTEGER PRIMARY KEY, product INTEGER NOT NULL REFERENCES products(id),
      number INTEGER NOT NULL CHECK(number > 0), options TEXT NOT NULL CHECK(json_valid(options)),
      UNIQUE(product, number), UNIQUE(product, options)
    ) STRICT;
    `);
    types = initialTypes;
    db.prepare('INSERT INTO definitions VALUES(1,?)').run(JSON.stringify(types));
    for (const [name, type, values] of models) {
      const slug = name.replaceAll(' ', '-');
      const options = Object.fromEntries(
        Object.keys(types[type].fields).map((key, i) => [key, values[i]]),
      );
      insert({
        type, options, name, sku: 'CL-' + slug.toUpperCase(),
        status: statuses[0], price_bani: null,
        notes: 'Colecția Cloud · Randare ilustrativă.',
      }, 'cloud-' + slug.toLowerCase(), 'img/' + slug + '.png');
    }
    db.exec('PRAGMA user_version=2');
  });
  function list() {
    const variants = db.prepare('SELECT * FROM variants WHERE product=? ORDER BY number');
    return db
      .prepare('SELECT * FROM products ORDER BY id')
      .all()
      .map((p) => ({
        ...p,
        variants: variants.all(p.id).map((v) => ({
          sku: p.sku + '/' + String(v.number).padStart(2, '0'),
          options: JSON.parse(v.options),
        })),
      }));
  }
  function save(input) {
    check(input && typeof input === 'object', 'Date invalide.');
    const { id, type, status, price_bani, revision, options } = input;
    check(Object.hasOwn(types, type) && statuses.includes(status), 'Tip sau stare invalidă.');
    check(
      price_bani === null ||
        (Number.isSafeInteger(price_bani) && price_bani >= 0 && price_bani <= 99999999),
      'Preț invalid.',
    );
    const name = clean(input.name, 80, true),
      notes = clean(input.notes, 2000);
    const sku = clean(input.sku, 32, true).toUpperCase();
    check(/^[A-Z0-9][A-Z0-9-]*$/.test(sku), 'Folosește litere A–Z, cifre și cratime pentru SKU.');
    return transaction(() => {
      if (id === undefined) return insert({ name, sku, type, status, price_bani, notes, options });
      check(Number.isSafeInteger(id) && Number.isSafeInteger(revision), 'Identificator invalid.');
      const result = db
        .prepare(
          'UPDATE products SET name=?,status=?,price_bani=?,notes=?,revision=revision+1 WHERE id=? AND revision=? AND type=? AND sku=?',
        )
        .run(name, status, price_bani, notes, id, revision, type, sku);
      check(result.changes, 'Model modificat între timp. Reîncarcă pagina.');
      if (options)
        db.prepare(
          'INSERT INTO variants(product,number,options) SELECT ?,max(number)+1,? FROM variants WHERE product=?',
        ).run(id, config(types, type, options), id);
      return id;
    });
  }
  function materials() {
    return db
      .prepare('SELECT * FROM materials ORDER BY archived, brand COLLATE NOCASE, polymer, color')
      .all();
  }
  function materialValues(m) {
    check(m && typeof m === 'object', 'Date invalide.');
    const { grams, bani, quoted, vat, archived } = m;
    check(Number.isSafeInteger(grams) && grams > 0 && grams <= 1000000, 'Greutate invalidă.');
    check(
      bani === null || (Number.isSafeInteger(bani) && bani >= 0 && bani <= 99999999),
      'Preț invalid.',
    );
    check(
      ['Cu TVA', 'Fără TVA', 'Necunoscut'].includes(vat) && [0, 1].includes(archived),
      'Date invalide.',
    );
    check(
      quoted === '' ||
        (typeof quoted === 'string' &&
          /^\d{4}-\d{2}-\d{2}$/.test(quoted) &&
          Number.isFinite(Date.parse(quoted)) &&
          new Date(quoted).toISOString().startsWith(quoted)),
      'Dată invalidă.',
    );
    return [
      clean(m.brand, 80, true),
      clean(m.polymer, 80, true),
      clean(m.color, 80, true),
      grams,
      bani,
      clean(m.source, 500),
      quoted,
      vat,
      archived,
    ];
  }
  function saveMaterial(m) {
    const args = materialValues(m);
    const { id, revision } = m;
    if (id === undefined)
      return db
        .prepare(
          'INSERT INTO materials(brand,polymer,color,grams,bani,source,quoted,vat,archived) VALUES(?,?,?,?,?,?,?,?,?)',
        )
        .run(...args).lastInsertRowid;
    check(Number.isSafeInteger(id) && Number.isSafeInteger(revision), 'Identificator invalid.');
    check(
      db
        .prepare(
          'UPDATE materials SET brand=?,polymer=?,color=?,grams=?,bani=?,source=?,quoted=?,vat=?,archived=?,revision=revision+1 WHERE id=? AND revision=?',
        )
        .run(...args, id, revision).changes,
      'Material modificat între timp. Reîncarcă pagina.',
    );
    return id;
  }
  function simulations() {
    return db
      .prepare('SELECT * FROM simulations ORDER BY updated DESC,id DESC')
      .all()
      .map(({ snapshot, ...meta }) => ({ ...meta, ...JSON.parse(snapshot) }));
  }
  function saveSimulation(input) {
    check(
      input && Array.isArray(input.lines) && input.lines.length && input.values,
      'Simulare invalidă.',
    );
    const { id, revision } = input;
    const name = clean(input.name, 100, true);
    function numeric(n, max = 1e8) {
      check(n === null || (Number.isFinite(n) && n >= 0 && n <= max), 'Valoare numerică invalidă.');
      return n;
    }
    const bundle = input.values.cloud === true;
    if (bundle) check(input.lines.length <= 3, 'Set Cloud invalid.');
    const values = bundle ? {
      cloud: true, parts: numeric(input.values.parts), packaging: numeric(input.values.packaging),
    } : Object.fromEntries(
      Object.keys(fields).map((k) => [
        k,
        numeric(input.values[k], k === 'reject' ? 99.9999 : k === 'fee' ? 100 : 1e8),
      ]),
    );
    function normalizeLine(line) {
      check(line && typeof line === 'object', 'Filament invalid.');
      if (bundle) {
        check(shades.some(s => s.id === line.shade), 'Model Cloud invalid.');
        return { shade: line.shade, unit: numeric(line.unit), source: clean(line.source, 120) };
      }
      const material = line.material ?? null;
      if (material !== null) materialValues(material);
      return {
        grams: numeric(line.grams),
        kg: material ? rate(material) : numeric(line.kg),
        material,
      };
    }
    const lines = input.lines.map(normalizeLine);
    if (bundle && input.values.prices !== undefined) {
      const { prices, extra = [] } = input.values;
      check(Array.isArray(prices) && prices.length === 3, 'Prețuri Cloud invalide.');
      check(Array.isArray(extra) && extra.length + lines.length <= 3, 'Set Cloud invalid.');
      values.prices = prices.map(price => numeric(price));
      values.extra = extra.map(normalizeLine);
    }
    const args = [name, new Date().toISOString(), JSON.stringify({ values, lines })];
    if (id === undefined)
      return db.prepare('INSERT INTO simulations(name,updated,snapshot) VALUES(?,?,?)').run(...args)
        .lastInsertRowid;
    check(Number.isSafeInteger(id) && Number.isSafeInteger(revision), 'Identificator invalid.');
    check(
      db
        .prepare(
          'UPDATE simulations SET name=?,updated=?,snapshot=?,revision=revision+1 WHERE id=? AND revision=?',
        )
        .run(...args, id, revision).changes,
      'Simularea a fost modificată în altă fereastră. Salvează o copie sau reîncarcă pagina.',
    );
    return id;
  }
  return {
    simulations,
    saveSimulation,
    materials,
    saveMaterial,
    types,
    list,
    save,
    close: () => db.close(),
  };
}
