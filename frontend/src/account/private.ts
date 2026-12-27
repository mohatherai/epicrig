// What is different for a private seller's laptop: its way through the approval, its days, and the featured place.
import { badge, label } from "../components/badge.js";
import { t } from "../i18n.js";
import { laptopPage } from "../market/api.js";
import { day, price } from "../market/parts.js";
import { notify } from "../state.js";
import type { Tone } from "../types.js";
import { el } from "../utils/dom.js";
import { askFeatured, cancelFeatured, sendPrivate, takeOff, type OwnLaptop, type SellerRules } from "./api.js";
import { pressing } from "./form.js";

const TONE: Partial<Record<OwnLaptop["status"], Tone>> = { active: "best", waiting: "good", rejected: "warn", expired: "warn" };
export const SENDABLE: ReadonlySet<OwnLaptop["status"]> = new Set<OwnLaptop["status"]>(["draft", "rejected", "hidden", "sold", "expired"]);
export const privateMark = ({ status }: OwnLaptop): HTMLElement => { const tone = TONE[status]; return tone ? badge(t(`pv.s.${status}`), tone) : label(t(`pv.s.${status}`)); };

export function privatePart(laptop: OwnLaptop, rules: SellerRules, text: HTMLElement, buttons: HTMLElement, put: (next: OwnLaptop) => void): void {
  const { listing_id: id, status, featured } = laptop, press = (key: string, act: () => Promise<OwnLaptop>, done: string, main = false): void => pressing(buttons, key, async () => { put(await act()); notify("good", t(done)); }, main);
  if (status === "rejected" && laptop.reject_reason) text.append(el("p", "callout callout--warn", t("pv.why", { reason: laptop.reject_reason })));
  if (status === "active") {
    text.append(el("p", "fine", `${t("pv.until", { date: day(laptop.expires_on!) })}. ${t("pv.edit")}`));
    const link = el("a", "btn", t("la.see"));
    link.href = laptopPage(id);
    buttons.append(link);
  }
  if (featured) text.append(el("p", "callout", featured.ends_on ? t("pv.on", { date: day(featured.ends_on) }) : t("pv.asked", { price: price(featured.price_iqd), days: featured.days })));
  if (SENDABLE.has(status)) press("pv.send", () => sendPrivate(id), "pv.sent", true);
  if (status === "active") press("pv.isSold", () => takeOff(id, true), "pv.offDone");
  if (status === "active" || status === "waiting") press("pv.off", () => takeOff(id, false), "pv.offDone");
  if (featured && !featured.ends_on) press("pv.unask", () => cancelFeatured(id), "pv.unasked");
  if (status === "active" && !featured && rules.featured_price_iqd && rules.featured_days) {
    press("pv.ask", () => askFeatured(id), "pv.askedDone");
    [...buttons.querySelectorAll(".btn")].at(-1)!.firstElementChild!.textContent = t("pv.ask", { price: price(rules.featured_price_iqd), days: rules.featured_days });
  }
}
