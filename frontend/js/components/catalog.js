// "Games for this PC": a message, skeleton cards while loading, or the shared notes and one card per game.
import { getState, watch } from "../state.js";
import { byId, el, fillList } from "../utils/dom.js";
import { createGameCard } from "./gameCard.js";
import { skeletonCards } from "./skeleton.js";
const MESSAGES = {
    idle: "Press “Estimate performance” to see the games for your computer.",
    empty: "There are no games in the catalog yet.",
    error: "Could not load the games list.",
};
export function mountCatalog(onRetry) {
    const message = byId("catalog-message");
    const notes = byId("catalog-warnings");
    const cards = byId("catalog-cards");
    function showMessage(text, withRetry = false) {
        message.replaceChildren(el("span", "", text));
        if (withRetry) {
            const retry = el("button", "btn btn--secondary", "Try again");
            retry.type = "button";
            retry.addEventListener("click", onRetry);
            message.append(" ", retry);
        }
        message.hidden = false;
        notes.replaceChildren();
        cards.replaceChildren();
    }
    function showCatalog(catalog) {
        if (catalog.cards.length === 0) {
            showMessage(MESSAGES.empty);
            return;
        }
        const { art } = getState();
        message.hidden = true;
        fillList(notes, catalog.warnings);
        cards.replaceChildren(...catalog.cards.map((game, i) => createGameCard(game, art[game.game_key], i)));
    }
    watch((s) => s.catalog, (catalog) => {
        switch (catalog.status) {
            case "ready":
                showCatalog(catalog.data);
                break;
            case "error":
                showMessage(MESSAGES.error, true);
                break;
            case "loading":
                message.hidden = true;
                notes.replaceChildren();
                cards.replaceChildren(...skeletonCards());
                break;
            default:
                showMessage(MESSAGES.idle);
        }
    });
}
