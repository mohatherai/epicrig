// A game's picture: ours, then Steam's own, then the name. The name stands next to it, so the picture needs no words.
import { el, steamPicture } from "../utils/dom.js";

/** Tries the addresses in order; the first one that loads stays. When none does, the picture goes and what is below it shows. */
function load(picture: HTMLImageElement, addresses: string[]): void {
  const left = [...addresses], next = (): void => { const address = left.shift(); if (address) picture.src = address; else picture.remove(); };
  picture.alt = "";
  picture.decoding = "async";
  picture.referrerPolicy = "no-referrer";
  picture.addEventListener("error", next);
  next();
}

function framed(name: string, addresses: string[], width: number, height: number, eager: boolean): HTMLElement {
  const box = el("span", "cover"), picture = el("img");
  box.setAttribute("aria-hidden", "true");
  box.append(el("b", "", name));
  picture.width = width; picture.height = height;
  picture.loading = eager ? "eager" : "lazy";
  if (addresses.length) { box.append(picture); load(picture, addresses); }
  return box;
}

const own = (image: string | null): string[] => (image ? [image] : []);
const steam = (id: number | null, ...kinds: Parameters<typeof steamPicture>[1][]): string[] => (id ? kinds.map((kind) => steamPicture(id, kind)) : []);

/** Wide picture. Newer games have no header at the usual address, only the large one. */
export const cover = (name: string, image: string | null, steamId: number | null, eager = false): HTMLElement =>
  framed(name, [...own(image), ...steam(steamId, "header", "library_hero")], 460, 215, eager);

/** The large picture at the top of a dialog. small: the picture of the card, shown until the large one is here. */
export function banner(name: string, image: string | null, steamId: number | null, small: string): HTMLElement {
  const box = framed(name, [...steam(steamId, "library_hero", "header"), ...own(image)], 1920, 620, true);
  if (small) { const first = el("img"); first.src = small; first.alt = ""; first.referrerPolicy = "no-referrer"; box.querySelector("b")!.after(first); }
  return box;
}

/** Tall picture, like a box on a shelf. */
export const poster = (name: string, image: string | null, steamId: number | null): HTMLElement =>
  framed(name, [...steam(steamId, "library_600x900", "library_hero"), ...own(image)], 300, 450, false);

/** The large picture behind the Check page. The old one leaves when the new one has arrived. */
export function backdrop(box: HTMLElement, image: string | null, steamId: number | null): void {
  const picture = el("img", "is-out"), small = innerWidth < 700;
  picture.addEventListener("load", () => {
    if (!picture.isConnected) return;
    void picture.offsetWidth;                        // start from "out", so it fades in
    picture.classList.remove("is-out");
    Array.from(box.children).forEach((old) => { if (old !== picture && (old as HTMLImageElement).complete) { old.classList.add("is-out"); setTimeout(() => old.remove(), 1000); } });
  });
  Array.from(box.children).slice(0, -1).forEach((old) => old.remove());      // quick choices: never more than two
  box.append(picture);
  load(picture, [...(small ? steam(steamId, "library_600x900", "header") : steam(steamId, "library_hero", "header")), ...own(image)]);
}
