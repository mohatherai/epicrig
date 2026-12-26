// One game in the grid. Pressing it opens the dialog with all the evidence (gameSheet.ts).
import { t } from "../i18n.js";
import { openBar } from "../motion/move.js";
import { isGiven } from "../types.js";
import { el, ltr } from "../utils/dom.js";
import { fpsRange } from "../utils/format.js";
import { noEstimate, verdictBadge } from "./badge.js";
import { cover } from "./cover.js";
import { openSheet, remember, type GameView } from "./gameSheet.js";
import { rangeBar } from "./rangeBar.js";

/** max: the shared end of the scale, so bars can be compared between cards. */
export function gameCard(view: GameView, max: number): HTMLLIElement {
  const { game, art } = view, item = el("li"), card = el("article", "panel game"), text = el("div", "game__text"), head = el("h3"), button = el("button", "game__open");
  card.dataset.tilt = "";
  item.dataset.game = game.game_key;
  remember(item, view);
  button.type = "button";
  button.append(el("bdi", "", game.game_name), el("span", "sr", `. ${t("game.open")}`));
  button.addEventListener("click", () => openSheet(item));
  head.append(button);
  const line = el("p", "game__line");
  if (isGiven(game)) {
    const number = ltr(fpsRange(game.fps_low, game.fps_high), "strong", "game__n"), bar = rangeBar(game, max);
    number.append(el("small", "", " FPS"));
    line.append(number, verdictBadge(game.verdict, true));
    text.append(head, line, bar);
    openBar(bar);
  } else {
    line.append(noEstimate());
    text.append(head, line);
  }
  card.append(cover(game.game_name, art?.image ?? null, art?.steam_app_id ?? game.steam_appid), text);
  item.append(card);
  return item;
}
