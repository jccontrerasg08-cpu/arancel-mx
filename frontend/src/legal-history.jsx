import { useEffect, useState } from 'react';

const duty = value => /^\d+(?:\.\d+)?$/.test(value) ? value + '%' : value || '—';

export function LegalHistory({ code, version, language }) {
  const [entries, setEntries] = useState(null);
  const t = (es, en) => language === 'en' ? en : es;
  useEffect(() => {
    const controller = new AbortController();
    fetch(`/data/v1/history/${code.slice(0, 2)}.json`, { signal: controller.signal })
      .then(response => response.ok ? response.json() : null)
      .then(data => {
        if (controller.signal.aborted) return;
        const rows = data?.tag === 'data-' + version ? data.rows?.[code] : null;
        setEntries(Array.isArray(rows) ? rows.filter(row =>
          /^https:\/\/(www\.diputados\.gob\.mx|sidof\.segob\.gob\.mx)\//.test(row.source_url)
        ).sort((a, b) => b.dof_date.localeCompare(a.dof_date)) : []);
      }).catch(() => { if (!controller.signal.aborted) setEntries([]); });
    return () => controller.abort();
  }, [code, version]);
  if (!entries?.length) return null;
  const day = version.slice(0, 10).replaceAll('.', '-');
  const scheduled = entries.filter(row => row.entry_into_force > day);
  return <section className="legal-history" aria-labelledby="law-heading">
    <h2 id="law-heading">{t('Historial de la fracción', 'Tariff fraction history')} · {code}</h2>
    <p className="field-hint">{t('Instrumentos documentados al corte. Las tasas históricas pueden haber cambiado.', 'Documented instruments at this release. Historical duties may have changed.')}</p>
    {scheduled.length > 0 && <p role="status">{t('Próxima entrada en vigor', 'Next effective date')} · {scheduled.map(row => row.entry_into_force).sort()[0]}</p>}
    <details open={scheduled.length > 0}><summary>{t('Consultar publicaciones', 'View publications')} ({entries.length})</summary>
      <ol>{entries.map((row, i) => <li key={i}>
        <a href={row.source_url} target="_blank" rel="noreferrer">DOF · {row.dof_date}</a>
        <div>{row.kind === 'rate' ? `IGI ${duty(row.igi)} · IGE ${duty(row.ige)}`
          : row.kind === 'unmodeled' ? t('Alcance por determinar', 'Scope undetermined')
          : (row.kind === 'create' ? t('Alta NICO ', 'NICO added ') : t('Baja NICO ', 'NICO withdrawn ')) + row.nico}
        {row.entry_into_force && <small>{row.entry_into_force > day ? t('Programado', 'Scheduled') : t('Inicio', 'Start')} · {row.entry_into_force}
          {row.validity_end && ` · ${t('Fin', 'End')} · ${row.validity_end}`}</small>}</div>
      </li>)}</ol>
    </details>
  </section>;
}
