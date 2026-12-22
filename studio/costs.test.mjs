import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { openStore, Invalid } from './database.mjs';
import { estimate, rate } from './public/estimate.mjs';

const spool = {
  brand: 'Test',
  polymer: 'PLA',
  color: 'Alb',
  grams: 750,
  bani: 6000,
  source: 'Test',
  quoted: '2026-01-02',
  vat: 'Cu TVA',
  archived: 0,
};
const values = {
  hours: 5,
  machine: 2,
  reject: 10,
  parts: 5,
  minutes: 30,
  labor: 20,
  packaging: 2,
  shipping: 5,
  fee: 10,
  sale: 100,
};
const lines = [
  { grams: 50, kg: rate(spool) },
  { grams: 100, kg: 40 },
];
test('multiple filaments, full reprint allowance and per-unit selling costs', () => {
  const r = estimate(lines, values);
  assert.equal(rate(spool), 80);
  assert.deepEqual(r.amounts, [4, 4]);
  assert.equal(r.attempt, 18);
  assert.equal(r.printed, 20);
  assert.equal(r.production, 37);
  assert.equal(r.margin, 63);
  assert.equal(r.contribution, 48);
});
test('unknowns and impossible yield are distinct from zero', () => {
  assert.equal(rate({ ...spool, bani: null }), null);
  for (const reject of [null, 100, 101, -1])
    assert.equal(estimate(lines, { ...values, reject }).production, null);
  assert.equal(estimate([...lines, { kg: null, grams: 1 }], values).production, null);
  const r = estimate(lines, { ...values, reject: 0, sale: 0 });
  assert.equal(r.production, 35);
  assert.equal(r.margin, null);
  assert.equal(r.contribution, -40);
  assert.equal(estimate(lines, { ...values, shipping: null }).contribution, null);
});
test('material records persist, archive and reject invalid or stale writes', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'studio-'));
  const file = join(dir, 'test.sqlite');
  let db = openStore(file);
  t.after(() => {
    db.close();
    rmSync(dir, { recursive: true });
  });
  for (const patch of [
    { grams: 0 },
    { bani: -1 },
    { bani: 0.1 },
    { quoted: '2026-02-31' },
    { vat: 'invalid' },
  ])
    assert.throws(() => db.saveMaterial({ ...spool, ...patch }), Invalid);
  const id = db.saveMaterial(spool);
  const original = db.materials()[0];
  db.saveMaterial({ ...original, archived: 1, bani: null });
  assert.throws(() => db.saveMaterial(original), Invalid);
  db.close();
  db = openStore(file);
  assert.deepEqual(
    { ...db.materials()[0] },
    { ...spool, id, archived: 1, bani: null, revision: 2 },
  );
});
