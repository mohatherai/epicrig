// One game: a card in the grid, and the dialog it opens into with all the evidence.
import { serverList, setServerText, t } from "../i18n.js";
import { morph, openBar } from "../motion/move.js";
import { isGiven, type GameArtEntry, type GameCard, type RequirementGame } from "../types.js";
import { el, ltr, named } from "../utils/dom.js";
import { fpsRange } from "../utils/format.js";
import { confidenceLine, noEstimate, verdictBadge } from "./badge.js";
import { needChips } from "./checklist.js";
import { cover } from "./cover.js";
import { facts } from "./facts.js";
import { gauge } from "./gauge.js";
import { rangeBar } from "./rangeBar.js";
import { term } from "./term.js";

export interface GameView { game: GameCard; art: GameArtEntry | undefined; needs: RequirementGame | undefined; notes: string[] }

const picture = ({ game, art }: GameView, eager = false): HTMLElement => cover(game.game_name, art?.image ?? null, art?.steam_app_id ?? game.steam_appid, eager);

function details({ game, needs, notes, art }: GameView, close: () => void): Node[] {
  const head = el("header", "sheet__head"), title = el("div"), shut = el("button", "tool", "✕"), body = el("div", "sheet__body"), side = el("div", "stack");
  shut.type = "button";
  shut.setAttribute("aria-label", t("close"));
  shut.addEventListener("click", close);
  title.append(named("h3", game.game_name));
  if (game.year !== null) title.append(el("p", "fine", t("card.steam", { year: game.year })));
  head.append(picture({ game, needs, notes, art }, true), title, shut);
  const dial = el("div", "stack center"), label = el("p", "fine"), verdict = el("p");
  if (isGiven(game)) {
    label.append(`${t("range.full")} · ${t("label.unmeasured")}`);
    verdict.append(verdictBadge(game.verdict));
    dial.append(gauge(game), label, verdict);
    side.append(facts(game));
  } else {
    verdict.append(noEstimate());
    dial.append(verdict);
  }
  if (needs) { const line = el("p"); line.append(term("needs")); side.append(line, needChips(needs)); }
  if (game.ram_note) { const ram = el("p", "callout callout--warn"); setServerText(ram, game.ram_note); side.append(ram); }
  if (notes.length > 0) { const list = el("ul", "notes"); serverList(list, notes); side.append(list); }
  body.append(dial, side);
  return [head, body];
}

let sheet: HTMLDialogElement | null = null;
function open(view: GameView, card: HTMLElement): void {
  sheet?.remove();
  const box = sheet = el("dialog", "sheet");
  box.setAttribute("aria-label", view.game.game_name);
  const small = card.querySelector<HTMLElement>(".cover")!;
  // the picture of the card becomes the picture of the dialog, and back
  const swap = (from: HTMLElement | null, to: HTMLElement | null, change: () => void): void => {
    if (from) from.style.viewTransitionName = "cover";
    morph(() => { if (from) from.style.viewTransitionName = ""; change(); if (to) to.style.viewTransitionName = "cover"; });
    setTimeout(() => { if (to) to.style.viewTransitionName = ""; }, 700);
  };
  const close = (): void => swap(box.querySelector(".cover"), small, () => { box.close(); });
  box.append(...details(view, close));
  box.addEventListener("click", (event) => { if (event.target === box) close(); });
  box.addEventListener("cancel", (event) => { event.preventDefault(); close(); });
  box.addEventListener("close", () => box.remove());
  document.body.append(box);
  swap(small, box.querySelector(".cover"), () => box.showModal());
}
export const closeSheet = (): void => { sheet?.close(); };

/** max: the shared end of the scale, so bars can be compared between cards. */
export function gameCard(view: GameView, max: number): HTMLLIElement {
  const { game } = view, item = el("li"), card = el("article", "panel game"), text = el("div", "game__text"), head = el("h3"), button = el("button", "game__open");
  card.dataset.tilt = "";
  item.dataset.game = game.game_key;
  button.type = "button";
  button.append(el("bdi", "", game.game_name), el("span", "sr", `. ${t("game.open")}`));
  button.addEventListener("click", () => open(view, card));
  head.append(button);
  const line = el("p", "game__line");
  if (isGiven(game)) {
    const number = ltr(fpsRange(game.fps_low, game.fps_high), "strong", "game__n"), bar = rangeBar(game, max);
    number.append(el("small", "", " FPS"));
    line.append(number, verdictBadge(game.verdict, true));
    text.append(head, line, bar, confidenceLine(game.confidence));
    openBar(bar);
  } else {
    line.append(noEstimate());
    text.append(head, line);
  }
  card.append(picture(view), text);
  item.append(card);
  return item;
}
