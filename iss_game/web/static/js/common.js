// Helpers shared by the student and instructor pages.
export const pageData = JSON.parse(document.getElementById("page-data").textContent);
export const $ = id => document.getElementById(id);
export const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export const money = x => "$" + Number(x).toFixed(1) + "M";
export const ordinal = n => n + (["th", "st", "nd", "rd"][(n % 100 - 20) % 10] || ["th", "st", "nd", "rd"][n % 100] || "th");
export const placeLabel = n => (["", "🥇 ", "🥈 ", "🥉 "][n] || "") + ordinal(n);

let statusTimer = null;
export function toast(msg, err) {
  const s = $("status"); s.textContent = msg; s.className = err ? "err" : "";
  clearTimeout(statusTimer); statusTimer = setTimeout(() => s.classList.add("hidden"), err ? 5000 : 2500);
}

// Update a scrolling log, staying at the bottom unless the reader has scrolled up.
export function setFeed(el, lines) {
  const atBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 30;
  const txt = lines.join("\n");
  if (el.textContent !== txt) { el.textContent = txt; if (atBottom || !el.dataset.init) el.scrollTop = el.scrollHeight; el.dataset.init = 1; }
}

export async function postJson(url, obj) {
  const res = await fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(obj)});
  return res.json();
}

// Connect a tab bar to panels with ids "t-<name>".
export function setupTabs(onShow) {
  const buttons = [...document.querySelectorAll("#tabs button")];
  $("tabs").addEventListener("click", e => {
    const b = e.target.closest("button[data-t]"); if (!b) return;
    for (const x of buttons) {
      x.classList.toggle("on", x === b);
      $("t-" + x.dataset.t).classList.toggle("hidden", x !== b);
    }
    if (onShow) onShow(b.dataset.t);
  });
}

// Milliseconds deadline for a server-reported number of seconds, and its "m:ss" display.
export const deadlineFrom = secs => secs != null ? Date.now() + secs * 1000 : null;
export function clockText(deadline) {
  const s = Math.max(0, Math.round((deadline - Date.now()) / 1000));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

// Replace an element's HTML only when it changed, keeping keyboard focus on the same control (matched by data-key).
const drawn = new WeakMap();
export function setHtml(el, html) {
  if (drawn.get(el) === html) return;
  const key = el.contains(document.activeElement) ? document.activeElement.dataset.key : null;
  drawn.set(el, html); el.innerHTML = html;
  if (key) el.querySelector(`[data-key="${key}"]`)?.focus();
}

// A big box the player clicks to choose something. "on" marks the option in force now.
export const choice = ({key, icon, title, text, on, cls = "", off, attrs = ""}) =>
  `<button class="choice ${cls} ${on ? "on" : ""}" data-key="${key}" ${attrs} ${on === undefined ? "" : `aria-pressed="${!!on}"`} ${off ? "disabled" : ""}>
    <span class="ic">${icon}</span><b>${title}</b><span>${text}</span></button>`;

const TONES = {good: ["🎉", "Good news"], bad: ["🚨", "Setback"], neutral: ["🛰️", "All quiet"]};
export const eventHtml = e => `<span class="ic">${TONES[e.tone][0]}</span><div><small>🌍 Global event: every team gets it · ${TONES[e.tone][1]}</small>
  <b>${esc(e.title)}</b><span>${esc(e.text)}</span></div>`;
