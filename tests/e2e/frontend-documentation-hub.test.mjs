import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import test from 'node:test';

import { DOCUMENTATION_LINKS } from '../../frontend/src/content.js';

const root = path.resolve(import.meta.dirname, '../..');

test('the documentation hub lists eight real documents', () => {
  assert.equal(DOCUMENTATION_LINKS.length, 8);
  for (const doc of DOCUMENTATION_LINKS) assert.ok(existsSync(path.join(root, doc.path)), `${doc.path} exists`);
  assert.equal(new Set(DOCUMENTATION_LINKS.map((doc) => doc.path)).size, 8);
});

test('every document has its own bilingual title, audience and summary', () => {
  for (const field of ['title', 'audience', 'summary']) {
    for (const language of [0, 1]) {
      const values = DOCUMENTATION_LINKS.map((doc) => doc[field][language]);
      assert.ok(values.every((value) => typeof value === 'string' && value.trim().length > 0), `${field}[${language}] is filled`);
      if (field !== 'audience') assert.equal(new Set(values).size, values.length, `${field}[${language}] is distinct per document`);
    }
  }
  const generic = /contrato público mantenido|maintained public contract/i;
  assert.ok(DOCUMENTATION_LINKS.every((doc) => !generic.test(doc.summary.join(' '))), 'no generic placeholder summary is left');
});

test('every example is copied verbatim from the document it describes', () => {
  for (const doc of DOCUMENTATION_LINKS.filter((item) => item.example)) {
    const text = readFileSync(path.join(root, doc.path), 'utf8');
    assert.ok(text.includes(doc.example), `${doc.path} contains “${doc.example}”`);
  }
});

test('the summaries only name sections the document really has', () => {
  // A cheap guard against promising content that is not there: a few distinctive terms per summary must appear in
  // the document (case-insensitive).
  const terms = {
    'docs/consumer-quickstart.md': ['/data/v1', 'verify'],
    'docs/external-consumption.md': ['Autoingesta', 'procedencia', 'Fuera de alcance', 'Licencia'],
    'docs/nico-ligie-guide.md': ['NICO', 'coincidencia'],
    'docs/official-source-roles.md': ['DOF', 'SNICE', 'VUCEM'],
    'docs/data-model.md': ['schema v2', 'DuckDB', 'Erratas'],
    'docs/consumer-cli.md': ['Parquet', 'doctor', 'Anexo 2.4.1', 'Comparar dos releases'],
    'docs/production-certification.md': ['workflow_dispatch', 'Recuperación'],
    'docs/operations/public-service-observability.md': ['records/85.json', 'search-index.json', 'Lighthouse'],
  };
  for (const doc of DOCUMENTATION_LINKS) {
    const text = readFileSync(path.join(root, doc.path), 'utf8').toLowerCase();
    for (const term of terms[doc.path]) assert.ok(text.includes(term.toLowerCase()), `${doc.path} mentions ${term}`);
  }
});
