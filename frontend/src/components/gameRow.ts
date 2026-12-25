// One measured game as a row: picture, name, bar, most likely range and verdict. It opens to show the evidence.
import { serverList, setServerText, t } from "../i18n.js";
import type { GameArtEntry, GameCard, RequirementGame } from "../types.js";
import { el, ltr, named, steamHeader } from "../utils/dom.js";
import { fpsRange, initials } from "../utils/format.js";
import { verdictBadge } from "./badge.js";
import { needChips } from "./checklist.js";
import { confidenceLine, facts } from "./facts.js";
import { likelyBand, rangeBar } from "./rangeBar.js";
import { term } from "./term.js";

/** Our picture, then Steam's own, then the game's initials. The name is next to it, so the picture needs no words. */
function picture(name: string, art: GameArtEntry | undefined): HTMLElement {
  const box = el("span", "thumb");
  box.setAttribute("aria-hidden", "true");
  box.append(el("span", "", initials(name)));
  const steam = art?.steam_app_id ? steamHeader(art.steam_app_id) : null, first = art?.image ?? steam;
  if (!first) return box;
  const image = el("img");
  image.alt = "";
  image.loading = "lazy";
  image.decoding = "async";
  image.referrerPolicy = "no-referrer";
  image.addEventListener("error", () => { if (steam && image.src !== steam) image.src = steam; else image.remove(); });
  image.src = first;
  box.append(image);
  return box;
}

/** max: the shared end of the scale. notes: only what is true of this game and not of all of them. */
export function gameRow(game: GameCard, art: GameArtEntry | undefined, max: number, needs: RequirementGame | undefined, notes: string[]): HTMLLIElement {
  const item = el("li"), row = el("details", "row"), summary = el("summary"), more = el("div", "row__more");
  row.dataset.game = game.game_key;
  const title = el("span", "row__name");
  title.append(named("strong", game.display_name));
  if (game.steam_release_year !== null) title.append(el("span", "fine", t("card.steam", { year: game.steam_release_year })));
  const likely = likelyBand(game), [low, high] = likely ?? [game.fps_low!, game.fps_high!];
  const fps = ltr(`${fpsRange(low, high)} FPS`, "span", "row__fps");
  if (game.full) fps.append(confidenceLine(game));
  summary.append(picture(game.display_name, art), title, rangeBar(game.fps_low!, game.fps_mid!, game.fps_high!, max, likely),
    fps, verdictBadge(game.verdict!, true));

  const extra = el("div", "stack");
  if (needs) {
    const line = el("p");
    line.append(term("needs"));
    extra.append(line, needChips(needs));
  }
  if (game.ram_warning) {
    const ram = el("p", "callout callout--warn hint");
    setServerText(ram, game.ram_warning);
    extra.append(ram);
  }
  if (notes.length > 0) {
    const list = el("ul", "notes");
    serverList(list, notes);
    extra.append(list);
  }
  more.append(facts(game));
  if (extra.childElementCount > 0) more.append(extra);
  row.append(summary, more);
  item.append(row);
  return item;
}
