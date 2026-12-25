// The rows of the Compare page: the same game on both laptops, on one scale.
import { t } from "../i18n.js";
import { onSight, openBar, tween } from "../motion/move.js";
import { isGiven, type GameCard, type Given } from "../types.js";
import { el, ltr, named } from "../utils/dom.js";
import { fpsRange, scaleMax } from "../utils/format.js";
import { confidenceLine, noEstimate, verdictBadge } from "./badge.js";
import { rangeBar } from "./rangeBar.js";

/** Without a likely number: the middle of the range, as FPS ratios go. Used to compare, never shown. */
const middle = (r: Given): number => r.fps_likely ?? Math.sqrt(r.fps_low * r.fps_high);

/** What the two ranges allow us to say, and no more. A rough guess on either side never names a winner. */
function finding(a: Given, b: Given): "cmp.a" | "cmp.b" | "cmp.aMaybe" | "cmp.bMaybe" | "cmp.same" | "cmp.low" {
  if (a.confidence === "low" || b.confidence === "low") return "cmp.low";
  if (a.fps_low > b.fps_high) return "cmp.a";
  if (b.fps_low > a.fps_high) return "cmp.b";
  const [one, two] = [middle(a), middle(b)], gap = (two - one) / Math.max(1, Math.min(one, two));
  return Math.abs(gap) < 0.1 ? "cmp.same" : gap > 0 ? "cmp.bMaybe" : "cmp.aMaybe";
}

export function duels(first: GameCard[], second: GameCard[]): { rows: HTMLElement[]; score: HTMLElement[]; without: number; unsure: number } {
  const count = { A: 0, same: 0, B: 0, unsure: 0 };
  const other = new Map(second.map((card) => [card.game_key, card]));
  const pairs = first.flatMap((a) => { const b = other.get(a.game_key); return b ? [[a, b] as const] : []; });
  const both = ([a, b]: readonly [GameCard, GameCard]): boolean => isGiven(a) && isGiven(b);
  pairs.sort((p, q) => Number(both(q)) - Number(both(p)));                // games we can compare first, otherwise the order stays
  const max = scaleMax(Math.max(0, ...pairs.flat().map((r) => r.fps_high ?? 0)));
  const rows = pairs.map(([a, b]) => {
    const item = el("li", "duel panel");
    item.append(named("h3", a.game_name));
    for (const [letter, card] of [["A", a], ["B", b]] as const) {
      const side = el("div", "duel__side"), mark = el("span", "letter", letter);
      side.dataset.side = mark.dataset.side = letter;
      if (isGiven(card)) {
        const bar = rangeBar(card, max), fps = el("div", "duel__fps");
        openBar(bar);
        fps.append(ltr(`${fpsRange(card.fps_low, card.fps_high)} FPS`), confidenceLine(card.confidence));
        side.append(mark, bar, fps, verdictBadge(card.verdict, true));
      } else side.append(mark, noEstimate());
      item.append(side);
    }
    if (!isGiven(a) || !isGiven(b)) { item.append(el("p", "fine", t("cmp.cannot"))); return item; }
    const found = finding(a, b), winner = found === "cmp.low" ? "unsure" : found === "cmp.same" ? "same" : found.startsWith("cmp.a") ? "A" : "B";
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
  return { rows, score, without: pairs.filter((pair) => !both(pair)).length, unsure: count.unsure };
}
