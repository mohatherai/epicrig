// The rows of the Compare page: the same game on both laptops, on one scale.
import { t } from "../i18n.js";
import { onSight, openBar, tween } from "../motion/move.js";
import type { GameCard } from "../types.js";
import { el, ltr, named } from "../utils/dom.js";
import { fpsRange, scaleMax } from "../utils/format.js";
import { verdictBadge } from "./badge.js";
import { likelyBand, rangeBar } from "./rangeBar.js";

/** What the two ranges allow us to say, and no more. */
function finding(a: GameCard, b: GameCard): "cmp.a" | "cmp.b" | "cmp.aMaybe" | "cmp.bMaybe" | "cmp.same" {
  if (a.fps_low! > b.fps_high!) return "cmp.a";
  if (b.fps_low! > a.fps_high!) return "cmp.b";
  const gap = (b.fps_mid! - a.fps_mid!) / Math.max(1, Math.min(a.fps_mid!, b.fps_mid!));
  return Math.abs(gap) < 0.1 ? "cmp.same" : gap > 0 ? "cmp.bMaybe" : "cmp.aMaybe";
}

export function duels(first: GameCard[], second: GameCard[]): { rows: HTMLElement[]; score: HTMLElement[] } {
  const count = { A: 0, same: 0, B: 0 };
  const other = new Map(second.map((card) => [card.game_key, card]));
  const pairs = first.flatMap((a) => { const b = other.get(a.game_key); return b && a.fps_low !== null && b.fps_low !== null ? [[a, b] as const] : []; });
  const max = scaleMax(Math.max(0, ...pairs.flatMap(([a, b]) => [a.fps_high!, b.fps_high!])));
  const rows = pairs.map(([a, b]) => {
    const item = el("li", "duel panel");
    item.append(named("h3", a.display_name));
    for (const [letter, card] of [["A", a], ["B", b]] as const) {
      const side = el("div", "duel__side"), mark = el("span", "letter", letter);
      side.dataset.side = mark.dataset.side = letter;
      const bar = rangeBar(card.fps_low!, card.fps_mid!, card.fps_high!, max, likelyBand(card));
      openBar(bar);
      side.append(mark, bar,
        ltr(`${fpsRange(card.fps_low!, card.fps_high!)} FPS`, "span", "duel__fps"), verdictBadge(card.verdict!, true));
      item.append(side);
    }
    const found = finding(a, b), winner = found === "cmp.same" ? "same" : found.startsWith("cmp.a") ? "A" : "B";
    count[winner] += 1;
    item.dataset.winner = winner;
    item.append(el("p", "fine", t(found)));
    return item;
  });
  const score = ([["A", "cmp.nA"], ["same", "cmp.nSame"], ["B", "cmp.nB"]] as const).map(([who, text]) => {
    const tile = el("p", "score__tile"), number = el("strong", "", String(count[who]));
    tile.dataset.side = who;
    onSight(tile, () => tween(0, count[who], (n) => { number.textContent = String(Math.round(n)); }));
    tile.append(number, el("span", "", t(text)));
    return tile;
  });
  return { rows, score };
}
