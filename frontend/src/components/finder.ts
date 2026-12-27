// The site's search: pages, games and laptops for sale in one list. Typed words may be in either language.
import { getGameArt, getGames } from "../api.js";
import { getLang, t } from "../i18n.js";
import { getMarket, laptopPage, photoUrl, type Listing } from "../market/api.js";
import { TEXT } from "../text.js";
import type { Game, GameArt } from "../types.js";
import { el, ltr } from "../utils/dom.js";
import { cover } from "./cover.js";
import "./finder.text.js";

interface Page { key: string; href: string; more?: string }
const PAGES: Page[] = [
  { key: "nav.check", href: "./", more: "fps home الرئيسية اطارات" }, { key: "find.market", href: "shops.html", more: "buy laptops shops شراء متاجر" }, { key: "nav.compare", href: "compare.html", more: "versus قارن" },
  { key: "nav.library", href: "games.html", more: "requirements متطلبات" }, { key: "nav.about", href: "about.html", more: "us how من نحن كيف" }, { key: "find.guide", href: "protocol.html", more: "measure قياس" },
  { key: "find.sell", href: "sell.html", more: "بيع" }, { key: "find.login", href: "login.html", more: "shop account دخول متجر حساب" },
];
const ADMIN: Page[] = [{ key: "find.a1", href: "admin.html" }, { key: "find.a2", href: "sales.html" }, { key: "find.a3", href: "sellers.html" }];
/** Lower case, one shape for the Arabic letters people mix up, no marks. */
const plain = (text: string): string => text.toLowerCase().replace(/[\u064B-\u0652]/g, "").replace(/[أإآ]/g, "ا").replace(/ة/g, "ه").replace(/ى/g, "ي");
/** People type GTA V, CS2 and RDR2. */
const initials = (name: string): string => name.split(/[\s:\-]+/).map((word) => (/^\d+$/.test(word) ? word : word.charAt(0))).join("");
const POPULAR = ["grandTheftAuto5", "Valorant", "playerUnknownsBattlegrounds", "minecraft"];

/** The laptop already chosen on this page goes along. */
function withChoice(href: string, game?: string): string {
  const q = new URLSearchParams(location.search);
  for (const name of ["id", "shop", ...(href === "compare.html" ? [] : ["gpu2", "cpu2", "ram2"])]) q.delete(name);
  if (game) q.set("game", game);
  return q.size ? `${href}?${q}` : href;
}

export function openFinder(): void {
  const box = el("dialog", "find"), top = el("div", "find__top"), input = el("input", "find__q"), list = el("ul", "find__list"), said = el("p", "sr"), keys = el("p", "find__keys");
  box.setAttribute("aria-label", t("find.hint"));
  input.type = "text";
  input.maxLength = 60;
  input.dir = "auto";
  input.autocomplete = "off";
  input.spellcheck = false;
  input.placeholder = t("find.hint");
  for (const [name, value] of [["role", "combobox"], ["aria-expanded", "true"], ["aria-controls", "find-list"], ["aria-autocomplete", "list"], ["aria-label", t("find.hint")]]) input.setAttribute(name!, value!);
  list.id = "find-list";
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", t("find.hint"));
  said.setAttribute("role", "status");
  keys.ariaHidden = "true";
  for (const [key, word] of [["↑ ↓", "find.move"], ["Enter", "find.open"], ["Esc", "find.shut"]]) keys.append(el("kbd", "", key), ` ${t(word!)} `);
  const shut = el("button", "tool", "✕");
  shut.type = "button";
  shut.setAttribute("aria-label", t("find.shut"));
  shut.addEventListener("click", () => box.close());
  top.append(input, shut);
  box.append(top, list, said, keys);

  let waits = 3, games: Game[] = [], art: GameArt = {}, laptops: Listing[] = [], active = -1;
  const options = (): HTMLElement[] => [...list.querySelectorAll<HTMLElement>("[role=option]")];
  function light(index: number): void {
    const all = options();
    if (!all.length) { active = -1; input.removeAttribute("aria-activedescendant"); return; }
    active = (index + all.length) % all.length;
    all.forEach((one, i) => one.setAttribute("aria-selected", String(i === active)));
    input.setAttribute("aria-activedescendant", all[active]!.id);
    all[active]!.scrollIntoView({ block: "nearest" });
  }
  function draw(): void {
    const words = plain(input.value).split(/\s+/).filter(Boolean), fits = (...texts: string[]): boolean => { const all = plain(texts.join(" ")); return words.every((word) => all.includes(word)); };
    let n = 0;
    const item = (href: string, name: Node | string, picture?: Node, side?: Node): HTMLElement => {
      const row = el("li", "find__item"), link = el("a");
      row.id = `find-${n++}`;
      row.setAttribute("role", "option");
      row.setAttribute("aria-selected", "false");
      link.href = href;
      link.tabIndex = -1;
      link.append(picture ?? el("i", "find__dot"), name, ...(side ? [side] : []));
      row.append(link);
      return row;
    };
    const group = (key: string, rows: HTMLElement[]): HTMLElement[] => {
      if (!rows.length) return [];
      const title = el("li", "find__h", t(key));
      title.setAttribute("role", "presentation");
      return [title, ...rows];
    };
    const page = ({ key, href, more = "" }: Page): HTMLElement[] => (fits(...TEXT[key]!, more) ? [item(withChoice(href), el("bdi", "", t(key)))] : []);
    const found = games.filter((g) => (words.length ? fits(g.name, initials(g.name)) : POPULAR.includes(g.key))).sort((a, b) => Number(plain(b.name).startsWith(words[0] ?? "")) - Number(plain(a.name).startsWith(words[0] ?? ""))).slice(0, words.length ? 7 : 4);
    list.replaceChildren(
      ...(document.querySelector(".desk") ? group("find.admin", ADMIN.flatMap(page)) : []),
      ...group("find.pages", PAGES.flatMap(page)),
      ...group("find.games", found.map((g) => item(withChoice("./", g.key), el("bdi", "", g.name), cover("", art[g.key]?.image ?? null, art[g.key]?.steam_app_id ?? g.steam_appid)))),
      ...group("find.laptops", laptops.filter((one) => words.length && fits(one.title, one.gpu_name, one.cpu_name)).slice(0, 5).map((one) => {
        const photo = el("span", "cover");
        if (one.photos[0]) { const image = el("img"); image.src = photoUrl(one.photos[0]); image.alt = ""; photo.append(image); }
        return item(laptopPage(one.listing_id), el("bdi", "", one.title), photo, ltr(`${one.price_iqd.toLocaleString("en-US")} IQD`, "span", "fine"));
      })));
    if (!n) { const none = el("li", waits ? "find__none skeleton" : "find__none", waits ? "" : t("find.none")); none.setAttribute("role", "presentation"); list.append(none); }
    said.textContent = n ? t("find.count", { n }) : waits ? "" : t("find.none");
    light(0);
    list.scrollTop = 0;
  }
  input.addEventListener("input", draw);
  input.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") { event.preventDefault(); light(active + (event.key === "ArrowDown" ? 1 : -1)); }
    else if (event.key === "Enter" && !event.isComposing) { event.preventDefault(); options()[active]?.querySelector("a")?.click(); }
  });
  list.addEventListener("pointermove", (event) => { const row = (event.target as Element).closest<HTMLElement>("[role=option]"), at = row ? options().indexOf(row) : -1; if (at >= 0 && at !== active) light(at); });
  box.addEventListener("click", (event) => { if (event.target === box) box.close(); });
  box.addEventListener("close", () => setTimeout(() => box.remove(), 300));
  box.lang = getLang();
  document.body.append(box);
  draw();
  box.showModal();
  input.focus();
  // each answer is shown as soon as it is here
  for (const answer of [getGames().then((all) => { games = all; }), getGameArt().then((all) => { art = all; }), getMarket().then((all) => { laptops = all.laptops; })])
    void answer.catch(() => undefined).then(() => { waits -= 1; const was = active; if (box.open) { draw(); light(was); } });
}
