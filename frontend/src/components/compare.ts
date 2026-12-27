// The answer of the Compare page: the count of each laptop, the games only one of them plays, and every game on one scale.
import { t } from "../i18n.js";
import { onSight, openBar, tween } from "../motion/move.js";
import { isGiven, type GameArt, type GameCard, type Given } from "../types.js";
import { el, ltr, named, setVars } from "../utils/dom.js";
import { fpsRange, scaleMax } from "../utils/format.js";
import { verdictBadge } from "./badge.js";
import { cover } from "./cover.js";
import { rangeBar } from "./rangeBar.js";

/** Without a likely number: the middle of the range, as FPS ratios go. Used to compare, never shown. */
const middle = (r: Given): number => r.fps_likely ?? Math.sqrt(r.fps_low * r.fps_high);

type Finding = "cmp.a" | "cmp.b" | "cmp.aMaybe" | "cmp.bMaybe" | "cmp.same" | "cmp.low";
/** What the two ranges allow us to say, and no more. A rough guess on either side never names a winner. */
function finding(a: Given, b: Given): Finding {
  if (a.confidence === "low" || b.confidence === "low") return "cmp.low";
  if (a.fps_low > b.fps_high) return "cmp.a";
  if (b.fps_low > a.fps_high) return "cmp.b";
  const [one, two] = [middle(a), middle(b)], gap = (two - one) / Math.max(1, Math.min(one, two));
  return Math.abs(gap) < 0.1 ? "cmp.same" : gap > 0 ? "cmp.bMaybe" : "cmp.aMaybe";
}

export interface Pair { a: GameCard & Given; b: GameCard & Given; found: Finding }
/** Games with an estimate on both laptops; the others are only counted. */
export function pairUp(first: GameCard[], second: GameCard[]): { pairs: Pair[]; without: number } {
  const other = new Map(second.map((card) => [card.game_key, card])), pairs: Pair[] = [];
  let without = 0;
  for (const a of first) {
    const b = other.get(a.game_key);
    if (b && isGiven(a) && isGiven(b)) pairs.push({ a, b, found: finding(a, b) }); else without += 1;
  }
  return { pairs, without };
}

/** The low end decides, as on a laptop in the market. */
const reaches = (r: Given, fps: number): boolean => r.fps_low >= fps;
export type Group = "all" | "onlyA" | "onlyB" | "both30" | "both60";
export const GROUPS: Record<Group, (pair: Pair) => boolean> = {
  all: () => true,
  onlyA: ({ a, b }) => reaches(a, 30) && !reaches(b, 30),
  onlyB: ({ a, b }) => reaches(b, 30) && !reaches(a, 30),
  both30: ({ a, b }) => reaches(a, 30) && reaches(b, 30),
  both60: ({ a, b }) => reaches(a, 60) && reaches(b, 60),
};
export const topOf = (pairs: Pair[]): number => scaleMax(Math.max(0, ...pairs.flatMap(({ a, b }) => [a.fps_high, b.fps_high])));

const pictureOf = (card: GameCard, art: GameArt): HTMLElement => cover(card.game_name, art[card.game_key]?.image ?? null, art[card.game_key]?.steam_app_id ?? card.steam_appid);
function letterOf(who: "A" | "B"): HTMLElement { const node = el("span", "letter", who); node.dataset.side = who; return node; }

/** max: one scale for every game. mixed: false when no game has a winner; the line above the list says it once then. */
export function duel({ a, b, found }: Pair, art: GameArt, max: number, mixed: boolean): HTMLElement {
  const item = el("li", "duel panel"), top = el("div", "duel__top"), sides = el("div", "duel__sides"), wins = found.startsWith("cmp.a") ? "A" : found.startsWith("cmp.b") ? "B" : "";
  item.dataset.tilt = "";
  top.append(pictureOf(a, art), named("h3", a.game_name));
  for (const [who, card] of [["A", a], ["B", b]] as const) {
    const side = el("div", "duel__side"), line = el("div", "duel__line"), bar = rangeBar(card, max), number = ltr(fpsRange(card.fps_low, card.fps_high), "strong", "duel__fps");
    side.dataset.side = who;
    side.classList.toggle("is-ahead", wins === who);
    number.append(el("small", "", " FPS"));
    line.append(letterOf(who), number, verdictBadge(card.verdict, true));
    openBar(bar);
    side.append(line, bar);
    sides.append(side);
  }
  item.append(top, sides);
  if (mixed || found !== "cmp.low") item.append(el("p", "duel__found", t(found)));
  return item;
}

/** Two counts that pull on one rope, from the middle outwards. */
export function scoreboard(pairs: Pair[], names: [string, string]): HTMLElement[] {
  const count = (who: "a" | "b", fps: number): number => pairs.filter((pair) => reaches(pair[who], fps)).length;
  return (["a", "b"] as const).map((who, i) => {
    const n = count(who, 30), letter = who.toUpperCase() as "A" | "B", tile = el("div", "score__tile"), top = el("div", "score__top"), number = el("strong"), bar = el("div", "score__bar"), words = el("p", "", t("cmp.n30"));
    tile.dataset.side = letter;
    top.append(letterOf(letter), ltr(names[i]!, "span", "score__name"));
    const step = (x: number): void => { number.textContent = String(Math.round(x)); setVars(bar, { "--width": `${pairs.length ? (x / pairs.length) * 100 : 0}%` }); };
    step(n);
    onSight(tile, () => tween(0, n, step));
    const line = el("div", "score__line");
    line.append(number, words);
    tile.append(top, line, bar, el("p", "fine", t("cmp.n60", { n: count(who, 60) })));
    return tile;
  });
}

const FEW = 7;
/** The covers of the games that reach 30 FPS on one laptop only. */
export function onlyOn(pairs: Pair[], art: GameArt, show: (group: Group) => void): HTMLElement[] {
  return (["onlyA", "onlyB"] as const).flatMap((group) => {
    const games = pairs.filter(GROUPS[group]), who = group === "onlyA" ? "A" : "B";
    if (!games.length) return [];
    const box = el("button", "only panel"), head = el("span", "only__t"), shelf = el("span", "only__shelf");
    box.type = "button";
    box.dataset.side = who;
    head.append(letterOf(who), el("strong", "", String(games.length)), el("span", "", t(`cmp.${group}P`)));
    shelf.append(...games.slice(0, FEW).map(({ a }) => pictureOf(a, art)));
    if (games.length > FEW) shelf.append(ltr(`+${games.length - FEW}`, "span", "only__more"));
    box.append(head, shelf);
    box.addEventListener("click", () => show(group));
    return [box];
  });
}
