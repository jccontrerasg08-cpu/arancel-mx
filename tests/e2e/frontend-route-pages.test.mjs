import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import test from 'node:test';

const root = path.resolve(import.meta.dirname, '../..');
const site = path.join(root, 'src/arancel_mx/api/static/site');
const load = (file) => import(pathToFileURL(path.join(root, file)).href);
const attribute = (html, pattern) => html.match(pattern)?.[1];

test('every public page except the home, the desk, the aliases and the dynamic ones has its own HTML file', async () => {
  const { routePageRoutes, routePageFile } = await load('scripts/route-pages.mjs');
  const { PUBLIC_ROUTES, ROUTE_ALIASES } = await load('frontend/src/routes.js');
  const routes = routePageRoutes();

  const expected = PUBLIC_ROUTES.map(({ path: route }) => route).filter((route) => !route.includes(':') && route !== '/' && route !== '/trade' && !(route in ROUTE_ALIASES));
  assert.deepEqual(routes, expected);
  assert.ok(routes.length >= 16);
  for (const route of routes) assert.match(routePageFile(route), /^[a-z-]+\.html$/, `${route} maps to a flat file`);
  for (const alias of Object.keys(ROUTE_ALIASES)) assert.ok(!routes.includes(alias), `${alias} redirects, so it has no page`);
});

test('each route file is exactly what the build generates and carries its own head metadata', async () => {
  const { GENERATED_MARKER, renderRoutePage, routePageFile, routePageMeta, routePageRoutes } = await load('scripts/route-pages.mjs');
  const index = await readFile(path.join(site, 'index.html'), 'utf8');
  const titles = new Set();

  for (const route of routePageRoutes()) {
    const html = await readFile(path.join(site, routePageFile(route)), 'utf8');
    assert.equal(html, renderRoutePage(index, route), `${route}: run "npm run build:frontend" and commit the result`);
    const meta = routePageMeta(route);
    assert.equal(attribute(html, /<link rel="canonical" href="([^"]*)"/), `https://arancel-mx.vercel.app${route}`);
    assert.equal(attribute(html, /<meta property="og:url" content="([^"]*)"/), `https://arancel-mx.vercel.app${route}`);
    assert.ok(html.includes(GENERATED_MARKER));
    assert.ok(meta.title.startsWith('arancel-mx — ') && meta.description.length > 20, `${route} has a real title and description`);
    titles.add(meta.title);
  }
  assert.equal(titles.size, routePageRoutes().length, 'no two pages share a title');
});

test('a route file differs from index.html only in its head metadata and its page text, so the app boots the same way', async () => {
  const { renderRoutePage, stripPrerender } = await load('scripts/route-pages.mjs');
  const index = await readFile(path.join(site, 'index.html'), 'utf8');
  const page = renderRoutePage(index, '/learn');
  const stripHead = (html) => stripPrerender(html).replace(/<title>[^<]*<\/title>/, '').replace(/<meta (name="description"|property="og:(title|description|url)") content="[^"]*" \/>/g, '').replace(/<link rel="canonical" href="[^"]*" \/>/, '').replace(/<!-- generated route page[^>]*-->\r?\n/, '');
  assert.equal(stripHead(page), stripHead(index));
  assert.ok(page.includes('<div id="root"></div>') && page.includes('type="module"'));
});

test('rewriting fails loudly instead of publishing a page with the home metadata', async () => {
  const { renderRoutePage } = await load('scripts/route-pages.mjs');
  assert.throws(() => renderRoutePage('<!doctype html><html><head></head></html>', '/learn'), /exactly one <title>/);
  const index = await readFile(path.join(site, 'index.html'), 'utf8');
  assert.throws(() => renderRoutePage(index, '/pricing'), /has no title and description/);
});

test('every page file carries its own readable text for readers that do not run JavaScript', async () => {
  const { routePageFile, routePageMeta, routePageRoutes } = await load('scripts/route-pages.mjs');
  const { GLOSSARY_ENTRIES } = await load('frontend/src/glossary-data.js');
  const { MOA_LAW_ARTICLES } = await load('frontend/src/content.js');
  const visible = (html) => html.slice(html.indexOf('<div class="prerender" data-prerender>'), html.indexOf('<!-- /prerender -->'));
  const routes = routePageRoutes();
  for (const route of routes) {
    const html = await readFile(path.join(site, routePageFile(route)), 'utf8');
    const block = visible(html);
    assert.equal(html.split('data-prerender').length, 2, `${route} has exactly one text block`);
    assert.ok(html.indexOf('<div id="root"></div>') < html.indexOf('data-prerender'), `${route}: the text sits after the empty React root`);
    const title = routePageMeta(route).title.replace(/^arancel-mx — /, '').replace(/&/g, '&amp;').replace(/</g, '&lt;');
    assert.ok(block.includes(`<h1>${title}</h1>`), `${route} names itself in an h1`);
    for (const other of routes) assert.ok(block.includes(`href="${other}"`), `${route} links to ${other}`);
    assert.ok(block.includes('href="/llms.txt"') && block.includes('href="/data/v1/meta.json"'), `${route} points agents to the data`);
  }
  const glossary = visible(await readFile(path.join(site, 'glossary.html'), 'utf8'));
  assert.equal((glossary.match(/<dt>/g) || []).length, GLOSSARY_ENTRIES.length, 'the glossary file lists every term');
  const moa = visible(await readFile(path.join(site, 'moa.html'), 'utf8'));
  for (const [article] of MOA_LAW_ARTICLES) assert.ok(moa.includes(`Artículo ${article},`), `the MOA file cites article ${article}`);
  const { LEVELS } = await load('frontend/src/learn-levels.js');
  const learn = visible(await readFile(path.join(site, 'learn.html'), 'utf8'));
  for (const level of LEVELS) assert.ok(learn.includes(`<strong>${level.es[0]}</strong> (${level.size} dígitos)`), `the learn file explains the ${level.es[0]} level`);
  const home = await readFile(path.join(site, 'index.html'), 'utf8');
  assert.ok(visible(home).includes('<h1>La tarifa de México, abierta y comprobable</h1>'), 'the home file carries its own text');
  const brand = await readFile(path.join(site, 'assets/site-brand.css'), 'utf8');
  assert.match(brand, /@media \(scripting: enabled\) \{ \.prerender \{ display: none; \} \}/, 'a browser that runs scripts never paints the text block');
});
