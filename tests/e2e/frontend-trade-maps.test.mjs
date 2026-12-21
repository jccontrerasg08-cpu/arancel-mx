import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

import {
  change, divergingClass, flowArc, flowWidth, formatMoney, formatShare, magnitudeClass, magnitudeLegend, measureValue, toCsv,
  niceQuantileThresholds, PARTNER_THRESHOLDS, partnerFlows, partnerRank, rankPartners, stateSummary, trendPoints,
} from '../../frontend/src/trade-maps.js';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const json = async (file) => JSON.parse(await readFile(path.join(root, 'frontend/src', file), 'utf8'));
const world = await json('trade-maps-world.json');
const states = await json('trade-maps-states.json');
const worldGeometry = await json('world-map.json');
const stateGeometry = await json('state-map.json');
const sum = (values) => values.reduce((total, value) => total + value, 0);

test('money reads in words in both languages', () => {
  assert.equal(formatMoney(664_719.5, 'es'), '664.7 mil millones');
  assert.equal(formatMoney(664_719.5, 'en'), '664.7 billion');
  assert.equal(formatMoney(1_234_567, 'en'), '1.23 trillion');
  assert.equal(formatMoney(-2_500, 'es'), '−2.5 mil millones');
  assert.equal(formatMoney(42.25, 'es'), '42.3 millones');
  assert.equal(formatMoney(0.4, 'en'), '400 thousand');
  assert.equal(formatMoney(0, 'es'), '0 millones');
  assert.equal(formatMoney(null, 'es'), '—');
  assert.equal(formatShare(0.8123, 'es'), '81.2 %');
  assert.equal(formatShare(0.8123, 'en'), '81.2%');
  assert.equal(formatShare(Number.NaN, 'en'), '—');
});

test('colour classes: no data stays empty, zero is the diverging middle, steps are inclusive', () => {
  assert.equal(magnitudeClass(null, PARTNER_THRESHOLDS), null);
  assert.equal(magnitudeClass(5, PARTNER_THRESHOLDS), 0);
  assert.equal(magnitudeClass(10, PARTNER_THRESHOLDS), 1);
  assert.equal(magnitudeClass(500_000, PARTNER_THRESHOLDS), 5);
  assert.equal(divergingClass(0, [100, 1_000, 10_000]), 0);
  assert.equal(divergingClass(99, [100, 1_000, 10_000]), 0);
  assert.equal(divergingClass(-1_000, [100, 1_000, 10_000]), -2);
  assert.equal(divergingClass(50_000, [100, 1_000, 10_000]), 3);
  assert.equal(divergingClass(undefined, [1]), null);
  const legend = magnitudeLegend([10, 100], 'es');
  assert.deepEqual(legend.map((row) => row.cls), [0, 1, 2]);
  assert.equal(legend[0].label, 'Menos de 10 millones');
  assert.equal(magnitudeLegend([1_000, 10_000], 'en')[1].label, '1 billion to 10 billion');
  assert.equal(legend.at(-1).label, '100 millones o más');
});

test('state thresholds are round, increasing and give six classes for 32 states', () => {
  const values = states.states.map((state) => state.etef.at(-1));
  const thresholds = niceQuantileThresholds(values, 6);
  assert.equal(thresholds.length, 5);
  for (let index = 1; index < thresholds.length; index += 1) assert.ok(thresholds[index] > thresholds[index - 1]);
  for (const value of thresholds) assert.equal(Number(value.toPrecision(2)), value);
  assert.deepEqual(niceQuantileThresholds([1, 2], 6), []);
});

test('partner flows, rankings and the year-to-date period', () => {
  const partner = { iso3: 'AAA', exports: [10, 20], imports: [5, 30], ytd: { exports: 7, imports: 3, exports_before: 6, imports_before: 4 } };
  const other = { iso3: 'BBB', exports: [1, 50], imports: [1, 1], ytd: { exports: 1, imports: 1, exports_before: 1, imports_before: 1 } };
  assert.deepEqual(partnerFlows(partner, 1), { exports: 20, imports: 30, exportsBefore: 10, importsBefore: 5 });
  assert.deepEqual(partnerFlows(partner, 0), { exports: 10, imports: 5, exportsBefore: null, importsBefore: null });
  assert.deepEqual(partnerFlows(partner, 'ytd'), { exports: 7, imports: 3, exportsBefore: 6, importsBefore: 4 });
  assert.equal(measureValue(partnerFlows(partner, 1), 'balance'), -10);
  assert.equal(measureValue(partnerFlows(partner, 1), 'total'), 50);
  assert.deepEqual(rankPartners([partner, other], 1, 'exports').map((item) => item.partner.iso3), ['BBB', 'AAA']);
  assert.deepEqual(rankPartners([partner, other], 1, 'balance').map((item) => item.partner.iso3), ['BBB', 'AAA']);
  assert.equal(partnerRank([partner, other], 1, 'imports', 'AAA'), 1);
  assert.equal(partnerRank([partner, other], 1, 'imports', 'ZZZ'), null);
  assert.equal(change(110, 100).toFixed(2), '0.10');
  assert.equal(change(5, 0), null);
});

test('drawing helpers stay inside their box', () => {
  assert.deepEqual(trendPoints([0, 50, 100], 200, 100, { min: 0, max: 100 }), [[0, 100], [100, 50], [200, 0]]);
  assert.equal(flowWidth(100, 100), 9);
  assert.equal(flowWidth(0, 100), 1);
  assert.match(flowArc([0, 100], [100, 100]), /^M0,100 Q50,72 100,100$/);
});

test('national totals: partners add up to the INEGI total within one percent for every year', () => {
  assert.equal(world.years.length, world.mexico.exports.length);
  for (const [index, year] of world.years.entries()) {
    for (const flow of ['exports', 'imports']) {
      const partners = sum(world.partners.map((partner) => partner[flow][index]));
      const ratio = partners / world.mexico[flow][index];
      assert.ok(ratio > 0.99 && ratio <= 1.001, `${flow} ${year}: partners are ${ratio} of the total`);
    }
  }
  assert.ok(world.ytd_period.through_month >= 1 && world.ytd_period.through_month <= 12);
  assert.equal(world.ytd_period.year, world.years.at(-1) + 1);
});

test('partners carry valid codes, non-negative figures and five chapters at most', () => {
  const codes = new Set();
  for (const partner of world.partners) {
    assert.match(partner.iso3, /^[A-Z]{3}$/);
    assert.ok(!codes.has(partner.iso3), `duplicate ${partner.iso3}`);
    codes.add(partner.iso3);
    for (const value of [...partner.exports, ...partner.imports]) assert.ok(value >= 0);
    for (const flow of ['exports', 'imports']) {
      assert.ok(partner.chapters[flow].length <= 5);
      for (const [code, value] of partner.chapters[flow]) { assert.match(code, /^\d{2}$/); assert.ok(value >= 0); }
    }
  }
  assert.ok(codes.has('USA') && codes.has('CHN'));
  assert.equal(rankPartners(world.partners, world.years.length - 1, 'total')[0].partner.iso3, 'USA');
});

test('every state has a shape, a full ETEF series and customs figures', () => {
  assert.equal(states.states.length, 32);
  const shapes = new Set(stateGeometry.states.map((shape) => shape.cve_ent));
  for (const state of states.states) {
    assert.ok(shapes.has(state.cve_ent), state.cve_ent);
    assert.equal(state.etef.length, states.quarters.length);
    assert.ok(state.customs.exports >= 0 && state.customs.imports >= 0);
    const summary = stateSummary(state, states.quarters, states.states);
    assert.ok(summary.rank >= 1 && summary.rank <= 32);
  }
  assert.match(states.quarters.at(-1), /^\d{4}-T[1-4]$/);
  const shares = sum(states.states.map((state) => stateSummary(state, states.quarters, states.states).share));
  assert.ok(Math.abs(shares - 1) < 1e-9);
});

test('the world outline covers the largest partners and draws inside the frame', () => {
  const drawn = new Set([...worldGeometry.countries, ...worldGeometry.points].map((item) => item.iso3).filter(Boolean));
  for (const item of rankPartners(world.partners, world.years.length - 1, 'total').slice(0, 30)) {
    assert.ok(drawn.has(item.partner.iso3), `${item.partner.iso3} is not on the map`);
  }
  for (const [, [x, y, width, height]] of Object.entries(worldGeometry.regions)) {
    assert.ok(x >= 0 && y >= 0 && x + width <= worldGeometry.width + 0.5 && y + height <= worldGeometry.height + 0.5);
  }
  assert.ok(drawn.has('MEX'));
});

test('sources name the official publishers and a retrieval date', () => {
  for (const source of [world.sources.partners, world.sources.chapters, world.sources.world, states.sources.states]) {
    assert.ok(source.publisher && source.dataset && source.note);
    assert.match(source.url, /^https:\/\//);
  }
  assert.match(world.retrieved, /^\d{4}-\d{2}-\d{2}$/);
});

test('the CSV export quotes what RFC 4180 requires and leaves missing values empty', () => {
  const csv = toCsv(['iso3', 'name', 'value'], [['USA', 'Estados Unidos', 552013.4], ['KOR', 'Corea, República de', null], ['X', 'say "hi"', Number.NaN]]);
  assert.equal(csv, 'iso3,name,value\r\nUSA,Estados Unidos,552013.4\r\nKOR,"Corea, República de",\r\nX,"say ""hi""",\r\n');
});
