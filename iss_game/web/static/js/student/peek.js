// The card that appears when you point at a row in the Modules table or the Parts Yard: a picture and the details.
import {$, esc, pageData as D} from "../common.js";
import {price, versusBase} from "./panels.js";
import {defs, partSvg} from "./parts.js";

let view = null, shown = null;      // shown: {module: 3} or {part: "9"}

// The drawings point at the factory floor's gradients, which may not be on the page, so the card carries its own.
const picture = (x, y, w, h, body, id = "peek-") => `<svg viewBox="${x - 4} ${y - 4} ${w + 8} ${h + 8}" style="aspect-ratio:${w + 8}/${h + 8}">${defs(id)}${body.replaceAll("url(#p-", "url(#" + id)}</svg>`;

export function modulePicture(i, id) {
  const slots = D.blueprints[i], x = Math.min(...slots.map(s => s.x)), y = Math.min(...slots.map(s => s.y));
  const right = Math.max(...slots.map(s => s.x + s.w)), bottom = Math.max(...slots.map(s => s.y + s.h));
  return picture(x, y, right - x, bottom - y, slots.map(s => partSvg(s.part, s.x, s.y, "")).join(""), id);
}

function moduleCard(i) {
  const m = D.modules[i], t = view.team;
  const built = i < t.stage ? "Launched" : t.assembled.includes(i) ? "Assembled" : t.building === i ? "On the factory floor" : "";
  const rows = Object.entries(m.parts).map(([p, n]) => {
    const own = t.inventory[p] || 0, short = n - own;
    const status = built ? "" : short <= 0 ? `<td class="good">✔ have ${n}</td>` :
      `<td class="bad">need ${short} more</td><td>${price(view, p)} cr each${t.part_avail[p] > view.year ? `, from year ${t.part_avail[p]}` : ""}</td>`;
    return `<tr><td>#${esc(p)}</td><td>${esc(D.parts[p][2])} ×${n}</td>${status}</tr>`;
  }).join("");
  return modulePicture(i) +
    `<b>${i + 1}. ${esc(m.name)}</b><div class="muted">${built || `Launch cost ${t.launch_cost[i]} cr`}</div><table>${rows}</table>`;
}

// Price by year, with the base price as a dashed line. The last point is this year's.
function priceChart(p) {
  const past = view.finance?.price_history[p]; if (!past || view.phase !== "playing" || view.team.finished) return "";
  const prices = [...past, view.team.part_cost[p]], base = view.team.base_cost[p], last = prices.length;
  if (last < 2) return `<div class="muted">Prices start to move in year 2.</div>`;
  const W = 376, H = 130, L = 30, R = 44, T = 12, B = 22, low = Math.min(base, ...prices) * .95, high = Math.max(base, ...prices) * 1.05;
  const x = i => L + (W - L - R) * i / (last - 1), y = c => T + (H - T - B) * (high - c) / (high - low), step = Math.ceil(last / 8);
  const text = (tx, ty, s, cls = "") => `<text class="axis ${cls}" x="${tx}" y="${ty}">${s}</text>`;
  const clear = Math.abs(y(prices[last - 1]) - y(base)) > 13;           // the two labels on the right would overlap
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" style="aspect-ratio:${W}/${H}" role="img" aria-label="Price of part ${p} by year">
    <path d="M${L} ${y(high)}V${H - B}H${W - R}" class="frame"/>${text(L - 5, T + 3, high.toFixed(1), "end")}${text(L - 5, H - B - 3, low.toFixed(1), "end")}
    ${prices.map((_, i) => i % step ? "" : text(x(i), H - B + 11, (i ? "" : "Yr ") + (i + 1))).join("")}
    <path class="base" d="M${L} ${y(base)}H${W - R}"/>${clear ? text(W - R + 7, y(base), "base", "start") : ""}
    <path class="price" d="M${prices.map((c, i) => `${x(i).toFixed(1)} ${y(c).toFixed(1)}`).join("L")}"/>
    <circle class="now" cx="${x(last - 1)}" cy="${y(prices[last - 1])}" r="4.5"/>${text(W - R + 7, y(prices[last - 1]), prices[last - 1], "start strong")}</svg>${price(view, p) === view.team.part_cost[p] ? "" : `<div class="muted">The chart shows ${esc(D.suppliers.standard.name)}'s price.</div>`}`;
}

function partCard(p) {
  const [, w, h] = D.shapes[p], [color, , name] = D.parts[p], t = view.team;
  const used = D.modules.map((m, i) => [m, i]).filter(([m]) => m.parts[p]).map(([m, i]) => `<span class="${i < t.stage || t.assembled.includes(i) || t.building === i ? "used" : ""}">${i + 1}. ${esc(m.short)} ×${m.parts[p]}</span>`);
  return picture(0, 0, w, h, partSvg(p, 0, 0, "")) + `<b>#${esc(p)} ${esc(name)}</b>
    <div class="muted">${esc(color)} · <b>${price(view, p)} cr</b> (base ${t.base_cost[p]}, ${versusBase(view, p)})${t.part_avail[p] > view.year ? ` · from year ${t.part_avail[p]}` : ""} · you own ${t.inventory[p] || 0}</div><div>Used in: ${used.join(", ")}</div>${priceChart(p)}`;
}

function hide() { shown = null; $("peek").classList.add("hidden"); }
function show(row) {
  shown = row.dataset.row !== undefined ? {module: +row.dataset.row} : {part: row.dataset.part};
  refresh();
}
function refresh() {
  if (!shown || !view) return;
  $("peek").innerHTML = shown.part ? partCard(shown.part) : moduleCard(shown.module);
  $("peek").classList.remove("hidden");
}
// Beside the pointer, but always fully on screen and never under the pointer.
function moveTo(x, y) {
  const {offsetWidth: w, offsetHeight: h} = $("peek");
  $("peek").style.left = Math.max(8, x + 20 + w > innerWidth - 8 ? x - 20 - w : x + 20) + "px";
  $("peek").style.top = Math.max(8, Math.min(y - 30, innerHeight - h - 8)) + "px";
}

export function renderPeek(v) { view = v; refresh(); }      // keeps an open card up to date

export function setupPeek() {
  const rowOf = e => e.target.closest?.("tr[data-row],tr[data-part]");
  for (const table of [$("mods"), $("parts")]) {
    table.addEventListener("pointerover", e => { const row = rowOf(e); if (row) { show(row); moveTo(e.clientX, e.clientY); } else hide(); });
    table.addEventListener("pointermove", e => { if (shown) moveTo(e.clientX, e.clientY); });
    table.addEventListener("pointerleave", e => { if (e.pointerType === "mouse") hide(); });      // a tap keeps it open
    table.addEventListener("focusin", e => { const row = rowOf(e); if (row && e.target.matches(":focus-visible")) { show(row); const b = e.target.getBoundingClientRect(); moveTo(b.right, b.top); } });
    table.addEventListener("focusout", hide);
  }
  document.addEventListener("pointerdown", e => { if (!e.target.closest?.("#mods,#parts")) hide(); });
  addEventListener("scroll", hide, {passive: true});
}
