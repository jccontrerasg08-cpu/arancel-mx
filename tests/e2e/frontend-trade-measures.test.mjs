import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const data = JSON.parse(await readFile(new URL('../../frontend/src/trade-measures.json', import.meta.url)));

test('trade measures stay uncertified, link to the DOF and carry no duty figures', () => {
  assert.equal(data.certified, false);
  assert.ok(data.measures.length);
  for (const m of data.measures) {
    assert.match(m.url, /^https:\/\/(?:www\.)?dof\.gob\.mx\/nota_detalle\.php\?codigo=\d+/);
    assert.match(m.published, /^\d{4}-\d{2}-\d{2}$/);
    assert.match(m.textSha256, /^[a-f\d]{64}$/);
    assert.ok(m.fractions.every((f) => /^\d{8}$/.test(f)));
    assert.deepEqual(Object.keys(m).sort(), ['fractions', 'note', 'origin', 'procedure', 'published', 'stage', 'textSha256', 'title', 'url']);
  }
  for (const [fraction, indexes] of Object.entries(data.byFraction)) {
    assert.match(fraction, /^\d{8}$/);
    assert.ok(indexes.every((i) => data.measures[i].fractions.includes(fraction)));
  }
});

test('the antidumping resolutions the daily monitor missed are linked to their fractions', () => {
  for (const note of ['5797809', '5805846', '5805847']) {
    const index = data.measures.findIndex((m) => m.note === note);
    assert.ok(index >= 0, note);
    for (const fraction of data.measures[index].fractions) assert.ok(data.byFraction[fraction].includes(index));
  }
});
