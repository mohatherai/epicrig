// What the signed-in pages share: number tiles, what waits for an answer, lists that show what changed, empty places and the page menu.
import { skeletons } from "../components/skeleton.js";
import { t } from "../i18n.js";
import { onSight, reveal, tween } from "../motion/move.js";
import { byId, el, ltr, named, setVars } from "../utils/dom.js";
import { iqd } from "./parts.js";

const NS = "http://www.w3.org/2000/svg";
const DRAWN = {
  shop: "M4 10v10h16V10M3 10l2-6h14l2 6M3 10h18M10 20v-6h4v6", laptop: "M5 5h14v10H5zM2 19h20M9 19h6", calendar: "M4 6h16v14H4zM4 10h16M9 3v4M15 3v4M9 15l2 2 4-4",
  money: "M3 6h18v12H3zM12 9.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5M6 9v6M18 9v6", phone: "M7 3h10v18H7zM11 18h2", star: "M12 3l2.700 5.800 6.300.7-4.700 4.300 1.300 6.200L12 16.900 6.400 20l1.300-6.200L3 9.500l6.300-.7z",
  scale: "M12 4v16M7 20h10M5 7h14M5 7l-3 7h6zM19 7l-3 7h6z", mail: "M3 6h18v12H3zM3 7l9 6 9-6", check: "M4 12l5 5L20 6",
};
export type Icon = keyof typeof DRAWN;
export function drawn(name: Icon): SVGSVGElement {
  const svg = document.createElementNS(NS, "svg"), path = document.createElementNS(NS, "path");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", "drawn");
  path.setAttribute("d", DRAWN[name]);
  svg.append(path);
  return svg;
}

export interface Tile { icon: Icon; key: string; n: number; money?: boolean; href?: string; wants?: boolean }
const before = new WeakMap<HTMLElement, Map<string, number>>();
/** The numbers count from what stood there before, so a change can be seen. wants: this number asks for something. */
export function drawTiles(box: HTMLElement, tiles: Tile[]): void {
  const old = before.get(box) ?? new Map<string, number>(), first = !box.querySelector(".tile");
  box.replaceChildren(...tiles.map(({ icon, key, n, money, href, wants }) => {
    const tile = el(href ? "a" : "div", "tile"), number = ltr(iqd(n), "strong");
    if (href) (tile as HTMLAnchorElement).href = href;
    tile.classList.toggle("tile--wants", !!wants && n > 0);
    tile.append(drawn(icon), number, el("span", "", t(key)));
    const step = (x: number): void => { number.textContent = iqd(Math.round(x)); if (money) number.append(el("small", "", " IQD")); };
    step(n);
    const from = old.get(key) ?? 0;
    if (from !== n) onSight(tile, () => tween(from, n, step));
    return tile;
  }));
  before.set(box, new Map(tiles.map(({ key, n }) => [key, n])));
  if (first) reveal(box.children);
}

export interface Task { icon: Icon; key: string; n: number; href: string }
/** What waits for the admin, on whichever page it is. */
export function drawTasks(box: HTMLElement, tasks: Task[]): void {
  const open = tasks.filter(({ n }) => n > 0);
  if (!open.length) { const line = el("p", "clear"); line.append(drawn("check"), el("span", "", t("bo.clear"))); box.replaceChildren(line); return; }
  const list = el("ul", "tasks");
  list.append(...open.map(({ icon, key, n, href }) => {
    const item = el("li"), link = el("a", "task");
    link.href = href;
    link.append(drawn(icon), el("strong", "", String(n)), el("span", "", t(key)), el("i", "task__go"));
    item.append(link);
    return item;
  }));
  box.replaceChildren(list);
}

/** An empty place says so, with a drawing. */
export function none(key: string, icon: Icon): HTMLElement {
  const item = el("li", "none");
  item.append(drawn(icon), el("p", "", t(key)));
  return item;
}

export interface Entry { id: string | number; node: HTMLElement; mark: string }
const shown = new WeakMap<HTMLElement, Map<string, string>>();
/** Rows rise when they are new and flash when what they say has changed. mark: whatever makes a row different from before. */
export function drawRows(list: HTMLElement, entries: Entry[], empty: HTMLElement): void {
  const old = shown.get(list);
  list.replaceChildren(...(entries.length ? entries.map(({ node }) => node) : [empty]));
  if (!old) reveal(list.children);
  else for (const { id, node, mark } of entries) {
    const was = old.get(String(id));
    if (was === undefined) reveal([node]);
    else if (was !== mark) node.classList.add("is-changed");
  }
  shown.set(list, new Map(entries.map(({ id, mark }) => [String(id), mark])));
}
/** The next drawing is a new view of the list (another filter), not a change of its rows. */
export const forgetRows = (list: HTMLElement): void => { shown.delete(list); };

/** The number beside a heading. */
export function drawCount(heading: string, n: number): void {
  const title = byId(heading);
  title.querySelector(".count")?.remove();
  if (n) title.append(el("span", "count", String(n)));
}

/** The first letter of a name on a plate, then the name and what stands under it. */
export function nameplate(name: string, ...under: Node[]): HTMLElement {
  const box = el("div", "plate"), letter = el("span", "plate__a", [...name.trim()][0]?.toUpperCase() ?? ""), words = el("div");
  letter.setAttribute("aria-hidden", "true");
  words.append(named("h3", name), ...under);
  box.append(letter, words);
  return box;
}

/** A line that fills: paid out of all, or time that is gone. */
export function meter(part: number, all: number, label: string, tone: "ice" | "hot" = "ice"): HTMLElement {
  const box = el("div", "meter"), bar = el("div", "meter__bar"), share = all > 0 ? Math.min(100, Math.max(0, (part / all) * 100)) : 0;
  bar.dataset.tone = tone;
  setVars(bar, { "--width": `${share}%` });
  onSight(bar, () => tween(0, share, (x) => setVars(bar, { "--width": `${x}%` })));
  box.append(bar, el("p", "fine", label));
  return box;
}

/** While the first answer is on its way. */
export const waitingRoom = (message: HTMLElement): void => {
  const top = el("div", "tiles");
  top.append(...skeletons(4, "tile", "div"));
  message.className = "stack";
  message.replaceChildren(top, ...skeletons(3, "row", "div"));
};

/** The menu of a long page marks the part that is on screen. */
export function mountMenu(): void {
  const links = [...document.querySelectorAll<HTMLAnchorElement>(".jump a[href^='#']")];
  const spy = new IntersectionObserver((entries) => {
    for (const { isIntersecting, target } of entries) if (isIntersecting) links.forEach((link) => {
      const on = link.hash === `#${target.id}`;
      if (on) link.setAttribute("aria-current", "true"); else link.removeAttribute("aria-current");
      if (on && link.parentElement!.scrollWidth > link.parentElement!.clientWidth) link.parentElement!.scrollTo({ left: link.offsetLeft - link.parentElement!.clientWidth / 2 + link.offsetWidth / 2 });
    });
  }, { rootMargin: "-30% 0px -65% 0px" });
  links.forEach((link) => { const target = document.getElementById(link.hash.slice(1)); if (target) spy.observe(target); });
}
