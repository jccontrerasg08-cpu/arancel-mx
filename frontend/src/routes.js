export const PUBLIC_ROUTES = Object.freeze([
  { path: '/', label: 'Home' },
  { path: '/app', label: 'Explorer' },
  { path: '/product', label: 'Explorer alias' },
  { path: '/app/record/:code', label: 'Verified record' },
  { path: '/chapters', label: 'Chapters' },
  { path: '/changes', label: 'Changes' },
  { path: '/data', label: 'Data figures' },
  { path: '/learn', label: 'Start here' },
  { path: '/moa', label: 'MOA guide' },
  { path: '/moa-guide', label: 'MOA guide alias' },
  { path: '/wiki', label: 'Wiki' },
  { path: '/glossary', label: 'Glossary' },
  { path: '/trade-context', label: 'Trade context' },
  { path: '/trade-analytics', label: 'Trade analytics' },
  { path: '/maps', label: 'Trade maps' },
  { path: '/documentation', label: 'Documentation' },
  { path: '/trust', label: 'Trust' },
  { path: '/records', label: 'My records' },
  { path: '/trade', label: 'Trade desk' },
  { path: '/features', label: 'Product features' },
  { path: '/releases', label: 'Data releases' },
  { path: '/release-analytics', label: 'Release analytics' },
  { path: '/community', label: 'Community' },
]);

// Old addresses that now redirect permanently (vercel.json and the local app) to the page that replaced them.
export const ROUTE_ALIASES = Object.freeze({ '/product': '/app', '/moa-guide': '/moa' });

// The estimator has its own HTML entry point and needs document navigation.
export const STANDALONE_ROUTES = new Set(['/trade']);

// Keys of PAGE_COMPONENTS in pages.jsx, in the same order (checked by tests/e2e/frontend-router-contract.test.mjs).
export const PAGE_PATHS = ['/', '/app', '/app/record/:code', '/chapters', '/changes', '/moa', '/moa-guide', '/wiki', '/trade-context', '/documentation', '/trust', '/records', '/trade', '/features', '/releases', '/community'];
