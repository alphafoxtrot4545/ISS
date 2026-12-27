// Instructor dashboard: controls and the live connection.
import {$, clockText, deadlineFrom, pageData as H, postJson, setupTabs, toast} from "../common.js";
import {render, showReport, state} from "./render.js";

let settingsLoaded = false, deadline = null;

$("url").textContent = H.url; $("minteam").textContent = H.minTeam;
if (H.code) { $("code").textContent = H.code; $("codebox").classList.remove("hidden"); }
if (H.cloud) $("reporttitle").textContent = "Final Results (click Download Results to keep a copy; they are cleared when you start a New Game)";

async function cmd(c, extra) {
  try {
    const r = await postJson("/api/host/cmd", Object.assign({key: H.key, cmd: c}, extra || {}));
    if (r.error) toast(r.error, true); else if (c === "settings") toast("Settings applied.");
    return r;
  } catch (e) { toast("Can't reach the game server. Is the host window still open?", true); }
}
const applySettings = () => cmd("settings", {timer: +$("timer").value || 0, max_years: +$("maxy").value || 66, years_after_first: +$("after").value || 0});

$("newgame").onclick = () => {
  if (confirm("Start a NEW game? This clears every team, score and result. Download the results first if you need them.")) cmd("new_game").then(() => {
    settingsLoaded = false; $("reportbox").classList.add("hidden"); toast("New game ready. Students can join now."); });
};
$("dl").href = "/api/host/report?key=" + encodeURIComponent(H.key);
$("copy").onclick = () => { navigator.clipboard && navigator.clipboard.writeText(H.url); toast("Address copied."); };
$("apply").onclick = () => applySettings();
$("start").onclick = async () => {
  const small = state.view ? state.view.teams.filter(t => t.members.length < H.minTeam).map(t => t.team) : [];
  if (state.view && !state.view.teams.length) return toast("No teams have joined yet.", true);
  if (small.length && !confirm("These teams have fewer than " + H.minTeam + " players: " + small.join(", ") + "\n\nStart anyway?")) return;
  await applySettings();
  cmd("start");
};
$("force").onclick = () => { if (confirm("End the current year for every team now?")) cmd("end_year"); };
$("end").onclick = () => { if (state.view && state.view.phase === "over") return showReport(); if (confirm("End the game now and publish final results to everyone?")) cmd("end_game"); };
setupTabs();
$("teams").addEventListener("change", e => {
  const {team, role} = e.target.dataset; if (!role) return;
  e.target.blur();      // let the table update again
  cmd("set_role", {team, role, player: e.target.value});
});

setInterval(() => {
  if (state.view && state.view.phase === "playing")
    $("phase").textContent = "YEAR " + state.view.year + (deadline != null ? `  ⏱ ${clockText(deadline)}` : "");
}, 500);

const es = new EventSource("/api/host/stream?key=" + encodeURIComponent(H.key));
es.onmessage = e => {
  const v = JSON.parse(e.data);
  if (!settingsLoaded) { $("timer").value = v.timer; $("maxy").value = v.max_years; $("after").value = v.years_after_first; settingsLoaded = true; }
  deadline = deadlineFrom(v.timer_left);
  render(v);
};
es.onerror = () => toast("Lost connection to the game server. Is the host window still open?", true);
