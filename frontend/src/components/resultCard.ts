// The answer: dial, verdict, evidence, cautions and the link. The hero shows its short form (readout).
import { onLang, serverList, t } from "../i18n.js";
import { copyLink } from "../share.js";
import { getState, notify, watch } from "../state.js";
import { isGiven, type Estimate } from "../types.js";
import { byId, el, ltr } from "../utils/dom.js";
import { fpsRange } from "../utils/format.js";
import { noEstimate, verdictBadge } from "./badge.js";
import { facts, making } from "./facts.js";
import { gauge } from "./gauge.js";
import { failure } from "./message.js";
import type { HeroNumber, Meaning } from "./number.js";
import { skeletons } from "./skeleton.js";

function answer(r: Estimate, picture: HTMLElement | null): Node[] {
  const dial = el("div", "stack center"), verdict = el("p"), side = el("div", "stack");
  if (picture) side.append(picture);
  if (isGiven(r)) {
    verdict.append(verdictBadge(r.verdict));
    dial.append(gauge(r), verdict);
    side.append(facts(r));
  } else {
    verdict.append(noEstimate());
    dial.append(verdict);
  }
  if (r.ram_note) { const ram = el("ul", "callout callout--warn"); serverList(ram, [r.ram_note]); side.append(ram); }
  if (!isGiven(r)) { const why = el("ul", "notes"); serverList(why, r.details); side.append(why); }
  const share = el("button", "btn"), line = el("p");
  share.type = "button";
  share.append(el("span", "", t("share")));
  share.addEventListener("click", () => void copyLink().then((ok) => notify("neutral", t(ok ? "share.done" : "share.manual"))));
  line.append(share);
  side.append(...(isGiven(r) ? making(r.details) : []), line);
  return [dial, side];
}

/** What the giant number stands for: the one likely number where the server gives one, otherwise the low end, as in the verdict. */
const meaning = (r: Estimate): Meaning => (r.fps_low === null ? "num.none" : r.fps_likely !== null ? "num.likely" : "num.low");

export function mountResultCard(number: HeroNumber, gameName: (key: string) => string, picture: (key: string) => HTMLElement | null, onRetry: () => void): void {
  const box = byId("result"), about = byId("result-for"), readout = byId("readout"), idle = Array.from(readout.childNodes);
  readout.tabIndex = -1;

  function short(): void {
    const { estimate, slow } = getState();
    if (estimate.status === "loading") readout.replaceChildren(el("p", "readout__t", t(slow ? "result.slow" : "result.working")));
    else if (estimate.status === "ready") {
      const r = estimate.data, title = el("p", "readout__t"), line = el("p"), verdict = el("p"), more = el("a", "", t("num.go")), go = el("p");
      title.append(isGiven(r) ? el("strong", "", t("readout.t", { range: `\u2066${fpsRange(r.fps_low, r.fps_high)}` }).replace(/FPS$/, "FPS\u2069")) : t("result.none"));
      if (isGiven(r)) {
        line.append(t(meaning(r)));
        verdict.append(verdictBadge(r.verdict));
      } else {
        const why = el("ul");
        serverList(why, r.details);
        line.append(t("num.noneP"));
        verdict.append(...Array.from(why.children, (item) => el("span", "", `${item.textContent ?? ""} `)));
      }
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
    else if (estimate.status === "ready") box.replaceChildren(...answer(estimate.data, c ? picture(c.game) : null));
    else if (estimate.status === "error") box.replaceChildren(failure(estimate.message, onRetry));
    short();
  }
  const spin = (): void => {
    const { estimate } = getState();
    number.busy(estimate.status === "loading");
    if (estimate.status === "ready") number.show(estimate.data.fps_likely ?? estimate.data.fps_low, meaning(estimate.data), estimate.data.verdict);
    if (estimate.status === "error") number.show(null);
  };
  watch((s) => s.estimate, () => { draw(); spin(); });
  watch((s) => s.slow, () => { if (getState().estimate.status === "loading") short(); });
  onLang(() => { draw(); spin(); });
}
