// Small DOM helpers. Server text always goes in with textContent, never as markup.

export function byId<T extends HTMLElement>(id: string): T {
  const node = document.getElementById(id);
  if (!node) throw new Error(`Missing element #${id} in the page`);
  return node as T;
}

export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K, className = "", text = "",
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

export function fillSelect(select: HTMLSelectElement, options: [value: string, label: string][]): void {
  select.replaceChildren(...options.map(([value, label]) => {
    const option = el("option", "", label);
    option.value = value;
    return option;
  }));
}

/** A name in its own direction, without moving the line it stands on. */
export function named<K extends "h2" | "h3" | "strong">(tag: K, name: string): HTMLElementTagNameMap[K] {
  const node = el(tag);
  node.append(el("bdi", "", name));
  return node;
}

/** "13–92 FPS": always reads left to right, also inside an Arabic sentence. */
export function ltr(text: string, tag: "bdi" | "span" | "strong" = "bdi", className = ""): HTMLElement {
  const node = el(tag, className, text);
  node.dir = "ltr";
  return node;
}

/** Dynamic geometry goes through CSS variables, so no style attribute is ever written. */
export function setVars(node: HTMLElement, vars: Record<string, string>): void {
  for (const [name, value] of Object.entries(vars)) node.style.setProperty(name, value);
}

/** Steam's own pictures, loaded from Steam by the visitor's browser; we keep no copy. Not every game has every one here. */
export const steamPicture = (appid: number, kind: "header" | "library_600x900" | "library_hero"): string => `https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/${appid}/${kind}.jpg`;
