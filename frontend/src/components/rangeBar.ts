// The one picture of an FPS answer: the range, lines at 30 and 60 FPS and, with high confidence, a mark at the most likely number.
import { t } from "../i18n.js";
import type { Given } from "../types.js";
import { el, setVars } from "../utils/dom.js";
import { percentOf } from "../utils/format.js";

/** The answer in words, for people who do not see the picture. */
export const spoken = (r: Given): string =>
  `${t("range.alt", { low: r.fps_low, high: r.fps_high })}${r.fps_likely === null ? "" : `. ${t("term.likely")}: ${r.fps_likely} FPS`}`;

/** max: the end of the scale. Bars that are compared must share it. */
export function rangeBar(r: Given, max: number): HTMLElement {
  const bar = el("div", "range");
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", spoken(r));
  const part = (name: string, from: number, to?: number): void => {
    const node = el("span", `range__${name}`), left = percentOf(from, max);
    setVars(node, { "--left": `${left}%`, ...(to === undefined ? {} : { "--width": `${Math.max(1.5, percentOf(to, max) - left)}%` }) });
    bar.append(node);
  };
  part("band", r.fps_low, r.fps_high);
  [30, 60].forEach((fps) => part("line", fps));
  if (r.fps_likely !== null) part("mid", r.fps_likely);
  return bar;
}
