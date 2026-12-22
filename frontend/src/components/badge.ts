// Verdict badges: one place decides which colour role a verdict gets (lime = good, amber = warn, coral = fail).
import type { Tone, Verdict } from "../types.js";
import { el } from "../utils/dom.js";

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

export const verdictBadge = (label: string, verdict: Verdict): HTMLSpanElement =>
  badge(label, verdictTone(verdict));
