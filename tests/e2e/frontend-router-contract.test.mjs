import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import test from 'node:test';

import { PAGE_PATHS } from '../../frontend/src/routes.js';

const root = path.resolve(import.meta.dirname, '../..');
const read = (file) => readFile(path.join(root, file), 'utf8');

test('app routes every maintained page through the shared source manifest', async () => {
  const source = await read('frontend/src/App.jsx');
  assert.match(source, /import\s*\(\s*'\.\/pages\.jsx'\s*\)/, 'pages.jsx loads on demand');
  assert.doesNotMatch(source, /from\s+'\.\/pages\.jsx'/, 'a static import would put every page in the first download');
  assert.match(source, /pages\.PAGE_COMPONENTS\[path\]/);
  assert.match(source, /<Route/);
  assert.match(source, /Object\.entries\(PAGE_COMPONENTS\)/);
  assert.ok(source.includes('<Component /></Suspense>'), 'on-demand pages render inside a Suspense boundary');
});

test('PAGE_PATHS lists the keys of the PAGE_COMPONENTS manifest in order', async () => {
  const pages = await read('frontend/src/pages.jsx');
  const manifest = pages.slice(pages.indexOf('export const PAGE_COMPONENTS'));
  const keys = [...manifest.slice(0, manifest.indexOf('\n};')).matchAll(/^\s+'([^']+)':/gm)].map((match) => match[1]);
  assert.deepEqual(PAGE_PATHS, keys);
});

test('no module imports pages.jsx statically, so it stays out of the main bundle', async () => {
  const { readdir } = await import('node:fs/promises');
  const files = (await readdir(path.join(root, 'frontend/src'))).filter((name) => /\.(jsx?|mjs)$/.test(name));
  for (const name of files) {
    assert.doesNotMatch(await read(`frontend/src/${name}`), /from\s+'\.\/pages\.jsx'/, name);
  }
});
