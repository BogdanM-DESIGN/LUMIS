import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { openStore, Invalid } from './database.mjs';

test('seed once and preserve local edits on restart', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'studio-'));
  const file = join(dir, 'test.sqlite');
  let db = openStore(file);
  t.after(() => {
    db.close();
    rmSync(dir, { recursive: true });
  });
  const products = db.list();
  assert.equal(products.length, 8);
  assert.ok(products.every((p) => p.price_bani === null));
  assert.equal(products.flatMap((p) => p.variants).length, 8);
  const p = products[0];
  db.save({ ...p, price_bani: 12345, status: 'Arhivat' });
  db.close();
  db = openStore(file);
  assert.equal(db.list().length, 8);
  assert.equal(db.list()[0].price_bani, 12345);
  assert.equal(db.list()[0].status, 'Arhivat');
  assert.throws(() => db.save(p), Invalid);
});
test('new models have unique case-insensitive SKUs, validated prices and options', (t) => {
  const db = openStore(':memory:');
  t.after(() => db.close());
  const p = db.list().find((p) => p.type === 'lamp');
  const model = { ...p, id: undefined, sku: 'new', options: p.variants[0].options };
  for (const price_bani of [-1, 1.2, '12'])
    assert.throws(() => db.save({ ...model, price_bani }), Invalid);
  assert.throws(() => db.save({ ...model, options: {} }), Invalid);
  const id = db.save(model);
  assert.throws(() => db.save({ ...model, sku: 'NEW' }), Invalid);
  assert.equal(db.list().find((p) => p.id === id).variants[0].sku, 'NEW/01');
});
test('variant creation is atomic and each Trio shade is independent', (t) => {
  const db = openStore(':memory:');
  t.after(() => db.close());
  const p = db.list().find(p => p.type === 'trio');
  const options = p.variants[0].options;
  assert.throws(() => db.save({ ...p, name: 'Rollback', options }), Invalid);
  assert.deepEqual(db.list().find(row => row.id === p.id), p);
  db.save({ ...p, options: { ...options, 'Abajur 2': 'wave' } });
  const variants = db.list().find(row => row.id === p.id).variants;
  assert.equal(variants[1].sku, 'CL-CLOUD-TRIO/02');
  assert.equal(variants[0].options['Abajur 2'], 'cloud');
  assert.equal(variants[1].options['Abajur 2'], 'wave');
});
