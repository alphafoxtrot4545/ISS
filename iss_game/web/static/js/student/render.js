// Draws the game page from the latest server view. One function per panel.
import {$, esc, eventHtml, pageData as D, placeLabel, setFeed, setHtml} from "../common.js";
import {ROLES} from "../roles.js";
import {renderBoard} from "./boardroom.js";
import {renderDebug} from "./debug.js";
import {renderFactory} from "./factory.js";
import {renderLiftoff} from "./liftoff.js";
import {renderPeek} from "./peek.js";
import {renderIss} from "./station.js";
import {price, versusBase, renderEngineer, renderFinance, renderRoles} from "./panels.js";

export const state = {view: null};
let finalShown = false;

export function render(v) {
  state.view = v;
  renderDebug(v);
  renderHeader(v);
  renderStation(v.team);
  renderModules(v);
  renderParts(v);
  renderPeek(v);
  renderLiftoff(v);
  renderStandings(v);
  renderFeeds(v);
  renderRoles(v);
  renderFactory(v);
  renderEngineer(v);
  renderFinance(v);
  renderBoard(v);
  const sign = v.phase === "playing" && v.engineer?.review;
  $("ceoalert").classList.toggle("hidden", !(v.ceo && v.ceo.dilemma) && !sign);
  $("ceoalert").textContent = sign ? "✍️ The CEO needs your signature" : "🏛️ Boardroom decision needed";
  if (v.phase !== "over") finalShown = false;   // a new game has started since the last results
  else if (!finalShown) { finalShown = true; $("finaltext").textContent = v.final_report || ""; $("final").classList.remove("hidden"); }
}

function renderHeader(v) {
  const t = v.team, playing = v.phase === "playing", yr = v.year;
  $("year").textContent = v.phase === "lobby" ? "Lobby: waiting for the instructor to start" : v.phase === "over" ? "GAME OVER" : "Year " + yr;
  const togo = v.last_year - yr;      // counts down once a team has finished, or when the last years are near
  $("lastyear").classList.toggle("hidden", !playing || t.finished || !v.closing && togo > 5);
  $("lastyear").textContent = togo > 0 ? `🏁 Game ends after year ${v.last_year} (${togo} more after this)` : "🏁 This is the final year!";
  $("credits").textContent = "Credits: " + t.credits;
  $("launches").textContent = `Launches left: ${t.launches_left} of ${t.launches_allowed}`;
  $("dice").textContent = playing ? `🎲 ${{start: "starting funds", steady: "guaranteed funding", roll: "budget roll " + t.roll}[t.funding]} (+${t.budget} cr)` : "";
  const ev = $("event"), show = t.finished || playing;
  ev.classList.toggle("hidden", !show); ev.className = show ? "event " + (t.finished ? "good" : t.event ? t.event.tone : "neutral") : "hidden";
  if (show) setHtml(ev, t.finished ? `<span class="ic">🎉</span><div><b>STATION COMPLETE in year ${t.finish_year}!</b><span>Your team finished #${t.rank}.</span></div>` :
    t.event ? `<!--${yr}-->` + eventHtml(t.event) : `<span class="ic">🚀</span><div><small>Year 1</small><b>The race begins</b><span>Every team starts with ${D.startingCredits} credits. Global events start next year.</span></div>`);
  $("news").classList.toggle("hidden", !show);
  if (show) { renderIss(t.stage); renderLaunched(v); }
  $("members").innerHTML = `<b>Team ${esc(t.name)}</b>: ` + t.members.map(m => esc(m.name) + (m.roles.length ? ` (${m.roles.map(r => ROLES[r].name).join(", ")})` : "") +
    (m.online ? "" : " <i>[offline]</i>") + (m.name === v.me.name ? " ← you" : "")).join(", ") +
    (t.members.length < D.minTeam ? ` <span style="color:var(--red)">(teams need at least ${D.minTeam} players)</span>` : "");
  renderDone(v);
}

// The year moves on once every online player on every team is done.
function renderDone(v) {
  const t = v.team, me = v.me, playing = v.phase === "playing" && !t.finished, eb = $("endyear");
  const done = t.done.includes(me.name), others = t.waiting_for.filter(n => n !== me.name);
  const counts = me.roles.length || !t.members.some(m => m.online && m.roles.length);     // spectators don't hold up the year
  eb.classList.toggle("hidden", !counts);
  const left = playing && !done ? me.todo : [];
  eb.disabled = !playing || left.length > 0;
  eb.textContent = done ? "✔ Done (click to undo)" : playing ? `I'm done with Year ${v.year}` : "Done";
  const ready = playing && !done && counts && !left.length;       // nothing left to decide
  eb.className = "go" + (done ? " finished" : "") + (ready ? " ready" : "") + (counts ? "" : " hidden");
  const who = n => { const r = t.members.find(m => m.name === n)?.roles[0]; return esc(n) + (r ? ` (${ROLES[r].name})` : ""); };
  const teams = v.leaderboard.filter(l => l.team !== t.name && !l.finished && l.online && !l.done).map(l => esc(l.team));
  $("endwrap").classList.toggle("tip", playing && !!counts);
  setHtml($("endtip"), left.length ? `<b>Before you can finish Year ${v.year}:</b><ul>${left.map(x => `<li>☐ ${esc(x[0].toUpperCase() + x.slice(1))}</li>`).join("")}</ul>` :
    done ? `<b>✔ You're done with Year ${v.year}.</b><p>${others.length ? `Waiting for ${others.map(who).join(", ")}.` : "Waiting for the other teams."} Click to undo.</p>` :
    `<b>✅ Nothing left that you must do.</b><p>Click to finish Year ${v.year}.${me.roles.includes("ceo") ? " Embezzling, donating and sabotage are optional." : ""}</p>`);
  $("waiting").className = left.length ? "todo" : ready ? "todo ready" : playing && (done || !counts) ? "" : "hidden";
  if (left.length) { $("waiting").textContent = `👉 Still to decide: ${left.join("; ")}`; return; }
  if (ready) { $("waiting").textContent = `✅ Nothing left to decide. Press “I'm done with Year ${v.year}” when you're ready.`; return; }
  $("waiting").innerHTML = others.length ? `⏳ Waiting for ${others.map(who).join(", ")}` : `⏳ Your team is done. Waiting for ${teams.length > 4 ? teams.length + " other teams" : teams.join(", ") || "the next year"}`;
}

// Every team by modules launched. Finished teams come first, in the order they finished; other ties share a place.
function renderLaunched(v) {
  const key = r => r.finished ? 1000 - r.rank : r.stage, list = $("launched").querySelector("ol");
  const rows = [...v.leaderboard].sort((a, b) => key(b) - key(a) || a.team.localeCompare(b.team));
  const html = rows.map(r => {
    const place = 1 + rows.filter(x => key(x) > key(r)).length, mine = r.team === v.team.name;
    return `<li class="${mine ? "mine" : ""} ${r.finished ? "fin" : ""}"><span class="pl">${place}</span><span class="nm" title="${esc(r.team)}">${esc(r.team)}${mine ? " (you)" : ""}</span>
      <span class="bar"><i style="width:${100 * r.stage / D.stages}%"></i></span><b>${r.finished ? `🏁 yr ${r.finish_year}` : `${r.stage}/${D.stages}`}</b><span class="muted" title="Team score: half from finishing place, half from places in each role">${v.phase === "lobby" ? "" : r.score + " pts"}</span></li>`;
  }).join("");
  if (list.dataset.html === html) return;       // don't undo the reader's scrolling
  list.dataset.html = list.innerHTML = html;
  const mine = list.querySelector(".mine");
  if (mine) list.scrollTop = mine.offsetTop - list.clientHeight / 2;
}

function renderStation(t) {
  $("station").innerHTML = D.modules.map((m, i) => {
    const c = i < t.stage ? "done" : t.assembled.includes(i) ? "asm" : i === t.stage ? "next" : "";
    return `<div class="${c}" title="${esc(m.name)}">${i + 1}. ${esc(m.short)}</div>`;
  }).join("");
}

function renderModules(v) {
  const t = v.team, playing = v.phase === "playing", yr = v.year;
  const inv = t.inventory, my = new Set(v.me.roles);
  let h = "<tr><th>#</th><th>Module</th><th class=c>Parts</th><th class=c>Launch cr</th><th>Action</th></tr>";
  D.modules.forEach((m, i) => {
    const need = Object.values(m.parts).reduce((a, b) => a + b, 0);
    const have = Object.entries(m.parts).reduce((a, [p, n]) => a + Math.min(inv[p] || 0, n), 0);
    let cls = "", action = "";
    if (i < t.stage) { cls = "launched"; action = "✔ Launched"; }
    else if (t.assembled.includes(i)) {
      cls = "ready";
      if (i !== t.stage) action = `Assembled, waits for #${t.stage + 1}`;
      else if (!t.launches_left) action = "Ready (no launches left)";
      else action = my.has("engineer") ? button("launch", i, "🚀 LAUNCH", "go") : "Ready to launch";
      if (my.has("engineer")) {
        const found = v.engineer.inspected[i], risk = found && found.fit + found.parts;
        if (!found) action += " " + button("inspect", i, "Inspect");
        else if (risk) action += " " + button("send_back", i, `Send back (+${risk}%)`);
      }
      if (my.has("factory") && v.factory.risks[i]) action += ` <span class="bad">🔒 ${v.factory.risks[i]}% hidden risk</span>`;
    } else if (t.building === i) {
      cls = "ready"; action = "🏭 On the factory floor";
    } else {
      if (i === t.stage) cls = "nextup";
      const missing = Object.entries(m.parts).filter(([p, n]) => (inv[p] || 0) < n);
      const late = missing.filter(([p]) => t.part_avail[p] > yr).map(([p]) => t.part_avail[p]);
      if (!missing.length) action = my.has("factory") && t.building == null && !v.factory.built ? button("start_build", i, "Build", "primary") : "Parts ready";
      else if (late.length && playing) action = `<span class=muted>Parts avail. year ${Math.max(...late)}</span>`;
      else { const cost = missing.reduce((a, [p, n]) => a + (n - (inv[p] || 0)) * price(v, p), 0).toFixed(1).replace(".0", "");
        action = my.has("finance") ? v.finance.choices.supplier ? button("buy_module", i, `Buy missing (${cost} cr)`) : "Choose a supplier first" : `Needs parts (${cost} cr)`; }
    }
    if ((!playing || t.finished) && i >= t.stage) action = t.assembled.includes(i) ? "Assembled" : "-";
    h += `<tr class="${cls}" data-row="${i}"><td>${i + 1}</td><td>${esc(m.name)}</td>
      <td class=c>${i < t.stage ? "-" : t.assembled.includes(i) || t.building === i ? need + "/" + need : have + "/" + need}</td><td class=c>${t.launch_cost[i]}</td><td>${action}</td></tr>`;
  });
  $("mods").innerHTML = h;
}

const button = (action, i, label, cls = "") => `<button class="small ${cls}" data-a="${action}" data-m="${i}">${label}</button>`;

function renderParts(v) {
  $("yard").classList.toggle("hidden", !v.finance); $("grid").classList.toggle("noyard", !v.finance);     // only finance buys
  const t = v.team, inv = t.inventory, playing = v.phase === "playing", yr = v.year;
  const needTot = {};
  D.modules.forEach((m, i) => { if (i >= t.stage && !t.assembled.includes(i) && t.building !== i) for (const [p, n] of Object.entries(m.parts)) needTot[p] = (needTot[p] || 0) + n; });
  let h = "<tr><th>Part</th><th>Description</th><th>Color</th><th class=c>Cost</th><th class=c title='Price against base price'>vs base</th><th class=c>Avail</th><th class=c>Own</th><th class=c>Need</th><th></th></tr>";
  for (const p of D.partOrder) {
    const [color, , desc] = D.parts[p], own = inv[p] || 0, need = Math.max(0, (needTot[p] || 0) - own), av = t.part_avail[p];
    const na = av > yr;
    h += `<tr class="${na ? "na" : need ? "need" : ""}" data-part="${esc(p)}"><td>#${esc(p)}</td><td>${esc(desc)}</td><td>${esc(color)}</td>
      <td class=c>${price(v, p)}</td><td class=c>${versusBase(v, p)}</td><td class=c>${av}</td><td class=c>${own}</td><td class=c>${need}</td>
      <td>${v.me.roles.includes("finance") ? `<button class="small" data-buy="${esc(p)}" ${na || !playing || t.finished || !v.finance.choices.supplier ? "disabled" : ""}>Buy</button>` : ""}</td></tr>`;
  }
  $("parts").innerHTML = h;
}

// The four role rankings, one in each quarter of the box.
function renderStandings(v) {
  setHtml($("quads"), Object.entries(ROLES).map(([id, r]) => `<section class="${v.me.roles.includes(id) ? "me" : ""}"><h4>${r.icon} ${r.name} <span class="muted">${r.scored}</span></h4>
    <div class="scroll"><table>${v.standings[id].map(s => `<tr class="${s.team === v.team.name ? "mine" : ""}"><td class="pl">${s.ai ? "AI" : placeLabel(s.place)}</td>
      <td>${s.ai ? "" : `<b>${esc(s.name)}</b> `}<span class="muted">${esc(s.team)}</span>${s.finished ? " 🏁" : ""}</td><td class="sc">${r.score(s.score)}</td></tr>`).join("")}</table></div></section>`).join(""));
}

function renderFeeds(v) {
  const t = v.team;
  setFeed($("t-log"), t.log); setFeed($("chatfeed"), t.chat); setFeed($("t-news"), v.news);
  $("years").innerHTML = "<tr>" + D.columns.map(c => `<th>${esc(c)}</th>`).join("") + "</tr>" + t.year_rows.map(r =>
    `<tr><td>${r.year}</td><td>${r.start}</td><td>${r.budget}</td><td>${r.spent}</td><td>${r.adj}</td><td>${r.end}</td><td>${r.allowed}</td><td>${r.made}</td><td>${r.parts}</td><td>${esc(r.assembled.join(", ") || "-")}</td><td>${r.stage}</td></tr>`).join("");
}
