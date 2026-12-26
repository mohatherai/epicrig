// The moving strip under the Check page's number: games we know and short facts. Decoration for the eyes: the shelf below it does the same with a keyboard.
import { onLang, t } from "../i18n.js";
import { full } from "../motion/prefs.js";
import type { GameArt, Options } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { cover } from "./cover.js";
import { SHOWN } from "./rail.js";

const FACTS = ["tick.games", "tick.30", "tick.60", "tick.account", "tick.market"], GAMES = 15;

export function mountTicker(games: Options["games"], art: GameArt, onPick: (key: string) => void): void {
  const box = byId("ticker"), run = el("div", "ticker__run");
  // games that are not on the shelf, spread over the whole list
  const others = games.filter((g) => !SHOWN.includes(g.key) && (art[g.key]?.image || art[g.key]?.steam_app_id || g.steam_appid)), step = Math.max(1, Math.floor(others.length / GAMES));
  const chosen = others.filter((_, i) => i % step === 0).slice(0, GAMES);
  function lane(): HTMLElement {
    const part = el("div", "ticker__lane");
    chosen.forEach((game, i) => {
      if (i % 3 === 0) part.append(el("span", "ticker__fact", t(FACTS[i / 3]!, { n: games.length })));
      const button = el("button", "ticker__game");
      button.type = "button";
      button.tabIndex = -1;
      button.append(cover(game.name, art[game.key]?.image ?? null, art[game.key]?.steam_app_id ?? game.steam_appid), el("bdi", "", game.name));
      button.addEventListener("click", () => onPick(game.key));
      part.append(button);
    });
    return part;
  }
  const draw = (): void => run.replaceChildren(lane(), lane());        // twice, so the end meets the start
  draw();
  onLang(draw);
  box.replaceChildren(run);

  // the strip runs faster while the page is scrolled, then settles
  let last = scrollY, rate = 1, awake = false;
  const settle = (): void => {
    rate += (1 - rate) * 0.06;
    run.getAnimations()[0]?.updatePlaybackRate(rate);
    if (rate > 1.02) requestAnimationFrame(settle); else awake = false;
  };
  addEventListener("scroll", () => {
    rate = Math.min(6, Math.max(rate, 1 + Math.abs(scrollY - last) / 12));
    last = scrollY;
    if (!awake && full()) { awake = true; requestAnimationFrame(settle); }
  }, { passive: true });
}
