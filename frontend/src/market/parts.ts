// Pieces of the market pages: a laptop's card, its photos, its specs and the WhatsApp button.
import { getLang, t } from "../i18n.js";
import type { Tone } from "../types.js";
import { badge, label } from "../components/badge.js";
import { morph, onSight, tween } from "../motion/move.js";
import { el, ltr, named, setVars } from "../utils/dom.js";
import { laptopPage, photoUrl, type Listing, type ReservationState, type Strength } from "./api.js";
import { pickButton } from "./tray.js";

export const price = (iqd: number): string => `${iqd.toLocaleString("en")} IQD`;
export const day = (iso: string): string => new Date(iso).toLocaleDateString(getLang() === "ar" ? "ar-IQ-u-nu-latn" : "en-GB", { dateStyle: "medium" });
export const conditionBadge = (condition: "new" | "used"): HTMLElement => label(t(`mk.${condition}`));

const STATE_TONE: Record<ReservationState, Tone> = { open: "good", wait_buyer: "good", wait_shop: "good", sold: "best", not_sold: "neutral", dispute: "warn", cancelled: "neutral", expired: "neutral" };
export const stateBadge = (state: ReservationState): HTMLElement => (STATE_TONE[state] === "neutral" ? label(t(`rv.${state}`)) : badge(t(`rv.${state}`), STATE_TONE[state]));
/** ABC-DEFG is easier to read aloud than ABCDEFG. */
export const spoken = (code: string): string => `${code.slice(0, 3)}-${code.slice(3)}`;

const NS = "http://www.w3.org/2000/svg";
function drawing(className: string, d: string, box = "0 0 24 24"): SVGSVGElement {
  const svg = document.createElementNS(NS, "svg"), path = document.createElementNS(NS, "path");
  svg.setAttribute("viewBox", box);
  svg.setAttribute("aria-hidden", "true");
  if (className) svg.setAttribute("class", className);
  path.setAttribute("d", d);
  svg.append(path);
  return svg;
}
const ICON = { gpu: "M3 7h18v10H3zM3 20V5M8 12a2 2 0 1 0 4 0 2 2 0 0 0-4 0M15 10h3M15 14h3", cpu: "M7 7h10v10H7zM10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4", ram: "M3 8h18v8H3zM7 11v2M11 11v2M15 11v2M6 16v2M18 16v2" };
export const arrow = (): SVGSVGElement => drawing("go", "M5 12h14M13 6l6 6-6 6");

/** A laptop on its plate: the first photo, or a drawn laptop when there is none. Moving the mouse across shows the other photos. */
export function stage(photos: string[], eager = false): HTMLElement {
  const box = el("div", "stage"), first = photos[0];
  box.setAttribute("aria-hidden", "true");
  if (!first) { box.append(drawing("stage__none", "M22 14h76v48H22zM10 70h100l-6 6H16zM50 70h20", "0 0 120 90")); return box; }
  const image = el("img");
  image.alt = "";
  image.loading = eager ? "eager" : "lazy";
  image.src = photoUrl(first);
  box.append(image);
  if (photos.length > 1) {
    const dots = el("span", "stage__dots"), marks = photos.map(() => el("i")), ready = new Set([0]);
    let shown = 0;
    const show = (n: number): void => {
      shown = n;
      marks.forEach((mark, i) => mark.classList.toggle("is-on", i === n));
      if (ready.has(n)) { image.src = photoUrl(photos[n]!); return; }
      const next = new Image();                      // change only when the photo is here, so nothing flashes
      next.onload = () => { ready.add(n); if (shown === n) image.src = next.src; };
      next.src = photoUrl(photos[n]!);
    };
    dots.append(...marks);
    marks[0]!.classList.add("is-on");
    box.append(dots);
    // the whole card is one link that lies over the photo, so the card listens
    queueMicrotask(() => {
      const card = box.closest<HTMLElement>(".product, .spot__card") ?? box;
      card.addEventListener("pointermove", (event) => {
        if (event.pointerType !== "mouse") return;
        const at = box.getBoundingClientRect(), n = event.clientY > at.bottom ? 0 : Math.min(photos.length - 1, Math.max(0, Math.floor(((event.clientX - at.left) / at.width) * photos.length)));
        if (n !== shown) show(n);
      }, { passive: true });
      card.addEventListener("pointerleave", () => { if (shown) show(0); });
    });
  }
  return box;
}

/** "160 of 202 games reach 30 FPS" with a bar that fills. big: the laptop's own page. */
export function power({ games_at_30: n, games_estimated: all }: Strength, big = false): HTMLElement {
  if (n === null) return badge(t("mk.noEstimate"), "neutral");
  const box = el("div", big ? "power power--big" : "power"), bar = el("div", "power__bar"), words = el("p");
  if (big) { const number = el("strong", "", String(n)); words.append(number, ` ${t("mk.runs", { n: "", all }).trim()}`); onSight(box, () => tween(0, n, (x) => { number.textContent = String(Math.round(x)); })); }
  else words.textContent = t("mk.runs", { n, all });
  const fill = (x: number): void => setVars(bar, { "--width": `${(x / all) * 100}%` });
  fill(n);
  onSight(box, () => tween(0, n, fill));
  box.append(words, bar);
  return box;
}

export function priceTag(iqd: number, tag: "p" | "strong" = "p"): HTMLElement {
  const node = el(tag, "price", iqd.toLocaleString("en"));
  node.dir = "ltr";
  node.append(el("small", "", " IQD"));
  return node;
}
export function tags(laptop: Pick<Listing, "condition" | "featured">, extra?: string): HTMLElement {
  const box = el("div", "tags");
  if (laptop.featured) box.append(badge(t("pm.featured"), "hot"));
  if (extra) box.append(label(extra));
  box.append(conditionBadge(laptop.condition));
  return box;
}
const line = (kind: keyof typeof ICON, text: string): HTMLElement => { const item = el("li"); item.append(drawing("", ICON[kind]), ltr(text)); return item; };

/** answer: what stands under the parts when the visitor chose a game. */
export function laptopCard(laptop: Listing, answer?: HTMLElement): HTMLLIElement {
  const item = el("li"), card = el("article", "panel game product"), text = el("div", "game__text"), head = el("h3"), link = el("a", "game__open"), parts = el("ul", "parts");
  card.dataset.tilt = "";
  link.href = laptopPage(laptop.listing_id);
  link.append(el("bdi", "", laptop.title));
  head.append(link);
  parts.append(line("gpu", laptop.gpu_name), line("cpu", laptop.cpu_name), line("ram", [`${laptop.ram_gb} GB RAM`, laptop.storage_gb && `${laptop.storage_gb.toLocaleString("en")} GB`].filter(Boolean).join(" · ")));
  const from = el("p", "seller");
  from.append(el("bdi", "", laptop.seller ? [t("mk.private"), laptop.seller.name, laptop.seller.city].filter(Boolean).join(" · ") : laptop.shop_name ?? ""));
  text.append(head, priceTag(laptop.price_iqd), parts, answer ?? power(laptop), from);
  const plate = stage(laptop.photos);
  card.append(plate, tags(laptop), pickButton(laptop), text);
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

/** One large photo; the small ones below change it. The mouse is a magnifying glass. */
export function gallery(laptop: Listing): HTMLElement {
  const box = el("div", "gallery"), main = el("img");
  if (!laptop.photos.length) { box.append(stage([])); return box; }
  const buttons = laptop.photos.map((path, i) => {
    const button = el("button", "gallery__pick"), small = el("img");
    button.type = "button";
    button.setAttribute("aria-label", t("mk.photo", { name: laptop.title, n: i + 1 }));
    small.alt = "";
    small.src = photoUrl(path);
    button.append(small);
    button.addEventListener("click", () => morph(() => pick(i)));
    return button;
  });
  const pick = (chosen: number): void => {
    main.src = photoUrl(laptop.photos[chosen]!);
    main.alt = t("mk.photo", { name: laptop.title, n: chosen + 1 });
    buttons.forEach((button, i) => button.setAttribute("aria-pressed", String(i === chosen)));
  };
  pick(0);
  const frame = el("div", "stage stage--zoom"), strip = el("div", "gallery__strip");
  frame.append(main, tags(laptop));
  frame.addEventListener("pointermove", (event) => {
    if (event.pointerType !== "mouse") return;
    const at = frame.getBoundingClientRect();
    setVars(frame, { "--px": `${((event.clientX - at.left) / at.width) * 100}%`, "--py": `${((event.clientY - at.top) / at.height) * 100}%` });
  }, { passive: true });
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
