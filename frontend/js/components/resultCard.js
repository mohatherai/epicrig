// "Your estimate": the most likely range first, then the bar, the verdict, the evidence and every caution.
import { onLang, serverList, t } from "../i18n.js";
import { copyLink } from "../share.js";
import { getState, notify, watch } from "../state.js";
import { byId, el, ltr } from "../utils/dom.js";
import { fpsRange, scaleMax } from "../utils/format.js";
import { verdictBadge } from "./badge.js";
import { facts } from "./facts.js";
import { failure } from "./message.js";
import { likelyBand, rangeBar, rangeTicks } from "./rangeBar.js";
import { skeletons } from "./skeleton.js";
import { term } from "./term.js";
function answer(r) {
    if (r.fps_low === null || r.fps_high === null || r.verdict === null) { // the full-coverage model says when it does not know
        const why = el("ul", "notes");
        serverList(why, r.warnings);
        return [el("p", "figure figure--word", t("result.none")), why];
    }
    const likely = likelyBand(r), [low, high] = likely ?? [r.fps_low, r.fps_high], max = scaleMax(r.fps_high);
    const label = el("p"), figure = el("p", "figure"), numbers = ltr(fpsRange(low, high)), gauge = el("div"), verdict = el("p");
    label.append(likely ? term("likely") : t("range.full"), r.full ? ` · ${t(`confidence.${r.confidence}`)}` : "", ` · ${t("label.unmeasured")}`);
    numbers.append(" ", el("small", "", "FPS"));
    figure.append(numbers);
    gauge.append(rangeBar(r.fps_low, r.fps_mid, r.fps_high, max, likely), rangeTicks(max));
    verdict.append(verdictBadge(r.verdict));
    const notes = el("ul", "notes");
    serverList(notes, r.warnings);
    const nodes = [label, figure, gauge, verdict, facts(r)];
    if (r.ram_warning) {
        const ram = el("ul", "callout callout--warn");
        serverList(ram, [r.ram_warning]);
        nodes.push(ram);
    }
    const share = el("button", "btn", t("share")), line = el("p");
    share.type = "button";
    share.addEventListener("click", () => void copyLink().then((ok) => notify("neutral", t(ok ? "share.done" : "share.manual"))));
    line.append(share);
    return [...nodes, notes, line];
}
export function mountResultCard(gameName, onRetry) {
    const box = byId("result"), status = byId("result-status"), about = byId("result-for");
    function draw() {
        const { estimate, lastChoice: c, slow } = getState();
        about.replaceChildren();
        if (c) {
            about.append(ltr(gameName(c.game)), ` · ${c.resolution}p · ${t(`level.${c.setting}`)} · `, ltr(`${c.gpu} · ${c.cpu}${c.ram_gb ? ` · ${c.ram_gb} GB` : ""}`));
        }
        status.textContent = estimate.status === "loading" ? t("result.working") : estimate.status === "ready" ? t("result.ready") : "";
        if (estimate.status === "loading") {
            box.replaceChildren(...skeletons(1, "line", "div"), ...skeletons(1, "figure", "div"), ...skeletons(2, "line", "div"), ...skeletons(1, "facts", "div"));
            if (slow)
                box.prepend(el("p", "hint", t("result.slow")));
        }
        else if (estimate.status === "ready")
            box.replaceChildren(...answer(estimate.data));
        else if (estimate.status === "error")
            box.replaceChildren(failure(estimate.message, onRetry));
    }
    watch((s) => s.estimate, draw);
    watch((s) => s.slow, () => { if (getState().estimate.status === "loading")
        draw(); });
    onLang(draw);
}
