import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const data = JSON.parse(await readFile(new URL('../../frontend/src/basket-exemptions.json', import.meta.url)));

test('the basic-basket exemption stays uncertified and cites the decree line of its term', () => {
  assert.equal(data.certified, false);
  assert.equal(data.until.date, '2026-12-31');
  assert.match(data.until.url, /^https:\/\/dof\.gob\.mx\/nota_detalle\.php\?codigo=5777651/);
  assert.match(data.until.textSha256, /^[a-f\d]{64}$/);
  for (const [fraction, item] of Object.entries(data.byFraction)) {
    assert.match(fraction, /^\d{8}$/);
    assert.ok(['vigente', 'por confirmar', 'vencida'].includes(item.status), item.status);
    assert.match(item.url, /^https:\/\/dof\.gob\.mx\/nota_detalle\.php\?codigo=\d+/);
    assert.match(item.textSha256, /^[a-f\d]{64}$/);
    assert.ok(Number.isInteger(item.line) && item.line > 0);
    if (item.status === 'vigente') assert.deepEqual([item.igi, item.ige], ['Ex.', 'Ex.']);
  }
});
