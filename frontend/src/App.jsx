import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import { createBrowserRouter, createRoutesFromElements, Link, Outlet, Route, RouterProvider, useLocation } from 'react-router-dom';
import { Analytics } from '@vercel/analytics/react';
import { SpeedInsights } from '@vercel/speed-insights/react';

import { editorialPage, FOOTER_GROUPS, NAV_GROUPS, OFFICIAL_LINKS } from './content.js';
import { CommandPalette, OPEN_SEARCH_EVENT, shortcutLabel } from './command-palette.jsx';
import { LocaleProvider, useLocale } from './locale.jsx';
import { applyPageMeta, DEFAULT_SUMMARY, recordMetaFor } from './page-meta.js';
import { routeMeta } from './marketing-copy.js';
import { STANDALONE_ROUTES } from './routes.js';
import { PAGE_COMPONENTS } from './pages.jsx';
import { loadTradeMapsFigures, loadTradeMapsGeometry } from './trade-maps-data.js';

const GlossaryPage = lazy(() => import('./glossary-page.jsx'));
const DataPage = lazy(() => import('./data-page.jsx'));
const ReleaseAnalyticsPage = lazy(() => import('./release-analytics-page.jsx'));
const LearnPage = lazy(() => import('./learn-page.jsx'));
const TradeAnalyticsPage = lazy(() => import('./trade-analytics-page.jsx'));
// The map's figures and geometry download alongside the page's code (the loader is in the main bundle, so no extra
// round trip); the page waits only for the figures.
const TradeMapsPage = lazy(() => {
  loadTradeMapsGeometry().catch(() => {});
  return Promise.all([import('./trade-maps-page.jsx'), loadTradeMapsFigures()])
    .then(([page, figures]) => { page.setTradeMapsFigures(figures); return page; });
});
const DofChangeDetail = lazy(() => import('./dof-change-detail.jsx'));

// The mark is drawn inline, not as an <img>, so its ink and paper follow the light or dark theme.
function BrandMark() {
  return <svg className="brand-mark" viewBox="-2 0 44 40" aria-hidden="true" focusable="false"><path className="bm-ink-s" d="M13.5 16V12.5a6.5 6.5 0 0 1 13 0V16" fill="none" strokeWidth="4" strokeLinecap="round"/><rect className="bm-ink" x="7" y="14.5" width="26" height="21.5" rx="5"/><path className="bm-green" d="M0.5 19.5 4.5 18v15l-4-1.5Z"/><path className="bm-red" d="M39.5 19.5 35.5 18v15l4-1.5Z"/><path className="bm-paper" d="M13 18.5h9.5l4.5 4.5v10a1.5 1.5 0 0 1-1.5 1.5h-12.5a1.5 1.5 0 0 1-1.5-1.5v-13a1.5 1.5 0 0 1 1.5-1.5Z"/><path className="bm-fold" d="M22.5 18.5v3a1.5 1.5 0 0 0 1.5 1.5h3Z"/><rect className="bm-ink" x="15" y="24" width="7.5" height="2.2" rx="1.1"/><rect className="bm-line" x="15" y="28.2" width="6" height="1.8" rx=".9"/><circle className="bm-check" cx="29.5" cy="31" r="6.2"/><path d="m26.8 31.1 1.9 1.9 3.6-4" fill="none" stroke="#fff" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round"/></svg>;
}

function ThemeToggle() {
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light');
  const { copy } = useLocale();
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('theme', theme);
  }, [theme]);
  return <button className="icon-button" type="button" onClick={() => setTheme((current) => current === 'light' ? 'dark' : 'light')} aria-label={theme === 'light' ? copy.header.themeDark : copy.header.themeLight}><svg className="theme-icon" viewBox="0 0 24 24" aria-hidden="true">{theme === 'light' ? <path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5Z"/> : <><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></>}</svg></button>;
}

function LanguageToggle() {
  const { language, setLanguage, copy } = useLocale();
  return <label className="language-toggle"><span className="sr-only">{copy.header.language}</span><select aria-label={copy.header.language} value={language} onChange={(event) => setLanguage(event.target.value)}><option value="es">ES</option><option value="en">EN</option></select></label>;
}

function useMediaQuery(query) {
  const [matches, setMatches] = useState(() => window.matchMedia(query).matches);
  useEffect(() => {
    const media = window.matchMedia(query);
    const update = () => setMatches(media.matches);
    update();
    media.addEventListener('change', update);
    return () => media.removeEventListener('change', update);
  }, [query]);
  return matches;
}

function NavMenu({ group, pathname }) {
  const { copy } = useLocale();
  const [open, setOpen] = useState(false);
  const rootRef = useRef(null);
  const buttonRef = useRef(null);
  const id = `nav-menu-${group.id}`;
  useEffect(() => setOpen(false), [pathname]);
  useEffect(() => {
    if (!open) return undefined;
    const closeOutside = (event) => { if (!rootRef.current?.contains(event.target)) setOpen(false); };
    const closeWithEscape = (event) => {
      if (event.key !== 'Escape') return;
      setOpen(false);
      buttonRef.current?.focus();
    };
    document.addEventListener('pointerdown', closeOutside);
    document.addEventListener('keydown', closeWithEscape);
    return () => {
      document.removeEventListener('pointerdown', closeOutside);
      document.removeEventListener('keydown', closeWithEscape);
    };
  }, [open]);
  return <div className="nav-menu" ref={rootRef}><button ref={buttonRef} type="button" className={group.items.includes(pathname) ? 'is-active' : ''} aria-expanded={open} aria-controls={id} onClick={() => setOpen((current) => !current)}>{copy.navGroups[group.id]}<span className="nav-menu__chevron" aria-hidden="true"/></button><ul id={id} className="nav-menu__panel" data-open={open}>{group.items.map((href) => <li key={href}><Link to={href} viewTransition className={pathname === href ? 'is-active' : ''} aria-current={pathname === href ? 'page' : undefined}>{copy.navigation[href]}</Link></li>)}</ul></div>;
}

function SiteHeader() {
  const [open, setOpen] = useState(false);
  const toggleRef = useRef(null);
  const location = useLocation();
  const { copy } = useLocale();
  const compact = useMediaQuery('(max-width: 900px)');
  const link = (href, label) => {
    if (STANDALONE_ROUTES.has(href)) return <a key={href} href={href}>{label}</a>;
    const current = location.pathname === href;
    const active = current || (href === '/app' && location.pathname.startsWith('/app/'));
    return <Link key={href} className={active ? 'is-active' : ''} aria-current={current ? 'page' : undefined} to={href} viewTransition>{label}</Link>;
  };
  useEffect(() => setOpen(false), [location.pathname]);
  useEffect(() => {
    const closeWithEscape = (event) => {
      if (event.key !== 'Escape') return;
      setOpen(false);
      toggleRef.current?.focus();
    };
    window.addEventListener('keydown', closeWithEscape);
    return () => window.removeEventListener('keydown', closeWithEscape);
  }, []);
  const groups = compact
    ? <>{NAV_GROUPS.map((group) => group.href ? link(group.href, copy.navGroups[group.id]) : <div className="nav-section" key={group.id}><p className="nav-section__label">{copy.navGroups[group.id]}</p>{group.items.map((href) => link(href, copy.navigation[href]))}</div>)}{link('/records', copy.navigation['/records'])}</>
    : <>{NAV_GROUPS.map((group) => group.href ? link(group.href, copy.navGroups[group.id]) : <NavMenu key={group.id} group={group} pathname={location.pathname}/>)}</>;
  return <><a className="skip-link" href="#main-content">{copy.header.skip}</a><header className="site-header"><div className="site-header__inner"><Link className="brand-lockup" to="/" aria-label="arancel.mx" viewTransition><BrandMark/><span className="brand-word" aria-hidden="true">arancel<i>.</i><b>mx</b></span></Link><button ref={toggleRef} className="nav-toggle" type="button" aria-label={open ? copy.header.close : copy.header.open} aria-expanded={open} aria-controls="site-navigation" onClick={() => setOpen((current) => !current)}><span aria-hidden="true">{open ? '×' : '☰'}</span></button><nav id="site-navigation" className={open ? 'site-nav is-open' : 'site-nav'} aria-label={copy.header.navigation}>{groups}</nav><div className="site-header__actions"><button className="search-trigger" type="button" aria-keyshortcuts="Control+K Meta+K /" onClick={() => window.dispatchEvent(new CustomEvent(OPEN_SEARCH_EVENT))}><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><span className="sr-only">{copy.header.searchVerb} </span><span className="search-trigger__label">{copy.header.search}</span><kbd>{shortcutLabel()}</kbd></button><Link className="records-link" to="/records">{copy.navigation['/records']}</Link><LanguageToggle/><ThemeToggle/><a className="github-link" href={OFFICIAL_LINKS.github} target="_blank" rel="noreferrer">GitHub</a></div></div></header></>;
}
function SiteFooter() {
  const { copy } = useLocale();
  const link = (href) => STANDALONE_ROUTES.has(href) ? <a key={href} href={href}>{copy.navigation[href]}</a> : <Link key={href} to={href}>{copy.navigation[href]}</Link>;
  return <footer className="site-footer"><div className="site-footer__brand"><strong>arancel.mx</strong><p>{copy.footer.description}</p><p className="site-footer__legal">© 2026 arancel-mx · Apache-2.0</p></div>{FOOTER_GROUPS.map((group) => <nav key={group.id} aria-label={`${copy.navGroups[group.id]} · footer`}><p className="site-footer__title">{copy.navGroups[group.id]}</p>{group.items.map(link)}{group.id === 'project' && <><a href={OFFICIAL_LINKS.github} target="_blank" rel="noreferrer">GitHub</a><a href={OFFICIAL_LINKS.pypi} target="_blank" rel="noreferrer">PyPI · latest</a></>}</nav>)}</footer>;
}

function NotFoundPage() {
  return <section className="empty-state"><h1>Page not found</h1><p>The requested public route is not available in this release.</p><Link className="button primary" to="/app">Open explorer</Link></section>;
}

function DeferredGlossaryPage() {
  return <Suspense fallback={<p className="status" role="status">Loading glossary…</p>}><GlossaryPage /></Suspense>;
}

function DeferredLearnPage() {
  return <Suspense fallback={<p className="status" role="status">Cargando la guía…</p>}><LearnPage /></Suspense>;
}

function DeferredTradeAnalyticsPage() {
  return <Suspense fallback={<p className="status" role="status">Cargando análisis…</p>}><TradeAnalyticsPage /></Suspense>;
}

function DeferredTradeMapsPage() {
  return <Suspense fallback={<p className="status" role="status">Cargando mapas…</p>}><TradeMapsPage /></Suspense>;
}

function DeferredDataPage() {
  return <Suspense fallback={<p className="status" role="status">Cargando cifras…</p>}><DataPage /></Suspense>;
}

function DeferredReleaseAnalyticsPage() {
  return <Suspense fallback={<p className="status" role="status">Cargando análisis de releases…</p>}><ReleaseAnalyticsPage /></Suspense>;
}

function DeferredChangeDetail() {
  return <Suspense fallback={<p className="status" role="status">Cargando la publicación…</p>}><DofChangeDetail /></Suspense>;
}

function RoutedPage({ Component }) {
  const location = useLocation();
  const { language, copy } = useLocale();
  useEffect(() => {
    const localizedRoute = ['/', '/app', '/product', '/documentation', '/trust', '/records', '/changes', '/data', '/trade-analytics', '/maps', '/learn', '/release-analytics'].includes(location.pathname) || location.pathname.startsWith('/changes/') || location.pathname.startsWith('/app/record/') || location.pathname.startsWith('/app/chapter/');
    document.documentElement.lang = localizedRoute && language === 'en' ? 'en' : 'es-MX';
    const page = editorialPage(location.pathname, language) || routeMeta(location.pathname, language);
    const record = recordMetaFor(location.pathname);
    applyPageMeta({
      pathname: location.pathname,
      title: record?.title || (location.pathname === '/' ? `${copy.home.title}${copy.home.titleEmphasis}` : page?.title || DEFAULT_SUMMARY),
      summary: record?.summary || page?.description || DEFAULT_SUMMARY,
      locale: language === 'en' && localizedRoute ? 'en_US' : 'es_MX',
    });
  }, [copy.home, language, location.pathname]);
  return <main id="main-content" tabIndex="-1"><Component /></main>;
}

// A data router (rather than <BrowserRouter>) is what lets <Link viewTransition> animate navigation.
function SiteLayout() {
  return <><SiteHeader/><CommandPalette/><Outlet/><SiteFooter/></>;
}

const router = createBrowserRouter(createRoutesFromElements(<Route element={<SiteLayout/>}>{Object.entries(PAGE_COMPONENTS).map(([path, Component]) => <Route key={path} path={path} element={<RoutedPage Component={Component} />} />)}<Route path="/glossary" element={<RoutedPage Component={DeferredGlossaryPage} />}/><Route path="/data" element={<RoutedPage Component={DeferredDataPage} />}/><Route path="/maps" element={<RoutedPage Component={DeferredTradeMapsPage} />}/><Route path="/release-analytics" element={<RoutedPage Component={DeferredReleaseAnalyticsPage} />}/><Route path="/trade-analytics" element={<RoutedPage Component={DeferredTradeAnalyticsPage} />}/><Route path="/learn" element={<RoutedPage Component={DeferredLearnPage} />}/><Route path="/changes/:id" element={<RoutedPage Component={DeferredChangeDetail} />}/><Route path="/product" element={<RoutedPage Component={PAGE_COMPONENTS['/app']} />}/><Route path="/app/chapter/:code" element={<RoutedPage Component={PAGE_COMPONENTS['/app/record/:code']} />}/><Route path="*" element={<RoutedPage Component={NotFoundPage} />}/></Route>));

export function App() {
  return <LocaleProvider><RouterProvider router={router}/><Analytics /><SpeedInsights /></LocaleProvider>;
}
