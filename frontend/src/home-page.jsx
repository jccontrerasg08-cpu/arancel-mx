// The home page lives apart from pages.jsx so the first load does not download every other page:
// App imports it directly and loads the rest of PAGE_COMPONENTS on demand.
import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { DATA_BASE } from './data-base.js';
import { useLocale } from './locale.jsx';
import { createStaticApi } from './static-api.js';
import { formatCode, VERIFIED_EXAMPLES } from './verified-examples.js';

const dataClient = createStaticApi({ base: DATA_BASE });
const api = (path, signal) => dataClient.request(path, signal);
const localize = (language, spanish, english) => language === 'en' ? english : spanish;

const HOME_TILE_ICONS = {
  explore: <><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></>,
  learn: <><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5Z"/><path d="M4 21.5V5.5"/><path d="M9 8h7"/></>,
  data: <path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>,
  trust: <><path d="M12 3 4 6v6c0 4.5 3.2 8 8 9 4.8-1 8-4.5 8-9V6Z"/><path d="m9 12 2 2 4-4"/></>,
};

export function usePublicRelease() {
  const [release, setRelease] = useState(null);
  useEffect(() => {
    const controller = new AbortController();
    api('/v1/meta', controller.signal)
      .then(metadata => { if (!controller.signal.aborted) setRelease(metadata || {}); })
      .catch(() => { if (!controller.signal.aborted) setRelease({}); });
    return () => controller.abort();
  }, []);
  return release;
}

export const verifiedRelease = release => release?.release_verified === true && release.structural_valid === true;
export const countLabel = (release, level) => {
  const count = release?.level_counts?.[level];
  return Number.isSafeInteger(count) && count >= 0 ? count.toLocaleString('en-US') : '—';
};

export function HomePage() {
  const [query, setQuery] = useState('');
  const navigate = useNavigate();
  const { copy, language } = useLocale();
  const release = usePublicRelease();
  const dailyCounts = [countLabel(release, 'fraccion8'), countLabel(release, 'nico10')];
  const submit = (event) => {
    event.preventDefault();
    navigate(`/app${query.trim() ? `?q=${encodeURIComponent(query.trim())}` : ''}`);
  };
  return <>
    <section className="home-hero" aria-labelledby="home-title">
      <p className="release-pill" data-testid="release-pill">{verifiedRelease(release) && <span aria-hidden="true"/>}{release?.dataset_version ? `release ${release.dataset_version}` : localize(language, 'Corte sin confirmar', 'Release unconfirmed')}{verifiedRelease(release) && ` · ${copy.home.verified}`}</p>
      <h1 id="home-title">{copy.home.title}<span>{copy.home.titleEmphasis}</span></h1>
      <p className="home-hero__lead">{copy.home.description}</p>
      <form className="hero-search" onSubmit={submit}><label className="sr-only" htmlFor="home-query">{copy.home.searchLabel}</label><div className="inline-form"><input id="home-query" type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder={copy.home.searchPlaceholder}/><button className="button primary" type="submit">{copy.home.submit}</button></div></form>
      <div className="home-chips"><span>{copy.home.tryWith}</span>{VERIFIED_EXAMPLES.map((example) => <Link key={example.code} className="chip" viewTransition to={`/app?q=${encodeURIComponent(formatCode(example.code))}`} title={example.description}>{formatCode(example.code)}</Link>)}</div>
      <dl className="home-stats">{copy.home.metrics.map(([value, label], i) => <div key={label}><dt>{label}</dt><dd>{dailyCounts[i] ?? value}</dd></div>)}</dl>
    </section>
    <section className="home-start" aria-labelledby="home-start-title"><h2 id="home-start-title">{copy.home.startTitle}</h2><div className="home-tiles">{copy.home.tiles.map(([description, href, id]) => <Link key={id} className={`home-tile home-tile--${id}`} to={href} viewTransition><span className="home-tile__badge"><svg viewBox="0 0 24 24" aria-hidden="true">{HOME_TILE_ICONS[id]}</svg><strong>{copy.navGroups[id]}</strong></span><p>{description}</p></Link>)}</div></section>
  </>;
}

