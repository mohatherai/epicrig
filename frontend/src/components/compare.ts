// The rows of the Compare page: the same game on both laptops, on one scale.
import { t } from "../i18n.js";
import type { GameCard } from "../types.js";
import { el, ltr, named } from "../utils/dom.js";
import { fpsRange, scaleMax } from "../utils/format.js";
import { verdictBadge } from "./badge.js";
import { confidenceLine } from "./facts.js";
import { likelyBand, rangeBar } from "./rangeBar.js";

/** Without a likely number: the middle of the range, as FPS ratios go. Used to compare, never shown. */
const middle = (card: GameCard): number => card.fps_mid ?? Math.sqrt(card.fps_low! * card.fps_high!);

/** What the two ranges allow us to say, and no more. */
function finding(a: GameCard, b: GameCard): string {
  if (a.fps_low! > b.fps_high!) return t("cmp.a");
  if (b.fps_low! > a.fps_high!) return t("cmp.b");
  const [one, two] = [middle(a), middle(b)], gap = (two - one) / Math.max(1, Math.min(one, two));
  return t(Math.abs(gap) < 0.1 ? "cmp.same" : gap > 0 ? "cmp.bMaybe" : "cmp.aMaybe");
}

export function duels(first: GameCard[], second: GameCard[]): HTMLElement[] {
  const other = new Map(second.map((card) => [card.game_key, card]));
  const pairs = first.flatMap((a) => { const b = other.get(a.game_key); return b && a.fps_low !== null && b.fps_low !== null ? [[a, b] as const] : []; });
  const max = scaleMax(Math.max(0, ...pairs.flatMap(([a, b]) => [a.fps_high!, b.fps_high!])));
  return pairs.map(([a, b]) => {
    const item = el("li", "duel");
    item.append(named("h3", a.display_name));
    for (const [letter, card] of [["A", a], ["B", b]] as const) {
      const side = el("div", "duel__side"), mark = el("span", "letter", letter);
      side.dataset.side = mark.dataset.side = letter;
      const fps = ltr(`${fpsRange(card.fps_low!, card.fps_high!)} FPS`, "span", "duel__fps");
      if (card.full) fps.append(confidenceLine(card));
      side.append(mark, rangeBar(card.fps_low!, card.fps_mid!, card.fps_high!, max, likelyBand(card)),
        fps, verdictBadge(card.verdict!, true));
      item.append(side);
    }
    item.append(el("p", "hint", finding(a, b)));
    return item;
  });
}
