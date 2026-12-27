// Drawings of the parts, based on NASA photos of the real hardware: white panelled hulls with berthing rings, amber solar
// blankets on a mast, gold foil, hatches with yellow rims. Each part has a silhouette (its exact edge, also used for the
// outline on the blueprint) and details drawn inside it.
import {esc, pageData as D} from "../common.js";

const INK = "#26323a", ACCENT = {Black: "#37474f", Yellow: "#f9b916", Gray: "#90a4ae", Green: "#2e9e55", Blue: "#1e78d2", White: "#ffffff", "Blue/Gray": "#6f86c2"};

// Gradients and patterns. "id" keeps two drawings on one page from sharing (and breaking) each other's.
export const defs = id => {
  const grad = (name, stops, attrs = 'x1="0" y1="0" x2="0" y2="1"') => `<linearGradient id="${id}${name}" ${attrs}>${stops.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join("")}</linearGradient>`;
  return `<defs>${grad("hull", [[0, "#c9d1d7"], [.18, "#ffffff"], [.5, "#e4e9ed"], [.82, "#aab5bd"], [1, "#7c8993"]])}
    ${grad("ring", [[0, "#6d7a84"], [.3, "#b9c4cb"], [1, "#3d4951"]])}${grad("gold", [[0, "#fff0b8"], [.35, "#e9b949"], [.6, "#c98d1f"], [1, "#8a5a0c"]])}
    ${grad("sun", [[0, "#e39a3c"], [.5, "#b9651b"], [1, "#8d430f"]])}${grad("glass", [[0, "#16324a"], [.6, "#2d6d9c"], [1, "#9fd4f2"]], 'x1="0" y1="0" x2="1" y2="1"')}
    ${grad("steel", [[0, "#f5f7f8"], [.5, "#c3ccd2"], [1, "#87939b"]])}${grad("wall", [[0, "#cfd8de"], [1, "#eef2f4"]])}
    <radialGradient id="${id}ball" cx=".38" cy=".3" r=".8"><stop offset="0" stop-color="#fff"/><stop offset=".55" stop-color="#cdd5da"/><stop offset="1" stop-color="#74818a"/></radialGradient>
    <pattern id="${id}cells" width="9" height="8" patternUnits="userSpaceOnUse"><path d="M0 0H9M0 0V8" stroke="#5d2a08" stroke-width=".9"/><path d="M0 4H9" stroke="#e8ab5c" stroke-width=".4"/></pattern></defs>`;
};
const g = name => `url(#p-${name})`;
const line = (d, color = INK, width = 1, extra = "") => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" ${extra}/>`;
const shape = (d, fill, color = INK, width = .9) => `<path d="${d}" fill="${fill}" stroke="${color}" stroke-width="${width}" stroke-linejoin="round"/>`;
const rect = (x, y, w, h, fill, rx = 1, color = INK, width = .8) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${fill}" stroke="${color}" stroke-width="${width}"/>`;
const disc = (x, y, r, fill, color = INK, width = .8) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${color}" stroke-width="${width}"/>`;
const range = (n, f) => Array.from({length: n}, (_, i) => f(i)).join("");
const rivets = (x0, x1, y, n) => range(n, i => `<circle cx="${x0 + (x1 - x0) * i / (n - 1)}" cy="${y}" r=".7" fill="#6b7881"/>`);

// ------------------------------------------------------------- silhouettes
const petals = (at, w, h) => "M" + Array.from({length: 72}, (_, i) => {      // a docking ring with guide petals
  const a = i * 5, r = at.some(p => Math.abs((a - p + 540) % 360 - 180) < 22) ? .5 : .42;
  return `${(w / 2 + Math.cos(a * Math.PI / 180) * r * w).toFixed(1)} ${(h / 2 + Math.sin(a * Math.PI / 180) * r * h).toFixed(1)}`;
}).join("L") + "Z";
const hullEdge = (w, h) => `M0 ${h * .17}H7L17 0H${w - 17}L${w - 7} ${h * .17}H${w}V${h * .83}H${w - 7}L${w - 17} ${h}H17L7 ${h * .83}H0Z`;
const trussEdge = (w, h) => `M0 0H9V5H${w - 9}V0H${w}V${h}H${w - 9}V${h - 5}H9V${h}H0Z`;
const solarEdge = (w, h) => `M0 ${h / 2 - 8}H9V0H${w - 9}V${h / 2 - 8}H${w}V${h / 2 + 8}H${w - 9}V${h}H9V${h / 2 + 8}H0Z`;
const plateEdge = (w, h, tab) => `M3 0H${w - 3}L${w} 3V${h - 3}L${w - 3} ${h}H${w * (.5 + tab)}V${h - 3}H${w * (.5 - tab)}V${h}H3L0 ${h - 3}V3Z`;
const aFrame = (w, h) => `M${w * .3} 0H${w * .7}L${w} ${h}H${w * .78}L${w * .6} ${h * .5}H${w * .4}L${w * .22} ${h}H0Z`;
const aFrameDown = (w, h) => `M${w * .3} ${h}H${w * .7}L${w} 0H${w * .78}L${w * .6} ${h * .5}H${w * .4}L${w * .22} 0H0Z`;
const EDGES = {
  "6": trussEdge, "7": trussEdge, "10": solarEdge, "11": solarEdge, "12": solarEdge, "14": solarEdge, "15": solarEdge,
  "5": (w, h) => `M0 8H10L16 0H34L40 8H${w}V32H40L34 ${h}H16L10 32H0Z`,
  "9": () => "M20 0H40V7.1A25 25 0 0 1 52.9 20H60V40H52.9A25 25 0 0 1 40 52.9V60H20V52.9A25 25 0 0 1 7.1 40H0V20H7.1A25 25 0 0 1 20 7.1Z",
  "16": (w, h) => petals([90, 210, 330], w, h), "18": (w, h) => petals([0, 90, 180, 270], w, h),
  "17": (w, h) => plateEdge(w, h, .12), "26": (w, h) => plateEdge(w, h, .3), "28": (w, h) => plateEdge(w, h, .2), "30": (w, h) => plateEdge(w, h, .36), "32": (w, h) => plateEdge(w, h, .08),
  "19": () => "M5 0H11V12H10V66H13L16 72V80H0V72L3 66H6V12H5Z",
  "22": () => "M6 0H10V6H16V10H10V18H16V22H10V30H16V34H10V58L14 62V70H2V62L6 58V34H0V30H6V22H0V18H6V10H0V6H6Z",
  "20": (w, h) => `M0 0H16V4H50V0H70V4H104V0H${w}V${h}H104V14H70V${h}H50V14H16V${h}H0Z`,
  "21": aFrame, "23": aFrameDown, "31": aFrameDown,
  "24": (w, h) => `M0 ${h}V${h - 9}H${w * .25}L${w * .34} 0H${w * .66}L${w * .75} ${h - 9}H${w}V${h}Z`,
  "25": (w, h) => `M0 ${h * .24}A${w / 2} ${h * .24} 0 0 1 ${w} ${h * .24}Q${w * .93} ${h * .8} ${w * .62} ${h * .88}V${h}H${w * .38}V${h * .88}Q${w * .07} ${h * .8} 0 ${h * .24}Z`,
  "27": () => "M20 0H40V8H54L60 14V40L54 46H6L0 40V14L6 8H20Z",
  "29": (w, h) => `M0 0H${w}V7L${w * .78} ${h}H${w * .66}L${w * .5} 9L${w * .34} ${h}H${w * .22}L0 7Z`,
  "33": (w, h) => `M8 6H28V0H42V6H62L${w} 14V${h}H0V14Z`,
};
export const outline = p => { const [, w, h] = D.shapes[p]; return `<path d="${(EDGES[p] || hullEdge)(w, h)}"/>`; };

// ----------------------------------------------------------------- details
const win = (x, y, r) => disc(x, y, r + 1.8, g("steel")) + disc(x, y, r, g("glass")) + line(`M${x - r * .5} ${y - r * .1}L${x} ${y - r * .6}`, "#fff", 1.1);
const hatch = (x, y, r) => disc(x, y, r, "#f2f4f5") + disc(x, y, r - 1.6, "none", "#f2b400", 2.2) + disc(x, y, r * .5, g("steel")) + line(`M${x - r * .32} ${y}H${x + r * .32}M${x} ${y - r * .32}V${y + r * .32}`, INK, 1.3);
const foil = (x, y, w, h) => rect(x, y, w, h, g("gold"), 1.5) + line(range(Math.floor(w / 7), i => `M${x + i * 7 + 3} ${y + 1}l3 ${h / 2 - 1}l-3 ${h / 2 - 1}`), "#8a5a0c", .5);
const grapple = (x, y, r) => disc(x, y, r, "#e8ecee") + line(`M${x} ${y}V${y - r + 1}M${x} ${y}L${x - r * .75} ${y + r * .5}M${x} ${y}L${x + r * .75} ${y + r * .5}`, INK, 1.4) + disc(x, y, r * .25, INK);
const vents = (x, y, w, h) => rect(x, y, w, h, "#aeb9c0") + line(range(Math.floor(h / 3) - 1, i => `M${x + 2} ${y + 3 + i * 3}H${x + w - 2}`), "#4b5a64", .9);
const flag = (x, y) => rect(x, y, 15, 9, "#fff", .5, INK, .5) + line(range(4, i => `M${x} ${y + 1.2 + i * 2.3}h15`), "#c62828", 1) + rect(x, y, 6.5, 5, "#1a3f8b", 0, "#1a3f8b", .2);

const hull = extra => (w, h, accent) => shape(hullEdge(w, h), g("hull"), INK, 1) + rect(0, h * .17, 7, h * .66, g("ring")) + rect(w - 7, h * .17, 7, h * .66, g("ring")) +
  line(`M17 0V${h}M${w - 17} 0V${h}M${w * .5} 1V${h - 1}`, "#98a4ac", .8) + line(`M17 ${h * .3}H${w - 17}M17 ${h * .72}H${w - 17}`, "#b4bec4", .7) +
  rivets(20, w - 20, 3, 14) + rivets(20, w - 20, h - 3, 14) + `<rect x="17" y=".8" width="4" height="${h - 1.6}" fill="${accent}"/>` +
  line(`M${w * .3} 6.5H${w * .7}`, "#d9a514", 1.4) + extra(w, h, h / 2);
const truss = (w, h) => {
  const bays = Math.round((w - 18) / 34), step = (w - 18) / bays, top = 8.5, low = h - 8.5;
  const web = range(bays, i => { const x = 9 + i * step; return i % 2 ? `M${x} ${low}L${x + step} ${top}` : `M${x} ${top}L${x + step} ${low}`; }), posts = range(bays - 1, i => `M${9 + (i + 1) * step} ${top}V${low}`);
  const bay = (i, draw) => draw(9 + i * step + 4, top + 5, step - 8, low - top - 10);
  return shape(trussEdge(w, h), "#46545e", INK, 1) + line(web, "#26323a", 4.6) + line(web, "#eef1f3", 3) + line(posts, "#26323a", 4.2) + line(posts, "#d5dce0", 2.6) +
    bay(1, foil) + bay(bays - 2, vents) + (bays > 9 ? bay(3, vents) + bay(bays - 4, foil) : "") +
    rect(0, 0, 9, h, g("steel")) + rect(w - 9, 0, 9, h, g("steel")) + rect(9, 5, w - 18, 5.5, g("steel")) + rect(9, h - 10.5, w - 18, 5.5, g("steel")) + rivets(14, w - 14, 7.7, bays * 2);
};
const solar = (w, h, accent) => {
  const blanket = y => rect(9, y, w - 18, h / 2 - 5, g("sun"), .5) + `<rect x="9" y="${y}" width="${w - 18}" height="${h / 2 - 5}" fill="${g("cells")}"/>`;
  return shape(solarEdge(w, h), "#f0dcc0", INK, 1) + blanket(.5) + blanket(h / 2 + 4.5) + rect(9, h / 2 - 3, w - 18, 6, g("steel"), 0) +
    line(range(Math.floor((w - 20) / 8), i => `M${11 + i * 8} ${h / 2 - 2.5}l6 5m0 -5l-6 5`), "#66747d", .7) +
    shape(`M${w * .7} .8H${w * .78}L${w * .72} ${h / 2 - 5}H${w * .64}Z`, "rgba(255,255,255,.28)", "none", 0) + rect(0, h / 2 - 8, 9, 16, g("steel")) + rect(w - 9, h / 2 - 8, 9, 16, g("steel")) +
    `<rect x="9" y="0" width="3" height="${h}" fill="${accent}"/><rect x="${w - 12}" y="0" width="3" height="${h}" fill="${accent}"/>`;
};
const dockingRing = at => (w, h, accent) => shape(petals(at, w, h), g("steel"), INK, 1) + disc(w / 2, h / 2, w * .4, accent) + disc(w / 2, h / 2, w * .33, g("ring")) + disc(w / 2, h / 2, w * .25, "#1c262c") +
  range(12, i => { const a = i * Math.PI / 6; return `<circle cx="${w / 2 + Math.cos(a) * w * .365}" cy="${h / 2 + Math.sin(a) * h * .365}" r="1.1" fill="#fff"/>`; });
const plate = (fill, extra, tab) => (w, h, accent) => shape(plateEdge(w, h, tab), fill(accent), INK, 1) + extra(w, h) + rivets(5, w - 5, 2.6, 9);
const bracket = edge => (w, h, accent) => shape(edge(w, h), g("steel"), INK, 1) + (edge === aFrame
  ? rect(w * .33, 2, w * .34, h * .3, accent) + disc(w * .11, h - 4, 1.8, INK) + disc(w * .89, h - 4, 1.8, INK)
  : rect(w * .33, h * .68, w * .34, h * .26, accent) + disc(w * .11, 4, 1.8, INK) + disc(w * .89, 4, 1.8, INK));

const ART = {
  "1": hull((w, h, y) => win(w * .27, y, 8) + flag(w * .69, y - 11) + vents(w * .69, y + 4, 15, 10)),
  "2": hull((w, h, y) => hatch(w * .29, y, 11) + win(w * .72, y, 7)),
  "3": hull((w, h, y) => win(w * .24, y, 5.5) + win(w * .35, y, 5.5) + foil(w * .64, y - 8, 26, 16)),
  "4a": hull((w, h, y) => foil(w * .23, y - 9, 20, 18) + win(w * .75, y, 6)),
  "4b": hull((w, h, y) => grapple(w * .3, y, 7.5) + vents(w * .67, y - 7, 13, 14)),
  "8": hull((w, h, y) => shape(`M${w * .2} ${y + 11}L${w * .24} ${y - 11}H${w * .37}L${w * .41} ${y + 11}Z`, g("steel")) + shape(`M${w * .235} ${y + 7}L${w * .26} ${y - 7}H${w * .35}L${w * .375} ${y + 7}Z`, g("glass")) + line(`M${w * .305} ${y - 7}V${y + 7}`, "#dfe6ea", 1.6) + hatch(w * .73, y, 10)),
  "13": hull((w, h, y) => win(w * .23, y, 9) + flag(w * .62, y - 12) + vents(w * .62, y + 3, 15, 12) + grapple(w * .8, y, 7.5)),
  "6": truss, "7": truss, "10": solar, "11": solar, "12": solar, "14": solar, "15": solar,
  "16": dockingRing([90, 210, 330]), "18": dockingRing([0, 90, 180, 270]),
  "9": () => shape(EDGES["9"](), g("ring"), INK, 1) + disc(30, 30, 24.6, g("ball")) + line("M8 22Q30 30 52 22M8 38Q30 46 52 38", "#98a4ac", .8) + hatch(30, 30, 14) + range(8, i => { const a = i * Math.PI / 4 + .39; return `<circle cx="${30 + Math.cos(a) * 20}" cy="${30 + Math.sin(a) * 20}" r="1.2" fill="#56636c"/>`; }),
  "5": (w, h, accent) => shape(EDGES["5"](w, h), g("steel"), INK, 1) + rect(0, 8, 8, 24, g("ring")) + rect(w - 8, 8, 8, 24, g("ring")) + line("M16 1V39M34 1V39", "#7d8a93", 1) + rect(18, 3, 14, 5, accent) + disc(25, 34, 2.5, "#f2b400"),
  "17": plate(() => "#2f7fcb", (w, h) => line(`M${w * .33} 1V${h - 3}M${w * .66} 1V${h - 3}`, "#164c80", 1.2) + line(`M5 7H${w * .3}M${w * .7} 7H${w - 5}M5 18H${w * .3}M${w * .7} 18H${w - 5}`, "#9ccaf3", 1), .12),
  "26": plate(() => g("steel"), (w, h) => line(`M10 ${h - 6}V${h / 2}H22V${h - 6}M${w - 22} ${h - 6}V${h / 2}H${w - 10}V${h - 6}`, "#d9a514", 1.8), .3),
  "28": plate(() => "#b8c3ca", (w, h) => vents(5, 6, 15, h - 13) + vents(w - 20, 6, 15, h - 13), .2),
  "30": plate(() => g("gold"), (w, h) => line(range(Math.floor(w / 9), i => `M${i * 9 + 4} 5l5 ${h / 2 - 5}l-5 ${h / 2 - 5}`), "#8a5a0c", .7), .36),
  "32": plate(() => "#f3f5f6", (w, h) => line(range(Math.floor((w - 8) / 5), i => `M${6 + i * 5} 5V${h - 4}`), "#a9b5bc", 1), .08),
  "19": (w, h, accent) => shape(EDGES["19"](), g("steel"), INK, 1) + rect(5, 0, 6, 12, "#f2b400") + rect(6, 18, 4, 5, accent) + rect(6, 52, 4, 5, accent) + rect(0, 72, 16, 8, g("ring")),
  "22": (w, h, accent) => shape(EDGES["22"](), g("steel"), INK, 1) + disc(8, 3, 1.8, "#e53935") + rect(6, 48, 4, 6, accent) + rect(2, 62, 12, 8, g("ring")),
  "20": (w, h) => shape(EDGES["20"](w, h), g("steel"), INK, 1) + [0, 50, 104].map((x, i) => rect(x, 0, i === 1 ? 20 : 16, h, "#dfe5e8", 2) + disc(x + (i === 1 ? 10 : 8), h / 2, 5, g("ring"))).join("") + line("M20 6.5H46M74 6.5H100", "#f2b400", 1.6),
  "21": bracket(aFrame), "23": bracket(aFrameDown), "31": bracket(aFrameDown),
  "24": (w, h, accent) => shape(EDGES["24"](w, h), g("steel"), INK, 1) + rect(0, h - 9, w, 9, g("ring")) + rect(w * .36, 3, w * .28, 5, accent) + disc(w * .1, h - 4.5, 1.7, "#fff") + disc(w * .9, h - 4.5, 1.7, "#fff"),
  "25": (w, h) => shape(EDGES["25"](w, h), g("hull"), INK, 1) + `<ellipse cx="${w / 2}" cy="${h * .24}" rx="${w / 2 - .6}" ry="${h * .23}" fill="#efe9dc" stroke="${INK}"/><ellipse cx="${w / 2}" cy="${h * .27}" rx="${w * .34}" ry="${h * .14}" fill="#d9d0bd"/>` +
    line(`M${w * .14} ${h * .24}L${w / 2} ${h * .06}L${w * .86} ${h * .24}M${w / 2} ${h * .06}V${h * .36}`, "#5b6770", 1.4) + disc(w / 2, h * .09, 3, "#f2b400"),
  "27": (w, h, accent) => shape(EDGES["27"](), g("steel"), INK, 1) + rect(20, 0, 20, 8, g("ring")) + rect(5, 13, 50, 28, "#dbe2e6", 3) + `<rect x="5" y="13" width="50" height="4" fill="${accent}"/>` + [[10, 36], [50, 36], [10, 22], [50, 22]].map(([x, y]) => disc(x, y, 2.4, "#f2b400")).join(""),
  "29": (w, h) => shape(EDGES["29"](w, h), g("steel"), INK, 1) + rect(0, 0, w, 6, g("ring")) + line(`M${w * .1} 9L${w * .27} ${h - 3}M${w * .9} 9L${w * .73} ${h - 3}M${w * .45} 11L${w * .32} ${h - 4}M${w * .55} 11L${w * .68} ${h - 4}`, "#7d8a93", 1.2),
  "33": (w, h) => shape(EDGES["33"](w, h), "#f1f4f5", INK, 1) + rect(28, 0, 14, 6, g("ring")) + foil(4, 18, 14, 16) + vents(w - 19, 17, 15, 18) + line(`M0 14H${w}`, "#98a4ac", 1),
};

// One part as SVG: its silhouette, its details and its number, plus the risk once it has been placed loosely.
export function partSvg(p, x, y, attrs, risk) {
  const [, w, h] = D.shapes[p], [color, , name] = D.parts[p];
  return `<g ${attrs} transform="translate(${x} ${y})"><title>#${p} ${esc(name)}</title>${ART[p](w, h, ACCENT[color] || "#90a4ae")}
    ${tag(p, p + (risk ? ` +${risk}%` : ""), risk ? "risky" : "")}</g>`;
}
// A part's number in the middle of the part, or of its empty outline on the blueprint.
export function tag(p, label = p, cls = "") {
  const [, w, h] = D.shapes[p], small = w < 30, lw = label.length * (small ? 5 : 7) + (small ? 3 : 9), lh = small ? 11 : Math.min(16, h - 2);
  return `<rect class="tag ${cls}" x="${(w - lw) / 2}" y="${(h - lh) / 2}" width="${lw}" height="${lh}" rx="${lh / 2}"/><text class="${small ? "small" : ""}" x="${w / 2}" y="${h / 2}">${label}</text>`;
}

// The assembly hall behind the module: a clean room with a steel frame, an overhead crane and a stand under the module.
export function hall(w, h, slots) {
  const left = Math.min(...slots.map(s => s.x)), right = Math.max(...slots.map(s => s.x + s.w)), low = Math.max(...slots.map(s => s.y + s.h)), high = Math.min(...slots.map(s => s.y)), floor = h - 26;
  const person = (x, flip) => `<g transform="translate(${x} ${floor + 10}) scale(${flip ? -1 : 1} 1)"><path d="M-6 0V-20Q-6 -34 0 -34T7 -20V0H2V-13H-1V0Z" fill="#8fc3e6" stroke="${INK}" stroke-width=".9"/><path d="M4 -28L15 -31" stroke="#8fc3e6" stroke-width="4.5" stroke-linecap="round"/><circle cx="16" cy="-31" r="2.2" fill="#e9b48a"/><circle cx="1" cy="-39" r="5" fill="#e9b48a" stroke="${INK}" stroke-width=".8"/><path d="M-4.5 -39A5.5 5.5 0 0 1 6.5 -40Z" fill="#d6ecf8" stroke="${INK}" stroke-width=".7"/></g>`;
  const stand = x => {           // reaches up to whatever part is above it
    const top = Math.min(floor - 8, Math.max(...slots.filter(s => s.x <= x && x <= s.x + s.w).map(s => s.y + s.h), high));
    return line(`M${x} ${top}V${floor + 4}M${x - 14} ${floor + 6}L${x} ${top + 4}L${x + 14} ${floor + 6}`, "#f5b301", 4);
  };
  return `<rect width="${w}" height="${h}" rx="10" fill="${g("wall")}"/>` + line(range(9, i => `M${(i + .5) * w / 9} 16V${floor}`), "#bcc8cf", 2) + line(`M0 90H${w}M0 170H${w}`, "#c6d0d6", 1) +
    `<rect y="${floor}" width="${w}" height="${h - floor}" fill="#a7b4bc"/><rect y="${floor}" width="${w}" height="3" fill="#8796a0"/>` + line(`M20 ${h - 9}H${w - 20}`, "#f5b301", 3, 'stroke-dasharray="16 10"') +
    `<rect y="6" width="${w}" height="9" fill="#f5b301" stroke="${INK}" stroke-width=".8"/>` + rect((left + right) / 2 - 22, 3, 44, 15, "#546570", 2) +
    (high > 40 ? line(`M${(left + right) / 2} 18V${high - 12}M${(left + right) / 2} ${high - 12}q8 2 4 8`, "#37474f", 1.6) : "") +
    (low < floor ? stand(left + (right - left) * .2) + stand(left + (right - left) * .8) : "") + (left > 60 ? person(left / 2 + 6) + person(w - left / 2 - 6, true) : "");
}
