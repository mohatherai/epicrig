// Placeholders shown while the server works, so the screen is never blank. Same sizes as the real content.
import { el } from "../utils/dom.js";

const CARD_COUNT = 8;

export function skeletonCards(): HTMLLIElement[] {
  return Array.from({ length: CARD_COUNT }, () => el("li", "skeleton skeleton--card"));
}

export function settingsSkeleton(): HTMLElement {
  const card = el("div", "card settings-card");
  card.setAttribute("aria-hidden", "true");
  card.append(
    el("div", "skeleton skeleton--figure"),
    el("div", "skeleton skeleton--line"),
    el("div", "skeleton skeleton--line"),
    el("div", "skeleton skeleton--badge"),
  );
  return card;
}
