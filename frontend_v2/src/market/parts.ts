// Pieces of the market pages: a laptop's card, its photos, its specs and the WhatsApp button.
import { getLang, t } from "../i18n.js";
import type { Tone } from "../types.js";
import { badge, label } from "../components/badge.js";
import { el, ltr, named } from "../utils/dom.js";
import { laptopPage, photoUrl, type Listing, type ReservationState, type Strength } from "./api.js";

export const price = (iqd: number): string => `${iqd.toLocaleString("en")} IQD`;
export const day = (iso: string): string => new Date(iso).toLocaleDateString(getLang() === "ar" ? "ar-IQ-u-nu-latn" : "en-GB", { dateStyle: "medium" });
export const conditionBadge = (condition: "new" | "used"): HTMLElement => label(t(`mk.${condition}`));

const STATE_TONE: Record<ReservationState, Tone> = { open: "good", wait_buyer: "good", wait_shop: "good", sold: "best", not_sold: "neutral", dispute: "warn", cancelled: "neutral", expired: "neutral" };
export const stateBadge = (state: ReservationState): HTMLElement => (STATE_TONE[state] === "neutral" ? label(t(`rv.${state}`)) : badge(t(`rv.${state}`), STATE_TONE[state]));
/** ABC-DEFG is easier to read aloud than ABCDEFG. */
export const spoken = (code: string): string => `${code.slice(0, 3)}-${code.slice(3)}`;

/** The first photo, or a drawn laptop when there is none. */
export function cover(path: string | undefined): HTMLElement {
  const box = el("span", "cover cover--laptop");
  box.setAttribute("aria-hidden", "true");
  if (path) { const image = el("img"); image.alt = ""; image.loading = "lazy"; image.src = photoUrl(path); box.append(image); }
  return box;
}

const strengthTone = (share: number): Tone => (share >= 0.66 ? "best" : share >= 0.33 ? "good" : "warn");
export function strengthBadge({ games_at_30: n, games_estimated: all }: Strength): HTMLElement {
  return n === null ? badge(t("mk.noEstimate"), "neutral") : badge(t("mk.runs", { n, all }), strengthTone(n / all));
}

export function laptopCard(laptop: Listing): HTMLLIElement {
  const item = el("li"), card = el("article", "panel game product"), text = el("div", "game__text"), head = el("h3"), link = el("a", "game__open"), line = el("p", "game__line");
  card.dataset.tilt = "";
  link.href = laptopPage(laptop.listing_id);
  link.append(el("bdi", "", laptop.title));
  head.append(link);
  line.append(ltr(price(laptop.price_iqd), "strong", "game__n"), conditionBadge(laptop.condition));
  text.append(head, line, ltr(`${laptop.gpu_name} · ${laptop.cpu_name} · ${laptop.ram_gb} GB`, "span", "fine product__parts"), strengthBadge(laptop));
  if (laptop.seller) text.append(el("p", "fine", [laptop.seller.name, laptop.seller.city].filter(Boolean).join(" · ")));
  if (laptop.featured) line.append(badge(t("pm.featured"), "best"));
  card.append(cover(laptop.photos[0]), text);
  item.append(card);
  return item;
}

function fact(name: string, text: string | HTMLElement): HTMLElement {
  const row = el("div"), dd = el("dd");
  dd.append(typeof text === "string" ? ltr(text) : text);
  row.append(el("dt", "", name), dd);
  return row;
}

/** Only what the shop filled in: nothing is guessed. */
export function specs(l: Pick<Listing, "gpu_name" | "cpu_name" | "ram_gb" | "storage_gb" | "storage_type" | "screen_inches" | "screen_resolution" | "refresh_hz" | "condition" | "warranty_months">): HTMLElement[] {
  const screen = [l.screen_inches && `${l.screen_inches}″`, l.screen_resolution?.replace("x", " × "), l.refresh_hz && `${l.refresh_hz} Hz`].filter(Boolean).join(" · ");
  const disk = [l.storage_gb && `${l.storage_gb.toLocaleString("en")} GB`, l.storage_type && t(`mk.${l.storage_type}`)].filter(Boolean).join(" ");
  return [fact(t("part.gpu"), l.gpu_name), fact(t("part.cpu"), l.cpu_name), fact(t("part.ram"), `${l.ram_gb} GB`),
    ...(disk ? [fact(t("mk.disk"), disk)] : []), ...(screen ? [fact(t("mk.screen"), screen)] : []), fact(t("mk.state"), el("span", "", t(`mk.${l.condition}`))),
    ...(l.warranty_months !== null ? [fact(t("mk.warranty"), el("span", "", l.warranty_months ? t("mk.months", { n: l.warranty_months }) : t("mk.noWarranty")))] : [])];
}

/** One large photo; the small ones below change it. */
export function gallery(laptop: Listing): HTMLElement {
  const box = el("div", "gallery"), main = el("img");
  if (!laptop.photos.length) { box.append(cover(undefined)); return box; }
  const buttons = laptop.photos.map((path, i) => {
    const button = el("button", "gallery__pick"), small = el("img");
    button.type = "button";
    button.setAttribute("aria-label", t("mk.photo", { name: laptop.title, n: i + 1 }));
    small.alt = "";
    small.src = photoUrl(path);
    button.append(small);
    button.addEventListener("click", () => pick(i));
    return button;
  });
  const pick = (chosen: number): void => {
    main.src = photoUrl(laptop.photos[chosen]!);
    main.alt = t("mk.photo", { name: laptop.title, n: chosen + 1 });
    buttons.forEach((button, i) => button.setAttribute("aria-pressed", String(i === chosen)));
  };
  pick(0);
  const frame = el("div", "gallery__main"), strip = el("div", "gallery__strip");
  frame.append(main);
  strip.append(...buttons);
  box.append(frame, ...(buttons.length > 1 ? [strip] : []));
  return box;
}

/** phone: digits with the country code. */
export function whatsapp(phone: string, message = "", key = "mk.wa", main = true): HTMLElement {
  const link = el("a", main ? "btn btn--main" : "btn");
  link.href = `https://wa.me/${phone}${message ? `?text=${encodeURIComponent(message)}` : ""}`;
  link.rel = "noopener noreferrer";
  link.target = "_blank";
  link.append(el("span", "", t(key)));
  return link;
}

/** In place of a shop or laptop that is not there. */
export function gone(): HTMLElement {
  const box = el("div", "panel stack"), back = el("a", "btn", t("mk.back"));
  back.href = "shops.html";
  box.append(named("h2", t("mk.gone")), back);
  return box;
}
