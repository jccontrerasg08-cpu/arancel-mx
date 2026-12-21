// Pure helpers behind /maps: money formatting, colour classes, rankings and the per-entity summaries the cards show.
// Everything is computed from trade-maps-world.json and trade-maps-states.json; nothing is typed by hand.

// Millions of US dollars, compact and in words: 1.2 billones / mil millones / millones (es), trillion / billion / million (en).
export function formatMoney(millions, language) {
  if (millions === null || millions === undefined || Number.isNaN(millions)) return '—';
  const locale = language === 'en' ? 'en-US' : 'es-MX';
  const abs = Math.abs(millions);
  const sign = millions < 0 ? '−' : '';
  const number = (value, digits) => value.toLocaleString(locale, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  if (abs >= 1_000_000) return `${sign}${number(abs / 1_000_000, 2)} ${language === 'en' ? 'trillion' : 'billones'}`;
  if (abs >= 1_000) return `${sign}${number(abs / 1_000, 1)} ${language === 'en' ? 'billion' : 'mil millones'}`;
  if (abs >= 1) return `${sign}${number(abs, abs >= 100 ? 0 : 1)} ${language === 'en' ? 'million' : 'millones'}`;
  if (abs === 0) return language === 'en' ? '0 million' : '0 millones';
  return `${sign}${number(abs * 1000, 0)} ${language === 'en' ? 'thousand' : 'mil'}`;
}

export const formatShare = (ratio, language) => (ratio === null || ratio === undefined || !Number.isFinite(ratio)
  ? '—'
  : `${(ratio * 100).toLocaleString(language === 'en' ? 'en-US' : 'es-MX', { minimumFractionDigits: ratio < 0.001 ? 2 : 1, maximumFractionDigits: ratio < 0.001 ? 2 : 1 })}${language === 'en' ? '%' : ' %'}`);

// Fixed, round thresholds (millions of dollars) so a legend reads in words, not as arbitrary quantiles. Mexico's partners
// span five orders of magnitude (the United States alone is ~80 % of exports), so the steps are powers of ten.
export const PARTNER_THRESHOLDS = [10, 100, 1_000, 10_000, 100_000];
export const WORLD_THRESHOLDS = [1_000, 10_000, 100_000, 500_000, 1_000_000];

// Class 0..thresholds.length for a magnitude; null stays null (no data is not zero).
export function magnitudeClass(value, thresholds) {
  if (value === null || value === undefined || Number.isNaN(value)) return null;
  let index = 0;
  while (index < thresholds.length && value >= thresholds[index]) index += 1;
  return index;
}

// Thresholds at round numbers (two significant digits) near the quantiles, for small sets like the 32 states.
export function niceQuantileThresholds(values, classes = 6) {
  const sorted = values.filter((value) => Number.isFinite(value)).sort((a, b) => a - b);
  if (sorted.length < classes) return [];
  const round = (value) => {
    if (value <= 0) return 0;
    const magnitude = 10 ** (Math.floor(Math.log10(value)) - 1);
    return Math.round(value / magnitude) * magnitude;
  };
  const thresholds = [];
  for (let index = 1; index < classes; index += 1) {
    const cut = round(sorted[Math.floor((index * sorted.length) / classes)]);
    if (!thresholds.length || cut > thresholds.at(-1)) thresholds.push(cut);
  }
  return thresholds;
}

// Diverging class −3..+3 for a balance or a change: sign carries the side, magnitude the step. Zero (or within the
// first step) is the neutral middle, so a tiny surplus is not painted like a large one.
export function divergingClass(value, steps) {
  if (value === null || value === undefined || Number.isNaN(value)) return null;
  const abs = Math.abs(value);
  let level = 0;
  while (level < steps.length && abs >= steps[level]) level += 1;
  return value < 0 ? -level : level;
}

// Legend rows for a magnitude scale: "Menos de 10 millones", "10 a 100 millones", …, "100 mil millones o más".
export function magnitudeLegend(thresholds, language) {
  // Thresholds are round numbers, so drop the ".0" formatMoney keeps for data values (10 millones, not 10.0 millones).
  const money = (value) => formatMoney(value, language).replace(/\.0(?= )/, '');
  const rows = [{ cls: 0, label: language === 'en' ? `Under ${money(thresholds[0])}` : `Menos de ${money(thresholds[0])}` }];
  for (let index = 1; index < thresholds.length; index += 1) {
    rows.push({ cls: index, label: language === 'en' ? `${money(thresholds[index - 1])} to ${money(thresholds[index])}` : `${money(thresholds[index - 1])} a ${money(thresholds[index])}` });
  }
  rows.push({ cls: thresholds.length, label: language === 'en' ? `${money(thresholds.at(-1))} or more` : `${money(thresholds.at(-1))} o más` });
  return rows;
}

// Mexico's trade with one partner for a period: a year index, or 'ytd' for the year to date.
export function partnerFlows(partner, period) {
  if (!partner) return null;
  if (period === 'ytd') {
    const { exports, imports, exports_before: exportsBefore, imports_before: importsBefore } = partner.ytd;
    return { exports, imports, exportsBefore, importsBefore };
  }
  return {
    exports: partner.exports[period],
    imports: partner.imports[period],
    exportsBefore: period > 0 ? partner.exports[period - 1] : null,
    importsBefore: period > 0 ? partner.imports[period - 1] : null,
  };
}

export const MEASURES = ['exports', 'imports', 'total', 'balance'];

export function measureValue(flows, measure) {
  if (!flows) return null;
  if (measure === 'exports') return flows.exports;
  if (measure === 'imports') return flows.imports;
  if (measure === 'total') return flows.exports + flows.imports;
  return flows.exports - flows.imports;
}

// Ratio change against the comparison period; null when there is nothing to compare with.
export const change = (now, before) => (before ? now / before - 1 : null);

// Partners ranked by a measure for a period (largest first; for the balance, by size of the surplus or deficit).
export function rankPartners(partners, period, measure) {
  return partners
    .map((partner) => ({ partner, value: measureValue(partnerFlows(partner, period), measure) }))
    .filter((item) => item.value !== null && (measure === 'balance' ? item.value !== 0 : item.value > 0))
    .sort((a, b) => (measure === 'balance' ? Math.abs(b.value) - Math.abs(a.value) : b.value - a.value) || a.partner.iso3.localeCompare(b.partner.iso3));
}

// Mexico's totals for a period (same shape as partnerFlows).
export const mexicoFlows = (mexico, period) => partnerFlows(mexico, period);

// A partner's rank (1-based) by a measure, among partners with that flow.
export function partnerRank(partners, period, measure, iso3) {
  const index = rankPartners(partners, period, measure).findIndex((item) => item.partner.iso3 === iso3);
  return index === -1 ? null : index + 1;
}

// ETEF state figures: latest quarter, change against the same quarter a year earlier, last four quarters, share.
export function stateSummary(state, quarters, allStates) {
  const last = state.etef.length - 1;
  const latest = state.etef[last];
  const yearAgo = last >= 4 ? state.etef[last - 4] : null;
  const fourQuarters = state.etef.slice(Math.max(0, last - 3)).reduce((sum, value) => sum + value, 0);
  const nationalLatest = allStates.reduce((sum, item) => sum + item.etef[last], 0);
  const rank = [...allStates].sort((a, b) => b.etef[last] - a.etef[last]).findIndex((item) => item.cve_ent === state.cve_ent) + 1;
  return {
    quarter: quarters[last],
    latest,
    yoy: change(latest, yearAgo),
    fourQuarters,
    share: nationalLatest ? latest / nationalLatest : null,
    rank,
    balance: state.customs.exports - state.customs.imports,
  };
}

// A quadratic arc from Mexico to a partner, bowed upward so lines to the same side of the world fan out.
export function flowArc([x1, y1], [x2, y2]) {
  const mx = (x1 + x2) / 2;
  const my = (y1 + y2) / 2;
  const distance = Math.hypot(x2 - x1, y2 - y1);
  const lift = Math.min(distance * 0.28, 120);
  return `M${x1},${y1} Q${mx},${my - lift} ${x2},${y2}`;
}

// Width of a flow line: square root of its share of the largest flow, between 1 and 9 drawing units.
export const flowWidth = (value, largest) => (largest > 0 ? 1 + 8 * Math.sqrt(Math.max(value, 0) / largest) : 1);

// Polyline points for a small trend chart: values scaled into a width x height box (y grows downward).
export function trendPoints(values, width, height, { min = Math.min(0, ...values), max = Math.max(...values) } = {}) {
  const span = max - min || 1;
  const step = values.length > 1 ? width / (values.length - 1) : 0;
  return values.map((value, index) => [Math.round(index * step * 10) / 10, Math.round((height - ((value - min) / span) * height) * 10) / 10]);
}

// Country display name in the page language: Intl when the browser knows the region, else the source's Spanish name.
export function countryName(iso2, fallback, language) {
  if (iso2) {
    try {
      const name = new Intl.DisplayNames([language === 'en' ? 'en' : 'es-MX'], { type: 'region' }).of(iso2);
      if (name && name !== iso2) return name;
    } catch { /* older engines: keep the source name */ }
  }
  return fallback;
}

// RFC 4180 CSV for the "download the data" links: a field with a comma, quote or line break is quoted and its quotes
// doubled; null becomes an empty field. Values stay unrounded (millions of US dollars) so the file can be re-analysed.
export function toCsv(header, rows) {
  const field = (value) => {
    if (value === null || value === undefined || (typeof value === 'number' && !Number.isFinite(value))) return '';
    const text = String(value);
    return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
  };
  return [header, ...rows].map((row) => row.map(field).join(',')).join('\r\n') + '\r\n';
}
