// A requirements answer as a short checklist: your part, what the store page asks for, and yes / no / cannot tell.
import { t } from "../i18n.js";
import type { CheckStatus, RequirementGame, Tone } from "../types.js";
import { el } from "../utils/dom.js";
import { badge } from "./badge.js";

const TONES: Record<CheckStatus, Tone> = { recommended: "best", minimum: "good", below: "fail", cannot_tell: "neutral" };

export const checkBadge = (status: CheckStatus): HTMLElement => badge(t(`check.${status}`), TONES[status]);

const MARK = { yes: "✓", no: "✕", unknown: "?" } as const;
const answer = (ok: boolean | null): keyof typeof MARK => (ok === null ? "unknown" : ok ? "yes" : "no");

/** "Intel Core i5-6200U" -> "Core i5-6200U": the brand is clear from the rest. */
const shorten = (name: string): string => name.replace(/^(NVIDIA GeForce|GeForce|NVIDIA|Intel|AMD|ATI) /, "");

/** In the dialog of a game: your part beside the ones the store page names. */
export function partTable(game: RequirementGame): HTMLElement {
  const list = el("ul", "asks__list");
  for (const part of game.parts) {
    const item = el("li", "ask"), wants = el("div", "ask__wants");
    const want = (level: "minimum" | "recommended"): void => {
      const name = part[level], state = answer(part[`${level}_ok`]), line = el("p"), mark = el("i", "", MARK[state]);
      line.dataset.ok = state;
      mark.setAttribute("aria-hidden", "true");
      line.append(mark, el("span", "fine", t(`level.${level}`)), el("bdi", "", name ? shorten(name) : t("check.unnamed")), el("span", "sr", t(`mark.${state}`)));
      wants.append(line);
    };
    want("minimum");
    if (part.recommended) want("recommended");
    item.append(el("p", "ask__part", t(`part.${part.part}`)), wants);
    list.append(item);
  }
  return list;
}

export function checklist(game: RequirementGame): HTMLElement {
  const rows = el("dl", "check");
  for (const part of game.parts) {
    const state = game.status ? answer(part.minimum_ok) : "unknown";
    const row = el("div");
    row.dataset.ok = state;
    const value = el("dd");
    const need = (level: "minimum" | "recommended"): HTMLElement => {
      const line = el("span");
      const name = el("bdi", "", part[level] ? shorten(part[level]!) : t("check.unnamed"));
      line.append(`${t(`level.${level}`)}: `, name);
      return line;
    };
    value.append(need("minimum"));
    if (part.recommended) value.append(need("recommended"));
    const title = el("dt", "", t(`part.${part.part}`));
    if (game.status) {
      const mark = el("span", "check__mark", MARK[state]);
      mark.setAttribute("role", "img");
      mark.setAttribute("aria-label", t(`mark.${state}`));
      title.prepend(mark);
    }
    row.append(title, value);
    rows.append(row);
  }
  return rows;
}
