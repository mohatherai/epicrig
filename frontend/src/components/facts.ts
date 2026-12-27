// The evidence behind a range, in the same words everywhere: range, most likely number, tests.
import { serverList, t } from "../i18n.js";
import type { Given } from "../types.js";
import { el, ltr } from "../utils/dom.js";
import { fpsRange } from "../utils/format.js";
import { term } from "./term.js";

export function facts(r: Given): HTMLElement {
  const list = el("dl", "facts");
  const row = (name: string | HTMLElement, value: string | HTMLElement): void => {
    const pair = el("div"), title = el("dt"), text = el("dd");
    title.append(name);
    text.append(value);
    pair.append(title, text);
    list.append(pair);
  };
  row(term("range"), ltr(`${fpsRange(r.fps_low, r.fps_high)} FPS`));
  if (r.fps_likely !== null) row(term("likely"), ltr(`${r.fps_likely} FPS`));
  row(term("samples"), t("samples.full", { m: r.tests_of_card_in_game, n: r.tests_of_card }));
  return list;
}

/** What the server says about this answer, folded away under "How we got this". */
export function making(notes: string[]): HTMLElement[] {
  if (!notes.length) return [];
  const box = el("details"), list = el("ul", "notes");
  box.append(el("summary", "", t("how.made")), list);
  serverList(list, notes);
  return [box];
}
