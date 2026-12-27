// The Chief Engineer's map of launch sites: their weather, which ones the team has, and where the next rocket leaves from.
import {esc, pageData as D} from "../common.js";

// Outline of the lower 48 states as [longitude, latitude], clockwise from the northwest, then lines for three states
const COAST = [[-124.7,48.4],[-123.1,48.2],[-122.8,49],[-95.2,49],[-95.1,49.4],[-94.6,48.7],[-93,48.6],[-91.5,48.1],[-89.6,48],[-90.8,47.3],[-92,46.7],[-90.8,46.9],[-89.2,46.9],[-88,47.4],[-88.4,46.9],[-87.4,46.5],[-86,46.7],[-84.9,46.7],[-84.4,46.5],[-83.9,46],[-84.7,46],[-86.3,45.9],[-87,45.7],[-87.6,45.1],[-88,44.6],[-87.3,44.9],[-87.5,44.2],[-87.9,43],[-87.8,42.3],[-87.5,41.7],[-86.9,41.7],[-86.3,42.4],[-86.5,43.6],[-86.2,44.7],[-85.6,45],[-85,45.6],[-84.7,45.8],[-83.4,45.2],[-83.4,44.3],[-83.9,43.7],[-82.9,44],[-82.5,43],[-83.1,42.1],[-83.4,41.7],[-82.5,41.4],[-81.2,41.8],[-79.8,42.3],[-78.9,42.9],[-79,43.3],[-77.5,43.3],[-76.3,43.5],[-76.3,44.1],[-75,45],[-71.5,45],[-70.8,45.4],[-70,46.7],[-69.2,47.5],[-68.3,47.4],[-67.8,47.1],[-67.8,45.7],[-67,44.9],[-68.5,44.3],[-70,43.8],[-70.7,43],[-70.9,42.3],[-70.6,42],[-70.2,42.1],[-70,41.7],[-70.7,41.5],[-71.4,41.4],[-72.9,41.2],[-73.7,41],[-72,41],[-73.9,40.6],[-74.1,39.7],[-74.9,38.9],[-75.5,39.5],[-75.1,38.7],[-75.2,38],[-75.9,37.1],[-76,38.2],[-76.4,39.1],[-76.4,38.3],[-76.3,37],[-75.9,36.6],[-75.5,35.3],[-76.5,34.7],[-77.9,33.9],[-79.1,33.3],[-80.5,32.3],[-81.3,31.3],[-81.4,30.7],[-81.3,29.9],[-80.9,29],[-80.5,28.4],[-80,26.8],[-80.2,25.6],[-80.9,25.1],[-81.7,25.9],[-82.2,26.9],[-82.8,27.8],[-82.7,28.9],[-83.9,30],[-85,29.7],[-86.3,30.4],[-87.5,30.3],[-88.1,30.4],[-89.5,30.2],[-89.6,29.7],[-89.1,29.1],[-90.2,29.1],[-91.4,29.5],[-93.8,29.7],[-94.8,29.3],[-95.9,28.6],[-97.2,27.6],[-97.4,26.8],[-97.1,25.9],[-99.1,26.4],[-99.5,27.5],[-100.3,28.3],[-101.4,29.8],[-102.4,29.8],[-103.1,29],[-104.4,29.5],[-104.9,30.6],[-106.6,31.8],[-108.2,31.8],[-108.2,31.3],[-111.1,31.3],[-114.8,32.5],[-117.1,32.5],[-117.3,33.1],[-118.4,33.8],[-119.2,34.1],[-120.5,34.5],[-120.7,35],[-121.9,36.6],[-122.5,37.5],[-123,38],[-123.8,39.3],[-124.4,40.4],[-124.1,41],[-124.2,42],[-124.5,42.8],[-124,44.7],[-123.9,46.2],[-124.7,48.4]];
const BORDERS = [[[-124.2,42],[-120,42],[-120,39],[-114.6,35],[-114.7,32.7]],
  [[-106.6,31.8],[-106.6,32],[-103.1,32],[-103,36.5],[-100,36.5],[-100,34.6],[-97.2,33.9],[-94.5,33.6],[-94,33],[-94,32],[-93.6,31.1],[-93.8,29.7]],
  [[-81.4,30.7],[-82.1,30.4],[-82.2,30.6],[-84.9,30.7],[-85,31],[-87.6,31],[-87.5,30.3]]];

// Albers equal-area projection, the usual one for US maps
const rad = d => d * Math.PI / 180, N = (Math.sin(rad(29.5)) + Math.sin(rad(45.5))) / 2, C = Math.cos(rad(29.5)) ** 2 + 2 * N * Math.sin(rad(29.5));
const rho = lat => Math.sqrt(C - 2 * N * Math.sin(rad(lat))) / N;
const project = ([lon, lat]) => { const a = N * rad(lon + 96); return [290 + 740 * rho(lat) * Math.sin(a), 185 - 740 * (rho(37.5) - rho(lat) * Math.cos(a))]; };
// Long straight edges are split up so that they curve with the map
const path = points => "M" + points.flatMap((p, i) => {
  const q = points[i + 1] || p, n = Math.max(1, Math.ceil(Math.abs(q[0] - p[0]) / 3));
  return Array.from({length: n}, (_, k) => project([p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n]).map(x => x.toFixed(1)).join(" "));
}).join("L");
const LAND = `<path class="land" d="${path(COAST)}Z"/>` + BORDERS.map(b => `<path class="border" d="${path(b)}"/>`).join("");

let picked = null;       // the site the engineer clicked

export const pick = site => { picked = site; };
// Where the next rocket leaves from: the site the engineer picked, or else the open one with the best weather.
export const launchSite = v => v.engineer.open_sites.includes(picked) ? picked : v.engineer.open_sites[0];

export function mapHtml(v) {
  const e = v.engineer, t = v.team, from = launchSite(v), price = D.launchSiteCost, extra = Object.keys(D.launchSites).length - t.sites.length;
  const own = id => t.sites.includes(id), used = id => own(id) && !e.open_sites.includes(id);
  const status = id => !own(id) ? "for sale" : id === from ? "next launch leaves from here" : used(id) ? "already launched this year" : "yours";
  const markers = Object.entries(D.launchSites).map(([id, s]) => {
    const [x, y] = project([s.lon, s.lat]), w = e.weather[id];
    return `<g class="site ${own(id) ? "own" : ""} ${id === from ? "from" : ""} ${id === picked ? "picked" : ""}" data-site="${id}" tabindex="0" role="button" transform="translate(${x.toFixed(1)} ${y.toFixed(1)})"
      aria-label="${esc(s.name)}: ${esc(w.name)}, +${w.risk}% risk, ${status(id)}"><circle r="13"/><text class="mk" y="5">${own(id) ? "🚀" : "+"}</text>
      <text class="lb" x="18" y="-1">${esc(s.name)}</text><text class="wx" x="18" y="13">${w.icon} +${w.risk}%</text></g>`;
  }).join("");
  const cards = Object.entries(D.launchSites).map(([id, s]) => {
    const w = e.weather[id];
    const action = own(id) ? `<span class="${id === from ? "good" : "muted"}">${id === from ? "🚀 Next launch leaves from here" : used(id) ? "✔ Already launched this year" : `<button class="small" data-site="${id}">Launch from here</button>`}</span>` :
      `<button class="small primary" data-buy-site="${id}" ${t.finished || t.credits < price ? "disabled" : ""}>Open for ${price} credits</button>`;
    return `<li class="${id === picked ? "picked" : ""} ${own(id) ? "own" : ""}"><div><b>${esc(s.name)}</b><br><span class="muted">${esc(s.place)}</span></div>
      <div>${w.icon} ${esc(w.name)}<br><b class="${w.risk ? "bad" : "good"}">+${w.risk}% risk</b></div><div>${action}</div></li>`;
  }).join("");
  return `<section class="sites"><p class="ask">Launch sites: ${t.sites.length} of ${Object.keys(D.launchSites).length}${extra ? ` <span class="badge">More are optional</span>` : ""}</p>
    <p class="muted">Each site gives you 1 launch every year. The weather changes every year, is the same for every team, and adds to the risk of losing a rocket launched from there.</p>
    <div class="sitemap"><svg viewBox="0 0 690 375" role="group" aria-label="Map of the United States with launch sites">${LAND}${markers}</svg><ul>${cards}</ul></div></section>`;
}
