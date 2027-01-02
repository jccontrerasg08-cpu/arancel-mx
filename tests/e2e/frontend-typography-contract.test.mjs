import assert from 'node:assert/strict';
import { readFile, stat } from 'node:fs/promises';
import path from 'node:path';
import test from 'node:test';

const root = path.resolve(import.meta.dirname, '../..');
const read = (file) => readFile(path.join(root, file), 'utf8');

test('every heading uses the display face of the home page', async () => {
  const css = await read('frontend/src/styles.css');
  for (const tag of ['h1', 'h2', 'h3']) {
    assert.match(css, new RegExp(`^${tag} \\{[^}]*font-family:var\\(--display\\)`, 'm'), `${tag} must use --display`);
  }
  // Headings speak in the serif of a printed law; the interface and the figures use Public Sans.
  assert.match(css, /--display:'Source Serif 4'/);
  assert.match(css, /--sans:'Public Sans'/);
  assert.doesNotMatch(css, /DM Sans|DM Mono|Fredoka/);
});

test('the typefaces are served from the site itself, declared once and preloaded', async () => {
  const [brand, index, trade, missing, vercel] = await Promise.all([read('src/arancel_mx/api/static/site/assets/site-brand.css'), read('frontend/index.html'), read('src/arancel_mx/api/static/site/trade.html'), read('src/arancel_mx/api/static/site/404.html'), read('vercel.json')]);
  for (const [family, file] of [['Public Sans', 'public-sans'], ['Source Serif 4', 'source-serif-4']]) {
    assert.match(brand, new RegExp(`@font-face \\{ font-family: '${family}';[^}]*font-display: swap; src: url\\("/assets/fonts/${file}\\.woff2"\\)`));
    const font = await stat(path.join(root, `src/arancel_mx/api/static/site/assets/fonts/${file}.woff2`));
    assert.ok(font.size > 10_000 && font.size < 200_000, `${file}.woff2 is a real, subset font`);
    await stat(path.join(root, `src/arancel_mx/api/static/site/assets/fonts/LICENSE-${file}.md`));
  }
  for (const html of [index, trade, missing]) {
    assert.doesNotMatch(html, /fonts\.googleapis\.com|fonts\.gstatic\.com/, 'no third-party font request');
    assert.match(html, /<link rel="preload" as="font" type="font\/woff2" href="\/assets\/fonts\/public-sans\.woff2" crossorigin \/>/);
  }
  assert.match(trade, /<link rel="stylesheet" href="\/assets\/site-brand\.css" \/>/);
  assert.match(missing, /<link rel="stylesheet" href="\/assets\/site-brand\.css" \/>/);
  // With every face on this origin, the policy allows fonts and styles from the site alone.
  assert.match(vercel, /font-src 'self';/);
  assert.match(vercel, /style-src 'self' 'unsafe-inline';/);
  assert.doesNotMatch(vercel, /fonts\.googleapis\.com|fonts\.gstatic\.com/);
});

test('the trade desk shares the site typefaces', async () => {
  const css = await read('src/arancel_mx/api/static/site/assets/trade-desk.css');
  assert.doesNotMatch(css, /Instrument Serif|DM Sans|DM Mono|Fredoka/);
  assert.match(css, /font-family: "Public Sans"/);
  assert.match(css, /\.trade-hero h1 \{[^}]*font-family: "Source Serif 4"/);
});
