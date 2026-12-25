// "Every game on this laptop": the cautions that hold for all games once, then one row per game.
import { onLang, serverList, t } from "../i18n.js";
import { getState, watch } from "../state.js";
import type { CatalogResponse } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { scaleMax } from "../utils/format.js";
import { gameRow } from "./gameRow.js";
import { failure } from "./message.js";
import { skeletons } from "./skeleton.js";

const EXPECTED_GAMES = 14;

export function mountCatalog(onRetry: () => void): void {
  const section = byId("games"), message = byId("catalog-message"), notes = byId("catalog-notes"), rows = byId("catalog-rows");

  function show(cards: CatalogResponse): void {
    const { art, needs, estimate } = getState();
    const usable = cards.filter((card) => card.fps_low !== null && card.verdict !== null);
    if (usable.length === 0) message.replaceChildren(el("p", "muted", t("catalog.empty")));
    const shared = (usable[0]?.notes ?? []).filter((note) => usable.every((card) => card.notes.includes(note)));
    const said = estimate.status === "ready" ? estimate.data.warnings : [];     // already written in the answer above
    serverList(notes, shared.filter((note) => !said.includes(note)));
    if (usable.length > 0 && usable.length < cards.length) notes.append(el("li", "", t("catalog.without", { n: cards.length - usable.length })));
    const open = new Set(Array.from(rows.querySelectorAll<HTMLElement>("details[open]"), (row) => row.dataset.game));
    const max = scaleMax(Math.max(0, ...usable.map((card) => card.fps_high ?? 0)));
    rows.replaceChildren(...usable.map((card) =>
      gameRow(card, art[card.game_key], max, needs[card.game_key], card.notes.filter((note) => !shared.includes(note)))));
    rows.querySelectorAll<HTMLDetailsElement>("details").forEach((row) => { row.open = open.has(row.dataset.game); });
  }

  function draw(): void {
    const { catalog } = getState();
    section.hidden = catalog.status === "idle" || catalog.status === "hidden";
    message.replaceChildren();
    if (catalog.status === "ready") return show(catalog.data);
    notes.replaceChildren();
    rows.replaceChildren(...(catalog.status === "loading" ? skeletons(EXPECTED_GAMES, "row") : []));
    if (catalog.status === "error") message.replaceChildren(failure(catalog.message, onRetry));
  }
  watch((s) => s.catalog, draw);
  // the store-page answers, the pictures and the answer above can arrive after the rows
  const again = (): void => { if (getState().catalog.status === "ready") draw(); };
  watch((s) => s.needs, again);
  watch((s) => s.art, again);
  watch((s) => s.estimate, again);
  onLang(draw);
}
