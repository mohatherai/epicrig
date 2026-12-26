// Covers to pick a game from: the same choice as the list in the form, made with the eyes.
import type { GameArt, Options } from "../types.js";
import { full } from "../motion/prefs.js";
import { getLang } from "../i18n.js";
import { byId, el } from "../utils/dom.js";
import { poster } from "./cover.js";

/** Our choice of well-known games, in this order; names that are not in the list are left out. */
export const SHOWN = ["playerUnknownsBattlegrounds", "Valorant", "fortnite", "grandTheftAuto5", "Counter-Strike 2", "EA Sports FC 25", "leagueOfLegends", "minecraft", "apexLegends", "Call of Duty: Warzone 2.0",
  "Red Dead Redemption 2", "Cyberpunk 2077", "Elden Ring", "The Witcher 3: Wild Hunt", "Forza Horizon 5", "God of War", "rocketLeague", "dota2", "Rainbow Six Siege", "Black Myth: Wukong", "Hogwarts Legacy", "rust"];

export function mountRail(games: Options["games"], art: GameArt, onPick: (key: string) => void): { mark(key: string): void } {
  const list = byId("rail"), known = new Map(games.map((game) => [game.key, game]));
  const buttons = SHOWN.flatMap((key) => {
    const game = known.get(key);
    if (!game) return [];
    const item = el("li"), button = el("button", "poster"), name = el("span", "poster__name");
    button.type = "button";
    button.dataset.key = key;
    name.append(el("bdi", "", game.name));
    button.append(poster(game.name, art[key]?.image ?? null, art[key]?.steam_app_id ?? game.steam_appid), name);
    button.addEventListener("click", () => { if (!dragged) onPick(key); });
    item.append(button);
    list.append(item);
    return [button];
  });
  const move = (steps: number): void => list.scrollBy({ left: steps * list.clientWidth * 0.8 * (getLang() === "ar" ? -1 : 1), behavior: full() ? "smooth" : "auto" });
  byId("rail-next").addEventListener("click", () => move(1));
  byId("rail-back").addEventListener("click", () => move(-1));

  // a mouse can pull the shelf; a finger already can
  let from: number | null = null, start = 0, dragged = false;
  list.addEventListener("pointerdown", (event) => { dragged = false; if (event.pointerType === "mouse" && event.button === 0) { from = event.clientX; start = list.scrollLeft; } });
  addEventListener("pointermove", (event) => {
    if (from === null) return;
    if (Math.abs(event.clientX - from) > 6) dragged = true;
    if (dragged) list.scrollLeft = start - (event.clientX - from);
  });
  addEventListener("pointerup", () => { from = null; });
  list.addEventListener("dragstart", (event) => event.preventDefault());

  return { mark(key) { buttons.forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.key === key))); } };
}
