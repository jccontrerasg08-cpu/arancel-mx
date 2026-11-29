import assert from 'node:assert/strict';
import test from 'node:test';

import { createStaticApi } from '../../frontend/src/static-api.js';

test('prefix lookup is release-specific and preserves exact NOM names', async () => {
  const calls = [];
  const api = createStaticApi({ base: '/data/v1', fetchImpl: async (url) => {
    calls.push(url);
    return Response.json({
      dataset_tag: 'data-2026.11.20',
      annex: { status: 'available' },
      entries: [
        { nom: 'NOM-024-SCFI-2013', fractions: ['85171301', '85171491'] },
        { nom: 'NOM-024-ENER-2020', fractions: ['84181001'] },
        { nom: 'NOM-208-SCFI-2016', fractions: ['85171301'] },
      ],
    });
  } });
  const found = await api.nomSearch(' nom-024 ', 1);
  assert.equal(found.total, 2);
  assert.equal(found.entries[0].nom, 'NOM-024-SCFI-2013');
  assert.equal(found.dataset_tag, 'data-2026.11.20');
  assert.deepEqual(calls, ['/data/v1/nom-index.json']);
  assert.deepEqual((await api.nomSearch('NOM-999')).entries, []);
});

test('missing index remains unavailable instead of implying no NOM applies', async () => {
  const api = createStaticApi({ fetchImpl: async () => new Response(null, { status: 404 }) });
  assert.deepEqual(await api.nomSearch('NOM-024'), {
    annex: { status: 'not_included' }, entries: [], total: 0, dataset_tag: null,
  });
  await assert.rejects(api.nomSearch('../NOM-024'), /invalid NOM search/);
});
