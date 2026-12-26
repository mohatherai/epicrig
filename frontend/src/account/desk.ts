// The frame of the three admin pages: the same menu with what waits on each page, a search in the page's lists, and the way out.
import { t, onLang } from "../i18n.js";
import { byId, el } from "../utils/dom.js";
import * as api from "./api.js";
import { attempt } from "./form.js";
import { drawn, type Icon } from "./board.js";

interface Known { overview?: Awaited<ReturnType<typeof api.overview>> | null; sales?: api.Sales | null; sellers?: api.Sellers | null }
const ICONS: Record<string, Icon> = { shops: "shop", sales: "money", sellers: "phone" };

/** known: what the page has asked for already; the rest is read quietly, only for the numbers in the menu. */
export function mountDesk(known: Known): void {
  const links = [...document.querySelectorAll<HTMLAnchorElement>("[data-desk]")], out = byId<HTMLButtonElement>("sign-out");
  links.forEach((link) => link.prepend(drawn(ICONS[link.dataset.desk!]!)));
  out.addEventListener("click", () => void attempt(out, byId("out-problem"), async () => { await api.signOut(); location.replace("login.html"); }));
  const counts = new Map<string, number>();
  const draw = (): void => links.forEach((link) => {
    const n = counts.get(link.dataset.desk!) ?? 0;
    link.querySelector(".count")?.remove();
    if (!n) return;
    const mark = el("span", "count"), number = el("span", "", String(n));
    number.ariaHidden = "true";
    mark.append(number, el("span", "sr", t("desk.waits", { n })));
    link.append(mark);
  });
  const ask = async <T>(have: T | null | undefined, read: () => Promise<T>): Promise<T | null> => have ?? read().catch(() => null);
  void Promise.all([ask(known.overview, api.overview), ask(known.sales, api.sales), ask(known.sellers, api.sellers)]).then(([shops, sales, sellers]) => {
    if (shops) counts.set("shops", shops.shops.filter((one) => one.status === "waiting" && !one.ended).length);
    if (sales) counts.set("sales", sales.reservations.filter((one) => one.needs_decision).length + sales.fees.filter((one) => one.state === "late").length);
    if (sellers) counts.set("sellers", sellers.sellers.filter((one) => one.status === "waiting").length + sellers.waiting.length + sellers.featured.filter((one) => !one.ends_on).length);
    draw();
  });
  onLang(draw);
  mountSift();
}

/** Typed words leave only the rows that have them; parts of the page without a hit step aside. */
function mountSift(): void {
  const input = byId<HTMLInputElement>("desk-q"), found = byId("desk-found"), blocks = [...document.querySelectorAll<HTMLElement>(".desk__main .block")];
  const lists = blocks.flatMap((block) => [...block.querySelectorAll<HTMLElement>("ul.columns, ul.rows")]);
  const words = (): void => { input.placeholder = t("desk.find"); };
  function sift(): void {
    const wanted = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    let n = 0;
    for (const list of lists) for (const row of list.children) {
      const text = (row.textContent ?? "").toLowerCase(), fits = !wanted.length || (!row.classList.contains("none") && wanted.every((word) => text.includes(word)));
      row.toggleAttribute("data-out", !fits);
      if (fits && wanted.length) n += 1;
    }
    blocks.forEach((block) => block.toggleAttribute("data-out", wanted.length > 0 && !lists.some((list) => block.contains(list) && list.querySelector(":scope > :not([data-out])"))));
    found.textContent = wanted.length ? t("desk.found", { n }) : "";
  }
  words();
  onLang(() => { words(); sift(); });
  input.addEventListener("input", sift);
  const eye = new MutationObserver(() => { if (input.value) sift(); });       // lists are drawn again after a change
  lists.forEach((list) => eye.observe(list, { childList: true }));
}
