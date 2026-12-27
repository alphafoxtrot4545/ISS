// What each role is called, does and is scored on. Shared by the student and instructor pages.
import {esc, money, placeLabel} from "./common.js";

export const ROLES = {
  ceo: {name: "CEO", short: "CEO", icon: "🏛️", does: "Makes confidential boardroom decisions.", scored: "Personal wealth", score: money},
  factory: {name: "Factory Lead", short: "Factory", icon: "🏭", does: "Assembles modules on the factory floor. Only you see the hidden risk from loose fits and wrong parts.", scored: "Assembly speed", score: x => x + "% of par"},
  engineer: {name: "Chief Engineer", short: "Engineer", icon: "🔧", does: "Decides when to launch, and can inspect modules for hidden faults.", scored: "Reputation", score: x => (x > 0 ? "+" : "") + x},
  finance: {name: "Finance Director", short: "Finance", icon: "💳", does: "Buys all the parts, and invests credits for future income. Only you know who made them, and so how safe they are.", scored: "Savings on parts", score: x => Number(x).toFixed(1) + "%"},
};

export function standingsTable(role, rows, myTeam) {
  const r = ROLES[role];
  return `<tr><th>Place</th><th>${r.name}</th><th>Team</th><th class=c>${r.scored}</th></tr>` + rows.map(s =>
    `<tr class="${s.team === myTeam ? "mine" : ""}"><td>${s.ai ? "AI" : placeLabel(s.place)}</td><td>${esc(s.name)}</td>
      <td>${esc(s.team)}${s.finished ? " 🏁" : ""}</td><td class=c>${r.score(s.score)}</td></tr>`).join("");
}
