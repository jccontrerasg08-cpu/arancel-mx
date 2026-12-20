// Atom feed of the DOF instruments that change the LIGIE Tarifa, built from frontend/src/dof-changes.json.
//
// A reader subscribes once and learns about a new decree without visiting /changes; each entry links to its
// detail page and to the official PDF. The feed is deterministic: its <updated> is the newest DOF date, not
// the build time, so rebuilding without new instruments produces the same bytes.
import { operationLabel } from '../frontend/src/dof-changes.js';

export const DOF_CHANGES_FEED_PATH = '/feeds/dof-changes.xml';

const escapeXml = (value) => String(value)
  .replaceAll('&', '&amp;')
  .replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;')
  .replaceAll('"', '&quot;');

const DATE = /^\d{4}-\d{2}-\d{2}$/;
// DOF editions are dated in Mexico City time (UTC-6, no daylight saving since 2022).
const timestamp = (day) => `${day}T00:00:00-06:00`;

function summary(instrument) {
  const parts = [`Publicado en el DOF el ${instrument.dof_date}.`];
  if (instrument.entry_into_force) parts.push(`Entra en vigor el ${instrument.entry_into_force}.`);
  if (instrument.validity_end) parts.push(`Vigente hasta el ${instrument.validity_end}.`);
  if (instrument.operations?.length) {
    parts.push(`Operaciones: ${instrument.operations.map((operation) => operationLabel(operation, 'es')).join(', ')}.`);
  }
  if (Number.isInteger(instrument.rate_row_count) && instrument.rate_row_count > 0) {
    parts.push(`${instrument.rate_row_count} ${instrument.rate_row_count === 1 ? 'fila de tasa extraída' : 'filas de tasa extraídas'}.`);
  }
  if (instrument.pending_reason) parts.push(`Pendiente: ${instrument.pending_reason}`);
  parts.push('Consulta el DOF para efectos legales.');
  return parts.join(' ');
}

export function renderDofChangesFeed(data, origin) {
  if (!data || !Array.isArray(data.instruments) || data.instruments.length === 0) {
    throw new Error('dof-changes data has no instruments');
  }
  const seen = new Set();
  for (const instrument of data.instruments) {
    if (!instrument.id || !/^[a-z0-9_]+$/.test(instrument.id)) throw new Error(`invalid instrument id: ${instrument.id}`);
    if (seen.has(instrument.id)) throw new Error(`duplicate instrument id: ${instrument.id}`);
    if (!DATE.test(instrument.dof_date || '')) throw new Error(`${instrument.id}: invalid dof_date`);
    seen.add(instrument.id);
  }
  const instruments = [...data.instruments].sort((a, b) => b.dof_date.localeCompare(a.dof_date) || a.id.localeCompare(b.id));
  const updated = timestamp(instruments[0].dof_date);
  const entries = instruments.map((instrument) => {
    const page = `${origin}/changes/${instrument.id}`;
    const links = [`    <link rel="alternate" type="text/html" href="${escapeXml(page)}"/>`];
    if (instrument.pdf) links.push(`    <link rel="related" type="application/pdf" href="${escapeXml(instrument.pdf)}"/>`);
    return [
      '  <entry>',
      `    <id>${escapeXml(page)}</id>`,
      `    <title>${escapeXml(instrument.title)}</title>`,
      `    <published>${timestamp(instrument.dof_date)}</published>`,
      `    <updated>${timestamp(instrument.dof_date)}</updated>`,
      ...links,
      `    <category term="${escapeXml(instrument.section)}"/>`,
      `    <summary type="text">${escapeXml(summary(instrument))}</summary>`,
      '  </entry>',
    ].join('\n');
  });
  return [
    '<?xml version="1.0" encoding="utf-8"?>',
    '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="es-MX">',
    `  <id>${escapeXml(origin + DOF_CHANGES_FEED_PATH)}</id>`,
    '  <title>arancel-mx · Cambios del DOF a la Tarifa de la LIGIE</title>',
    `  <subtitle>${escapeXml(`Instrumentos del inventario observado el ${data.inventory_observed_at}. No es una publicación oficial; el DOF es la fuente con efectos legales.`)}</subtitle>`,
    `  <updated>${updated}</updated>`,
    `  <link rel="self" type="application/atom+xml" href="${escapeXml(origin + DOF_CHANGES_FEED_PATH)}"/>`,
    `  <link rel="alternate" type="text/html" href="${escapeXml(`${origin}/changes`)}"/>`,
    '  <author><name>arancel-mx</name></author>',
    '  <rights>Apache-2.0 (código). Textos y datos oficiales: Diario Oficial de la Federación.</rights>',
    ...entries,
    '</feed>',
    '',
  ].join('\n');
}
