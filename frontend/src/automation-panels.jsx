import { useEffect, useState } from 'react';

import { loadDofCandidates, loadWorkflowStatus, REPOSITORY } from './automation-feed.js';

// Local on purpose: importing the DOF helpers here would pull their chunk into the main bundle.
const formatDate = (isoDate, language) => new Date(`${isoDate}T00:00:00Z`).toLocaleDateString(language === 'en' ? 'en-US' : 'es-MX', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });

function useLoad(loader) {
  const [state, setState] = useState({ kind: 'loading' });
  useEffect(() => {
    const controller = new AbortController();
    loader({ signal: controller.signal })
      .then((data) => setState({ kind: 'ready', data }))
      .catch((error) => { if (error?.name !== 'AbortError') setState({ kind: 'error' }); });
    return () => controller.abort();
  }, [loader]);
  return state;
}

function External({ href, children }) {
  return <a href={href} target="_blank" rel="noreferrer">{children} <span aria-hidden="true">↗</span></a>;
}

// DOF publications the daily watch detected that nobody has reviewed yet. They are listed apart from the
// timeline and never counted as changes: a detection is a reason to read the DOF, not a change in force.
export function PendingDofCandidates({ language, inventoryObservedAt }) {
  const t = (spanish, english) => (language === 'en' ? english : spanish);
  const state = useLoad(loadDofCandidates);
  const later = state.kind === 'ready' && inventoryObservedAt ? state.data.filter((item) => item.date > inventoryObservedAt).length : 0;
  return <section className="data-section" aria-labelledby="pending-title" data-testid="dof-pending">
    <h2 id="pending-title">{t('Detectadas, pendientes de revisión', 'Detected, pending review')}</h2>
    <p>{t('La vigilancia diaria del DOF abre un aviso por cada publicación que podría tocar la Tarifa. Hasta que una persona la revisa no forma parte de la línea de tiempo ni de los datos: puede no cambiar nada.', 'The daily DOF watch opens a notice for each publication that might touch the tariff. Until a person reviews it, it is not part of the timeline or the data: it may change nothing.')}</p>
    {state.kind === 'loading' && <p className="status" role="status">{t('Consultando los avisos abiertos…', 'Checking open notices…')}</p>}
    {state.kind === 'error' && <p className="status" role="status">{t('No se pudieron consultar los avisos. ', 'The notices could not be loaded. ')}<External href={`https://github.com/${REPOSITORY}/issues?q=is%3Aopen+label%3Adof-candidate`}>{t('Verlos en GitHub', 'See them on GitHub')}</External></p>}
    {state.kind === 'ready' && <>
      <p className="status" role="status">{state.data.length === 0
        ? t('No hay publicaciones pendientes de revisión.', 'No publications are pending review.')
        : t(`${state.data.length} publicaciones pendientes de revisión.`, `${state.data.length} publications pending review.`)}
      {later > 0 && <> {t(`${later} son posteriores al inventario revisado el ${inventoryObservedAt}.`, `${later} are later than the inventory reviewed on ${inventoryObservedAt}.`)}</>}</p>
      {state.data.length > 0 && <ul className="pending-list">{state.data.map((item) => <li key={item.number}>
        <time dateTime={item.date}>{formatDate(item.date, language)}</time>
        <span>{item.title}</span>
        <span className="pending-links">{item.sidofUrl && <External href={item.sidofUrl}>{t('Nota en el DOF', 'DOF note')}</External>}{item.sidofUrl && ' · '}<External href={item.issueUrl}>{t(`Aviso #${item.number}`, `Notice #${item.number}`)}</External></span>
      </li>)}</ul>}
    </>}
  </section>;
}

const STATE_LABELS = {
  ok: ['Correcto', 'Passing'],
  degraded: ['Incompleto', 'Incomplete'],
  failed: ['Falló', 'Failed'],
  running: ['En curso', 'Running'],
  stale: ['Sin corridas recientes', 'No recent runs'],
  unknown: ['Sin datos', 'No data'],
  unavailable: ['No disponible', 'Unavailable'],
};

// Newest automatic run of each scheduled job. Labels carry the state in words; colour only repeats it.
export function AutomationStatus({ language }) {
  const t = (spanish, english) => (language === 'en' ? english : spanish);
  const state = useLoad(loadWorkflowStatus);
  const attention = state.kind === 'ready' ? state.data.filter((item) => ['failed', 'stale', 'degraded'].includes(item.state)).length : 0;
  const unavailable = state.kind === 'ready' ? state.data.filter((item) => item.state === 'unavailable').length : 0;
  return <section className="legal-history" aria-labelledby="automation-heading" data-testid="automation-status">
    <h2 id="automation-heading">{t('Estado de la automatización', 'Automation status')}</h2>
    <p>{t('Última corrida automática en main de cada tarea: la programada o la que sigue al pipeline de datos (las manuales no cuentan). Es un estado técnico: no certifica los datos ni su vigencia jurídica.', 'Latest automatic run on main of each job: the scheduled one or the one that follows the data pipeline (manual runs do not count). It is a technical status: it does not certify the data or its legal force.')}</p>
    {state.kind === 'loading' && <p className="status" role="status">{t('Consultando las corridas…', 'Checking the runs…')}</p>}
    {state.kind === 'error' && <p className="status" role="status">{t('No se pudo consultar GitHub. ', 'GitHub could not be reached. ')}<External href={`https://github.com/${REPOSITORY}/actions`}>{t('Ver las corridas', 'See the runs')}</External></p>}
    {state.kind === 'ready' && <>
      <p className="status" role="status">{attention > 0
        ? t(`${attention} ${attention === 1 ? 'tarea requiere' : 'tareas requieren'} atención.`, `${attention} ${attention === 1 ? 'job needs' : 'jobs need'} attention.`)
        : unavailable === 0 ? t('Ninguna tarea requiere atención.', 'No job needs attention.') : t('Ninguna de las tareas consultadas requiere atención.', 'None of the jobs checked needs attention.')}
      {unavailable > 0 && <> {t(`${unavailable === 1 ? 'Una tarea no se pudo consultar' : `${unavailable} tareas no se pudieron consultar`}: GitHub limita las consultas anónimas por hora. Vuelve a intentarlo más tarde o `, `${unavailable === 1 ? 'One job could not be checked' : `${unavailable} jobs could not be checked`}: GitHub limits anonymous requests per hour. Try again later or `)}<External href={`https://github.com/${REPOSITORY}/actions`}>{t('consulta las corridas en GitHub', 'see the runs on GitHub')}</External>.</>}</p>
      <ul className="automation-list">{state.data.map((item) => <li key={item.file} data-state={item.state}>
        <span className="automation-state">{t(...STATE_LABELS[item.state])}</span>
        <External href={item.url}>{t(item.es, item.en)}</External>
        <span className="automation-meta">{t(...item.cadence)}{item.state === 'degraded' && <> · {t('terminó, pero el descubrimiento del DOF quedó incompleto', 'finished, but DOF discovery was incomplete')}</>}{item.createdAt && <> · <time dateTime={item.createdAt}>{new Date(item.createdAt).toLocaleString(language === 'en' ? 'en-US' : 'es-MX', { dateStyle: 'medium', timeStyle: 'short' })}</time></>}</span>
      </li>)}</ul>
    </>}
  </section>;
}
