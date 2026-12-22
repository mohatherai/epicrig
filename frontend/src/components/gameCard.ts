// One measured game: cover, FPS range with low / middle / high, verdict, evidence and what the store page asks for.
import type { GameArtEntry, GameCard, RequirementGame } from "../types.js";
import { setServerText, t } from "../i18n.js";
import { icon } from "../icons.js";
import { el, setVars, steamHeader } from "../utils/dom.js";
import { fpsRange, initials } from "../utils/format.js";
import { countUp } from "../utils/motion.js";
import { evidenceTerm, verdictBadge } from "./badge.js";
import { needChips } from "./checklist.js";
import { likelyBand, rangeBar } from "./rangeBar.js";
import { term } from "./term.js";

const MAX_STAGGER_STEPS = 10;                     // later cards do not wait longer than this
const EAGER_IMAGES = 4;                           // the first row loads at once; the rest wait until scrolled near

// The panel under every picture, drawn in code, so a card without a picture still looks finished.
function panel(name: string): HTMLElement {
  const box = el("div", "panel");
  box.setAttribute("aria-hidden", "true");
  box.append(el("span", "", initials(name)), icon("game"));
  return box;
}

function artFor(game: GameCard, art: GameArtEntry | undefined, index: number): HTMLElement {
  const frame = el("div", "game-card__art");
  frame.append(panel(game.display_name));
  const steam = art?.steam_app_id ? steamHeader(art.steam_app_id) : null;
  const first = art?.image ?? steam;
  if (!art || !first) return frame;
  const image = el("img");
  image.referrerPolicy = "no-referrer";
  image.src = first;
  image.alt = t("card.art", { name: game.display_name });
  image.loading = index < EAGER_IMAGES ? "eager" : "lazy";
  image.decoding = "async";
  if (art.width && art.height) {                  // the real size lets the browser reserve the space
    image.width = art.width;
    image.height = art.height;
  }
  const show = (): void => image.classList.add("is-loaded");
  image.addEventListener("load", show, { once: true });
  image.addEventListener("error", () => {         // our picture, then Steam's own, then the panel
    if (steam && image.src !== steam) image.src = steam;
    else image.remove();
  });
  frame.append(image);
  if (image.complete && image.naturalWidth > 0) show();
  return frame;
}

/** "Full range 34–93 FPS": the honest outer range, always next to the inner band. */
export function fullRange(low: number, high: number): HTMLElement {
  const line = el("p", "fine", `${t("range.full")} `);
  const numbers = el("bdi", "", `${fpsRange(low, high)} FPS`);
  numbers.dir = "ltr";
  line.append(numbers);
  return line;
}

/** max: the shared end of the scale, so bars can be compared from card to card. */
export function createGameCard(game: GameCard, art: GameArtEntry | undefined, index: number, max: number,
  needs: RequirementGame | undefined): HTMLLIElement {
  const card = el("li", "card card--lift game-card");
  setVars(card, { "--i": String(Math.min(index, MAX_STAGGER_STEPS)) });
  const quiet = index > 0;                        // one card is enough in the tab order
  const info = el("div", "game-card__info");
  const name = el("h3", "game-card__name", game.display_name);
  name.dir = "auto";
  info.append(name);
  // The year on Steam, only when known. Genre is not shown: it is marked unreliable.
  if (game.steam_release_year !== null) info.append(el("p", "fine", t("card.steam", { year: game.steam_release_year })));

  const { fps_low: low, fps_mid: mid, fps_high: high } = game;
  if (game.status === "ok" && low !== null && mid !== null && high !== null && game.verdict !== null) {
    const range = el("p", "game-card__fps");
    range.dir = "ltr";
    const likely = likelyBand(game);
    countUp(range, likely ?? [low, high], ([a, b]) => `${fpsRange(a ?? 0, b ?? 0)} FPS`);
    if (likely) {
      const label = el("p", "game-card__likely");
      label.append(term("likely", undefined, quiet));
      info.append(label);
    }
    info.append(range, rangeBar(low, mid, high, max, likely));
    if (likely) info.append(fullRange(low, high));
    info.append(verdictBadge(game.verdict));

    const facts = el("dl", "facts");
    const fact = (key: "confidence" | "samples", value: string): void => {
      const title = el("dt");
      title.append(term(key, undefined, quiet));
      const pair = el("div");
      pair.append(title, el("dd", "", value));
      facts.append(pair);
    };
    fact("confidence", t(`conf.${game.confidence}`));
    fact("samples", game.game_sample_count === null ? t("samples.none") : String(game.game_sample_count));
    info.append(el("p", "fine", t(game.estimate_label === "Estimate" || (game.game_sample_count ?? 0) > 0 ? "label.estimate" : "label.unmeasured")), facts);

    if (needs) {
      const title = el("p", "game-card__needs");
      title.append(term("needs", undefined, quiet));
      info.append(title, needChips(needs));
    }
    if (game.ram_warning) {
      const ram = el("p", "game-card__ram");
      setServerText(ram, game.ram_warning);
      info.append(ram);
    }
  } else {
    info.append(el("p", "game-card__none", t("card.none")));
  }

  const frame = artFor(game, art, index);
  const evidence = evidenceTerm(game.game_sample_count, quiet);
  evidence.classList.add("game-card__measured");
  frame.append(evidence);
  card.append(frame, info);
  return card;
}
