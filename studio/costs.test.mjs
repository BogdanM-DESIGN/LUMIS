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

test('saved simulation preserves a material quote, drafts, copies and revision checks', (t) => {
  const dir = mkdtempSync(join(tmpdir(), 'studio-'));
  const file = join(dir, 'test.sqlite');
  let db = openStore(file);
  t.after(() => {
    db.close();
    rmSync(dir, { recursive: true });
  });
  db.saveMaterial(spool);
  const material = db.materials()[0];
  const scenario = {
    name: 'Simulation A',
    values: { ...values, sale: null },
    lines: [{ grams: 100, material }],
  };
  const id = db.saveSimulation(scenario);
  db.saveMaterial({ ...material, bani: 12000 });
  db.close();
  db = openStore(file);
  const stored = db.simulations()[0];
  assert.equal(stored.id, id);
  assert.equal(stored.lines[0].kg, 80);
  assert.equal(stored.values.sale, null);
  assert.equal(estimate(stored.lines, stored.values).production, 37);
  db.saveSimulation({ ...stored, name: 'Edited' });
  assert.throws(() => db.saveSimulation(stored), Invalid);
  db.saveSimulation({ ...scenario, name: 'B' });
  assert.equal(db.simulations().length, 2);
  for (const patch of [{ name: '' }, { lines: [] }, { values: { ...values, reject: 100 } }])
    assert.throws(() => db.saveSimulation({ ...scenario, ...patch }), Invalid);
});

import { bundleCost, bundleProfit } from './public/estimate.mjs';
test('Cloud totals count repeated models and shared costs once, and preserve unknowns', () => {
  const values = { cloud: true, parts: 12, packaging: 3 };
  const lines = [20, 30, 20].map(unit => ({ unit }));
  assert.deepEqual([1, 2, 3].map(n => bundleCost(lines.slice(0, n), values)), [35, 65, 85]);
  assert.equal(bundleCost([{ unit: null }], values), null);
  assert.equal(bundleCost(lines, { ...values, parts: null }), null);
  assert.equal(bundleCost([{ unit: 0 }], values), 15);
});
test('saved Cloud sets preserve ordered quotes and reject unknown models', t => {
  const db = openStore(':memory:');
  t.after(() => db.close());
  const set = {
    name: 'Cloud Duo',
    lines: [{ shade: 'bud', unit: 20, source: 'Test #1' }, { shade: 'wave', unit: null, source: '' }],
    values: { cloud: true, parts: 5, packaging: 0 },
  };
  db.saveSimulation(set);
  assert.deepEqual(db.simulations()[0].lines, set.lines);
  assert.deepEqual(db.simulations()[0].values, set.values);
  assert.throws(() => db.saveSimulation({ ...set, lines: [...set.lines, ...set.lines] }), Invalid);
  assert.throws(() => db.saveSimulation({ ...set, lines: [{ shade: 'unknown' }] }), Invalid);
});

test('Cloud prices use the full set price and calculate gross margin on revenue', () => {
  const values = { parts: 12, packaging: 3, prices: [50, 65, 80] };
  const lines = [20, 30, 20].map(unit => ({ unit }));
  assert.deepEqual(bundleProfit(lines.slice(0, 1), values), { cost: 35, sale: 50, profit: 15, margin: 30 });
  assert.deepEqual(bundleProfit(lines.slice(0, 2), values), { cost: 65, sale: 65, profit: 0, margin: 0 });
  assert.deepEqual(bundleProfit(lines, values), { cost: 85, sale: 80, profit: -5, margin: -6.25 });
  assert.deepEqual(bundleProfit(lines, { ...values, prices: [null, null, 0] }),
    { cost: 85, sale: 0, profit: -85, margin: null });
  assert.equal(bundleProfit(lines, { ...values, prices: undefined }).profit, null);
  assert.equal(bundleProfit(lines, { ...values, parts: null }).margin, null);
});
test('Solo saves the comparison positions and prices without changing the selected size', t => {
  const db = openStore(':memory:');
  t.after(() => db.close());
  const lamp = { shade: 'bud', unit: 20, source: '' };
  const set = {
    name: 'Cloud Solo', lines: [lamp],
    values: { cloud: true, parts: 12, packaging: 3, prices: [50, null, 80], extra: [lamp, lamp] },
  };
  db.saveSimulation(set);
  assert.deepEqual(db.simulations()[0].values, set.values);
  assert.equal(db.simulations()[0].lines.length, 1);
  for (const prices of [[1], [1, 2, -1], [1, 2, '3']])
    assert.throws(() => db.saveSimulation({ ...set, values: { ...set.values, prices } }), Invalid);
});
