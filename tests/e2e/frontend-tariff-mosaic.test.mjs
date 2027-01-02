import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import test from 'node:test';

const root = path.resolve(import.meta.dirname, '../..');
const read = (file) => readFile(path.join(root, file), 'utf8');

test('the home mosaic draws one square per fracción of a named release, chapter 77 excluded', async () => {
  const mosaic = JSON.parse(await read('frontend/src/tariff-mosaic.json'));
  const counts = Object.values(mosaic.counts);
  assert.match(mosaic.dataset_version, /^\d{4}\.\d{2}\.\d{2}/);
  assert.equal(counts.reduce((sum, n) => sum + n, 0), mosaic.fracciones);
  assert.equal(Object.keys(mosaic.counts).length, 97);
  assert.ok(!('77' in mosaic.counts), 'chapter 77 is reserved');
  assert.deepEqual(Object.keys(mosaic.names).sort(), Object.keys(mosaic.counts).sort(), 'every chapter has its name');
});

test('the mosaic builder counts 8-digit codes and refuses a total the release does not declare', async () => {
  const { buildMosaic } = await import(pathToFileURL(path.join(root, 'scripts/build-tariff-mosaic.mjs')).href);
  const chapters = [{ code: '01', description: 'Animales vivos' }, { code: '85', description: 'Máquinas' }];
  const index = { entries: [['01', 'x'], ['0101', 'x'], ['01012101', 'x'], ['01012999', 'x'], ['85171301', 'x'], ['8517130100', 'x']] };
  const built = buildMosaic({ dataset_version: '2027.01.01.r0001', level_counts: { fraccion8: 3 } }, chapters, index);
  assert.deepEqual(built.counts, { '01': 2, '85': 1 });
  assert.equal(built.names['85'], 'Máquinas');
  assert.throws(() => buildMosaic({ dataset_version: 'x', level_counts: { fraccion8: 4 } }, chapters, index), /declares 4/);
});

test('the mosaic stays still for reduced motion and keeps a link to the chapters', async () => {
  const source = await read('frontend/src/tariff-mosaic.jsx');
  assert.match(source, /prefers-reduced-motion: reduce/);
  assert.match(source, /if \(reduce\) draw\(\); else frame = requestAnimationFrame\(tick\);/);
  assert.match(source, /<canvas ref=\{canvas\} aria-hidden="true"/);
  assert.match(source, /<Link to="\/chapters">/);
});
