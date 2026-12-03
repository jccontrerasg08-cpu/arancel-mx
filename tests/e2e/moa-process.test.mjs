import assert from 'node:assert/strict';
import test from 'node:test';

import { MOA_GUIDE_SOURCE_REVIEW, MOA_PROCESS_GUIDES } from '../../frontend/src/content.js';

test('MOA reading routes carry a dated primary source for every step', () => {
  assert.match(MOA_GUIDE_SOURCE_REVIEW, /^20\\d{2}-\\d{2}-\\d{2}$/u);
  assert.deepEqual(MOA_PROCESS_GUIDES.map((guide) => guide.id), ['cove', 'prevalidacion']);
  for (const guide of MOA_PROCESS_GUIDES) {
    assert.ok(guide.context && guide.limit);
    assert.ok(guide.steps.length >= 3);
    for (const [description, url] of guide.steps) {
      assert.ok(description);
      const parsed = new URL(url);
      assert.equal(parsed.protocol, 'https:');
      assert.ok(['www.ventanillaunica.gob.mx', 'www.diputados.gob.mx', 'anam.gob.mx', 'www.anam.gob.mx'].includes(parsed.hostname));
    }
  }
});
