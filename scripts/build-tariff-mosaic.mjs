// Writes frontend/src/tariff-mosaic.json: how many fracciones (8-digit codes) each chapter holds and its name,
// for the mosaic on the home page. It reads the published static API of one release, so the figures are the
// release's own; rerun it when a release changes the count of fracciones.
//
//   node scripts/build-tariff-mosaic.mjs [--from https://jccontrerasg08-cpu.github.io/arancel-mx/v1 | ./local-dir]
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const flag = process.argv.indexOf('--from');
const from = flag > -1 ? process.argv[flag + 1] : 'https://jccontrerasg08-cpu.github.io/arancel-mx/v1';

async function load(name) {
  if (/^https?:\/\//.test(from)) {
    const response = await fetch(`${from}/${name}`);
    if (!response.ok) throw new Error(`${name}: HTTP ${response.status}`);
    return response.json();
  }
  return JSON.parse(await readFile(path.join(from, name), 'utf8'));
}

export function buildMosaic(meta, chapters, searchIndex) {
  const counts = {};
  for (const [code] of searchIndex.entries) if (/^\d{8}$/.test(code)) counts[code.slice(0, 2)] = (counts[code.slice(0, 2)] || 0) + 1;
  const names = Object.fromEntries(chapters.filter((item) => counts[item.code]).map((item) => [item.code, item.description]));
  const total = Object.values(counts).reduce((sum, n) => sum + n, 0);
  if (total !== meta.level_counts.fraccion8) throw new Error(`counted ${total} fracciones, the release declares ${meta.level_counts.fraccion8}`);
  return { dataset_version: meta.dataset_version, fracciones: total, counts: Object.fromEntries(Object.entries(counts).sort()), names };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const [meta, chapters, searchIndex] = await Promise.all([load('meta.json'), load('chapters.json'), load('search-index.json')]);
  const mosaic = buildMosaic(meta, chapters, searchIndex);
  await writeFile(path.join(root, 'frontend/src/tariff-mosaic.json'), `${JSON.stringify(mosaic, null, 1)}\n`);
  console.log(`${mosaic.fracciones} fracciones in ${Object.keys(mosaic.counts).length} chapters (${mosaic.dataset_version})`);
}
