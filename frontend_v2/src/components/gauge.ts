// The answer as a dial: dim arc = full range, bright arc = most likely, needle mark = middle. The number inside is the most likely range.
import { t } from "../i18n.js";
import { onSight, tween } from "../motion/move.js";
import { el, ltr } from "../utils/dom.js";
import { fpsRange, percentOf, scaleMax } from "../utils/format.js";
import { likelyBand } from "./rangeBar.js";

const NS = "http://www.w3.org/2000/svg", R = 84, START = 150, SWEEP = 240;
const at = (share: number, radius: number): string => {
  const angle = ((START + SWEEP * share) * Math.PI) / 180;
  return `${(100 + radius * Math.cos(angle)).toFixed(2)} ${(100 + radius * Math.sin(angle)).toFixed(2)}`;
};
const ARC = `M${at(0, R)}A${R} ${R} 0 1 1 ${at(1, R)}`;

function shape(kind: string, d: string): SVGPathElement {
  const path = document.createElementNS(NS, "path");
  path.setAttribute("class", `gauge__${kind}`);
  path.setAttribute("d", d);
  path.setAttribute("pathLength", "100");
  return path;
}
interface Range { fps_low: number; fps_mid: number; fps_high: number; likely_low: number | null; likely_high: number | null }

export function gauge(r: Range): HTMLElement {
  const max = scaleMax(r.fps_high), share = (fps: number): number => percentOf(fps, max), [low, high] = likelyBand(r) ?? [r.fps_low, r.fps_high];
  const box = el("div", "gauge"), svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "-12 -8 224 160");
  svg.setAttribute("aria-hidden", "true");
  const band = (kind: string, from: number, to: number) => {
    const path = shape(kind, ARC), a = share(from), size = Math.max(1, share(to) - a);
    return { path, grow: (x: number): void => path.setAttribute("stroke-dasharray", `0 ${a} ${size * x} 100`) };
  };
  const full = band("full", r.fps_low, r.fps_high), likely = band("likely", low, high);
  svg.append(shape("track", ARC), full.path, likely.path);
  for (const fps of [30, 60]) {
    svg.append(shape("line", `M${at(share(fps) / 100, R - 9)}L${at(share(fps) / 100, R + 9)}`));
    const label = document.createElementNS(NS, "text"), [x, y] = at(share(fps) / 100, R + 19).split(" ");
    label.setAttribute("x", x!); label.setAttribute("y", y!); label.setAttribute("class", "gauge__tick"); label.textContent = String(fps);
    svg.append(label);
  }
  svg.append(shape("mid", `M${at(share(r.fps_mid) / 100, R - 12)}L${at(share(r.fps_mid) / 100, R + 12)}`));
  const figure = el("div", "gauge__n"), number = ltr(fpsRange(low, high), "strong");
  figure.append(number, el("span", "", "FPS"));
  box.append(svg, figure);
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", `${t("term.likely")}: ${low}–${high} FPS. ${t("range.alt", { low: r.fps_low, mid: r.fps_mid, high: r.fps_high })}`);
  const step = (x: number): void => { full.grow(x); likely.grow(x); number.textContent = fpsRange(Math.round(low * x), Math.round(high * x)); };
  step(1);
  onSight(box, () => tween(0, 1, step));
  return box;
}
