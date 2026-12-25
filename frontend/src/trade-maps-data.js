// The maps page's geometry and figures ship as separate JSON files. App.jsx starts these downloads
// alongside the page's code, so they run in parallel instead of inside one large JS chunk.
import stateGeometryUrl from './state-map.json?url';
import statesDataUrl from './trade-maps-states.json?url';
import worldDataUrl from './trade-maps-world.json?url';
import worldGeometryUrl from './world-map.json?url';

let pending;

const fetchJson = (url) => fetch(url).then((response) => {
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return response.json();
});

export function loadTradeMapsData() {
  pending ??= Promise.all([stateGeometryUrl, statesDataUrl, worldDataUrl, worldGeometryUrl].map(fetchJson))
    .then(([stateGeometry, statesData, worldData, worldGeometry]) => ({ stateGeometry, statesData, worldData, worldGeometry }))
    .catch((error) => { pending = undefined; throw error; });
  return pending;
}
