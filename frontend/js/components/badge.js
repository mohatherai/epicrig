import { el } from "../utils/dom.js";
const VERDICT_TONE = {
    smooth: "good",
    playable: "good",
    borderline: "warn",
    unknown: "neutral",
    poor: "fail",
};
export const verdictTone = (verdict) => VERDICT_TONE[verdict];
/** A badge for a verdict; the optional tone overrides it (used for the settings status). */
export function badge(label, tone) {
    const node = el("span", "badge verdict", label);
    node.dataset.tone = tone;
    return node;
}
export const verdictBadge = (label, verdict) => badge(label, verdictTone(verdict));
