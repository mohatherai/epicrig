// "Estimated result": idle hint, skeleton while loading, the big FPS range with verdict, or an error with retry.
import { watch } from "../state.js";
import { byId, fillList, setVars } from "../utils/dom.js";
import { fpsRange, percentOf, scaleMax } from "../utils/format.js";
import { countUp } from "../utils/motion.js";
import { verdictTone } from "./badge.js";
export function mountResultCard(onRetry) {
    const node = {
        empty: byId("empty"), skeleton: byId("result-skeleton"), result: byId("result"), error: byId("error"),
        errorText: byId("error-text"), status: byId("result-status"), slowNote: byId("slow-note"),
        range: byId("range"), verdict: byId("verdict"), fill: byId("fill"), tick30: byId("tick30"),
        tick60: byId("tick60"), scaleMax: byId("scale-max"), warnings: byId("warnings"),
        evidence: byId("evidence"),
    };
    const views = {
        empty: node.empty, skeleton: node.skeleton, result: node.result, error: node.error,
    };
    const show = (which) => {
        Object.keys(views).forEach((name) => { views[name].hidden = name !== which; });
    };
    function showResult(r) {
        show("result");
        countUp(node.range, [r.fps_low, r.fps_high], ([low, high]) => fpsRange(low ?? 0, high ?? 0));
        node.verdict.textContent = r.verdict_label;
        node.verdict.dataset.v = r.verdict;
        node.verdict.dataset.tone = verdictTone(r.verdict);
        popIn(node.verdict);
        // Bar: 0 .. max, with ticks at 30 and 60 FPS.
        const max = scaleMax(r.fps_high);
        const low = percentOf(r.fps_low, max);
        setVars(node.fill, { "--left": `${low}%`, "--width": `${Math.max(1, percentOf(r.fps_high, max) - low)}%` });
        setVars(node.tick30, { "--left": `${percentOf(30, max)}%` });
        setVars(node.tick60, { "--left": `${percentOf(60, max)}%` });
        node.scaleMax.textContent = String(max);
        const counts = r.sample_count === null || r.gpu_sample_count === null
            ? "sample count unavailable"
            : `samples: ${r.sample_count} for this setup, ${r.gpu_sample_count} for this graphics card`;
        node.evidence.textContent = `${r.estimate_label} · Confidence: ${r.confidence} · ${counts}`;
        fillList(node.warnings, r.ram_warning ? [r.ram_warning, ...r.warnings] : r.warnings);
        node.warnings.querySelectorAll("li").forEach((item, i) => setVars(item, { "--i": String(i + 3) }));
        node.status.textContent = "Estimate ready.";
    }
    watch((s) => s.estimate, (estimate) => {
        switch (estimate.status) {
            case "idle":
                show("empty");
                break;
            case "loading":
                node.status.textContent = "Working on your estimate.";
                show("skeleton");
                break;
            case "ready":
                showResult(estimate.data);
                break;
            case "error":
                node.errorText.textContent = estimate.message;
                node.status.textContent = "";
                show("error");
                break;
            default:
                break;
        }
    });
    watch((s) => s.slow, (slow) => { node.slowNote.hidden = !slow; });
    byId("retry-estimate").addEventListener("click", onRetry);
}
/** Restart the pop animation each time a new verdict arrives. */
function popIn(badgeNode) {
    badgeNode.classList.remove("badge--pop");
    requestAnimationFrame(() => badgeNode.classList.add("badge--pop"));
}
