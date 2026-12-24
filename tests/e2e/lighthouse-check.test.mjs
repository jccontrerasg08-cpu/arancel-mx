import assert from 'node:assert/strict';
import test from 'node:test';
import { FLOORS, details, detailTable, evaluate, summaryTable } from '../../scripts/lighthouse-check.mjs';

test('only accessibility, best practices and SEO can fail the run, never performance', () => {
  assert.deepEqual(Object.keys(FLOORS).sort(), ['accessibility', 'best-practices', 'seo']);
  assert.deepEqual(evaluate({ performance: 10, accessibility: 100, 'best-practices': 100, seo: 100 }), []);
  assert.deepEqual(evaluate({ performance: 99, accessibility: 94, 'best-practices': 89, seo: 100 }), ['accessibility 94 < 95', 'best-practices 89 < 90']);
});

test('the summary table lists every page with its status', () => {
  const table = summaryTable([
    { page: '/', scores: { performance: 90, accessibility: 100, 'best-practices': 96, seo: 100 }, problems: [] },
    { page: '/app', scores: { performance: 80, accessibility: 90, 'best-practices': 96, seo: 100 }, problems: ['accessibility 90 < 95'] },
  ]);
  assert.match(table, /\| \/ \| 90 \| 100 \| 96 \| 100 \| ok \|/);
  assert.match(table, /\| \/app \| 80 \| 90 \| 96 \| 100 \| below floor: accessibility 90 < 95 \|/);
});

test('the detail table shows what lies behind a performance score', () => {
  const detail = details({ audits: {
    'largest-contentful-paint': { displayValue: '3.0 s' },
    'cumulative-layout-shift': { displayValue: '0.179' },
    'total-blocking-time': { displayValue: '10 ms' },
    'network-requests': { details: { items: [
      { resourceType: 'Script', transferSize: 120 * 1024 },
      { resourceType: 'Script', transferSize: 32 * 1024 },
      { resourceType: 'Stylesheet', transferSize: 12 * 1024 },
    ] } },
    'render-blocking-resources': { details: { items: [{ url: 'https://arancel-mx.vercel.app/assets/index-abc.css', wastedMs: 300.4 }] } },
  } });
  assert.deepEqual(detail, { lcp: '3.0 s', cls: '0.179', tbt: '10 ms', js: 152, total: 164, blocking: 'index-abc.css 300 ms' });
  assert.match(detailTable([{ page: '/app', detail }]), /\| \/app \| 3\.0 s \| 0\.179 \| 10 ms \| 152 \| 164 \| index-abc\.css 300 ms \|/);
  assert.equal(details({ audits: {} }).blocking, 'none');
});
