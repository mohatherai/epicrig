// A requirements answer as a short checklist: your part, what the store page asks for, and yes / no / cannot tell.
import { t } from "../i18n.js";
import type { CheckStatus, RequirementGame, Tone } from "../types.js";
import { el } from "../utils/dom.js";
import { badge } from "./badge.js";

const TONES: Record<CheckStatus, Tone> = { recommended: "good", minimum: "warn", below: "fail", cannot_tell: "neutral" };

export const checkBadge = (status: CheckStatus): HTMLElement => badge(t(`check.${status}`), TONES[status]);

const MARK = { yes: "✓", no: "✕", unknown: "?" } as const;
const answer = (ok: boolean | null): keyof typeof MARK => (ok === null ? "unknown" : ok ? "yes" : "no");

/** "Intel Core i5-6200U" -> "Core i5-6200U": the brand is clear from the rest. */
const shorten = (name: string): string => name.replace(/^(NVIDIA GeForce|GeForce|NVIDIA|Intel|AMD|ATI) /, "");

/** Small chips on a measured game's card: the minimum of each part. */
export function needChips(game: RequirementGame): HTMLElement {
  const list = el("ul", "needs");
  for (const part of game.parts) {
    const state = answer(part.minimum_ok);
    const chip = el("li", "need");
    chip.dataset.ok = state;
    const mark = el("span", "need__mark", MARK[state]);
    mark.setAttribute("aria-hidden", "true");
    const name = el("span", "", part.minimum ? shorten(part.minimum) : `${t(`part.${part.part}`)}: ${t("check.unnamed")}`);
    name.dir = part.minimum ? "ltr" : "auto";
    chip.append(mark, name, el("span", "sr-only", t(`mark.${state}`)));
    list.append(chip);
  }
  return list;
}

export function checklist(game: RequirementGame): HTMLElement {
  const rows = el("dl", "check");
  for (const part of game.parts) {
    const state = game.status ? answer(part.minimum_ok) : "unknown";
    const row = el("div", "check__row");
    row.dataset.ok = state;
    const value = el("dd");
    const need = (level: "minimum" | "recommended"): HTMLElement => {
      const line = el("span", "check__need");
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
