// node scripts/art.mjs: draws the pictures for games that are not on Steam, and the grain tile. Same seed, same picture.
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { deflateSync, crc32 } from "node:zlib";
const out = join(import.meta.dirname, "../public/assets/art"); mkdirSync(out, { recursive: true });
let seed = 2049; const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32), int = (a, b) => Math.floor(a + rnd() * (b - a + 1));
// ---- pictures for the games Steam does not sell: our own scenes, no logo and no art of the game ----
const games = join(import.meta.dirname, "../public/assets/games"), W = 920, H = 430;
const P = (points, fill, more = "") => `<path fill="${fill}" d="M${points.map((p) => p.join(" ")).join("L")}z" ${more}/>`;
const ring = (x, y, r, stroke, width, more = "") => `<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="${stroke}" stroke-width="${width}" ${more}/>`;
const disc = (x, y, r, fill, more = "") => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" ${more}/>`;
const line = (x1, y1, x2, y2, stroke, width, more = "") => `<path d="M${x1} ${y1}L${x2} ${y2}" stroke="${stroke}" stroke-width="${width}" ${more}/>`;
const ridge = (base, rise, step, fill) => { const pts = [[0, H]]; for (let x = 0; x <= W + step; x += step) pts.push([x, base - rnd() * rise]); return P([...pts, [W + 200, H]], fill); };
const spires = (base, rise, wide, fill) => { let out = ""; for (let x = -20; x < W; x += int(wide / 2, wide)) { const w = int(wide / 3, wide), h = int(rise / 3, rise); out += P([[x, H], [x, base - h], [x + w / 2, base - h - w * 1.5], [x + w, base - h], [x + w, H]], fill); } return out; };
const road = (sky, edge) => { let out = P([[0, 235], [W, 235], [W, H], [0, H]], "#0C1115") + P([[430, 235], [490, 235], [860, H], [60, H]], "#1B242B") + line(430, 235, 60, H, edge, 5) + line(490, 235, 860, H, edge, 5); for (let i = 0; i < 6; i++) { const t = (i / 6) ** 2, y = 240 + t * 190, h = 4 + t * 40; out += P([[460 - 1 - t * 5, y], [460 + 1 + t * 5, y], [460 + 2 + t * 8, y + h], [460 - 2 - t * 8, y + h]], "#EDF2F5"); } return sky + out; };
function scene(name, from, to, body) {
  writeFileSync(join(games, `${name}.svg`), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}"><defs><linearGradient id="a" x2=".35" y2="1"><stop stop-color="${from}"/><stop offset="1" stop-color="${to}"/></linearGradient><radialGradient id="g"><stop stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs><path fill="url(#a)" d="M0 0h${W}v${H}H0z"/>${body}</svg>`);
}
// a land of cubes
{ let out = disc(720, 95, 90, "url(#g)") + `<path fill="#F6E7B4" d="M690 65h60v60h-60z"/>`; const S = 46;
  for (let row = 0; row < 5; row++) for (let c = -1; c < 21; c++) { const x = c * S + (row % 2) * S / 2, y = 225 + row * 46 - Math.round(1.6 * Math.sin(c * 0.7 + row) + 1.2 * Math.cos(c * 0.31)) * 23, top = ["#7FB069", "#6FA35A", "#5C8F4B", "#4C7C3F", "#3D6834"][row];
    out += P([[x, y], [x + S / 2, y - 13], [x + S, y], [x + S / 2, y + 13]], top) + P([[x, y], [x + S / 2, y + 13], [x + S / 2, H + 20], [x, H + 20]], "#6B4A32") + P([[x + S, y], [x + S / 2, y + 13], [x + S / 2, H + 20], [x + S, H + 20]], "#523624"); }
  scene("minecraft", "#7FB6D6", "#CFE4EA", out); }
// a sight on two broken planes
scene("Valorant", "#D9483B", "#7A1D22", P([[0, 0], [390, 0], [170, H], [0, H]], "#12181D") + P([[640, 0], [W, 0], [W, H], [820, H]], "#F0E9DC") + P([[520, 0], [600, 0], [780, H], [700, H]], "#B2322D") + ring(460, 215, 118, "#F0E9DC", 6, 'stroke-dasharray="150 35"') + ring(460, 215, 72, "#F0E9DC", 2) + line(460, 60, 460, 160, "#F0E9DC", 8) + line(460, 270, 460, 370, "#F0E9DC", 8) + line(305, 215, 405, 215, "#F0E9DC", 8) + line(515, 215, 615, 215, "#F0E9DC", 8) + disc(460, 215, 7, "#F0E9DC"));
// three lanes between two bases, seen from above
{ let out = ""; for (let i = 0; i < 90; i++) out += disc(int(0, W), int(0, H), int(10, 34), i % 2 ? "#17443F" : "#1D5249", 'opacity=".8"');
  out += `<path d="M150 360V110q0-40 40-40h560M150 360h560q50 0 50-50V70M150 360L760 70" fill="none" stroke="#C9A961" stroke-width="26" stroke-linejoin="round"/><path d="M40 60Q330 170 470 220T900 390" fill="none" stroke="#4FA3B5" stroke-width="30" opacity=".75"/>`;
  for (const [x, y] of [[150, 220], [330, 70], [330, 275], [560, 165], [560, 360], [760, 220]]) out += disc(x, y, 17, "#0F2A2A") + ring(x, y, 17, "#F2DFA6", 4);
  scene("leagueOfLegends", "#123A39", "#0B2226", out + disc(150, 360, 46, "#2E7FB8") + ring(150, 360, 46, "#F2DFA6", 7) + disc(760, 70, 46, "#B8433A") + ring(760, 70, 46, "#F2DFA6", 7)); }
// an island, a glider and the storm around it
scene("fortnite", "#4B6FD0", "#8E5BC9", disc(460, 420, 420, "#A9D3F2", 'opacity=".35"') + P([[0, 0], [150, 0], [95, H], [0, H]], "#5A2F9E", 'opacity=".75"') + P([[770, 0], [W, 0], [W, H], [830, H]], "#5A2F9E", 'opacity=".75"') + P([[190, 330], [330, 250], [410, 285], [520, 205], [620, 290], [735, 335], [640, 400], [300, 405]], "#5E9E57") + P([[190, 330], [300, 405], [640, 400], [735, 335], [600, H + 10], [350, H + 10]], "#7A5640") + P([[520, 205], [565, 243], [530, 252], [500, 240], [478, 238]], "#F2F6F8") + P([[380, 95], [460, 60], [540, 95], [500, 104], [460, 90], [420, 104]], "#FF7A33") + line(420, 104, 456, 150, "#EDF2F5", 3) + line(500, 104, 464, 150, "#EDF2F5", 3) + P([[452, 150], [468, 150], [470, 182], [450, 182]], "#14202B"));
// two roads
scene("Forza Horizon 3", "#F2994A", "#D9574A", road(disc(460, 225, 75, "#FCE3B0") + ridge(215, 80, 70, "#8A3F4A") + ridge(238, 40, 46, "#5C2E3E"), "#F2994A") + P([[395, 350], [412, 312], [508, 312], [525, 350], [530, 385], [390, 385]], "#1F6FA8") + P([[418, 318], [502, 318], [512, 344], [408, 344]], "#0C1115") + P([[396, 356], [424, 356], [424, 366], [396, 366]], "#FF4B3A") + P([[496, 356], [524, 356], [524, 366], [496, 366]], "#FF4B3A"));
scene("NFS The Run", "#22384A", "#0F1A24", road(ridge(210, 150, 110, "#33506A") + ridge(238, 90, 80, "#1C2F3E"), "#C7D3DB") + [0, 1, 2, 3, 4, 5, 6].map((i) => line(460 + (i - 3) * 60, 215 + int(0, 40), 460 + (i - 3) * 260, 420, "#9FD8FF", 3, 'opacity=".35"')).join("") + disc(415, 330, 24, "url(#g)") + disc(505, 330, 24, "url(#g)") + disc(415, 330, 7, "#fff") + disc(505, 330, 7, "#fff"));
// wind over far mountains
scene("Genshin Impact", "#7CC4C9", "#E9E2C4", disc(690, 110, 120, "url(#g)") + ridge(250, 160, 95, "#8DB7B0") + ridge(310, 120, 80, "#5F978D") + ridge(375, 80, 60, "#386B62") + ["M-20 130Q240 40 420 130T760 100T960 150", "M-20 190Q200 110 430 190T960 200", "M200 250Q420 190 560 250T960 260"].map((d) => `<path d="${d}" fill="none" stroke="#fff" stroke-width="5" opacity=".7" stroke-linecap="round"/>`).join("") + P([[250, 95], [300, 78], [350, 95], [300, 88]], "#22413C"));
// a gate on fire
scene("Diablo III", "#5A1712", "#160B0B", disc(460, 260, 260, "#F0642D", 'opacity=".35"') + disc(460, 280, 130, "#FFC46B", 'opacity=".6"') + spires(400, 230, 90, "#22100F") + P([[340, H], [340, 190], [460, 60], [580, 190], [580, H], [530, H], [530, 215], [460, 135], [390, 215], [390, H]], "#0E0707") + Array.from({ length: 40 }, () => disc(int(80, 840), int(30, 400), int(1, 4), "#FFB062")).join(""));
// a red moon over a city of spires
scene("Bloodborne", "#33414D", "#12181E", disc(620, 150, 105, "#B9503F") + disc(600, 140, 105, "#D9765C", 'opacity=".35"') + spires(330, 170, 70, "#222E37") + spires(400, 190, 100, "#0C1115") + P([[200, H], [210, 330], [196, 322], [225, 292], [254, 322], [240, 330], [262, H]], "#050709"));
// one torch in a dark forest
{ let out = P([[250, 370], [W, 60], [W, 420]], "#F3EBC8", 'opacity=".28"') + P([[250, 370], [W, 150], [W, 330]], "#FFF8DC", 'opacity=".4"'); for (let i = 0; i < 26; i++) { const x = int(0, W), w = int(8, 24); out += P([[x, 0], [x + w, 0], [x + w + 6, H], [x - 6, H]], i % 3 ? "#0A1013" : "#131D22"); }
  scene("Alan Wake 2", "#24414A", "#0B1417", out + P([[205, H], [214, 325], [230, 300], [246, 325], [256, H]], "#040607") + disc(250, 370, 10, "#FFF8DC")); }
// a target map
{ let out = ""; for (let y = 0; y < 9; y++) for (let x = 0; x < 13; x++) { const cx = x * 78 + (y % 2) * 39, cy = y * 54; out += `<path d="M${cx} ${cy - 34}l32 17v34l-32 17l-32-17v-34z" fill="${rnd() < 0.16 ? "#E07A2E" : rnd() < 0.3 ? "#2A3237" : "none"}" stroke="#48535A" stroke-width="2" opacity=".9"/>`; }
  scene("callOfDutyBlackOps4", "#1B2227", "#0C1013", out + ring(460, 215, 130, "#F0EDE6", 5, 'stroke-dasharray="90 24"') + ring(460, 215, 60, "#E07A2E", 8) + line(460, 40, 460, 390, "#F0EDE6", 2) + line(285, 215, 635, 215, "#F0EDE6", 2)); }
// grain: 96 x 96 grey noise with alpha, PNG
const N = 96, raw = Buffer.alloc(N * (N * 2 + 1)); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = y * (N * 2 + 1) + 1 + x * 2; raw[i] = rnd() < 0.5 ? 255 : 0; raw[i + 1] = int(0, 5) * 4; }
const chunk = (t, b) => { const n = Buffer.alloc(4); n.writeUInt32BE(b.length); const body = Buffer.concat([Buffer.from(t), b]), c = Buffer.alloc(4); c.writeUInt32BE(crc32(body)); return Buffer.concat([n, body, c]); };
const head = Buffer.alloc(13); head.writeUInt32BE(N, 0); head.writeUInt32BE(N, 4); head[8] = 8; head[9] = 4;
writeFileSync(join(out, "grain.png"), Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", head), chunk("IDAT", deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]));
