// The answer as a dial: the bright arc and the number inside are the range; a needle mark shows the most likely number (high confidence only).
import { onSight, tween } from "../motion/move.js";
import type { Given } from "../types.js";
import { el, ltr } from "../utils/dom.js";
import { fpsRange, percentOf, scaleMax } from "../utils/format.js";
import { spoken } from "./rangeBar.js";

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

export function gauge(r: Given): HTMLElement {
  const max = scaleMax(r.fps_high), share = (fps: number): number => percentOf(fps, max), { fps_low: low, fps_high: high } = r;
  const box = el("div", "gauge"), svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", "-12 -8 224 160");
  svg.setAttribute("aria-hidden", "true");
  const band = shape("band", ARC), start = share(low), length = Math.max(1, share(high) - start);
  const ring = shape("ring", Array.from({ length: Math.floor(max / 10) + 1 }, (_, i) => `M${at(share(i * 10) / 100, R - 15)}L${at(share(i * 10) / 100, R - 11)}`).join(""));      // one mark every 10 FPS
  svg.append(shape("track", ARC), ring, band);
  for (const fps of [30, 60]) {
    svg.append(shape("line", `M${at(share(fps) / 100, R - 9)}L${at(share(fps) / 100, R + 9)}`));
    const label = document.createElementNS(NS, "text"), [x, y] = at(share(fps) / 100, R + 19).split(" ");
    label.setAttribute("x", x!); label.setAttribute("y", y!); label.setAttribute("class", "gauge__tick"); label.textContent = String(fps);
    svg.append(label);
  }
  if (r.fps_likely !== null) svg.append(shape("mid", `M${at(share(r.fps_likely) / 100, R - 12)}L${at(share(r.fps_likely) / 100, R + 12)}`));
  const figure = el("div", "gauge__n"), number = ltr(fpsRange(low, high), "strong");
  figure.append(number, el("span", "", "FPS"));
  box.append(svg, figure);
  box.dataset.verdict = r.verdict;
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", spoken(r));
  const step = (x: number): void => { band.setAttribute("stroke-dasharray", `0 ${start} ${length * x} 100`); number.textContent = fpsRange(Math.round(low * x), Math.round(high * x)); };
  step(1);
  onSight(box, () => tween(0, 1, step));
  return box;
}
