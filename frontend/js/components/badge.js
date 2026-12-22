import { t } from "../i18n.js";
import { el } from "../utils/dom.js";
import { term } from "./term.js";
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
/** "Measured data" only when we hold trusted results for this graphics card in this game; otherwise "Estimate". */
export const evidenceTerm = (samples, quiet = false) => term(samples !== null && samples > 0 ? "measured" : "estimated", undefined, quiet);
export const verdictBadge = (verdict) => badge(t(`verdict.${verdict}`), verdictTone(verdict));
