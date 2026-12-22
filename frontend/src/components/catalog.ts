// "Games for this PC": a message, skeleton cards while loading, or the shared notes and one card per game.
import { onLang, serverList, t } from "../i18n.js";
import { getState, watch } from "../state.js";
import type { CatalogResponse, Remote } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { scaleMax } from "../utils/format.js";
import { createGameCard } from "./gameCard.js";
import { skeletonCards } from "./skeleton.js";

export function mountCatalog(onRetry: () => void): void {
  const message = byId("catalog-message");
  const notes = byId("catalog-warnings");
  const cards = byId("catalog-cards");

  function showMessage(text: string, withRetry = false): void {
    message.replaceChildren(el("span", "", text));
    if (withRetry) {
      const retry = el("button", "btn btn--secondary", t("retry"));
      retry.type = "button";
      retry.addEventListener("click", onRetry);
      message.append(" ", retry);
    }
    message.hidden = false;
    notes.replaceChildren();
    cards.replaceChildren();
  }

  function showCatalog(catalog: CatalogResponse): void {
    if (catalog.cards.length === 0) {
      showMessage(t("catalog.empty"));
      return;
    }
    const { art, needs } = getState();
    const max = scaleMax(Math.max(...catalog.cards.map((game) => game.fps_high ?? 0)));
    message.hidden = true;
    serverList(notes, catalog.warnings);
    cards.replaceChildren(...catalog.cards.map((game, i) => createGameCard(game, art[game.game_key], i, max, needs[game.game_key])));
  }

  const render = (catalog: Remote<CatalogResponse>): void => {
    switch (catalog.status) {
      case "ready":
        showCatalog(catalog.data);
        break;
      case "error":
        showMessage(t("catalog.error"), true);
        break;
      case "loading":
        message.hidden = true;
        notes.replaceChildren();
        cards.replaceChildren(...skeletonCards());
        break;
      default:
        showMessage(t("catalog.idle"));
    }
  };
  watch((s) => s.catalog, render);
  // the store-page chips can arrive after the cards
  watch((s) => s.needs, () => { if (getState().catalog.status === "ready") render(getState().catalog); });
  onLang(() => render(getState().catalog));
}
