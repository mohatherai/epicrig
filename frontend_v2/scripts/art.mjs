// node scripts/art.mjs: draws our own city (three depths) and the grain tile. Same seed, same picture.
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { deflateSync, crc32 } from "node:zlib";
const out = join(import.meta.dirname, "../public/assets/art"); mkdirSync(out, { recursive: true });
let seed = 2049; const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32), int = (a, b) => Math.floor(a + rnd() * (b - a + 1));
const W = 1600, H = 420;
function layer(name, { fill, min, max, low, high, windows, light, masts }) {
  let d = "", glass = "", red = "", x = 0;
  while (x < W) {
    const w = Math.min(int(min, max), W - x), h = int(low, high), top = H - h, cut = int(0, 2) ? 0 : int(8, 22);
    d += `M${x} ${H}V${top + cut}l${cut} ${-cut}H${x + w}V${H}z`;
    if (rnd() < 0.3) { const s = int(10, Math.max(12, w / 2)), sx = x + int(4, Math.max(5, w - s - 4)); d += `M${sx} ${top + 2}v${-int(12, 34)}h${s}V${top + 2}z`; }
    if (masts && rnd() < 0.35) { const mx = x + int(8, Math.max(9, w - 8)), mh = int(24, 70); d += `M${mx} ${top + 2}v${-mh}h2v${mh}z`; red += `M${mx - 1} ${top - mh}h4v4h-4z`; }
    if (windows) for (let wy = top + 24; wy < H - 20; wy += 14) for (let wx = x + 10; wx < x + w - 10; wx += 11) if (rnd() < windows) { const lit = rnd() < 0.25 ? 14 : 5; glass += `M${wx} ${wy}h${lit}v3h-${lit}z`; }
    x += w + (rnd() < 0.25 ? int(4, 22) : 0);
  }
  writeFileSync(join(out, `${name}.svg`), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" preserveAspectRatio="xMidYMax slice"><path fill="${fill}" d="${d}"/>${glass ? `<path fill="${light}" opacity=".5" d="${glass}"/>` : ""}${red ? `<path fill="#FF3DA5" d="${red}"/>` : ""}</svg>`);
}
layer("city-far", { fill: "#2A1650", min: 40, max: 110, low: 150, high: 380, windows: 0.1, light: "#8F62D9" });
layer("city-mid", { fill: "#1B0E37", min: 60, max: 150, low: 90, high: 270, windows: 0.12, light: "#FF7CC2", masts: true });
layer("city-near", { fill: "#0B0616", min: 90, max: 220, low: 30, high: 130, windows: 0, masts: true });
// grain: 96 x 96 grey noise with alpha, PNG
const N = 96, raw = Buffer.alloc(N * (N * 2 + 1)); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = y * (N * 2 + 1) + 1 + x * 2; raw[i] = rnd() < 0.5 ? 255 : 0; raw[i + 1] = int(0, 5) * 4; }
const chunk = (t, b) => { const n = Buffer.alloc(4); n.writeUInt32BE(b.length); const body = Buffer.concat([Buffer.from(t), b]), c = Buffer.alloc(4); c.writeUInt32BE(crc32(body)); return Buffer.concat([n, body, c]); };
const head = Buffer.alloc(13); head.writeUInt32BE(N, 0); head.writeUInt32BE(N, 4); head[8] = 8; head[9] = 4;
writeFileSync(join(out, "grain.png"), Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", head), chunk("IDAT", deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]));
