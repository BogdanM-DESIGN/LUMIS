import { openStore } from './database.mjs';
import { writeFileSync, existsSync } from 'node:fs';
const path = new URL('data/studio.sqlite', import.meta.url);
if (!existsSync(path)) throw Error('Missing local Studio database');
const db = openStore(path);
const payload = { products: db.list(), materials: db.materials(), simulations: db.simulations() };
db.close();
let sql = 'begin;\nset local standard_conforming_strings=on;\n';
for (const [kind, rows] of Object.entries(payload)) {
  const table = 'public.studio_' + kind;
  for (const { revision, updated, ...row } of rows) {
    if (kind === 'materials' && !row.quoted) row.quoted = null;
    const keys = Object.keys(row)
      .map((k) => '"' + k + '"')
      .join(',');
    const json = JSON.stringify(row).replaceAll("'", "''");
    sql +=
      'insert into ' +
      table +
      ' (' +
      keys +
      ') select ' +
      keys +
      ' from jsonb_populate_record(null::' +
      table +
      ",'" +
      json +
      "');\n";
  }
  if (rows.length)
    sql +=
      "select setval(pg_get_serial_sequence('" + table + "','id'),max(id)) from " + table + ';\n';
}
writeFileSync(new URL('data/import.sql', import.meta.url), sql + 'commit;\n', { mode: 0o600 });
