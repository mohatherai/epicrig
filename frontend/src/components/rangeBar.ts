// The one picture of an FPS answer: the full range, the most likely band lit inside it, a mark at the middle, lines at 30 and 60 FPS.
import { t } from "../i18n.js";
import { el, setVars } from "../utils/dom.js";
import { percentOf } from "../utils/format.js";

/** The inner band as [low, high], or null when the server has none (older model). */
export type Band = [number, number];
export const likelyBand = (r: { likely_low: number | null; likely_high: number | null }): Band | null =>
  r.likely_low !== null && r.likely_high !== null ? [r.likely_low, r.likely_high] : null;

export function rangeBar(low: number, mid: number, high: number, max: number, likely?: Band | null): HTMLElement {
  const bar = el("div", "range");
  bar.dir = "ltr";
  bar.setAttribute("role", "img");
  const spoken = t("range.alt", { low, mid, high });
  bar.setAttribute("aria-label", likely ? `${spoken}. ${t("term.likely")}: ${likely[0]}–${likely[1]} FPS` : spoken);
  const at = (fps: number): string => `${percentOf(fps, max)}%`;
  const fill = el("span", "range__fill"), middle = el("span", "range__mid");
  setVars(fill, { "--left": at(low), "--width": `${Math.max(1.5, percentOf(high, max) - percentOf(low, max))}%` });
  setVars(middle, { "--left": at(mid) });
  bar.append(...[30, 60].map((fps) => {
    const line = el("span", "range__line");
    setVars(line, { "--left": at(fps) });
    return line;
  }), fill);
  if (likely) {
    bar.classList.add("range--banded");
    const band = el("span", "range__likely");
    setVars(band, { "--left": at(likely[0]), "--width": `${Math.max(1.5, percentOf(likely[1], max) - percentOf(likely[0], max))}%` });
    bar.append(band);
  }
  bar.append(middle);
  return bar;
}

/** low / middle / high as three labelled numbers under a bar. */
export function rangeNumbers(low: number, mid: number, high: number): HTMLElement {
  const list = el("dl", "lmh");
  for (const [name, value] of [["low", low], ["mid", mid], ["high", high]] as const) {
    const pair = el("div");
    pair.append(el("dt", "", t(`range.${name}`)), el("dd", "", String(value)));
    list.append(pair);
  }
  return list;
}
