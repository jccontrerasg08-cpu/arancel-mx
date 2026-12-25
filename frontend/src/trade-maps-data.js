// The maps page's figures and geometry ship as separate JSON files. App.jsx starts both downloads alongside the
// page's code; the page shows its title and figures as soon as the figures arrive, and the maps once the geometry does.
import stateGeometryUrl from './state-map.json?url';
import statesDataUrl from './trade-maps-states.json?url';
import worldDataUrl from './trade-maps-world.json?url';
import worldGeometryUrl from './world-map.json?url';

const fetchJson = (url) => fetch(url).then((response) => {
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response.json();
});

// One shared download per group; a failed one is forgotten so the next attempt retries it.
function once(load) {
  let pending;
  return () => (pending ??= load().catch((error) => { pending = undefined; throw error; }));
}

export const loadTradeMapsFigures = once(() => fetchJson(worldDataUrl));
export const loadTradeMapsGeometry = once(() => Promise.all([stateGeometryUrl, statesDataUrl, worldGeometryUrl].map(fetchJson))
  .then(([stateGeometry, statesData, worldGeometry]) => ({ stateGeometry, statesData, worldGeometry })));
