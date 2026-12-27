// The factory floor: drag parts from the bin onto the blueprint. Nothing snaps, and a dropped part can't be moved: the
// server adds risk for a loose fit, and the only fix is to start over. Parts can also be clicked (or chosen with
// Enter) and then placed by clicking a slot.
import {$, choice, esc, pageData as D, setHtml, toast} from "../common.js";
import {defs, hall, outline, partSvg, tag} from "./parts.js";
import {act} from "./session.js";

const GAP = 14, WIDTH = D.board.width;

let build = null, drawnKey = null, onFloor = false;
let selected = null;           // index in the bin of the clicked part
let drag = null;               // {index, node, dx, dy, startX, startY, home, moved}
let redrawAfterDrag = false, clockBase = 0, droppedAt = 0;
let refocus = false;           // return keyboard users to the bin after placing a part

export function renderFactory(v) {
  const f = v.factory;
  $("factory").classList.toggle("hidden", !f || v.phase !== "playing");
  if (!f) return;
  build = f.build;
  clockBase = Date.now();
  if (!build) idle(v);
  const key = JSON.stringify(build && [build.module, build.filled, build.mistakes, build.restarts, build.done]);
  if (key === drawnKey) return;
  if (drag) { redrawAfterDrag = true; return; }      // never pull a part out of someone's hand
  const started = build && !onFloor;
  onFloor = !!build; drawnKey = key; draw();
  if (started) $("factory").scrollIntoView({block: "start"});      // the blueprint and the whole bin in one window
}

// Nothing on the floor: the Factory Lead picks this year's module.
function idle(v) {
  const f = v.factory, off = v.team.finished;
  setHtml($("flooridle"), f.built ? `<p class="muted">✔ This year's module is built. The factory can build one module a year.</p>` :
    !f.buildable.length ? `<p class="muted">You can't build yet: no module has all its parts in stock.</p>` :
    `<p class="ask">Which module will you build this year? You can only build one.</p><div class="choices">` +
      f.buildable.map(i => choice({key: "build" + i, icon: "🛠️", title: esc(D.modules[i].name), off, attrs: `data-build="${i}"`,
        text: `${D.blueprints[i].length} part${D.blueprints[i].length === 1 ? "" : "s"}${i === v.team.stage ? " · next to launch" : ` · launch #${i + 1}`}`})).join("") +
      choice({key: "none", icon: "⏸️", title: "Build nothing", text: "Leave the factory empty this year", on: f.skipped, off, attrs: `data-build="none"`}) + "</div>");
}

function draw() {
  selected = null;
  $("floor").classList.toggle("hidden", !build);
  $("flooridle").classList.toggle("hidden", !!build);
  if (!build) { $("floorinfo").textContent = ""; return; }
  $("floorinfo").innerHTML = `<b>${esc(D.modules[build.module].name)}</b> · par ${build.par}s · <span id="floorclock"></span> · ` +
    `<span class="${build.risk ? "bad" : ""}">Hidden launch risk: <b>${build.risk}%</b> (only you can see this)</span>`;
  showClock();
  const slots = D.blueprints[build.module], bin = layOutBin();
  const bottom = D.board.height;
  $("bench").setAttribute("viewBox", `0 0 ${WIDTH} ${bottom + 34 + bin.height}`);
  $("bench").innerHTML =
    defs("p-") + hall(WIDTH, bottom, slots) + `<rect class="shelf" x="0" y="${bottom + 6}" width="${WIDTH}" height="${bin.height + 26}" rx="8"/>` +
    slots.map((s, i) => {
      const off = build.filled[i], [kind] = D.shapes[s.part], edge = outline(s.part), risk = build.fit_risks[i];
      if (off) return partSvg(s.part, s.x + off[0], s.y + off[1], `class="part placed" data-placed="${i}" role="img"
        aria-label="Part ${s.part} in slot ${i + 1}, ${risk ? `loose, ${risk}% risk` : "perfect fit"}"`, risk) +
        `<g class="target ${risk ? "loose" : "tight"}" transform="translate(${s.x} ${s.y})">${edge}</g>`;
      return `<g class="slot" data-slot="${i}" tabindex="0" role="button" aria-label="Slot ${i + 1}: part ${s.part}, ${kind}, ${s.w} wide by ${s.h} high"
          transform="translate(${s.x} ${s.y})">${edge}${tag(s.part)}</g>`;
    }).join("") +
    `<text class="binlabel" x="4" y="${bottom + 21}">${build.done ? "" : "Parts bin"}${!build.done && build.bin.length > slots.length ? " (includes spare parts from your stock that don't belong in this module)" : ""}</text>` +
    bin.items.map(b => partSvg(b.part, b.x, b.y + bottom + 30,
      `class="part" data-bin="${b.index}" tabindex="0" role="button" aria-label="Part ${b.part}, ${esc(D.parts[b.part][2])}"`)).join("");
  $("ship").className = "choice " + (!build.done ? "hidden" : build.risk ? "warn" : "good");
  $("ship").innerHTML = `<span class="ic">${build.risk ? "⚠️" : "✅"}</span><b>Confirm and ship with ${build.risk}% hidden risk</b>
    <span>${build.risk ? "Only you know. The rocket may be lost at launch." : "A perfect build."} Stops the clock.</span>`;
  $("restart").className = build.done ? "choice" : "";
  $("restart").classList.toggle("hidden", !build.risk);
  $("restart").innerHTML = build.done ? `<span class="ic">🔁</span><b>Start over</b><span>Clears all the risk, but the clock keeps running.</span>` : "Start over (clears all risk, clock keeps running)";
  $("floorask").classList.toggle("hidden", !build.done); $("floorhint").classList.toggle("hidden", build.done);
  if (refocus) { refocus = false; (document.querySelector("#bench [data-bin]") || $(build.done ? "ship" : "bench")).focus(); }
}

// Parts still in the bin, in rows. Each filled slot uses up one part of its kind.
function layOutBin() {
  const used = {};
  for (const i of Object.keys(build.filled)) { const p = D.blueprints[build.module][i].part; used[p] = (used[p] || 0) + 1; }
  let x = 0, y = 0, row = 0; const items = [];
  build.bin.forEach((p, index) => {
    if (used[p]) { used[p]--; return; }
    if (build.done) return;
    const [, w, h] = D.shapes[p];
    if (x && x + w > WIDTH) { x = 0; y += row + GAP; row = 0; }
    items.push({part: p, index, x, y}); x += w + GAP; row = Math.max(row, h);
  });
  return {items, height: y + row + 6};
}

const luck = () => Math.random() * 2 - 1;
const round1 = x => Math.round(x * 10) / 10;

// Returns true if the server accepted the part there. x and y are the part's distance from a perfect fit.
async function place(index, slot, x, y) {
  const scale = $("bench").getScreenCTM().a, px = u => Math.round(u * scale) / scale;      // off by whole screen pixels
  const r = await act({type: "place", slot, part: build.bin[index], dx: round1(px(x)), dy: round1(px(y))}, true);
  if (r.error) { toast(r.error, true); $("bench").classList.add("shake"); setTimeout(() => $("bench").classList.remove("shake"), 400); }
  return !r.error;
}
function select(index) {
  selected = selected === index ? null : index;
  document.querySelectorAll("#bench .part").forEach(n => n.classList.toggle("sel", +n.dataset.bin === selected));
}

function toBench(e) { return new DOMPoint(e.clientX, e.clientY).matrixTransform($("bench").getScreenCTM().inverse()); }
// The open slot whose center is nearest to a part centered at (cx, cy), with the distance between centers.
function nearestSlot(cx, cy) {
  let best = null;
  D.blueprints[build.module].forEach((s, slot) => {
    if (build.filled[slot]) return;
    const x = cx - s.x - s.w / 2, y = cy - s.y - s.h / 2, d = Math.hypot(x, y);
    if (d <= D.fitReach && (!best || d < best.d)) best = {slot, x, y, d};
  });
  return best;
}

export function setupFactory() {
  const bench = $("bench");
  bench.addEventListener("pointerdown", e => {
    const node = e.target.closest("[data-bin]"); if (!node || e.button) return;
    const p = toBench(e), m = node.transform.baseVal.getItem(0).matrix;
    drag = {index: +node.dataset.bin, node, dx: p.x - m.e, dy: p.y - m.f, startX: p.x, startY: p.y, home: node.getAttribute("transform"), moved: false};
    bench.setPointerCapture(e.pointerId);
  });
  // on touch screens, dragging a part must not scroll the page (touching anywhere else still does)
  bench.addEventListener("touchstart", e => { if (e.target.closest("[data-bin]")) e.preventDefault(); }, {passive: false});
  bench.addEventListener("pointermove", e => {
    if (!drag) return;
    const p = toBench(e);
    if (!drag.moved && Math.hypot(p.x - drag.startX, p.y - drag.startY) < 5) return;
    if (!drag.moved) { drag.moved = true; bench.appendChild(drag.node); drag.node.classList.add("dragging"); }
    drag.x = p.x - drag.dx; drag.y = p.y - drag.dy;
    drag.node.setAttribute("transform", `translate(${drag.x} ${drag.y})`);
  });
  const finish = async e => {
    if (!drag) return;
    const d = drag; drag = null;
    droppedAt = d.moved ? Date.now() : 0;
    let kept = false;
    if (e.type === "pointerup" && build) {
      if (!d.moved) select(d.index); else kept = await dropFromBin(d);
    }
    if (d.node.isConnected && d.moved && !drag) {
      if (!kept) d.node.setAttribute("transform", d.home);
      d.node.classList.remove("dragging");
    }
    flushRedraw();
  };
  bench.addEventListener("pointerup", finish);
  bench.addEventListener("pointercancel", finish);
  // dropping a part also fires a click on the slot below it; ignore that one
  bench.addEventListener("click", e => { if (Date.now() - droppedAt < 50) return; const s = slotAt(e.clientX, e.clientY); if (s != null) useSlot(s, toBench(e)); });
  bench.addEventListener("keydown", e => {
    if (e.key !== "Enter" && e.key !== " ") return;
    const p = e.target.closest("[data-bin]"), s = e.target.closest(".slot"); if (!p && !s) return;
    e.preventDefault();
    if (p) select(+p.dataset.bin); else useSlot(+s.dataset.slot, null);
  });
  $("flooridle").addEventListener("click", e => {
    const b = e.target.closest("[data-build]"); if (!b) return;
    act(b.dataset.build === "none" ? {type: "skip_build"} : {type: "start_build", module: +b.dataset.build});
  });
  $("ship").onclick = () => act({type: "ship"});
  $("restart").onclick = () => act({type: "restart"});
  $("putaway").onclick = () => { if (confirm("Put this module away? Its parts go back in stock, and the clock keeps its time.")) act({type: "put_away"}); };
  setInterval(showClock, 500);
}
// Pointer capture sends clicks to the bench itself, so look up what is really under the pointer.
function slotAt(x, y) { const s = document.elementFromPoint(x, y)?.closest?.("#bench .slot"); return s ? +s.dataset.slot : null; }
// Click placing centers the part on the click, so aim still matters. From the keyboard, luck stands in for aim.
function useSlot(slot, point) {
  if (selected == null) return toast("Pick a part from the bin first.");
  const s = D.blueprints[build.module][slot];
  if (point) place(selected, slot, point.x - s.x - s.w / 2, point.y - s.y - s.h / 2); else { refocus = true; place(selected, slot, luck(), luck()); }
}
async function dropFromBin(d) {
  const [, w, h] = D.shapes[build.bin[d.index]], at = nearestSlot(d.x + w / 2, d.y + h / 2);
  if (!at) return false;
  return place(d.index, at.slot, at.x, at.y);
}
function flushRedraw() {
  if (redrawAfterDrag && !drag) { redrawAfterDrag = false; drawnKey = null; draw(); }
}
function showClock() {
  const el = $("floorclock"); if (!build || !el) return;
  const s = build.seconds + (build.running ? (Date.now() - clockBase) / 1000 : 0);
  el.textContent = `⏱ ${Math.round(s)}s`; el.className = s > build.par ? "bad" : "good";
}
