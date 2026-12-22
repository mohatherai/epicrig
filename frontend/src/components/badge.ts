// Verdict badges: one place decides how a verdict looks (solid, outline, dashed or grey; never a second colour).
import type { Tone, Verdict } from "../types.js";
import { t } from "../i18n.js";
import { el } from "../utils/dom.js";
import { term } from "./term.js";

const VERDICT_TONE: Record<Verdict, Tone> = {
  smooth: "good",
  playable: "good",
  borderline: "warn",
  unknown: "neutral",
  poor: "fail",
};

export const verdictTone = (verdict: Verdict): Tone => VERDICT_TONE[verdict];

/** A badge for a verdict; the optional tone overrides it (used for the settings status). */
export function badge(label: string, tone: Tone): HTMLSpanElement {
  const node = el("span", "badge verdict", label);
  node.dataset.tone = tone;
  return node;
}

/** "Measured data" only when we hold trusted results for this graphics card in this game; otherwise "Estimate". */
export const evidenceTerm = (samples: number | null, quiet = false): HTMLButtonElement =>
  term(samples !== null && samples > 0 ? "measured" : "estimated", undefined, quiet);

export const verdictBadge = (verdict: Verdict): HTMLSpanElement =>
  badge(t(`verdict.${verdict}`), verdictTone(verdict));
