// The debug bar: switches between the team's players and has testing shortcuts. Only shown when the server runs with
// --debug. Switching reloads the page, so nothing one player saw or chose carries over to the next.
import {$, pageData, toast} from "../common.js";
import {ROLES} from "../roles.js";
import {post} from "./session.js";

const TURNS = ["ceo", "finance", "factory", "engineer"];
const open = role => { location.href = "/debug?view=" + role; };

export function renderDebug(v) {
  if (!pageData.debug || !v.me.roles.length) return;
  const at = TURNS.indexOf(v.me.roles[0]), next = TURNS[(at + 1) % TURNS.length];
  $("viewing").innerHTML = `Playing as ${ROLES[TURNS[at]].icon} <b>${ROLES[TURNS[at]].name}</b> (${at + 1} of ${TURNS.length})`;
  $("nextview").textContent = `Next: ${ROLES[next].name} →`;
  $("nextview").dataset.view = next;
}

// Move on by itself when a player is done: to the next one who isn't, or to the CEO when that ends the year.
export function afterDone(v) {
  if (!pageData.debug || !v.me.roles.length) return;
  const at = TURNS.indexOf(v.me.roles[0]), left = [1, 2, 3].map(k => TURNS[(at + k) % TURNS.length]).filter(r => v.team.waiting_for.includes(v.team.roles[r].player));
  open(left[0] || "ceo");
}

export function setupDebug() {
  if (!pageData.debug) return;
  $("debug").classList.remove("hidden");
  $("debug").addEventListener("click", async e => {
    const {cmd, view} = e.target.dataset;
    if (view) open(view);
    if (!cmd) return;
    if (cmd === "new" && !confirm("Start a new debug game? This one is lost.")) return;
    const r = await post("/api/debug", {cmd});
    if (r.error) toast(r.error, true); else if (cmd === "new") open("ceo");
  });
}
