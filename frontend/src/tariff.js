export function displayRate(rate) {
  if (rate == null) return '—';
  if (typeof rate === 'string' || typeof rate === 'number') return String(rate);
  if (typeof rate.text === 'string' && rate.text.trim()) {
    const text = rate.text.trim();
    return rate.kind === 'ad_valorem' && /^\d+(?:[.,]\d+)?$/.test(text) ? text + '%' : text;
  }
  if (rate.kind === 'ad_valorem' && typeof rate.value === 'number' && Number.isFinite(rate.value)) return `${rate.value}%`;
  return '—';
}

export function selectPrimarySearchResults(results, query) {
  const candidates = Array.isArray(results) ? results : [];
  const code = String(query || '').replace(/\D/g, '');
  const exact = code
    ? candidates.filter((item) => String(item?.record?.code || item?.code || '') === code)
    : [];
  const exactIsEstimable = exact.some((item) => /^\d{8}(?:\d{2})?$/.test(String(item?.record?.code || item?.code || '')));
  return exact.length && exactIsEstimable ? exact : candidates;
}

// NICO identifies merchandise within a fraction. Duties belong to the fraction.
export function parentFraction(record, hierarchy) {
  if (record.level !== 'nico10' || !/^\d{10}$/.test(record.code) || !record.dataset_version ||
      record.parent_code !== record.code.slice(0, 8) || !Array.isArray(hierarchy)) return null;
  return hierarchy.find(item => item?.level === 'fraccion8' && item.code === record.parent_code &&
    item.dataset_version === record.dataset_version) ?? null;
}
