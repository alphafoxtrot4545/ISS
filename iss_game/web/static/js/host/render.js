// Draws the instructor dashboard from the latest server view.
import {$, esc, eventHtml, money, pageData as H, setFeed, setHtml} from "../common.js";
import {ROLES, standingsTable} from "../roles.js";

export const state = {view: null};

export function render(v) {
  const wasOver = state.view && state.view.phase === "over"; state.view = v;
  if (v.phase !== "playing") $("phase").textContent = v.phase === "lobby" ? "LOBBY" : "GAME OVER";
  $("start").disabled = v.phase !== "lobby"; $("force").disabled = v.phase !== "playing";
  $("counts").textContent = `${v.players} players on ${v.teams.length} teams · ${v.online} connected`;
  $("event").className = v.event ? "event " + v.event.tone : "hidden";
  if (v.event) setHtml($("event"), `<!--${v.year}-->` + eventHtml(v.event));
  renderTeams(v);
  $("standings").innerHTML = Object.entries(ROLES).map(([id, r]) => `<div class="card"><h3>${r.icon} ${r.name}: ${r.scored.toLowerCase()}</h3>
    <div class="scroll" style="max-height:300px"><table>${standingsTable(id, v.standings[id])}</table></div></div>`).join("");
  setFeed($("t-news"), v.news); setFeed($("t-ilog"), v.ilog.length ? v.ilog : ["Boardroom decisions will appear here once the game starts."]);
  if (v.phase === "over" && !wasOver) showReport();
}

export function showReport() { $("reportbox").classList.remove("hidden"); $("report").textContent = state.view.final_report || ""; $("reportbox").scrollIntoView({behavior: "smooth"}); }

function renderTeams(v) {
  if (document.activeElement && document.activeElement.closest("#teams select")) return;   // don't close an open menu
  $("teams").innerHTML = "<tr>" + ["Team", "Members", "Roles", "Stage", "Score", "Credits", "Launches", "Status", "CEO wealth", "Integrity", "Exposure", "Defect", "Hidden", "Scandals"]
    .map((c, i) => `<th class="${i > 2 && i !== 7 ? "c" : ""}">${c}</th>`).join("") + "</tr>" +
    v.teams.map(t => `<tr class="${t.finished ? "done" : t.members.length < H.minTeam ? "small-team" : ""}"><td><b>${esc(t.team)}</b></td>
      <td>${t.members.map(m => `<span class="${m.online ? "" : "off"}">${esc(m.name)}</span>`).join(", ")}</td><td>${rolePicker(v, t)}</td>` +
      [`${t.stage}/${H.stages}`, v.phase === "lobby" ? "-" : t.score, t.credits, t.launches].map(x => `<td class=c>${x}</td>`).join("") + `<td>${esc(t.status)}</td>` +
      [money(t.wealth), t.integrity, t.exposure, t.defect, t.hidden_risk, t.scandals].map(x => `<td class=c>${x}</td>`).join("") + "</tr>").join("");
}

function rolePicker(v, t) {
  return `<div class="rolepick">` + Object.entries(ROLES).map(([id, r]) => `<span title="${r.name}">${r.icon}</span>
    <select data-team="${esc(t.team)}" data-role="${id}" aria-label="${r.name} of ${esc(t.team)}"><option value="">${v.phase === "lobby" ? "Open" : "AI"}</option>${
      t.members.map(m => `<option value="${esc(m.name)}" ${t.roles[id] === m.name ? "selected" : ""}>${esc(m.name)}</option>`).join("")}</select>`).join("") + "</div>";
}
