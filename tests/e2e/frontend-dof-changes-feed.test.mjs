import assert from 'node:assert/strict';
import test from 'node:test';

import { renderDofChangesFeed } from '../../scripts/dof-changes-feed.mjs';

const instrument = (overrides = {}) => ({
  id: 'tarifa99', section: 'tariff_decree', title: 'DECRETO <Tarifa> & "notas"', dof_date: '2026-12-01',
  entry_into_force: null, validity_end: null, operations: ['modify_rate'], pdf: 'https://www.dof.gob.mx/a.pdf?x=1&y=2',
  rate_row_count: 1, pending_reason: null, ...overrides,
});

test('escapes XML in titles and links and uses the singular for one rate row', () => {
  const xml = renderDofChangesFeed({ inventory_observed_at: '2026-12-02', instruments: [instrument()] }, 'https://example.org');
  assert.match(xml, /<title>DECRETO &lt;Tarifa&gt; &amp; &quot;notas&quot;<\/title>/);
  assert.match(xml, /href="https:\/\/www\.dof\.gob\.mx\/a\.pdf\?x=1&amp;y=2"/);
  assert.match(xml, /1 fila de tasa extraída\./);
  assert.doesNotMatch(xml, /[<&](?![a-z/!?]|amp;|lt;|gt;|quot;)/);
});

test('orders entries newest first and dates the feed by its newest instrument, not by the build', () => {
  const xml = renderDofChangesFeed({
    inventory_observed_at: '2026-12-02',
    instruments: [instrument({ id: 'old', dof_date: '2025-01-01' }), instrument({ id: 'new', dof_date: '2026-06-01' })],
  }, 'https://example.org');
  assert.ok(xml.indexOf('/changes/new') < xml.indexOf('/changes/old'));
  assert.match(xml, /<feed[^>]*>\n(?:.*\n)*?  <updated>2026-06-01T00:00:00-06:00<\/updated>/);
});

test('refuses empty data, duplicate or unsafe ids and invalid dates instead of publishing a wrong feed', () => {
  const render = (instruments) => renderDofChangesFeed({ inventory_observed_at: 'x', instruments }, 'https://example.org');
  assert.throws(() => render([]), /no instruments/);
  assert.throws(() => render([instrument(), instrument()]), /duplicate/);
  assert.throws(() => render([instrument({ id: '../x' })]), /invalid instrument id/);
  assert.throws(() => render([instrument({ dof_date: '13/10/2026' })]), /invalid dof_date/);
});
