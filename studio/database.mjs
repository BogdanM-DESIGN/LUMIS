import { DatabaseSync } from 'node:sqlite';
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
const initialTypes = {
  lamp: { label: 'Lampă de masă', fields: { Soclu: BASES, Culoare: COLORS, Inel: RINGS } },
  single: { label: 'Lustră simplă', fields: pendant(1) },
  trio: { label: 'Lustră triplă', fields: pendant(3) },
};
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

export function openStore(file) {
  const db = new DatabaseSync(file);
  db.exec(`
    PRAGMA foreign_keys = ON;
    CREATE TABLE IF NOT EXISTS definitions (id INTEGER PRIMARY KEY CHECK(id=1), types TEXT NOT NULL) STRICT;
    CREATE TABLE IF NOT EXISTS products (
      id INTEGER PRIMARY KEY, source TEXT UNIQUE, sku TEXT UNIQUE NOT NULL COLLATE NOCASE,
      name TEXT NOT NULL, type TEXT NOT NULL CHECK(type IN ('lamp','single','trio')),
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
  db.prepare('INSERT OR IGNORE INTO definitions VALUES(1,?)').run(JSON.stringify(initialTypes));
  const types = JSON.parse(db.prepare('SELECT types FROM definitions').get().types);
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
    if (db.prepare('PRAGMA user_version').get().user_version) return;
    for (const p of [...catalog.PENDANTS].reverse().concat(catalog.PRODUCTS)) {
      const type = p.lamps === 3 ? 'trio' : p.lamps ? 'single' : 'lamp';
      const d = p.defaults,
        a = catalog.PENDANT_DEFAULTS;
      const values = p.lamps
        ? [...d.shades, a.size, a.color, d.collar, a.cord, a.canopy, a.length]
        : [d.base, d.color, d.ring];
      const options = Object.fromEntries(
        Object.keys(types[type].fields).map((key, i) => [key, values[i]]),
      );
      const image = p.lamps
        ? catalog.PENDANT_IMAGES[p.lamps === 3 ? 'trio' : d.shades[0]].thumb
        : p.images.day.srcset.split(' ')[0];
      const id = insert(
        {
          type,
          options,
          sku: 'LM-' + p.id.toUpperCase(),
          name: p.name,
          status: statuses[0],
          price_bani: null,
          notes: p.short,
        },
        p.id,
        image,
      );
      if (type === 'single') {
        let n = 1;
        for (const card of catalog.CARDS.filter(
          (c) => c.product === p.id && c.shades[0] !== d.shades[0],
        )) {
          db.prepare('INSERT INTO variants(product,number,options) VALUES(?,?,?)').run(
            id,
            ++n,
            config(types, type, { ...options, 'Abajur 1': card.shades[0] }),
          );
        }
      }
    }
    db.exec('PRAGMA user_version=1');
  });
  function list() {
    const variants = db.prepare('SELECT * FROM variants WHERE product=? ORDER BY number');
    return db
      .prepare('SELECT * FROM products ORDER BY id')
      .all()
      .map((p) => ({
        ...p,
        variants: variants
          .all(p.id)
          .map((v) => ({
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
  return { types, list, save, close: () => db.close() };
}
