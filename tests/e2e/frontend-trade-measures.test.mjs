import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const data = JSON.parse(await readFile(new URL('../../frontend/src/trade-measures.json', import.meta.url)));

test('trade measures stay uncertified, link to the DOF and carry no duty figures', () => {
  assert.equal(data.certified, false);
  assert.ok(data.measures.length);
  for (const m of data.measures) {
    assert.match(m.url, /^https:\/\/(?:www\.)?dof\.gob\.mx\/nota_detalle\.php\?codigo=\d+/);
    assert.ok(['countervailing_duty', 'estimated_price', 'quota', 'permit', 'nom', 'treaty', 'tigie_amendment', 'nico', 'sector_register', 'prosec'].includes(m.kind), m.kind);
    assert.match(m.published, /^\d{4}-\d{2}-\d{2}$/);
    assert.match(m.textSha256, /^[a-f\d]{64}$/);
    assert.ok(m.fractions.every((f) => /^\d{8}$/.test(f)));
    assert.deepEqual(Object.keys(m).sort(), ['fractions', 'kind', 'note', 'origin', 'procedure', 'published', 'stage', 'textSha256', 'title', 'url']);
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

test('estimated prices, quotas and permits from the captures are linked too', () => {
  const kinds = Object.fromEntries(data.measures.map((m) => [m.note, m.kind]));
  assert.equal(kinds['5805250'], 'estimated_price');
  assert.equal(kinds['5799245'], 'quota');
  assert.equal(kinds['5800055'], 'permit');
  assert.equal(kinds['5797809'], 'countervailing_duty');
});

test('amendments to the SE foreign-trade rules are typed by the annex they change', () => {
  const byNote = Object.fromEntries(data.measures.map((m) => [m.note, m]));
  assert.equal(byNote['5799697'].kind, 'nom');
  assert.equal(byNote['5802465'].kind, 'permit');
  assert.match(byNote['5802604'].procedure, /Anexo 2\.2\.1 y 2\.2\.2/);
});

test('treaty decisions name the partner; TIGIE decrees and NICO changes reach the page as notices', () => {
  const byNote = Object.fromEntries(data.measures.map((m) => [m.note, m]));
  assert.deepEqual([byNote['5801249'].kind, byNote['5801249'].origin], ['treaty', 'República de Colombia']);
  assert.deepEqual([byNote['5804508'].kind, byNote['5804508'].origin], ['treaty', 'República de Chile']);
  assert.equal(byNote['5800977'].kind, 'tigie_amendment');
  assert.equal(byNote['5804791'].kind, 'nico');
});
