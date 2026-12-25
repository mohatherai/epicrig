// A long list of games starts short; one button shows the rest.
import { t } from "../i18n.js";

const FIRST = 24;

/** The part of the list to show now. The button is hidden when nothing is left. */
export function firstPart<T>(items: T[], all: boolean, button: HTMLButtonElement): T[] {
  button.hidden = all || items.length <= FIRST;
  button.querySelector("span")!.textContent = t("games.all", { n: items.length });
  return all ? items : items.slice(0, FIRST);
}
