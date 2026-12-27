// The Boardroom panel (CEO decisions).
import {$, choice, esc, money, placeLabel, toast} from "../common.js";
import {act} from "./session.js";

let target = null;     // the team picked for sabotage
let boardKey = null;   // what is on screen; avoids redrawing (and losing the CEO's selection) when nothing changed

export function renderBoard(v) {
  const c = v.ceo, d = c && c.dilemma;
  $("board").classList.toggle("hidden", !c || v.phase !== "playing");
  if (!c) { boardKey = null; return; }
  const key = JSON.stringify([c.proposal, d && d.id, d ? null : c, c.place, c.of, v.year]);
  if (key === boardKey) return; boardKey = key;
  const b = $("boardin");
  const yr = v.year;
  let h = `<div class="wealth">Your wealth: ${money(c.wealth)}</div>
    ${c.place ? `<div style="font-weight:700">CEO standings: ${placeLabel(c.place)} of ${c.of}</div>` : ""}
    <div class=muted>Investigation risk: <b>${esc(c.investigation_risk)}</b> · Quality risk: <b>${esc(c.quality_risk)}</b> · Integrity: <b>${c.integrity >= 0 ? "+" : ""}${c.integrity}</b>${c.integrity_effect ? ` (scandals are <b class="${c.integrity_effect < 0 ? "good" : "bad"}">${Math.abs(c.integrity_effect)}% ${c.integrity_effect < 0 ? "less" : "more"} likely</b>)` : " (honest choices raise it, and make scandals less likely)"}</div>`;
  if (d) {
    h += `<p class="ask">${esc(d.title)}</p><div>${esc(d.text)}</div><div class="choices">` + d.options.map((o, i) =>
      `<label class="choice"><input type="radio" name="opt" value="${i}"><b>${esc(o.label)}</b></label>`).join("") +
      `</div><button class="primary" id="decide">Confirm my decision</button><div id="outlook" aria-live="polite"></div>`;
    b.innerHTML = h;
    const options = [...b.querySelectorAll(".choice")];
    // show the option under the pointer or keyboard focus, otherwise the selected one
    const show = i => {
      if (i < 0) i = options.findIndex(o => o.querySelector("input").checked);
      $("outlook").innerHTML = i < 0 ? `<p class=muted>Point at a choice to see its odds and consequences.</p>` :
        `<b>If you choose “${esc(d.options[i].label)}”:</b><ul>${d.options[i].outlook.map(l => `<li class="${l.tone}">${esc(l.text)}</li>`).join("")}</ul>`;
    };
    options.forEach((o, i) => { o.onmouseenter = () => show(i); o.onmouseleave = () => show(-1); o.onchange = () => show(i); o.querySelector("input").onfocus = () => show(i); });
    show(-1);
    $("decide").onclick = () => {
      const sel = document.querySelector("input[name=opt]:checked");
      if (!sel) return toast("Choose an option first.", true);
      act({type: "decide", id: d.id, option: +sel.value});
    };
  } else {
    if (c.proposal) h += `<p class="ask">⏳ Waiting for your Chief Engineer's signature</p><div>${esc(c.proposal.title)}: you chose <b>${esc(c.proposal.label)}</b>.
      ${esc(c.proposal.engineer)} can sign it or object. You may try to persuade them. Nobody has to wait for this: carry on, or finish your year.</div>`;
    const lr = c.proposal ? null : c.last_result;
    if (lr) h += `<h4>Last decision: ${esc(lr.title)}</h4><div>You chose: ${esc(lr.choice)}${lr.auto ? " <i>(board default; time ran out)</i>" : ""}</div><div class=muted>${esc(lr.result)}${lr.year === yr ? ` <b>This takes effect in year ${yr + 1}.</b>` : ""}</div>`;
    if (!c.proposal) h += `<p class=muted>${v.phase === "playing" ? (lr && lr.year === yr ? "" : "No boardroom matter this year. ") + "Boardroom cards arrive at random, about every other year, at the start of a year." : ""}</p>`;
    const bd = Object.entries(c.breakdown).filter(([, x]) => Math.abs(x) > 0.001).map(([k, x]) => `${esc(k)} ${money(x)}`).join(" · ");
    if (bd) h += `<div class=muted style="font-size:12px">Wealth sources: ${bd}</div>`;
    b.innerHTML = h + (v.team.finished ? "" : moves(v));
    for (const n of b.querySelectorAll("[data-move]")) n.onclick = () => act({type: n.dataset.move, team: target});
    const pick = $("target"); if (pick) pick.onchange = () => { target = pick.value; };
  }
}

// Things the CEO may do in any year. Each click lines up 1 credit for next year.
function moves(v) {
  const m = v.ceo.moves, lines = list => `<ul class="lines">${list.map(l => `<li class="${l.tone}">${esc(l.text)}</li>`).join("")}</ul>`;
  if (!m.targets.includes(target)) target = m.targets[0] || null;
  return `<section class="optional"><p class="ask"><span class="badge">Optional</span> Use your position</p><p><b>You can skip all of this.</b> You never need any of it to finish your year.</p><p class="muted">Each click takes effect at the start of year ${v.year + 1}. You can take ${m.spending_left} more of that year's credits (${m.limit} at most, for yourself and sabotage together).</p>` +
    (m.planned.length ? `<p>📌 <b>Lined up for year ${v.year + 1}:</b> ${m.planned.map(esc).join(", ")}</p>` : "") + `<div class="asks three"><div>` +
    choice({key: "embezzle", icon: "💰", title: "Embezzle 1 credit", text: "From the program to your pocket", off: m.spending_left < 1, attrs: `data-move="embezzle"`}) + lines(m.embezzle) + "</div><div>" +
    choice({key: "donate", icon: "🎁", title: "Donate 1 credit", text: `Pay ${money(m.donation_cost)} of your own money`, off: !m.can_donate, attrs: `data-move="donate"`}) +
    lines([{tone: "bad", text: `You lose ${money(m.donation_cost)} personally`}, {tone: "good", text: "+1 credit for the team next year"}, {tone: "info", text: "Perfectly legal, and your team hears about it"}]) + "</div><div>" +
    choice({key: "sabotage", icon: "🧨", title: "Sabotage a rival", text: `Costs your team ${m.sabotage_cost} credit next year`, off: !target || m.spending_left < m.sabotage_cost, attrs: `data-move="sabotage"`}) +
    (target ? `<label class="target">Target: <select id="target">${m.targets.map(n => `<option ${n === target ? "selected" : ""}>${esc(n)}</option>`).join("")}</select></label>` : `<p class="muted">There is no other team to sabotage.</p>`) +
    lines([{tone: "info", text: "−1 credit from their budget next year"}, {tone: "info", text: "They learn it was sabotage, but not who did it. The final report tells."}]) + "</div></div></section>";
}
