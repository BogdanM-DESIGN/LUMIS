import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PGlite } from '@electric-sql/pglite';
import { readFileSync } from 'node:fs';
test('Studio PostgreSQL authorization, concurrency, attribution and revocation', async (t) => {
  const db = new PGlite();
  t.after(() => db.close());
  const ids = [1, 2, 3].map((n) => '00000000-0000-4000-8000-00000000000' + n);
  await db.exec(`create role anon;create role authenticated;
 create schema auth;create table auth.users(id uuid primary key);
 create function auth.uid() returns uuid language sql as $$select nullif(current_setting('app.uid',true),'')::uuid$$;
 grant usage on schema auth to authenticated;
 insert into auth.users values ('${ids.join("'),('")}');`);
  const sql = (f) => readFileSync(new URL(f, import.meta.url), 'utf8');
  await db.exec(sql('sql/schema.sql'));
  await db.exec(
    sql('sql/members.sql').replace('FIRST-USER-UUID', ids[0]).replace('SECOND-USER-UUID', ids[1]),
  );
  if (process.env.TEST_IMPORT) await db.exec(sql('data/import.sql'));
  await db.exec(sql('sql/cloud.sql'));
  const products = (await db.query('select sku,variants from studio_products order by id')).rows;
  assert.equal(products.length, 8);
  assert.ok(products.every(p => p.sku.startsWith('CL-')));
  assert.equal(products.find(p => p.sku === 'CL-TWIN').variants[0].options['Abajur 2'], 'twin');
  const as = (i) => db.exec(`set role authenticated; set app.uid='${ids[i]}'`);
  const list = async () => (await db.query('select * from studio_simulations')).rows;
  const insert = `insert into studio_simulations(name,lines,"values") values ('One','[{"kg":10,"grams":2}]','{}') returning *`;
  await db.exec('set role anon');
  await assert.rejects(list(), /permission denied/);
  await as(2);
  await assert.rejects(db.exec(insert), /row-level security/);
  await assert.rejects(db.exec('insert into studio_members default values'), /permission denied/);
  await as(0);
  await db.exec(insert);
  const first = (await list()).at(-1);
  assert.equal(first.created_by, ids[0]);
  await as(1);
  const update = "update studio_simulations set name='Two',revision=2 where id=" + first.id;
  await db.exec(update);
  assert.equal((await list()).find((s) => s.id === first.id).updated_by, ids[1]);
  await assert.rejects(db.exec(update), /stale revision/);
  await assert.rejects(db.exec('delete from studio_simulations'), /permission denied/);
  assert.equal(
    (await db.query('select actor from studio_activity order by id desc limit 1')).rows[0].actor,
    ids[1],
  );
  await as(2);
  assert.equal((await list()).length, 0);
  await db.exec("reset role; delete from studio_members where id='" + ids[0] + "'");
  await as(0);
  assert.equal((await list()).length, 0);
});
