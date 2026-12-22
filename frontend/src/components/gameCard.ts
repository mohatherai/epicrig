// One game in "Games for this PC": picture on top, dark gradient, then name, range and verdict.
import type { GameArtEntry, GameCard } from "../types.js";
import { icon } from "../icons.js";
import { el, setVars } from "../utils/dom.js";
import { fpsRange } from "../utils/format.js";
import { countUp } from "../utils/motion.js";
import { verdictBadge } from "./badge.js";

const MAX_STAGGER_STEPS = 10;                     // later cards do not wait longer than this

const EAGER_IMAGES = 4;                           // the first row loads at once; the rest wait until scrolled near

// Each game without art gets its own green; unknown games fall back to a hash of the key (colours 1 to 4).
const PANEL_FOR: Record<string, number> = {
  leagueOfLegends: 1, minecraft: 2, fortnite: 3, callOfDutyBlackOps4: 4,
};
function panelNumber(key: string): number {
  if (key in PANEL_FOR) return PANEL_FOR[key] ?? 0;
  let sum = 0;
  for (const ch of key) sum += ch.charCodeAt(0);
  return (sum % 4) + 1;
}

// The branded panel: a small controller icon and the game name, drawn in code (no picture, no logo).
// It sits under every picture, so a card is never an empty box while the picture loads or if it fails.
function panel(name: string, key: string, withArt: boolean): HTMLElement {
  const box = el("div", `panel panel--${withArt ? 0 : panelNumber(key)}`);
  box.setAttribute("aria-hidden", "true");        // the card's own heading names the game
  box.append(icon("game"), el("span", "panel__name", name));
  return box;
}

function artFor(game: GameCard, art: GameArtEntry | undefined, index: number): HTMLElement {
  const name = game.display_name;
  const frame = el("div", "game-card__art");
  const withArt = Boolean(art?.image);
  frame.append(panel(name, game.game_key, withArt));
  if (!art?.image) return frame;
  const image = el("img");
  image.src = art.image;
  image.alt = `Game art: ${name}`;
  image.loading = index < EAGER_IMAGES ? "eager" : "lazy";
  image.decoding = "async";
  if (art.width && art.height) {                  // the real size lets the browser reserve the space
    image.width = art.width;
    image.height = art.height;
  }
  const show = (): void => image.classList.add("is-loaded");
  image.addEventListener("load", show, { once: true });
  image.addEventListener("error", () => image.remove(), { once: true });   // the panel stays
  frame.append(image);
  if (image.complete && image.naturalWidth > 0) show();
  return frame;
}

export function createGameCard(game: GameCard, art: GameArtEntry | undefined, index: number): HTMLLIElement {
  const card = el("li", "card card--lift game-card");
  setVars(card, { "--i": String(Math.min(index, MAX_STAGGER_STEPS)) });
  const info = el("div", "game-card__info");
  // With no picture the panel shows the name large, so the heading stays only for screen readers.
  const hasArt = Boolean(art?.image);
  info.append(el("h3", hasArt ? "game-card__name" : "game-card__name sr-only", game.display_name));

  // The year on Steam, only when known. Genre is not shown: it is marked unreliable.
  if (game.steam_release_year !== null) {
    info.append(el("p", "game-card__facts", `On Steam: ${game.steam_release_year}`));
  }

  if (game.status === "ok" && game.fps_low !== null && game.fps_high !== null && game.verdict !== null) {
    const range = el("p", "game-card__fps");
    countUp(range, [game.fps_low, game.fps_high], ([low, high]) => `${fpsRange(low ?? 0, high ?? 0)} FPS`);
    info.append(range, verdictBadge(game.verdict_label ?? "", game.verdict));
    const samples = game.sample_count === null ? "samples unknown" : `samples: ${game.sample_count}`;
    info.append(el("p", "game-card__facts", `${game.estimate_label} · ${game.confidence} confidence · ${samples}`));
    if (game.ram_warning) info.append(el("p", "game-card__facts", game.ram_warning));
  } else {
    info.append(el("p", "game-card__none", "No estimate for this game"));
  }

  card.append(artFor(game, art, index), el("div", "game-card__scrim"), info);
  return card;
}
