// The pop-up every team member sees the moment a module launches, good or bad. It never blocks the page: the Factory Lead may be mid-drag.
import {$, esc, pageData as D} from "../common.js";
import {modulePicture} from "./peek.js";

const SHOW_MS = 9000;
const FRESH_SECONDS = 10;       // a page that was asleep or offline doesn't announce anything older
let timer = null, seen = null;

export function renderLiftoff(v) {
  const last = v.team.last_launch, number = last ? last.number : 0;
  const before = seen;
  seen = number;
  if (before === null || number <= before || last.age > FRESH_SECONDS || v.phase !== "playing" && !v.team.finished) return;       // just opened the page, or old news
  const m = D.modules[last.module], site = D.launchSites[last.site], w = last.weather, count = last.stage, done = count === D.stages;
  $("liftofftext").innerHTML = `<h2>${!last.ok ? "💥 Launch failure!" : done ? "🎉 Station complete!" : "🚀 Liftoff!"}</h2>
    <p><b>${esc(m.name)}</b> ${last.ok ? "is in orbit" : "was lost"}.</p>${modulePicture(last.module, "lift-")}
    <p>Launched in year ${last.year} by ${esc(last.by)} from ${esc(site.name)} · ${w.icon} ${esc(w.name.toLowerCase())}</p>
    <div class="track"><i style="width:${100 * count / D.stages}%"></i></div>
    <p><b>${count} of ${D.stages}</b> modules launched · ${last.ok ? `<b class="good">+${D.launchReward} credits</b>` : `the launch cost ${last.cost} credit${last.cost === 1 ? "" : "s"}`}</p>` +
    (last.ok ? "" : `<p><b>Its parts must be bought and built again.</b></p>`);
  const box = $("liftoff"); box.classList.toggle("failed", !last.ok);
  box.classList.add("hidden"); void box.offsetWidth; box.classList.remove("hidden");       // restart the animation
  clearTimeout(timer); timer = setTimeout(close, SHOW_MS);
}

function close() { $("liftoff").classList.add("hidden"); }

export function setupLiftoff() {
  $("liftoffclose").onclick = close;
  document.addEventListener("keydown", e => { if (e.key === "Escape") close(); });
}
