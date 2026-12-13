import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const annexes = JSON.parse(await readFile(new URL('../../frontend/src/immex-annexes.json', import.meta.url)));

test('the reviewed IMMEX annexes preserve codes, scope and official evidence', () => {
  assert.equal(Object.keys(annexes.annexI).length, 370);
  const sections = {};
  for (const [code, [section, description]] of Object.entries(annexes.annexII)) {
    assert.match(code, /^\d{8}$/);
    assert.ok(description.trim());
    sections[section] = (sections[section] || 0) + 1;
  }
  assert.deepEqual(sections, { A: 9, B: 237, C: 585, D: 75, E: 8, F: 10, G: 13 });
  assert.match(annexes.annexI['64011001'], /puntera metálica/);
  assert.equal(annexes.annexI['17011205'], annexes.annexII['17011205'][1]);
  assert.equal(annexes.annexII['71129102'][0], 'E');
  assert.match(annexes.annexII['98020026'][1], /Regla 8/);
  assert.ok(annexes.annexI['61012003']);
  assert.equal(annexes.annexII['61012003'], undefined);
  for (const source of Object.values(annexes.sources)) {
    assert.match(source.url, /^https:\/\/(?:sidof\.segob|www\.diputados)\.gob\.mx\//);
    assert.match(source.sha256, /^[a-f\d]{64}$/);
  }
});
