// Readable page text for each route file, for readers that do not run JavaScript: crawlers, link previews and
// AI agents. scripts/route-pages.mjs writes it after `<div id="root"></div>`; site-brand.css hides it in any
// browser that runs scripts, so people see only the React page. The text comes from the same modules the app
// renders (content.js, the glossary, the DOF inventory, the INEGI balance), so it cannot drift from the page.
import { readFileSync } from 'node:fs';

import { DOCUMENTATION_LINKS, EDITORIAL_PAGES, MOA_GROUPS, MOA_LAW_ARTICLES, OFFICIAL_LINKS, WIKI_REFERENCES } from '../frontend/src/content.js';
import { GLOSSARY_ENTRIES } from '../frontend/src/glossary-data.js';
import { LEVELS } from '../frontend/src/learn-levels.js';
import { routeMeta } from '../frontend/src/marketing-copy.js';

const json = (file) => JSON.parse(readFileSync(new URL(`../frontend/src/${file}`, import.meta.url), 'utf8'));
const REPO = 'https://github.com/jccontrerasg08-cpu/arancel-mx';

export const PRERENDER_OPEN = '<div class="prerender" data-prerender>';
export const PRERENDER_CLOSE = '</div><!-- /prerender -->';

const text = (value) => String(value ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const attr = (value) => text(value).replace(/"/g, '&quot;');
const link = (href, label) => `<a href="${attr(href)}">${text(label)}</a>`;
const list = (items) => `<ul>${items.map((item) => `<li>${item}</li>`).join('')}</ul>`;
const money = (value) => Math.round(value).toLocaleString('en-US');

// Spanish title of a route, as the client shows it.
function pageTitle(route) {
  if (route === '/') return 'Inicio';
  if (route === '/trade') return 'Simulador de importación (T-MEC, permisos y contribuciones)';
  const editorial = EDITORIAL_PAGES[route];
  return editorial?.title || routeMeta(route, 'es')?.title || route;
}

function pageIntro(route) {
  const editorial = EDITORIAL_PAGES[route];
  if (editorial && route !== '/') return { description: editorial.description, disclaimer: editorial.disclaimer };
  const meta = routeMeta(route, 'es');
  return { description: meta?.description || '', disclaimer: '' };
}

const BODIES = {
  '/glossary': () => {
    const groups = [...new Set(GLOSSARY_ENTRIES.map((entry) => entry.category))];
    return groups.map((group) => `<h2>${text(group)}</h2><dl>${GLOSSARY_ENTRIES.filter((entry) => entry.category === group).map((entry) => `<dt>${text(entry.term)}</dt><dd>${text(entry.definition)}</dd>`).join('')}</dl>`).join('')
      + `<p>Fuente: glosario publicado por la Agencia Nacional de Aduanas de México (ANAM).</p>`;
  },
  '/moa': () => `<h2>Grupos del Manual de Operación Aduanera</h2>${list(MOA_GROUPS.map(([number, title, summary, href]) => `${text(number)}. ${link(href, title)}: ${text(summary)}`))}`
    + `<h2>Artículos de la Ley Aduanera</h2>${list(MOA_LAW_ARTICLES.map(([article, title, summary]) => `<strong>Artículo ${text(article)}, ${text(title)}.</strong> ${text(summary)}`))}`
    + `<p>Texto oficial: ${link(OFFICIAL_LINKS.law, 'Ley Aduanera en la Cámara de Diputados')}.</p>`,
  '/wiki': () => `<h2>Referencias oficiales</h2>${list(WIKI_REFERENCES.map(([group, title, summary, href]) => `${text(group)}: ${link(href, title)}. ${text(summary)}`))}`,
  '/documentation': () => `<h2>Documentos</h2>${list(DOCUMENTATION_LINKS.map((doc) => `${link(`${REPO}/blob/main/${doc.path}`, doc.title[0])} (${text(doc.audience[0])}). ${text(doc.summary[0])}${doc.example ? ` Ejemplo: <code>${text(doc.example)}</code>` : ''}`))}`,
  '/changes': () => {
    const { instruments } = json('dof-changes.json');
    const sorted = [...instruments].sort((a, b) => String(b.dof_date).localeCompare(String(a.dof_date)));
    return `<h2>Instrumentos publicados en el DOF</h2>${list(sorted.map((item) => `${text(item.dof_date)}: ${item.pdf ? link(item.pdf, item.title) : text(item.title)}${item.entry_into_force ? ` Entra en vigor el ${text(item.entry_into_force)}.` : ''}${Number.isInteger(item.rate_row_count) ? ` ${item.rate_row_count.toLocaleString('en-US')} fracciones con tasa.` : ''}`))}`;
  },
  '/learn': () => `<h2>Los cinco niveles de un código, de izquierda a derecha (ejemplo 8517.13.01)</h2>${list(LEVELS.map((level) => `<strong>${text(level.es[0])}</strong> (${level.size} dígitos): ${text(level.es[1])}`))}`,
  '/trade-analytics': () => balance(),
  '/data': () => balance(),
};

function balance() {
  const data = json('trade-balance.json');
  const rows = data.years.map((row) => `<tr><th scope="row">${row.year}</th><td>${money(row.exports)}</td><td>${money(row.imports)}</td><td>${money(row.balance)}</td></tr>`).join('');
  const latest = data.latest ? `<p>${text(data.latest.label)} (${text(data.latest.note)}, consultado el ${text(data.latest.retrieved)}): exportaciones ${money(data.latest.exports)}, importaciones ${money(data.latest.imports)}, saldo ${money(data.latest.balance)} ${text(data.unit)}.</p>` : '';
  return `<h2>Balanza comercial de México (${text(data.unit)})</h2><table><thead><tr><th scope="col">Año</th><th scope="col">Exportaciones</th><th scope="col">Importaciones</th><th scope="col">Saldo</th></tr></thead><tbody>${rows}</tbody></table>${latest}<p>Fuente: ${link(data.source_url, data.source)}.</p>`;
}

// `routes` lists every page the site map shows, so each file links to all the others.
export function renderRouteText(route, routes, { title, description } = {}) {
  const intro = pageIntro(route);
  const body = BODIES[route]?.() || '';
  const nav = list(['/', ...routes.filter((entry) => entry !== '/'), '/trade'].filter((entry, index, all) => all.indexOf(entry) === index).map((entry) => link(entry, pageTitle(entry))));
  return `${PRERENDER_OPEN}<header><p>${link('/', 'arancel.mx')}: la tarifa de México (LIGIE y NICO), abierta y comprobable.</p></header>`
    + `<main><h1>${text(title || pageTitle(route))}</h1><p>${text(description || intro.description)}</p>${body}${intro.disclaimer ? `<p>${text(intro.disclaimer)}</p>` : ''}`
    + `<h2>Datos para agentes</h2>${list([link('/llms.txt', 'llms.txt: índice del sitio para modelos de lenguaje'), link('/data/v1/meta.json', '/data/v1/meta.json: release activa y sus conteos'), link('/data/v1/records/85.json', '/data/v1/records/85.json: fichas de un capítulo en JSON'), link(`${REPO}/releases`, 'Releases con SHA256SUMS')])}</main>`
    + `<nav aria-label="Mapa del sitio"><h2>Mapa del sitio</h2>${nav}</nav>${PRERENDER_CLOSE}`;
}
