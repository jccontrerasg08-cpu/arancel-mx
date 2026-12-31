import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';

const data = JSON.parse(await readFile(new URL('../../frontend/src/trade-measures.json', import.meta.url)));

test('trade measures stay uncertified, link to the DOF and carry no duty figures', () => {
  assert.equal(data.certified, false);
  assert.ok(data.measures.length);
  for (const m of data.measures) {
    assert.match(m.url, /^https:\/\/(?:www\.)?dof\.gob\.mx\/nota_detalle\.php\?codigo=\d+/);
    assert.ok(['trade_remedy', 'estimated_price', 'quota', 'permit', 'nom', 'treaty', 'tigie_amendment', 'nico', 'sector_register', 'rgce_amendment', 'multi_instrument_amendment', 'prosec'].includes(m.kind), m.kind);
    assert.match(m.published, /^\d{4}-\d{2}-\d{2}$/);
    assert.match(m.textSha256, /^[a-f\d]{64}$/);
    assert.ok(m.fractions.every((f) => /^\d{8}$/.test(f)));
    const required = ['fractions', 'kind', 'note', 'origin', 'procedure', 'published', 'stage', 'textSha256', 'title', 'url'];
    const optional = ['relatedKinds', 'scopeNote', 'scopeNoteEn'];
    assert.ok(required.every((key) => Object.hasOwn(m, key)));
    assert.ok(Object.keys(m).every((key) => required.includes(key) || optional.includes(key)));
    if (m.relatedKinds) assert.ok(m.relatedKinds.every((kind) => ['tigie_amendment', 'prosec', 'quota'].includes(kind)));
    if (m.scopeNote) assert.ok(m.scopeNoteEn);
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

test('trade remedy records use a neutral label instead of claiming a compensatory duty exists', () => {
  const remedyRecords = data.measures.filter((m) => m.kind === 'trade_remedy');
  // The weekly refresh adds records as dof-diff-lab captures more days: a floor, never a fixed count.
  assert.ok(remedyRecords.length >= 60, String(remedyRecords.length));
  assert.ok(remedyRecords.every((m) => typeof m.procedure === 'string' && m.procedure.length > 0));
  assert.ok(data.measures.every((m) => m.kind !== 'countervailing_duty'));
});

test('estimated prices, quotas and permits from the captures are linked too', () => {
  const kinds = Object.fromEntries(data.measures.map((m) => [m.note, m.kind]));
  assert.equal(kinds['5805250'], 'estimated_price');
  assert.equal(kinds['5799245'], 'quota');
  assert.equal(kinds['5800055'], 'permit');
  assert.equal(kinds['5797809'], 'trade_remedy');
  assert.equal(data.measures.find((m) => m.note === '5797809').stage, 'final');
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


test('complex legal titles preserve multiple origins, annexes and instruments without implying legal effect', () => {
  const byNote = Object.fromEntries(data.measures.map((m) => [m.note, m]));
  assert.equal(byNote['5791119'].origin, 'Reino de Tailandia, la República de Filipinas y la República de Indonesia');
  assert.equal(byNote['5772394'].origin, 'Reino de España');
  assert.equal(byNote['5780168'].procedure, 'investigaciones antidumping y antisubvenciones');
  assert.equal(byNote['5780168'].origin, '');
  assert.ok(byNote['5780168'].scopeNote);
  assert.equal(byNote['5608676'].kind, 'rgce_amendment');
  assert.equal(byNote['5778241'].kind, 'rgce_amendment');
  assert.equal(byNote['5785818'].kind, 'multi_instrument_amendment');
  assert.deepEqual(byNote['5785818'].relatedKinds, ['tigie_amendment', 'prosec']);
  assert.equal(byNote['5671926'].kind, 'multi_instrument_amendment');
  assert.deepEqual(byNote['5671926'].relatedKinds, ['tigie_amendment', 'prosec', 'quota']);
  assert.equal(byNote['5783297'].kind, 'multi_instrument_amendment');
});


test('note 5780168 separates the operative paragraph 776 scope from contextual fraction mentions', async () => {
  const scope = JSON.parse(await readFile(new URL('../../frontend/src/trade-measure-scope-evidence.json', import.meta.url)));
  const record = data.measures.find((m) => m.note === '5780168');
  const evidence = scope.notes['5780168'];
  assert.ok(record);
  assert.equal(record.fractions.length, 35);
  assert.equal(evidence.legalEffect, 'investigation_initiated_not_duty_imposed');
  assert.equal(evidence.applicabilityStatus, 'not_determined');
  assert.equal(evidence.operativeTariffScope.paragraph, '776');
  assert.equal(evidence.operativeTariffScope.tigieFractions.length, 14);
  assert.equal(evidence.operativeTariffScope.rule8Fractions.length, 15);
  assert.equal(evidence.operativeTariffScope.explicitFractionCount, 29);
  assert.equal(evidence.operativeTariffScope.sharedListForBothInvestigations, true);
  assert.equal(evidence.operativeTariffScope.otherCodesExpanded, false);
  const explicit = [
    ...evidence.operativeTariffScope.tigieFractions,
    ...evidence.operativeTariffScope.rule8Fractions,
  ];
  assert.equal(new Set(explicit).size, 29);
  assert.ok(explicit.every((fraction) => record.fractions.includes(fraction)));
  assert.equal(evidence.otherMentions.count, 6);
  assert.deepEqual(
    evidence.otherMentions.fractions.map((item) => item.fraction).sort(),
    ['72251101', '72251999', '72255007', '72261101', '72261999', '72262001'].sort(),
  );
  assert.deepEqual(
    evidence.fractionExclusions.map((item) => item.fraction).sort(),
    ['72251101', '72251999', '72261101', '72261999'].sort(),
  );
  const nicoOnly = evidence.nicoExclusions.filter((item) => item.scope === 'nico_only');
  assert.equal(nicoOnly.length, 4);
  assert.ok(nicoOnly.every((item) => item.nicos.length > 0));
  assert.equal(evidence.rule8OperationDescriptionExclusions.length, 11);
  assert.ok(evidence.sourceLocators.some((item) => item.paragraph === '42(e)'));
  assert.ok(evidence.interpretationLimits.some((item) => item.includes('no genera códigos adicionales automáticamente')));
});
