// The evidence behind a range, in the same words everywhere: full range, middle, confidence, samples.
import { t } from "../i18n.js";
import type { Confidence, FullEvidence } from "../types.js";
import { el, ltr } from "../utils/dom.js";
import { fpsRange } from "../utils/format.js";
import { term } from "./term.js";

interface Evidence {
  fps_low: number | null; fps_mid: number | null; fps_high: number | null;
  confidence: Confidence | null; sample_count: number | null; game_sample_count: number | null; full?: FullEvidence;
}

/** "High confidence", small, under a range. */
export function confidenceLine(r: { confidence: Confidence | null }): HTMLElement {
  const line = el("span", "conf fine", t(`confidence.${r.confidence}`));
  line.dir = "auto";
  return line;
}

export function facts(r: Evidence): HTMLElement {
  const list = el("dl", "facts");
  const row = (name: string | HTMLElement, value: string | HTMLElement): void => {
    const pair = el("div"), title = el("dt"), text = el("dd");
    title.append(name);
    text.append(value);
    pair.append(title, text);
    list.append(pair);
  };
  row(term("range", t("range.full")), ltr(`${fpsRange(r.fps_low!, r.fps_high!)} FPS`));
  if (!r.full) row(t("range.mid"), ltr(`${r.fps_mid} FPS`));
  else if (r.fps_mid !== null) row(term("likely"), ltr(`${r.fps_mid} FPS`));
  row(term("confidence"), t(`conf.${r.confidence}`));
  const all = r.full ? r.full.tests_of_card : r.sample_count;
  row(term("samples"), all === null || r.game_sample_count === null
    ? t("samples.none") : t("samples.full", { m: r.game_sample_count, n: all }));
  return list;
}
