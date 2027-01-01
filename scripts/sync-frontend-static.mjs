import { cp, mkdir, readFile, readdir, rename, stat, unlink, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { DOF_CHANGES_FEED_PATH, renderDofChangesFeed } from './dof-changes-feed.mjs';
import { GENERATED_MARKER, renderHomePage, renderRoutePage, routePageFile, routePageRoutes } from './route-pages.mjs';
import { SITE_ORIGIN } from '../frontend/src/page-meta.js';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const source = path.join(root, 'frontend-dist');
const sourceAssets = path.join(source, 'assets');
// Single published copy: Vercel serves it (`outputDirectory`) and the wheel ships it.
const destination = path.join(root, 'src/arancel_mx/api/static/site');

await stat(source);
const assetNames = await readdir(sourceAssets);
const bundleName = assetNames.find((name) => /^index-[A-Za-z0-9_-]+\.js$/.test(name));
if (!bundleName) throw new Error('Vite did not emit an index JavaScript bundle');

const bundlePath = path.join(sourceAssets, bundleName);
const contentHash = createHash('sha256').update(await readFile(bundlePath)).digest('hex').slice(0, 12);
const stableBundleName = `index-${contentHash}.js`;
if (bundleName !== stableBundleName) {
  await rename(bundlePath, path.join(sourceAssets, stableBundleName));
}

for (const assetName of await readdir(sourceAssets)) {
  if (assetName === stableBundleName || !assetName.endsWith('.js')) continue;
  const assetPath = path.join(sourceAssets, assetName);
  const sourceCode = await readFile(assetPath, 'utf8');
  const publishedCode = sourceCode.replaceAll(`./${bundleName}`, `./${stableBundleName}`);
  if (publishedCode !== sourceCode) await writeFile(assetPath, publishedCode);
}

const sourceIndex = path.join(source, 'index.html');
const sourceFavicon = path.join(source, 'favicon.svg');
const index = await readFile(sourceIndex, 'utf8');
await writeFile(sourceIndex, index.replace(`/assets/${bundleName}`, `/assets/${stableBundleName}`));
const publishedAssetNames = new Set(await readdir(sourceAssets));
// Any chunk or JSON file Vite emitted: a lowercase name plus its 8-character content hash (the entry keeps a 12-hex hash). Matching
// the shape, not a list of names, means a new lazy page cannot leave its superseded copies behind. The independently
// maintained assets (trade-desk.js, site-bridge.js, static-api.js, …) carry no hash, so they never match.
const generatedBundle = /^(?:index-[0-9a-f]{12}\.js|[a-z][a-z0-9-]*-[A-Za-z0-9_-]{8}\.(?:js|css|json))$/;

await mkdir(destination, { recursive: true });
const destinationAssets = path.join(destination, 'assets');
await mkdir(destinationAssets, { recursive: true });
for (const existing of await readdir(destinationAssets)) {
  if (generatedBundle.test(existing) && !publishedAssetNames.has(existing)) {
    await unlink(path.join(destinationAssets, existing));
  }
}
await cp(sourceIndex, path.join(destination, 'index.html'));

// One HTML file per public route with its own title, description and canonical (see scripts/route-pages.mjs).
// Only files carrying the generated marker are ever removed, so trade.html and 404.html are never touched.
const publishedIndex = await readFile(path.join(destination, 'index.html'), 'utf8');
const routeFiles = new Map(routePageRoutes().map((route) => [routePageFile(route), route]));
for (const existing of await readdir(destination)) {
  if (!existing.endsWith('.html') || routeFiles.has(existing)) continue;
  if ((await readFile(path.join(destination, existing), 'utf8')).includes(GENERATED_MARKER)) await unlink(path.join(destination, existing));
}
for (const [file, route] of routeFiles) await writeFile(path.join(destination, file), renderRoutePage(publishedIndex, route));
// The home text goes into index.html last, so the route files above start from the same clean shell.
await writeFile(path.join(destination, 'index.html'), renderHomePage(publishedIndex));
await cp(sourceFavicon, path.join(destination, 'favicon.svg'));
const feedPath = path.join(destination, DOF_CHANGES_FEED_PATH.slice(1));
await mkdir(path.dirname(feedPath), { recursive: true });
await writeFile(feedPath, renderDofChangesFeed(JSON.parse(await readFile(path.join(root, 'frontend/src/dof-changes.json'), 'utf8')), SITE_ORIGIN));
await cp(sourceAssets, destinationAssets, {
  recursive: true,
  force: true,
});
await cp(
  path.join(root, 'node_modules/@vercel/analytics/LICENSE'),
  path.join(destinationAssets, 'vercel-analytics-license.txt'),
);

// Standalone pages (trade desk, hub scripts) import the same static data client.
await cp(path.join(root, 'frontend/src/static-api.js'), path.join(destinationAssets, 'static-api.js'));

// `trade.html` and its dedicated assets are independently maintained.
await stat(path.join(destination, 'trade.html'));
