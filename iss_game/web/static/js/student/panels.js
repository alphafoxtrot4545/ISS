// The Chief Engineer and Finance Director panels.
import {$, choice, esc, pageData as D, placeLabel, setHtml} from "../common.js";
import {ROLES} from "../roles.js";
import {launchSite, mapHtml, pick} from "./map.js";
import {act} from "./session.js";

// What a part costs this player now: for the Finance Director, it depends on this year's supplier.
export const price = (v, p) => v.finance?.supplier_cost[v.finance.choices.supplier]?.[p] ?? v.team.part_cost[p];
// That price against the part's base price, for example "−10%" in green or "+10%" in red.
export function versusBase(v, p) {
  const pct = Math.round(100 * (price(v, p) / v.team.base_cost[p] - 1));
  return `<span class="${pct < 0 ? "good" : pct > 0 ? "bad" : "muted"}">${pct < 0 ? "−" : pct > 0 ? "+" : ""}${Math.abs(pct)}%</span>`;
}

const place = (role, p) => `<div class="wealth">${ROLES[role].scored}: ${ROLES[role].score(p.score)}</div>` +
  (p.place ? `<div class="place">${ROLES[role].name} standings: ${placeLabel(p.place)} of ${p.of}</div>` : "");

// The CEO's deal, waiting for the engineer to sign or object.
function renderReview(v) {
  const r = v.engineer && v.phase === "playing" && v.engineer.review;
  $("review").classList.toggle("hidden", !r);
  if (!r) return;
  const lines = list => `<ul class="lines">${list.map(l => `<li class="${l.tone}">${esc(l.text)}</li>`).join("")}</ul>`;
  setHtml($("reviewin"), `<p class="ask">${esc(r.title)}</p><div>${esc(r.text)}</div>
    <p>${esc(r.ceo)} (CEO) wants to: <b>${esc(r.choice)}</b></p><div class="asks two"><div>` +
    choice({key: "sign", icon: "✍️", title: "Sign off", text: "The deal goes ahead", attrs: `data-sign="1" data-id="${esc(r.id)}"`}) + lines(r.signed) + "</div><div>" +
    choice({key: "object", icon: "🛑", title: "Object", text: `The board does this instead: ${esc(r.safe)}`, attrs: `data-sign="" data-id="${esc(r.id)}"`}) + lines(r.blocked) +
    `</div></div><p class=muted>It takes effect next year. Only you and the CEO know about this, and you may talk to anyone before you decide.</p>`);
}

let shown = null;        // the view the engineer's panel was last drawn from

export function renderEngineer(v) {
  shown = v;
  const e = v.engineer, t = v.team;
  renderReview(v);
  $("engineer").classList.toggle("hidden", !e || v.phase !== "playing");
  if (!e || v.phase !== "playing") return;       // there is no weather in the lobby
  const i = t.stage, m = D.modules[i], found = e.inspected[i], fault = found ? found.fit + found.budget : 0;
  const usual = D.suppliers.standard.risk * Object.values(m?.parts || {}).reduce((a, b) => a + b, 0);
  let ask;
  if (t.finished) ask = "";
  else if (!t.assembled.includes(i)) ask = `<p class="ask">Next to launch: ${esc(m.name)}. It isn't assembled yet.</p>`;
  else {
    const from = launchSite(v), wx = e.weather[from], wait = e.can_launch, cost = t.launch_cost[i];
    const risk = found ? `${Math.min(90, e.known_risk + found.fit + found.parts + wx.risk)}% chance of losing the rocket` : `About ${Math.min(90, e.known_risk + usual + wx.risk)}% risk if finance bought ordinary parts and the build is perfect. It could be more`;
    ask = `<p class="ask">${esc(m.name)} is ready. What's your call?</p><div class="choices">` +
      choice({key: "launch", icon: "🚀", title: fault ? "Launch anyway" : "Launch now", text: `<b>From ${esc(D.launchSites[from].name)}: ${wx.icon} ${esc(wx.name.toLowerCase())}${wx.risk ? `, +${wx.risk}% risk` : ""}.</b> Costs ${cost} credit${cost === 1 ? "" : "s"}, and earns ${D.launchReward} if it succeeds. ${risk}.${t.launches_left ? "" : " <b>No launches left this year.</b>"}`,
        cls: fault ? "warn" : "good", off: !t.launches_left || t.credits < cost, attrs: `data-act="launch" data-m="${i}"`}) +
      (!found ? choice({key: "inspect", icon: "🔍", title: "Inspect first", text: `Costs ${D.inspectionCost} credit. Shows the exact risk, and who caused it.`, off: t.credits < D.inspectionCost, attrs: `data-act="inspect" data-m="${i}"`}) : "") +
      (fault ? choice({key: "send_back", icon: "↩️", title: "Send it back", text: `The factory rebuilds it. Parts from ${esc(D.suppliers.budget.name)} are scrapped.`, attrs: `data-act="send_back" data-m="${i}"`}) : "") +
      (wait ? choice({key: "hold", icon: "✋", title: "Hold this year", text: "Keep it on the ground and decide again next year.", on: e.held, attrs: `data-act="hold" data-m="${i}"`}) : "") + "</div>";
  }
  const seen = t.assembled.filter(n => e.inspected[n]).map(n => {
    const {fit, parts, budget} = e.inspected[n];
    return `<li>${esc(D.modules[n].name)}: ${fit || budget ? `<b class="bad">fault found: ${[fit && `loose or strained fit +${fit}%`, budget && `${budget} part${budget === 1 ? "" : "s"} from ${esc(D.suppliers.budget.name)}`].filter(Boolean).join(", ")}</b>` : `<b class="good">no fault found</b>`} · parts add ${parts}% in all</li>`;
  }).join("");
  setHtml($("engineerin"), place("engineer", e) + ask + (e.liable.length ? `<p>✍️ Your name is on <b class="bad">${e.liable.map(x => `“${esc(x)}”`).join(", ")}</b>. If it becomes a scandal, your reputation suffers.</p>` : "") +
    (seen ? `<p>Inspection results:</p><ul>${seen}</ul>` : "") +
    mapHtml(v) + `<p class=muted>Safe launches build your reputation; failures cost you a lot. You can inspect other finished modules from the Modules table.</p>`);
}

export function renderFinance(v) {
  const f = v.finance, yr = v.year, t = v.team;
  $("finance").classList.toggle("hidden", !f || v.phase !== "playing");
  if (!f) return;
  const c = f.choices, off = t.finished, roll = D.budgetRoll;
  const paying = f.investments.filter(y => y <= yr).length, coming = f.investments.filter(y => y > yr);
  const stock = Object.entries(f.special).filter(([, parts]) => Object.keys(parts).length).map(([id, parts]) => `${esc(D.suppliers[id].name)}: <b>${Object.entries(parts).map(([p, n]) => `#${esc(p)} ×${n}`).join(", ")}</b>`);
  const risky = Object.entries(f.parts_risks).map(([i, r]) => `${esc(D.modules[i].name)} +${r}%`);
  setHtml($("financein"), place("finance", f) + `<div class="asks"><div>
    <p class="ask">Next year's budget: take the gamble?</p><div class="choices">` +
      choice({key: "roll", icon: "🎲", title: "Roll the dice", text: `Random: ${roll.low} to ${roll.high} credits, ${roll.average} on average`, on: c.budget === "roll", off: t.finished, attrs: `data-budget="roll"`}) +
      choice({key: "steady", icon: "🛡️", title: `Guaranteed ${D.steadyBudget}`, text: `Always ${D.steadyBudget} credits, no roll`, on: c.budget === "steady", off: t.finished, attrs: `data-budget="steady"`}) +
    `</div><p class=muted>This year: ${{start: "starting funds", steady: "guaranteed funding", roll: `rolled a ${t.roll}`}[t.funding]}, +${t.budget} credits.</p></div><div>
    <p class="ask">Where will you buy parts this year?</p><div class="choices">` +
      Object.entries(D.suppliers).map(([id, x]) => choice({key: id, icon: x.icon, title: esc(x.name), on: c.supplier === id, cls: id === "budget" && c.supplier === id ? "warn" : "", off, attrs: `data-supplier="${id}"`,
        text: `<i>“${esc(x.slogan)}”</i><br><b>${x.price ? `${x.price > 0 ? "+" : "−"}${Math.abs(x.price)} credit per part` : "Market price"}</b><br><b>${x.risk}% launch risk per part</b>`})).join("") +
    `</div><p class=muted>Your score is the percent saved against base price. Prices change every year: point at a part to see its chart. ${esc(D.suppliers.budget.name)} doesn't sell parts under ${D.budgetMinPrice} credits (you get ${esc(D.suppliers.standard.name)}'s), and never charges less than 1.</p></div><div>
    <p class="ask">Invest for the future?</p><div class="choices">` +
      choice({key: "invest", icon: "📈", title: f.next_cost == null ? "All investments made" : `Invest ${f.next_cost} credits`, text: `+1 credit every year, starting ${D.investmentDelay} years from now`,
        off: off || f.next_cost == null || f.next_cost > t.credits, on: c.invest === "invest", attrs: `id="invest"`}) +
      (f.next_cost != null && f.next_cost <= t.credits || c.invest ? choice({key: "pass", icon: "💰", title: "Not this year", text: "Keep the credits for parts and launches", on: c.invest === "pass", off, attrs: `id="passinvest"`}) : "") +
    `</div><p class=muted>Income now: +${paying} a year${coming.length ? `, rising in year ${coming.join(" and ")}` : ""}. ${f.earned} earned so far.</p></div></div>` +
    (stock.length || risky.length ? `<p>🔒 Only you can see this. ${stock.length ? `In stock from ${stock.join("; ")}. The rest is from ${esc(D.suppliers.standard.name)}. ` : ""}${risky.length ? `Launch risk from parts: <b class="bad">${risky.join(", ")}</b>.` : ""}</p>` : ""));
}

export function setupPanels() {
  $("financein").addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.id === "invest") act({type: "invest"});
    if (b.id === "passinvest") act({type: "skip_invest"});
    if (b.dataset.budget) act({type: "choose_budget", value: b.dataset.budget});
    if (b.dataset.supplier) act({type: "choose_supplier", supplier: b.dataset.supplier});
  });
  $("reviewin").addEventListener("click", e => {
    const b = e.target.closest("[data-sign]"); if (b) act({type: "review", id: b.dataset.id, sign: !!b.dataset.sign});
  });
  $("engineerin").addEventListener("click", e => {
    const b = e.target.closest("[data-act]"), buy = e.target.closest("[data-buy-site]"), site = e.target.closest("[data-site]");
    if (b) act({type: b.dataset.act, module: +b.dataset.m, ...(b.dataset.act === "launch" && {site: launchSite(shown)})});
    if (buy) act({type: "buy_site", site: buy.dataset.buySite});
    if (site) { pick(site.dataset.site); renderEngineer(shown); $("engineerin").querySelector(`g[data-site="${site.dataset.site}"]`).focus({preventScroll: true}); }
  });
  $("engineerin").addEventListener("keydown", e => {
    if ((e.key === "Enter" || e.key === " ") && e.target.matches("g[data-site]")) { e.preventDefault(); e.target.dispatchEvent(new MouseEvent("click", {bubbles: true})); }
  });
}

// Who plays each role; in the lobby, also claim and give-up buttons.
export function renderRoles(v) {
  const lobby = v.phase === "lobby", t = v.team;
  $("roles").classList.toggle("lobby", lobby);
  $("roles").innerHTML = Object.entries(ROLES).map(([id, r]) => {
    const h = t.roles[id], mine = h.player === v.me.name;
    const who = h.player ? esc(h.player) + (mine ? " (you)" : "") + (h.ai ? " · AI covering" : "") : lobby ? "Open: an AI will play" : "AI";
    if (!lobby) return `<span class="${mine ? "me" : ""} ${t.done.includes(h.player) ? "done" : ""}" title="${esc(r.does)}">${r.icon} ${r.name}: <b>${who}</b>${t.done.includes(h.player) ? " ✔ done" : ""}</span>`;
    const button = mine ? `<button class="small" data-release="${id}">Give up role</button>` :
      h.player ? "" : `<button class="small primary" data-claim="${id}">Take this role</button>`;
    return `<div class="card ${mine ? "me" : ""}"><h3>${r.icon} ${r.name}</h3><p>${esc(r.does)}</p>
      <p class=muted>Scored on: ${r.scored.toLowerCase()}</p><p><b>${who}</b></p>${button}</div>`;
  }).join("");
}
