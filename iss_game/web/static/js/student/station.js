// The picture of the team's station in orbit. Each module appears where it belongs once it has been launched; the ones
// still to come are faint.
import {$, pageData as D, setHtml} from "../common.js";
import {defs} from "./parts.js";

const INK = "#1d272d", g = name => `url(#s-${name})`;
const hull = (x, y, w, h, extra = "") => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${Math.min(w, h) * .28}" fill="${g("hull")}" stroke="${INK}"/><path d="M${x + w * .33} ${y + .8}v${h - 1.6}M${x + w * .67} ${y + .8}v${h - 1.6}" stroke="#9aa7af" stroke-width=".8"/>${extra}`;
const pane = (x, y, r = 2.4) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${g("glass")}" stroke="${INK}" stroke-width=".7"/>`;
const truss = (x, w, n = Math.round(w / 9), s = w / n) => `<rect x="${x}" y="68" width="${w}" height="11" fill="#4b5963" stroke="${INK}"/><path d="${Array.from({length: n}, (_, i) => `M${x + i * s} ${i % 2 ? 78 : 69}l${s} ${i % 2 ? -9 : 9}`).join("")}" stroke="#eef1f3" stroke-width="1.6" fill="none"/>`;
const wing = (x, y, h) => `<path d="M${x} ${y}v${h}" stroke="#dfe5e8" stroke-width="2"/>` + [-11, 1.5].map(dx => `<rect x="${x + dx}" y="${y}" width="9.5" height="${h}" fill="${g("sun")}" stroke="${INK}" stroke-width=".8"/><rect x="${x + dx}" y="${y}" width="9.5" height="${h}" fill="${g("cells")}"/>`).join("");
const pair = x => wing(x, 14, 52) + wing(x, 81, 46);

// One drawing per module, in launch order
const PIECES = [
  `<circle cx="210" cy="92" r="11" fill="${g("ball")}" stroke="${INK}"/>${pane(210, 92, 4)}`,
  hull(161, 83, 39, 18, pane(180, 92)),
  hull(220, 83, 42, 18, pane(233, 92) + pane(249, 92)),
  truss(165, 90) + `<path d="M203 79h14v5h-14z" fill="#8996a0" stroke="${INK}"/>`,
  wing(180, 16, 50),
  hull(203, 102, 14, 24, `<path d="M203 126h14l-3 7h-8z" fill="${g("ring")}" stroke="${INK}"/>`),
  truss(255, 95),
  `<path d="M232 68V48" stroke="#dfe5e8" stroke-width="2.4"/><path d="M219 34Q232 58 245 34Z" fill="#f4efe3" stroke="${INK}"/><path d="M226 38L232 26L238 38" stroke="#6b7881" fill="none"/><circle cx="232" cy="26" r="2" fill="#f2b400"/>`,
  truss(70, 95),
  pair(336), pair(84),
  hull(122, 81, 38, 22, `<rect x="130" y="86" width="9" height="12" fill="${g("gold")}" stroke="${INK}" stroke-width=".7"/>` + pane(150, 92)),
  pair(308), pair(112),
  hull(263, 81, 31, 22, pane(272, 92) + `<path d="M280 87h9M280 92h9M280 97h9" stroke="#5c6a73"/>`),
  wing(276, 16, 50),
];
const DRAW_ORDER = [3, 6, 8, 4, 15, 9, 10, 12, 13, 7, 1, 2, 11, 14, 5, 0];
const STARS = Array.from({length: 70}, (_, i) => `<circle cx="${(i * 97) % 640 - 110}" cy="${(i * 53) % 128}" r="${i % 5 ? .6 : 1.1}" fill="#fff" opacity="${i % 3 ? .55 : .95}"/>`).join("");
const SPACE = `<rect x="-110" width="640" height="170" fill="#060d1f"/>${STARS}<circle cx="210" cy="1040" r="900" fill="#1d6fc0" stroke="#8fd0ff" stroke-width="3"/>
  <g fill="#fff" opacity=".75"><ellipse cx="110" cy="158" rx="46" ry="3.4"/><ellipse cx="150" cy="163" rx="40" ry="3"/><ellipse cx="290" cy="156" rx="52" ry="3.2"/><ellipse cx="240" cy="150" rx="22" ry="2"/></g><path d="M176 148q26 -6 44 4q-8 10 -30 9q-18 -4 -14 -13z" fill="#3f9b57"/>`;

export function renderIss(stage) {
  $("iss").setAttribute("aria-label", `Your space station: ${stage} of ${D.stages} modules in orbit`);
  setHtml($("iss"), `<svg viewBox="-110 0 640 170" preserveAspectRatio="xMidYMid slice">${defs("s-")}${SPACE}<g class="float">${
    DRAW_ORDER.map(i => `<g class="${i < stage ? (i === stage - 1 ? "newest" : "") : "ghost"}"><title>${D.modules[i].name}</title>${PIECES[i]}</g>`).join("")}</g></svg>
    <figcaption>${stage ? `Your station: ${stage} of ${D.stages} modules` : "Launch your first module to start your station"}</figcaption>`);
}
