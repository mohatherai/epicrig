// Verdict badges: one place decides how an answer looks. Each kind has its own icon, words and fill.
import { icon } from "../icons.js";
import { t } from "../i18n.js";
import type { Tone, Verdict } from "../types.js";
import { el } from "../utils/dom.js";

const VERDICT_TONE: Record<Verdict, Tone> = {
  smooth: "best", playable: "good", borderline: "warn", unknown: "neutral", poor: "fail",
};

export function badge(label: string, tone: Tone): HTMLSpanElement {
  const node = el("span", "badge");
  node.dataset.tone = tone;
  node.append(icon(tone), el("span", "", label));
  return node;
}

/** short: one or two words, for lists. The full sentence is on the result and on the About page. */
export const verdictBadge = (verdict: Verdict, short = false): HTMLSpanElement =>
  badge(t(`${short ? "legend" : "verdict"}.${verdict}`), VERDICT_TONE[verdict]);
