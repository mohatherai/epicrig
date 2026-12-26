// The rows of the Compare page: the same game on both laptops, on one scale.
import { t } from "../i18n.js";
import { onSight, openBar, tween } from "../motion/move.js";
import { isGiven, type GameCard, type Given } from "../types.js";
import { el, ltr, named } from "../utils/dom.js";
import { fpsRange, scaleMax } from "../utils/format.js";
import { noEstimate, verdictBadge } from "./badge.js";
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
  let unsure = 0;
  const other = new Map(second.map((card) => [card.game_key, card]));
  const pairs = first.flatMap((a) => { const b = other.get(a.game_key); return b ? [[a, b] as const] : []; });
  const both = ([a, b]: readonly [GameCard, GameCard]): boolean => isGiven(a) && isGiven(b);
  pairs.sort((p, q) => Number(both(q)) - Number(both(p)));                // games we can compare first, otherwise the order stays
  const max = scaleMax(Math.max(0, ...pairs.flat().map((r) => r.fps_high ?? 0)));
  const mixed = pairs.some(([a, b]) => isGiven(a) && isGiven(b) && finding(a, b) !== "cmp.low");      // when no game has a winner, the line above the list says it once
  const rows = pairs.map(([a, b]) => {
    const item = el("li", "duel panel");
    item.append(named("h3", a.game_name));
    for (const [letter, card] of [["A", a], ["B", b]] as const) {
      const side = el("div", "duel__side"), mark = el("span", "letter", letter);
      side.dataset.side = mark.dataset.side = letter;
      if (isGiven(card)) {
        const bar = rangeBar(card, max), fps = el("div", "duel__fps");
        openBar(bar);
        fps.append(ltr(`${fpsRange(card.fps_low, card.fps_high)} FPS`));
        side.append(mark, bar, fps, verdictBadge(card.verdict, true));
      } else side.append(mark, noEstimate());
      item.append(side);
    }
    if (!isGiven(a) || !isGiven(b)) { item.append(el("p", "fine", t("cmp.cannot"))); return item; }
    const found = finding(a, b);
    if (found === "cmp.low") unsure += 1;
    if (mixed || found !== "cmp.low") item.append(el("p", "fine", t(found)));
    return item;
  });
  // the same count as on a laptop in the market: the low end decides
  const reach = (cards: GameCard[], line: number): number => cards.filter((card) => (card.fps_low ?? 0) >= line).length;
  const score = ([["A", pairs.map(([a]) => a)], ["B", pairs.map(([, b]) => b)]] as const).map(([who, cards]) => {
    const tile = el("div", "score__tile"), line = el("p"), number = el("strong"), top = el("div"), n = reach(cards, 30), letter = el("span", "letter", who);
    tile.dataset.side = letter.dataset.side = who;
    onSight(tile, () => tween(0, n, (x) => { number.textContent = String(Math.round(x)); }));
    number.textContent = String(n);
    top.append(letter, number, el("span", "", t("cmp.n30")));
    line.className = "fine";
    line.textContent = t("cmp.n60", { n: reach(cards, 60) });
    tile.append(top, line);
    return tile;
  });
  return { rows, score, without: pairs.filter((pair) => !both(pair)).length, unsure };
}
