// The answer: dial, verdict, evidence, cautions and the link. The hero shows its short form (readout).
import { onLang, serverList, t } from "../i18n.js";
import { copyLink } from "../share.js";
import { getState, notify, watch } from "../state.js";
import type { PredictResponse } from "../types.js";
import { byId, el, ltr } from "../utils/dom.js";
import { fpsRange } from "../utils/format.js";
import { verdictBadge } from "./badge.js";
import { facts } from "./facts.js";
import { gauge } from "./gauge.js";
import { failure } from "./message.js";
import type { HeroNumber } from "./number.js";
import { likelyBand } from "./rangeBar.js";
import { skeletons } from "./skeleton.js";
import { term } from "./term.js";

function answer(r: PredictResponse): Node[] {
  const dial = el("div", "stack center"), label = el("p"), verdict = el("p"), side = el("div", "stack"), notes = el("ul", "notes");
  label.append(likelyBand(r) ? term("likely") : t("range.full"), ` · ${t("label.unmeasured")}`);
  verdict.append(verdictBadge(r.verdict));
  dial.append(gauge(r), label, verdict);
  side.append(facts(r));
  if (r.ram_warning) { const ram = el("ul", "callout callout--warn"); serverList(ram, [r.ram_warning]); side.append(ram); }
  serverList(notes, r.warnings);
  const share = el("button", "btn"), line = el("p");
  share.type = "button";
  share.append(el("span", "", t("share")));
  share.addEventListener("click", () => void copyLink().then((ok) => notify("neutral", t(ok ? "share.done" : "share.manual"))));
  line.append(share);
  side.append(notes, line);
  return [dial, side];
}

export function mountResultCard(number: HeroNumber, gameName: (key: string) => string, onRetry: () => void): void {
  const box = byId("result"), about = byId("result-for"), readout = byId("readout"), idle = Array.from(readout.childNodes);
  readout.tabIndex = -1;

  function short(): void {
    const { estimate, slow } = getState();
    if (estimate.status === "loading") readout.replaceChildren(el("p", "readout__t", t(slow ? "result.slow" : "result.working")));
    else if (estimate.status === "ready") {
      const r = estimate.data, title = el("p", "readout__t"), line = el("p"), verdict = el("p"), more = el("a", "", t("num.go")), go = el("p");
      const [low, high] = likelyBand(r) ?? [r.fps_low, r.fps_high];
      title.append(el("strong", "", t(r.verdict === "unknown" ? "num.thin" : "num.mid")));
      line.append(`${t(likelyBand(r) ? "term.likely" : "range.full")}: `, ltr(`${fpsRange(low, high)} FPS`, "strong"), ` · ${t("label.unmeasured")}`);
      verdict.append(verdictBadge(r.verdict));
      more.href = "#answer";
      go.append(more);
      readout.replaceChildren(title, line, verdict, go);
    } else if (estimate.status === "error") readout.replaceChildren(failure(estimate.message, onRetry));
    else readout.replaceChildren(...idle);
  }
  function draw(): void {
    const { estimate, lastChoice: c } = getState();
    about.replaceChildren();
    if (c) about.append(ltr(gameName(c.game)), ` · ${c.resolution}p · ${t(`level.${c.setting}`)} · `, ltr(`${c.gpu} · ${c.cpu}${c.ram_gb ? ` · ${c.ram_gb} GB` : ""}`));
    if (estimate.status === "loading") box.replaceChildren(...skeletons(1, "dial", "div"), ...skeletons(1, "facts", "div"));
    else if (estimate.status === "ready") box.replaceChildren(...answer(estimate.data));
    else if (estimate.status === "error") box.replaceChildren(failure(estimate.message, onRetry));
    short();
  }
  const spin = (): void => {
    const { estimate } = getState();
    number.busy(estimate.status === "loading");
    if (estimate.status === "ready") number.show(estimate.data.fps_mid, estimate.data.verdict === "unknown");
    if (estimate.status === "error") number.show(null);
  };
  watch((s) => s.estimate, () => { draw(); spin(); });
  watch((s) => s.slow, () => { if (getState().estimate.status === "loading") short(); });
  onLang(() => { draw(); spin(); });
}
