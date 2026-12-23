// Marketplace pieces. Each one takes real data or null; null draws an empty form of itself, never invented values.
import { t } from "../i18n.js";
import { notify } from "../state.js";
import { el, fillSelect, ltr } from "../utils/dom.js";
import { routes } from "./source.js";
import type { Laptop } from "./types.js";

const DASH = "–";
const price = (iqd: number): string => `${iqd.toLocaleString("en")} IQD`;
function picture(laptop: Laptop | null): HTMLElement {
  const box = el("span", "cover cover--laptop");
  box.setAttribute("aria-hidden", "true");
  if (laptop?.image) { const image = el("img"); image.alt = ""; image.loading = "lazy"; image.src = laptop.image; box.append(image); }
  return box;
}

export function productCard(laptop: Laptop | null): HTMLLIElement {
  const item = el("li"), card = el("article", `panel game product${laptop ? "" : " is-empty"}`), text = el("div", "game__text"), head = el("h3"), line = el("p", "game__line");
  card.dataset.tilt = "";
  if (laptop) { const link = el("a", "game__open", laptop.name); link.href = routes.laptop(laptop.id); head.append(link); }
  else head.textContent = t("mk.laptop");
  line.append(ltr(laptop ? price(laptop.price_iqd) : `${DASH} IQD`, "strong", "game__n"));
  text.append(head, line, el("p", "fine", laptop ? `${laptop.gpu} · ${laptop.cpu} · ${laptop.ram_gb} GB` : `${t("mk.nofps")}: ${DASH} FPS`));
  card.append(picture(laptop), text);
  if (!laptop) card.append(el("span", "stamp stamp--card", t("mk.example")));
  item.append(card);
  return item;
}

export function filterBar(form: HTMLElement, open: boolean): void {
  const fields: [string, string][] = [["price", "mk.any"], ["game", "mk.any"], ["city", "mk.any"], ["sort", "mk.best"]];
  form.replaceChildren(...fields.map(([name, first]) => {
    const field = el("div", "field"), label = el("label", "", t(`mk.${name}`)), select = el("select", "control");
    select.id = `mk-${name}`;
    label.htmlFor = select.id;
    select.disabled = !open;
    fillSelect(select, [["", t(first)]]);
    field.append(label, select);
    return field;
  }));
}

/** phone: digits with the country code. Without one the button is off and says why. */
export function whatsapp(phone: string | null, message = ""): HTMLElement {
  const box = el("div", "stack"), label = el("span", "", t("mk.wa"));
  if (phone) {
    const link = el("a", "btn");
    link.href = `https://wa.me/${phone.replace(/\D/g, "")}?text=${encodeURIComponent(message)}`;
    link.rel = "noopener noreferrer";
    link.target = "_blank";
    link.append(label);
    box.append(link);
  } else {
    const button = el("button", "btn");
    button.type = "button";
    button.disabled = true;
    button.append(label);
    box.append(button, el("p", "fine", t("mk.waSoon")));
  }
  return box;
}

export function saleCode(code: string | null): HTMLElement {
  const box = el("div", "code stack"), value = ltr(code ?? "– – – –", "strong", "code__n"), copy = el("button", "btn");
  copy.type = "button";
  copy.disabled = code === null;
  copy.append(el("span", "", t("mk.codeCopy")));
  copy.addEventListener("click", () => { if (code) void navigator.clipboard.writeText(code).then(() => notify("neutral", t("share.done"))); });
  box.append(el("h2", "", t("mk.code")), value, copy, el("p", "fine", t("mk.codep")));
  return box;
}

export function laptopDetail(laptop: Laptop | null, code: string | null): HTMLElement[] {
  const main = el("div", "stack"), title = el("h1", "", laptop?.name ?? t("mk.laptop")), specs = el("dl", "facts"), buy = el("aside", "panel stack");
  title.id = "h1";
  const rows: [string, string | null][] = [["part.gpu", laptop?.gpu ?? null], ["part.cpu", laptop?.cpu ?? null], ["part.ram", laptop ? `${laptop.ram_gb} GB` : null],
    ["mk.disk", laptop ? `${laptop.storage_gb} GB` : null], ["mk.screen", laptop?.screen ?? null], ["mk.state", laptop?.condition ?? null]];
  specs.append(...rows.map(([name, value]) => { const row = el("div"), text = el("dd"); text.append(ltr(value ?? DASH)); row.append(el("dt", "", t(name)), text); return row; }));
  main.append(picture(laptop), title, specs);
  buy.append(el("p", "fine", t("mk.price")), ltr(laptop ? price(laptop.price_iqd) : `${DASH} IQD`, "strong", "game__n"), whatsapp(laptop?.shop.whatsapp ?? null, laptop?.name), saleCode(code));
  return [main, buy];
}
