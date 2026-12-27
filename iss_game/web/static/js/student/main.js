// Student page: joining, the live connection and button clicks.
import {$, clockText, deadlineFrom, esc, pageData, setupTabs, toast} from "../common.js";
import {launchSite} from "./map.js";
import {render, state} from "./render.js";
import {afterDone, setupDebug} from "./debug.js";
import {setupFactory} from "./factory.js";
import {setupLiftoff} from "./liftoff.js";
import {setupPanels} from "./panels.js";
import {setupPeek} from "./peek.js";
import {act, post, saveToken, session} from "./session.js";

let es = null, deadline = null;

// ---------------------------------------------------------------- join
async function loadTeams() {
  if (!$("game").classList.contains("hidden")) return;
  try {
    const r = await (await fetch("/api/teams")).json();
    const tl = $("teamlist");
    tl.innerHTML = r.teams.length ? "<span class='muted'>Existing teams: </span>" + r.teams.map(t =>
      `<button class="small" ${t.full ? "disabled" : ""} data-team="${esc(t.name)}">${esc(t.name)} (${t.members})</button>`).join("") : "";
    tl.querySelectorAll("button").forEach(b => b.onclick = () => { $("jteam").value = b.dataset.team; });
    if (r.phase !== "lobby") $("joinerr").textContent = "The game is in progress. You can still join an existing team.";
  } catch (e) {}
}
async function join() {
  $("joinerr").textContent = "";
  const r = await post("/api/join", {name: $("jname").value, team: $("jteam").value, code: $("jcode").value});
  if (r.error) { $("joinerr").textContent = r.error; return; }
  saveToken(r.token); start();
}
$("joinbtn").onclick = join;
if (pageData.needCode) $("codewrap").classList.remove("hidden");
["jname","jteam","jcode"].forEach(id => $(id).addEventListener("keydown", e => { if (e.key === "Enter") join(); }));

session.onReset = msg => {
  if (es) es.close();
  saveToken(null);
  $("final").classList.add("hidden");
  $("game").classList.add("hidden"); $("join").classList.remove("hidden");
  $("joinerr").textContent = msg || "";
};

// --------------------------------------------------------------- stream
function start() {
  $("join").classList.add("hidden"); $("game").classList.remove("hidden");
  $("dl").href = $("dl2").href = "/api/report?token=" + encodeURIComponent(session.token);
  if (es) es.close();
  es = new EventSource("/api/stream?token=" + encodeURIComponent(session.token));
  es.onmessage = e => {
    const v = JSON.parse(e.data);
    deadline = deadlineFrom(v.timer_left);
    if (deadline == null) $("timer").textContent = "";
    render(v);
  };
  es.onerror = async () => {
    toast("Connection lost - reconnecting…", true);
    try {
      const r = await fetch("/api/me?token=" + encodeURIComponent(session.token));
      if (r.status === 401) session.onReset("Your session ended (the instructor started a new game or the server restarted). Please join again.");
    } catch (e) {}
  };
}

$("mods").addEventListener("click", e => {
  const btn = e.target.closest("button[data-a]");
  if (btn) act({type: btn.dataset.a, module: +btn.dataset.m, ...(btn.dataset.a === "launch" && {site: launchSite(state.view)})});
});
$("parts").addEventListener("click", e => {
  const btn = e.target.closest("button[data-buy]");
  if (btn) act({type: "buy", part: btn.dataset.buy, qty: Math.max(1, Math.min(10, parseInt($("qty").value) || 1))});
});
$("ceoalert").onclick = () => $(state.view?.engineer?.review ? "review" : "board").scrollIntoView({behavior: "smooth", block: "center"});
$("endyear").onclick = async () => {
  const v = state.view, on = !v.team.done.includes(v.me.name), r = await act({type: "done", on});
  if (on && !r.error) afterDone(v);
};
$("finalclose").onclick = () => $("final").classList.add("hidden");
setupFactory(); setupDebug(); setupPanels(); setupPeek(); setupLiftoff();
$("roles").addEventListener("click", e => {
  const {claim, release} = e.target.dataset;
  if (claim) act({type: "claim_role", role: claim}); else if (release) act({type: "release_role", role: release});
});
setupTabs(name => { const f = name === "chat" ? $("chatfeed") : $("t-" + name); f.scrollTop = f.scrollHeight; });
function sendChat() { const v = $("chatin").value.trim(); if (v) { act({type: "chat", text: v}); $("chatin").value = ""; } }
$("chatbtn").onclick = sendChat; $("chatin").addEventListener("keydown", e => { if (e.key === "Enter") sendChat(); });
setInterval(() => { if (deadline != null) $("timer").textContent = `⏱ ${clockText(deadline)} left`; }, 500);
setInterval(loadTeams, 3000); loadTeams();
if (session.token) start();
