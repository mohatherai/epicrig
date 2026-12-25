// The end of an agreement, on the shop's page and on the admin's: what will happen, then one deliberate press.
import { t } from "../i18n.js";
import type { Tone } from "../types.js";
import { el } from "../utils/dom.js";
import type { Ending, MyShop, ShopRow, ShopStatus } from "./api.js";
import { attempt, button } from "./form.js";
import { date, iqd, TONE } from "./parts.js";

export const stateOf = (shop: MyShop | ShopRow): ShopStatus | "ended" => (shop.ended ? "ended" : shop.status);
export const stateTone = (shop: MyShop | ShopRow): Tone => (shop.ended ? "neutral" : TONE[shop.status]);

/** Null while nobody gave notice. */
export function endingNotice(shop: Ending): HTMLElement | null {
  if (!shop.ends_at) return null;
  const box = el("div", "callout callout--warn stack"), who = t(`en.by.${shop.ended_by!}`);
  box.append(el("p", "", t(shop.ended ? "en.over" : "en.coming", { date: date(shop.ends_at), who })), el("p", "", shop.owed_iqd > 0 ? t("en.owes", { n: iqd(shop.owed_iqd) }) : t("en.due")));
  return box;
}

export function endingForm(days: number, act: () => Promise<void>): HTMLElement {
  const box = el("details", "ending"), problem = el("p", "problem");
  problem.setAttribute("role", "alert");
  problem.hidden = true;
  const press: HTMLButtonElement = button("en.go", () => void attempt(press, problem, act));
  press.firstElementChild!.textContent = t("en.go", { n: days });
  box.append(el("summary", "", t("en.t")), el("p", "", t("en.p", { n: days })), el("p", "", t("en.final")), press, problem);
  return box;
}
