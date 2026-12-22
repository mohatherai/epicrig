// "Estimated result": idle hint, skeleton while loading, the big FPS range with verdict, or an error with retry.
import { onLang, serverList, setServerText, t } from "../i18n.js";
import { getState, watch } from "../state.js";
import { byId, setVars } from "../utils/dom.js";
import { fpsRange, scaleMax } from "../utils/format.js";
import { countUp } from "../utils/motion.js";
import { copyLink } from "../share.js";
import { evidenceTerm, verdictTone } from "./badge.js";
import { fullRange } from "./gameCard.js";
import { likelyBand, rangeBar, rangeNumbers } from "./rangeBar.js";
import { term } from "./term.js";
export function mountResultCard(onRetry) {
    const node = {
        empty: byId("empty"), skeleton: byId("result-skeleton"), result: byId("result"), error: byId("error"),
        errorText: byId("error-text"), status: byId("result-status"), slowNote: byId("slow-note"),
        range: byId("range"), likely: byId("likely"), full: byId("full-range"), badge: byId("evidence-badge"), verdict: byId("verdict"), gauge: byId("gauge"),
        warnings: byId("warnings"), evidence: byId("evidence"), terms: byId("terms"), share: byId("share"),
    };
    const views = {
        empty: node.empty, skeleton: node.skeleton, result: node.result, error: node.error,
    };
    const show = (which) => {
        Object.keys(views).forEach((name) => { views[name].hidden = name !== which; });
    };
    function showResult(r) {
        show("result");
        const likely = likelyBand(r);
        node.likely.replaceChildren(likely ? term("likely") : t("range.full"));
        node.full.replaceChildren(...(likely ? [fullRange(r.fps_low, r.fps_high)] : []));
        node.badge.replaceChildren(evidenceTerm(r.game_sample_count));
        countUp(node.range, likely ?? [r.fps_low, r.fps_high], ([low, high]) => fpsRange(low ?? 0, high ?? 0));
        node.verdict.textContent = t(`verdict.${r.verdict}`);
        node.verdict.dataset.v = r.verdict;
        node.verdict.dataset.tone = verdictTone(r.verdict);
        popIn(node.verdict);
        node.gauge.replaceChildren(rangeBar(r.fps_low, r.fps_mid, r.fps_high, scaleMax(r.fps_high), likely), rangeNumbers(r.fps_low, r.fps_mid, r.fps_high));
        node.terms.replaceChildren(...["range", "verdict", "confidence", "samples"].map((name) => term(name)));
        const counts = r.sample_count === null || r.game_sample_count === null
            ? t("samples.none")
            : t("samples.full", { n: r.sample_count, m: r.game_sample_count ?? 0 });
        const label = t(r.estimate_label === "Estimate" || (r.game_sample_count ?? 0) > 0 ? "label.estimate" : "label.unmeasured");
        node.evidence.textContent = `${label} · ${t(`confidence.${r.confidence}`)} · ${counts}`;
        serverList(node.warnings, r.ram_warning ? [r.ram_warning, ...r.warnings] : r.warnings);
        node.warnings.querySelectorAll("li").forEach((item, i) => setVars(item, { "--i": String(i + 3) }));
        node.status.textContent = t("result.ready");
    }
    const render = (estimate) => {
        switch (estimate.status) {
            case "idle":
                show("empty");
                break;
            case "loading":
                node.status.textContent = t("result.working");
                show("skeleton");
                break;
            case "ready":
                showResult(estimate.data);
                break;
            case "error":
                setServerText(node.errorText, estimate.message);
                node.status.textContent = "";
                show("error");
                break;
            default:
                break;
        }
    };
    watch((s) => s.estimate, render);
    onLang(() => render(getState().estimate));
    watch((s) => s.slow, (slow) => { node.slowNote.hidden = !slow; });
    byId("retry-estimate").addEventListener("click", onRetry);
    let restore = 0;
    node.share.addEventListener("click", () => {
        void copyLink().then((ok) => {
            node.share.textContent = t(ok ? "share.done" : "share.manual");
            clearTimeout(restore);
            restore = window.setTimeout(() => { node.share.textContent = t("share"); }, 2500);
        });
    });
}
/** Restart the pop animation each time a new verdict arrives. */
function popIn(badgeNode) {
    badgeNode.classList.remove("badge--pop");
    requestAnimationFrame(() => badgeNode.classList.add("badge--pop"));
}
