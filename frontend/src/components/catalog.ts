// "Every game on this laptop": cautions that hold for all games once, then one card per game.
import { onLang, serverList, t } from "../i18n.js";
import { reveal } from "../motion/move.js";
import { getState, watch } from "../state.js";
import { isGiven, type CatalogResponse } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { scaleMax } from "../utils/format.js";
import { gameCard } from "./gameCard.js";
import { closeSheet, refreshSheet } from "./gameSheet.js";
import { failure } from "./message.js";
import { firstPart } from "./more.js";
import { skeletons } from "./skeleton.js";

export function mountCatalog(onRetry: () => void): void {
  const section = byId("games"), message = byId("catalog-message"), notes = byId("catalog-notes"), list = byId("catalog-cards"), more = byId<HTMLButtonElement>("catalog-more");
  let fresh = true, all = false;
  function show(cards: CatalogResponse): void {
    const { art, needs, estimate } = getState();
    const usable = cards.filter(isGiven), compared = usable.length ? usable : cards;
    if (usable.length === 0) message.replaceChildren(el("p", "muted", t("catalog.empty")));
    const shared = (compared[0]?.details ?? []).filter((note) => compared.every((card) => card.details.includes(note)));
    const said = estimate.status === "ready" ? estimate.data.details : [];     // already written in the answer above
    serverList(notes, shared.filter((note) => !said.includes(note)));
    if (usable.length > 0 && usable.length < cards.length) notes.append(el("li", "", t("catalog.without", { n: cards.length - usable.length })));
    const max = scaleMax(Math.max(0, ...usable.map((card) => card.fps_high)));
    list.replaceChildren(...firstPart(cards, all, more).map((game) => gameCard({ game, art: art[game.game_key], needs: needs[game.game_key], notes: game.details.filter((note) => !shared.includes(note)) }, max)));
    if (fresh) reveal(list.children);
    fresh = false;
    refreshSheet();
  }
  function draw(): void {
    const { catalog } = getState();
    section.hidden = catalog.status === "idle";
    message.replaceChildren();
    if (catalog.status === "ready") return show(catalog.data);
    fresh = true;
    all = false;
    more.hidden = true;
    notes.replaceChildren();
    list.replaceChildren(...(catalog.status === "loading" ? skeletons(8, "card") : []));
    if (catalog.status === "error") message.replaceChildren(failure(catalog.message, onRetry));
  }
  more.addEventListener("click", () => {
    const before = list.children.length;
    all = true;
    draw();
    reveal([...list.children].slice(before));
    list.children[before]?.querySelector<HTMLElement>("button")?.focus();
  });
  watch((s) => s.catalog, draw);
  // store-page answers and pictures can arrive after the cards
  const again = (): void => { if (getState().catalog.status === "ready") draw(); };
  watch((s) => s.needs, again);
  watch((s) => s.art, again);
  watch((s) => s.estimate, again);
  onLang(() => { closeSheet(); draw(); });
}
