// Build frontend/src/world-map.json: one SVG path per country, for the world map on /maps.
//
// Geometry: Natural Earth 1:110m admin-0 countries (public domain) as packaged by world-atlas@2.0.2. Projection:
// Equal Earth (equal-area, so a large country is not inflated by latitude), computed by d3-geo. Country codes:
// ISO 3166-1 numeric -> alpha-3/alpha-2 from i18n-iso-countries. None of these packages is a project dependency:
// install them into a folder outside the repository and pass its node_modules as NODE_PATH:
//   npm install --prefix /tmp/arancel-geo world-atlas@2.0.2 topojson-client@3.1.0 d3-geo@3.1.2 i18n-iso-countries@7.14.0
//   NODE_PATH=/tmp/arancel-geo/node_modules node scripts/build_world_map.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const HINT = 'Set NODE_PATH to the node_modules folder holding world-atlas, topojson-client, d3-geo and i18n-iso-countries (see the header of this script).';
if (!process.env.NODE_PATH) {
  console.error(HINT);
  process.exit(1);
}
const require = createRequire(path.join(process.env.NODE_PATH.split(path.delimiter)[0], 'noop.js'));
for (const name of ['topojson-client', 'd3-geo', 'i18n-iso-countries', 'world-atlas/countries-110m.json']) {
  try { require.resolve(name); } catch {
    console.error(`Cannot find ${name} under NODE_PATH=${process.env.NODE_PATH}. ${HINT}`);
    process.exit(1);
  }
}
const { feature } = require('topojson-client');
const { geoEqualEarth, geoPath } = require('d3-geo');
const countries = require('i18n-iso-countries');
const topology = JSON.parse(readFileSync(require.resolve('world-atlas/countries-110m.json'), 'utf8'));

const WIDTH = 1000;
const OUT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../frontend/src/world-map.json');

const all = feature(topology, topology.objects.countries).features.filter((item) => item.properties.name !== 'Antarctica');
const projection = geoEqualEarth().fitWidth(WIDTH, { type: 'FeatureCollection', features: all });
const [[, y0], [, y1]] = geoPath(projection).bounds({ type: 'FeatureCollection', features: all });
projection.translate([projection.translate()[0], projection.translate()[1] - y0 + 2]);
const draw = geoPath(projection);
// One decimal is ~0.04 % of the width: invisible at any screen size and a third of the bytes.
const round = (d) => d.replace(/-?\d+\.\d+/g, (n) => String(Math.round(Number(n) * 10) / 10));

const shapes = all.map((item) => {
  const numeric = item.id ?? null;
  const iso3 = numeric ? countries.numericToAlpha3(numeric) ?? null : null;
  const iso2 = iso3 ? countries.alpha3ToAlpha2(iso3) ?? null : null;
  const [cx, cy] = draw.centroid(item);
  return { iso3, iso2, name: item.properties.name, d: round(draw(item)), c: [Math.round(cx), Math.round(cy)] };
}).sort((a, b) => (a.iso3 ?? `~${a.name}`).localeCompare(b.iso3 ?? `~${b.name}`));

// Economies too small for the 1:110m outlines, drawn as points at their capital so their trade stays visible.
const SMALL = {
  SGP: [103.82, 1.35], HKG: [114.17, 22.32], MAC: [113.54, 22.2], BHR: [50.58, 26.22], MLT: [14.51, 35.9],
  LIE: [9.52, 47.14], MCO: [7.42, 43.74], AND: [1.52, 42.51], SMR: [12.45, 43.94], BRB: [-59.6, 13.1],
  ABW: [-70.03, 12.52], CUW: [-68.93, 12.17], LCA: [-60.98, 13.91], DMA: [-61.39, 15.3], VGB: [-64.62, 18.42],
  CYM: [-81.25, 19.31], GUM: [144.79, 13.44], MDV: [73.51, 4.18], MUS: [57.5, -20.16], SYC: [55.45, -4.62],
  ATG: [-61.85, 17.12], KNA: [-62.72, 17.3], GRD: [-61.75, 12.06], VCT: [-61.23, 13.16], BMU: [-64.78, 32.3],
  SXM: [-63.05, 18.03], KIR: [173.0, 1.33], TON: [-175.2, -21.14], WSM: [-171.76, -13.83], CPV: [-23.51, 14.93],
  STP: [6.73, 0.34], COM: [43.26, -11.7], AIA: [-63.07, 18.22], TCA: [-71.8, 21.69], MHL: [171.38, 7.09],
};
const points = Object.entries(SMALL).map(([iso3, coordinates]) => {
  const [x, y] = projection(coordinates);
  return { iso3, iso2: countries.alpha3ToAlpha2(iso3) ?? null, c: [Math.round(x * 10) / 10, Math.round(y * 10) / 10] };
}).sort((a, b) => a.iso3.localeCompare(b.iso3));

// Zoom presets as viewBoxes, from a longitude/latitude box sampled along its edges (Equal Earth bends meridians).
const REGIONS = {
  world: null,
  north_america: [-170, 7, -50, 72],
  latin_america: [-118, -56, -33, 33],
  europe: [-25, 34, 45, 71],
  asia_pacific: [60, -48, 180, 55],
};
const regions = Object.fromEntries(Object.entries(REGIONS).map(([key, box]) => {
  if (!box) return [key, [0, 0, WIDTH, Math.ceil(y1 - y0 + 4)]];
  const [w, s, e, n] = box;
  const xy = [];
  for (let step = 0; step <= 40; step += 1) {
    const lon = w + ((e - w) * step) / 40;
    const lat = s + ((n - s) * step) / 40;
    xy.push(projection([lon, s]), projection([lon, n]), projection([w, lat]), projection([e, lat]));
  }
  const xs = xy.map((point) => point[0]);
  const ys = xy.map((point) => point[1]);
  // Clamped to the drawing, so a zoomed view never shows empty space past the map's edge.
  const minX = Math.max(0, Math.round(Math.min(...xs)));
  const minY = Math.max(0, Math.round(Math.min(...ys)));
  const maxX = Math.min(WIDTH, Math.round(Math.max(...xs)));
  const maxY = Math.min(Math.ceil(y1 - y0 + 4), Math.round(Math.max(...ys)));
  return [key, [minX, minY, maxX - minX, maxY - minY]];
}));

writeFileSync(OUT, `${JSON.stringify({
  source: 'Natural Earth 1:110m (dominio público), vía world-atlas 2.0.2',
  source_url: 'https://www.naturalearthdata.com/downloads/110m-cultural-vectors/',
  projection: 'Equal Earth (área igual)',
  width: WIDTH,
  height: Math.ceil(y1 - y0 + 4),
  regions,
  countries: shapes,
  points,
})}\n`);
console.log(`${shapes.length} countries, ${shapes.filter((item) => !item.iso3).length} without an ISO code`);
