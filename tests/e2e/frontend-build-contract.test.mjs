import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { readdir } from 'node:fs/promises';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import test from 'node:test';

const root = path.resolve(import.meta.dirname, '../..');

async function readJson(relativePath) {
  return JSON.parse(await readFile(path.join(root, relativePath), 'utf8'));
}

test('frontend has a reproducible build that keeps trade desk assets separate', async () => {
  const packageManifest = await readJson('package.json');

  assert.equal(typeof packageManifest.scripts['build:frontend'], 'string');
  assert.ok(packageManifest.scripts['build:frontend'].includes('node scripts/build-frontend.mjs'));
  assert.equal(existsSync(path.join(root, 'vite.config.js')), true);
  assert.equal(existsSync(path.join(root, 'frontend/index.html')), true);
  assert.equal(existsSync(path.join(root, 'frontend/src/main.jsx')), true);
});

test('published frontend bundles are built in production mode without local source metadata', async () => {
  const packageManifest = await readJson('package.json');
  const assets = await readdir(path.join(root, 'src/arancel_mx/api/static/site/assets'));
  const mainBundle = assets.find((name) => /^index-[A-Za-z0-9_-]+\.js$/.test(name));

  assert.match(packageManifest.scripts['build:frontend'], /node scripts\/build-frontend\.mjs/);
  assert.ok(mainBundle);

  const buildScript = await readFile(path.join(root, 'scripts/build-frontend.mjs'), 'utf8');
  assert.match(buildScript, /process\.env\.NODE_ENV\s*=\s*['\"]production['\"]/);
  assert.match(buildScript, /await build\(\)/);

  const publishedSource = await readFile(path.join(root, 'src/arancel_mx/api/static/site/assets', mainBundle), 'utf8');
  assert.doesNotMatch(publishedSource, /jsxDEV/);
  assert.doesNotMatch(publishedSource, /fileName:\"\/home\//);
});

test('glossary data is deferred into its own published chunk', async () => {
  const app = await readFile(path.join(root, 'frontend/src/App.jsx'), 'utf8');
  const pages = await readFile(path.join(root, 'frontend/src/pages.jsx'), 'utf8');
  const assets = await readdir(path.join(root, 'src/arancel_mx/api/static/site/assets'));
  const mainBundle = assets.find((name) => /^index-[A-Za-z0-9_-]+\.js$/.test(name));
  const glossaryBundle = assets.find((name) => /^glossary-page-[A-Za-z0-9_-]+\.js$/.test(name));

  assert.match(app, /lazy\(\(\) => import\('\.\/glossary-page\.jsx'\)\)/);
  assert.doesNotMatch(pages, /GLOSSARY_ENTRIES/);
  assert.ok(mainBundle);
  assert.ok(glossaryBundle);
  const glossarySource = await readFile(path.join(root, 'src/arancel_mx/api/static/site/assets', glossaryBundle), 'utf8');
  assert.match(glossarySource, new RegExp(`from["']\\./${mainBundle}["']`));
});

test('static-site sync removes superseded generated CSS bundles and JSON files', async () => {
  const source = await readFile(path.join(root, 'scripts/sync-frontend-static.mjs'), 'utf8');
  assert.match(source, /\(\?:js\|css\|json\)/);
});

test('the published site contains one trade analytics chunk', async () => {
  const assets = await readdir(path.join(root, 'src/arancel_mx/api/static/site/assets'));
  assert.equal(assets.filter((name) => /^trade-analytics-page-[A-Za-z0-9_-]+\.js$/.test(name)).length, 1);
});

test('the published site contains one trade maps chunk, kept out of the entry bundle', async () => {
  const assets = await readdir(path.join(root, 'src/arancel_mx/api/static/site/assets'));
  assert.equal(assets.filter((name) => /^trade-maps-page-[A-Za-z0-9_-]+\.js$/.test(name)).length, 1);
  const entry = assets.find((name) => /^index-[A-Za-z0-9_-]+\.js$/.test(name));
  const source = await readFile(path.join(root, 'src/arancel_mx/api/static/site/assets', entry), 'utf8');
  assert.equal(source.includes('Equal Earth'), false, 'the world geometry must load only with /maps');
  for (const file of ['world-map', 'state-map', 'trade-maps-world', 'trade-maps-states']) {
    assert.equal(assets.filter((name) => new RegExp(`^${file}-[A-Za-z0-9_-]{8}\\.json$`).test(name)).length, 1, `${file}.json ships as its own file`);
  }
  const page = assets.find((name) => /^trade-maps-page-[A-Za-z0-9_-]+\.js$/.test(name));
  const pageSource = await readFile(path.join(root, 'src/arancel_mx/api/static/site/assets', page), 'utf8');
  assert.equal(pageSource.includes('Equal Earth'), false, 'the maps chunk downloads the geometry instead of embedding it');
});

test('static-site sync script preserves the independently maintained trade desk', async () => {
  const syncScript = path.join(root, 'scripts/sync-frontend-static.mjs');
  assert.equal(existsSync(syncScript), true);

  const source = await readFile(syncScript, 'utf8');
  assert.match(source, /trade\.html/);
  assert.match(source, /src\/arancel_mx\/api\/static\/site/);
});


test('static-site sync preserves the maintained hub interactions asset', async () => {
  const interactions = await readFile(path.join(root, 'src/arancel_mx/api/static/site/assets/hub-interactions.js'), 'utf8');

  assert.match(interactions, /verified record/i);
});

test('published DOF views can load their shared data chunk', async () => {
  const assetDir = path.join(root, 'src/arancel_mx/api/static/site/assets');
  const assets = await readdir(assetDir);
  const timeline = assets.find((name) => /^dof-changes-page-[A-Za-z0-9_-]+\.js$/.test(name));
  assert.ok(timeline);
  const page = await readFile(path.join(assetDir, timeline), 'utf8');
  const helperName = page.match(/from\s*["']\.\/(dof-changes-[A-Za-z0-9_-]+\.js)["']/)?.[1];
  assert.ok(helperName);
  const helper = await readFile(path.join(assetDir, helperName), 'utf8');
  const dataName = helper.match(/import\((["'`])\.\/(dof-changes-[A-Za-z0-9_-]+\.js)\1\)/)?.[2];
  assert.ok(dataName);
  assert.ok(assets.includes(dataName), `${helperName} references a missing chunk: ${dataName}`);
});
