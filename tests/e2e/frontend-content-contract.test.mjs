import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const root = path.resolve(import.meta.dirname, '../..');
const contentPath = path.join(root, 'frontend/src/content.js');

test('editorial route content is maintained as declarative source data', async () => {
  assert.equal(existsSync(contentPath), true, 'expected declarative frontend content');
  const { EDITORIAL_PAGES } = await import(`${contentPath}?cacheBust=${Date.now()}`);

  for (const expected of ['/', '/moa', '/wiki', '/glossary', '/trade-context', '/maps', '/documentation', '/trust', '/records', '/chapters', '/changes']) {
    assert.ok(EDITORIAL_PAGES[expected], `missing content for ${expected}`);
    assert.equal(typeof EDITORIAL_PAGES[expected].title, 'string');
    assert.ok(EDITORIAL_PAGES[expected].title.length > 0);
    assert.equal(typeof EDITORIAL_PAGES[expected].disclaimer, 'string');
  }
});

test('Rule 8 note covers only heading 98.02, links the wiki and fixes no deadline', async () => {
  const { RULE_EIGHT } = await import(`${contentPath}?cacheBust=${Date.now()}`);
  assert.equal(RULE_EIGHT.prefix, '9802');
  for (const url of Object.values(RULE_EIGHT.links)) {
    assert.match(url, /^https:\/\/jccontrerasg08-cpu\.github\.io\/wiki-comercio-exterior-mx\/wiki\/programas\/(prosec|immex)\/$/);
  }
  for (const language of ['es', 'en']) {
    // The IMMEX 4.0 proposal's deadlines (13 or 15 days) are not in the DOF: none may appear here.
    assert.doesNotMatch(RULE_EIGHT[language].text, /\d+\s*(días|days)/);
  }
});
