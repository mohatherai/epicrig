// The dialog of one game: its large picture, the dial, what the range means at 30 and 60 FPS, and the parts the store page asks for.
// The arrows walk through the same list the card stands in.
import { getLang, setServerText, t } from "../i18n.js";
import { morph, reveal } from "../motion/move.js";
import { isGiven, type GameArtEntry, type GameCard, type Given, type RequirementGame } from "../types.js";
import { el, ltr, named } from "../utils/dom.js";
import { noEstimate, verdictBadge } from "./badge.js";
import { partTable } from "./checklist.js";
import { banner } from "./cover.js";
import { facts, making } from "./facts.js";
import { gauge } from "./gauge.js";
import { term } from "./term.js";

export interface GameView { game: GameCard; art: GameArtEntry | undefined; needs: RequirementGame | undefined; notes: string[] }

/** Only what the two numbers say: the low end holds the line, only the high end does, or neither. */
export function rungs(r: Given): HTMLElement {
  const list = el("ul", "rungs");
  for (const line of [30, 60]) {
    const state = r.fps_low >= line ? "yes" : r.fps_high >= line ? "maybe" : "no", item = el("li", "rung"), mark = el("i", "", { yes: "✓", maybe: "!", no: "✕" }[state]);
    item.dataset.state = state;
    mark.setAttribute("aria-hidden", "true");
    item.append(mark, ltr(`${line} FPS`, "strong"), el("span", "", t(`rung.${state}`)));
    list.append(item);
  }
  return list;
}

function content({ game, needs, notes, art }: GameView, small: string): Node[] {
  const head = el("header", "sheet__head"), words = el("div", "sheet__words"), body = el("div", "sheet__body"), dial = el("div", "stack center sheet__dial"), side = el("div", "stack");
  words.append(named("h3", game.game_name));
  if (game.year !== null) words.append(el("p", "fine", t("card.steam", { year: game.year })));
  head.append(banner(game.game_name, art?.image ?? null, art?.steam_app_id ?? game.steam_appid, small), words);
  const verdict = el("p");
  verdict.append(isGiven(game) ? verdictBadge(game.verdict) : noEstimate());
  if (isGiven(game)) { dial.append(gauge(game), verdict); side.append(rungs(game), facts(game)); }
  else dial.append(verdict);
  if (needs) {
    const box = el("section", "asks"), line = el("p", "asks__t");
    line.append(term("needs"));
    box.append(line, partTable(needs));
    side.append(box);
  }
  if (game.ram_note) { const ram = el("p", "callout callout--warn"); setServerText(ram, game.ram_note); side.append(ram); }
  side.append(...making(notes));
  body.append(dial, side);
  return [head, body];
}

const views = new WeakMap<Element, GameView>();
/** Every card says what it stands for, so the arrows can open its neighbour. */
export const remember = (item: HTMLElement, view: GameView): void => { views.set(item, view); };

let sheet: HTMLDialogElement | null = null, again: () => void = () => undefined;
/** The list was drawn again: pictures or store-page answers that came late also belong in the open dialog. */
export const refreshSheet = (): void => { if (sheet?.open) again(); };
export const closeSheet = (): void => { sheet?.close(); };

function tool(key: string, path: string, act: () => void): HTMLButtonElement {
  const button = el("button", "tool"), NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg"), line = document.createElementNS(NS, "path");
  button.type = "button";
  button.setAttribute("aria-label", t(key));
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  line.setAttribute("d", path);
  svg.append(line);
  button.append(svg);
  button.addEventListener("click", act);
  return button;
}

export function openSheet(start: HTMLElement): void {
  const list = start.parentElement;
  if (!list) return;                                  // the card was replaced in this very moment
  let key = start.dataset.game!;
  sheet?.remove();
  const box = sheet = el("dialog", "sheet"), view = el("div"), said = el("span", "sr"), tools = el("div", "sheet__tools");
  // the list may be drawn again while the dialog is open, so its cards are looked up each time
  const items = (): HTMLElement[] => [...list.children].filter((node): node is HTMLElement => views.has(node));
  const here = (): HTMLElement | undefined => items().find((item) => item.dataset.game === key);
  const thumb = (): HTMLElement | null => here()?.querySelector<HTMLElement>(".cover") ?? null;
  const near = (step: number): HTMLElement | undefined => { const all = items(), at = all.findIndex((item) => item.dataset.game === key); return at < 0 ? undefined : all[at + step]; };
  let last: GameView | null = null;
  function fill(): void {
    const item = here();
    if (!item) return;
    const shown = last = views.get(item)!;
    view.replaceChildren(...content(shown, item.querySelector<HTMLImageElement>(".cover img")?.currentSrc ?? ""));
    box.setAttribute("aria-label", shown.game.game_name);
    box.dataset.verdict = shown.game.verdict ?? "unknown";
    back.disabled = !near(-1);
    next.disabled = !near(1);
    reveal(view.querySelectorAll(".sheet__words, .sheet__dial, .sheet__body > .stack:last-child > *"));
  }
  again = () => {
    const item = here(), now = item && views.get(item);
    if (now && (now.needs !== last?.needs || now.art !== last?.art)) fill();
  };
  function go(step: number): void {
    const to = near(step);
    if (!to) return;
    key = to.dataset.game!;
    morph(() => { fill(); box.scrollTop = 0; });
    said.textContent = views.get(to)!.game.game_name;
  }
  // the picture of the card becomes the picture of the dialog, and back
  function swap(from: HTMLElement | null, change: () => void, to: () => HTMLElement | null): void {
    let end: HTMLElement | null = null;
    if (from) from.style.viewTransitionName = "cover";
    morph(() => { if (from) from.style.viewTransitionName = ""; change(); end = to(); if (end) end.style.viewTransitionName = "cover"; });
    setTimeout(() => { if (end) end.style.viewTransitionName = ""; }, 700);
  }
  const big = (): HTMLElement | null => box.querySelector<HTMLElement>(".cover");
  const close = (): void => { const moved = here() !== start ? here()?.querySelector("button") : null; swap(big(), () => { box.close(); moved?.focus(); }, thumb); };
  const back = tool("game.back", "M15 5l-7 7 7 7", () => go(-1)), next = tool("game.next", "M9 5l7 7-7 7", () => go(1)), shut = tool("close", "M6 6l12 12M18 6L6 18", close);
  back.classList.add("tool--turn");
  next.classList.add("tool--turn");
  said.setAttribute("role", "status");
  tools.append(back, next, shut);
  box.append(tools, view, said);
  box.addEventListener("click", (event) => { if (event.target === box) close(); });
  box.addEventListener("cancel", (event) => { event.preventDefault(); close(); });
  box.addEventListener("keydown", (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (step) { event.preventDefault(); go(getLang() === "ar" ? -step : step); }
  });
  box.addEventListener("close", () => { box.remove(); if (sheet === box) sheet = null; });
  document.body.append(box);
  swap(thumb(), () => { fill(); box.showModal(); }, big);
}
