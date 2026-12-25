// The one picture of an FPS answer: the full range, the most likely band inside it, a mark at the middle, lines at 30 and 60 FPS.
import { t } from "../i18n.js";
import { el, setVars } from "../utils/dom.js";
import { percentOf } from "../utils/format.js";

/** The inner band as [low, high], or null when the server has none (older model). */
export type Band = [number, number];
export const likelyBand = (r: { likely_low: number | null; likely_high: number | null }): Band | null =>
  r.likely_low !== null && r.likely_high !== null ? [r.likely_low, r.likely_high] : null;

const LINES = [30, 60];

/** max: the end of the scale. Bars that are compared must share it. mid: null when there is no number to stand behind. */
export function rangeBar(low: number, mid: number | null, high: number, max: number, likely: Band | null): HTMLElement {
  const bar = el("div", "range");
  bar.setAttribute("role", "img");
  const spoken = mid === null ? t("range.altOnly", { low, high }) : t("range.alt", { low, mid, high });
  bar.setAttribute("aria-label", likely ? `${spoken}. ${t("term.likely")}: ${likely[0]}–${likely[1]} FPS` : spoken);
  const part = (name: string, from: number, to?: number): void => {
    const node = el("span", `range__${name}`), left = percentOf(from, max);
    setVars(node, { "--left": `${left}%`, ...(to === undefined ? {} : { "--width": `${Math.max(1.5, percentOf(to, max) - left)}%` }) });
    bar.append(node);
  };
  part(likely ? "full" : "likely", low, high);          // without an inner band the whole range is the answer
  if (likely) part("likely", ...likely);
  LINES.forEach((fps) => part("line", fps));
  if (mid !== null) part("mid", mid);
  return bar;
}

/** The numbers under a large bar: 0, 30, 60 and the end of the scale. */
export function rangeTicks(max: number): HTMLElement {
  const box = el("div", "ticks");
  box.dir = "ltr";
  box.setAttribute("aria-hidden", "true");
  box.append(...[0, ...LINES, max].map((fps) => {
    const node = el("span", "", String(fps));
    setVars(node, { "--left": `${percentOf(fps, max)}%` });
    return node;
  }));
  return box;
}
