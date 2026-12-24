import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

import { OFFICIAL_LINKS } from './content.js';
import { useLocale } from './locale.jsx';
import { DATA_BASE } from './data-base.js';
import { CHECK_LABELS, EVENT_KIND, LEVELS, loadReleaseAnalytics, RELEASE_DIFF_EVENTS } from './release-analytics.js';

const LEVEL_LABELS = { hs2: ['Capítulo', 'Chapter'], hs4: ['Partida', 'Heading'], hs6: ['Subpartida', 'Subheading'], fraccion8: ['Fracción', 'Fraction'], nico10: ['NICO', 'NICO'] };
const AUXILIARY_LABELS = { nom: ['NOM (Anexo 2.4.1)', 'NOM (Annex 2.4.1)'], national_notes: ['Notas Nacionales', 'National Notes'] };
const STATUS_LABELS = { pass: ['Correcto', 'Pass'], fail: ['Falla', 'Fail'], skip: ['No evaluable', 'Not evaluable'] };

function External({ href, children }) {
  return <a href={href} target="_blank" rel="noreferrer">{children} <span aria-hidden="true">↗</span></a>;
}

function CountTable({ caption, head, rows }) {
  return <div className="data-table-wrap"><table className="data-table"><caption>{caption}</caption>
    <thead><tr>{head.map((name, index) => <th key={name} scope="col" className={index ? 'is-numeric' : undefined}>{name}</th>)}</tr></thead>
    <tbody>{rows.map(([key, label, ...values]) => <tr key={key}><th scope="row">{label}</th>{values.map((value, index) => <td key={index} className="is-numeric">{value}</td>)}</tr>)}</tbody>
  </table></div>;
}

export default function ReleaseAnalyticsPage({ base = DATA_BASE }) {
  const { language } = useLocale();
  const english = language === 'en';
  const t = (es, en) => (english ? en : es);
  const pick = (pair) => pair[english ? 1 : 0];
  const number = (value) => value.toLocaleString(english ? 'en-US' : 'es-MX');
  const [state, setState] = useState({ kind: 'loading' });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState({ kind: 'loading' });
    loadReleaseAnalytics(base, { signal: controller.signal })
      .then((result) => { if (!controller.signal.aborted) setState(result); })
      .catch(() => { if (!controller.signal.aborted) setState({ kind: 'error' }); });
    return () => controller.abort();
  }, [base, attempt]);

  const tag = (version) => <External href={`${OFFICIAL_LINKS.releases}/tag/data-${version}`}><code>data-{version}</code></External>;
  const { meta, manifest, entry, summary, checks = [], verdict } = state;
  const failed = checks.filter((check) => check.status === 'fail');

  return <>
    <section className="page-hero">
      <p className="eyebrow">{t('ANÁLISIS DE RELEASES', 'RELEASE ANALYTICS')}</p>
      <h1>{t('Qué cambió entre releases y con qué evidencia.', 'What changed between releases, and on what evidence.')}</h1>
      <p>{t('Auditamos en tu navegador la release publicada y su comparación con la anterior: identidad, verificación, SHA-256 contra el manifiesto y conteos declarados contra los cambios reales.', 'Your browser audits the published release and its comparison with the previous one: identity, verification, SHA-256 against the manifest, and declared counts against the actual changes.')}</p>
      <p className="disclaimer">{t('Una auditoría correcta demuestra consistencia de los artefactos, no certificación jurídica. La fecha en que surte efecto un cambio la determina el DOF.', 'A passing audit shows the artifacts are consistent, not that they are legally certified. The DOF determines when a change takes effect.')}</p>
      <div className="button-row"><Link className="button primary" to="/changes">{t('Ver publicaciones del DOF', 'See DOF publications')}</Link><Link className="button secondary" to="/releases">{t('Releases y artefactos', 'Releases and artifacts')}</Link></div>
    </section>

    {state.kind === 'loading' && <p className="status" role="status">{t('Auditando la release publicada…', 'Auditing the published release…')}</p>}
    {state.kind === 'error' && <section className="empty-state" role="alert"><h2>{t('No se pudo leer la identidad de la release (meta.json).', 'The release identity (meta.json) could not be read.')}</h2><p>{t('Sin ella no es posible auditar la comparación.', 'Without it the comparison cannot be audited.')}</p><button className="button primary" type="button" onClick={() => setAttempt((count) => count + 1)}>{t('Reintentar', 'Retry')}</button></section>}

    {state.kind === 'ready' && <>
      <section className="data-section" aria-labelledby="release-identity-heading">
        <h2 id="release-identity-heading">{t('Release publicada', 'Published release')}</h2>
        <dl className="home-stats">
          <div><dt>{t('Versión', 'Version')}</dt><dd>{meta.dataset_tag ? tag(meta.dataset_version) : <code>{meta.dataset_version}</code>}</dd></div>
          <div><dt>{t('Verificación', 'Verification')}</dt><dd>{meta.release_verified === true ? t('Verificada', 'Verified') : t('Sin verificar', 'Not verified')}</dd></div>
          <div><dt>{t('Certificación jurídica', 'Legal certification')}</dt><dd>{meta.legal_certification?.status === 'certified' ? t('Certificada', 'Certified') : t('No certificada', 'Not certified')}</dd></div>
          <div><dt>{t('Validación estructural', 'Structural validation')}</dt><dd>{meta.structural_valid === true ? t('Válida', 'Valid') : t('No válida', 'Not valid')}</dd></div>
          <div><dt>{t('Esquema', 'Schema')}</dt><dd><code>{meta.schema_version ?? '—'}</code></dd></div>
          <div><dt>{t('Archivos en el manifiesto', 'Files in the manifest')}</dt><dd>{manifest?.files ? number(Object.keys(manifest.files).length) : t('Manifiesto no disponible', 'Manifest unavailable')}</dd></div>
          <div><dt>{t('Generado', 'Generated')}</dt><dd>{manifest?.generated_at ? <time dateTime={manifest.generated_at}>{manifest.generated_at.slice(0, 10)}</time> : '—'}</dd></div>
        </dl>
      </section>

      <section className="data-section" aria-labelledby="release-audit-heading">
        <h2 id="release-audit-heading">{t('Auditoría de artefactos', 'Artifact audit')}</h2>
        <p role="status" data-verdict={verdict}>{verdict === 'verified'
          ? t('Todos los controles evaluables pasaron.', 'Every check that could be evaluated passed.')
          : verdict === 'empty'
            ? t('No hay una comparación publicada para esta release; no se muestran cifras de cambios.', 'No comparison is published for this release; no change figures are shown.')
            : t(`${failed.length} control(es) fallaron: las cifras de cambios no se muestran hasta que los artefactos sean consistentes.`, `${failed.length} check(s) failed: change figures are withheld until the artifacts are consistent.`)}</p>
        {state.index?.reason && <p>{t('Motivo declarado por el índice:', 'Reason declared by the index:')} <q>{state.index.reason}</q></p>}
        <div className="data-table-wrap"><table className="data-table">
          <caption>{t('Controles de integridad evaluados en el navegador', 'Integrity checks evaluated in the browser')}</caption>
          <thead><tr><th scope="col">{t('Control', 'Check')}</th><th scope="col">{t('Resultado', 'Result')}</th></tr></thead>
          <tbody>{checks.map((check) => <tr key={check.id} data-check={check.id} data-status={check.status}>
            <th scope="row">{pick(CHECK_LABELS[check.id] || [check.id, check.id])}</th>
            <td>{pick(STATUS_LABELS[check.status])}</td>
          </tr>)}</tbody>
        </table></div>
      </section>

      {entry && summary && <>
        <section className="data-section" aria-labelledby="release-pair-heading">
          <h2 id="release-pair-heading">{t('Comparación publicada', 'Published comparison')}</h2>
          <p>{t('Anterior', 'Previous')} {tag(entry.from)} <span aria-hidden="true">→</span> {t('Posterior', 'Later')} {tag(entry.to)}</p>
          <section className="stat-tiles" aria-label={t('Resumen de cambios', 'Change summary')}>
            <article className="metric-tile metric-tile--data"><strong>{number(summary.total)}</strong><span>{t('Cambios en total', 'Total changes')}</span></article>
            <article className="metric-tile metric-tile--explore"><strong>{number(summary.byKind.data)}</strong><span>{t('Cambios de datos (registro existente)', 'Data changes (existing record)')}</span></article>
            <article className="metric-tile metric-tile--learn"><strong>{number(summary.byKind.coverage)}</strong><span>{t('Cambios de cobertura (altas y bajas)', 'Coverage changes (added and removed)')}</span></article>
            {summary.rows && <article className="metric-tile metric-tile--trust"><strong>{summary.rows.delta > 0 ? '+' : ''}{number(summary.rows.delta)}</strong><span>{t(`Registros comparados: ${number(summary.rows.from)} → ${number(summary.rows.to)}`, `Records compared: ${number(summary.rows.from)} → ${number(summary.rows.to)}`)}</span></article>}
          </section>
          {summary.total === 0 && <p>{t('Las dos releases verificadas no difieren en los registros arancelarios comparados.', 'The two verified releases do not differ in the tariff records compared.')}</p>}
        </section>

        {summary.total > 0 && <section className="data-section" aria-labelledby="release-breakdown-heading">
          <h2 id="release-breakdown-heading">{t('Desglose de cambios', 'Change breakdown')}</h2>
          <CountTable caption={t('Cambios por tipo, contados en el reporte', 'Changes by type, counted in the report')} head={[t('Tipo', 'Type'), t('Clase', 'Kind'), t('Cambios', 'Changes')]}
            rows={Object.keys(RELEASE_DIFF_EVENTS).filter((id) => summary.byEvent[id]).map((id) => [id, pick(RELEASE_DIFF_EVENTS[id]), EVENT_KIND[id] === 'coverage' ? t('Cobertura', 'Coverage') : t('Datos', 'Data'), number(summary.byEvent[id])])}/>
          {Object.keys(summary.byLevel).length > 0 && <CountTable caption={t('Cambios por nivel de la jerarquía', 'Changes by hierarchy level')} head={[t('Nivel', 'Level'), t('Cambios', 'Changes')]}
            rows={LEVELS.filter((level) => summary.byLevel[level]).map((level) => [level, pick(LEVEL_LABELS[level]), number(summary.byLevel[level])])}/>}
          <CountTable caption={t('Capítulos con más cambios (máximo 10)', 'Chapters with the most changes (top 10)')} head={[t('Capítulo', 'Chapter'), t('Cambios', 'Changes')]}
            rows={summary.byChapter.slice(0, 10).map(({ chapter, count }) => [chapter, <Link key={chapter} to={`/app/record/${chapter}`}>{chapter}</Link>, number(count)])}/>
          <p><Link to="/data">{t('Revisar cada cambio, con valores antes y después', 'Review every change, with before and after values')}</Link></p>
        </section>}

        <section className="data-section" aria-labelledby="release-coverage-heading">
          <h2 id="release-coverage-heading">{t('Cobertura y procedencia', 'Coverage and provenance')}</h2>
          <CountTable caption={t('Tablas auxiliares comparadas', 'Auxiliary tables compared')} head={[t('Tabla', 'Table'), t('Estado', 'Status'), t('Cambios', 'Changes')]}
            rows={summary.auxiliary.map(({ table, status, changes, reason }) => [table, pick(AUXILIARY_LABELS[table] || [table, table]), status === 'compared' ? t('Comparada', 'Compared') : `${t('No comparada', 'Not compared')}${reason ? ` (${reason})` : ''}`, status === 'compared' ? number(changes) : '—'])}/>
          <CountTable caption={t('Procedencia de cada release comparada', 'Provenance of each compared release')} head={[t('Lado', 'Side'), t('Versión', 'Version'), t('Verificada', 'Verified'), t('Digest de GitHub', 'GitHub digest')]}
            rows={summary.provenance.map(({ side, version, verified, digest }) => [side, side === 'from' ? t('Anterior', 'Previous') : t('Posterior', 'Later'), version ?? '—', verified ? t('Sí', 'Yes') : t('No', 'No'), digest ?? '—'])}/>
        </section>
      </>}

      <aside className="example-note">
        <h2>{t('Comparar otro par de releases', 'Compare another pair of releases')}</h2>
        <p>{t('El sitio publica solo la comparación entre la release actual y la inmediata anterior. Para cualquier otro par, verifica ambas releases localmente con la CLI:', 'The site publishes only the comparison between the current release and the one right before it. For any other pair, verify both releases locally with the CLI:')}</p>
        <pre><code>arancel-mx data diff --from data-YYYY.MM.DD --to data-YYYY.MM.DD --format json</code></pre>
        <p><a href={`${base}/manifest.json`}>{t('Abrir manifiesto', 'Open manifest')}</a>{state.kind === 'ready' && entry && <> · <a href={`${base}/${entry.path}`}>{t('Abrir reporte JSON', 'Open JSON report')}</a></>} · <a href={`${base}/diffs/index.json`}>{t('Abrir índice de comparaciones', 'Open comparison index')}</a></p>
      </aside>
    </>}
  </>;
}
