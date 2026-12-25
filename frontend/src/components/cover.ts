// A game's picture: ours, then Steam's own, then the initials. The name stands next to it, so the picture needs no words.
import { el, steamHeader } from "../utils/dom.js";
import { initials } from "../utils/format.js";

export function cover(name: string, image: string | null, steamId: number | null, eager = false): HTMLElement {
  const box = el("span", "cover");
  box.setAttribute("aria-hidden", "true");
  box.append(el("b", "", initials(name)));
  const steam = steamId ? steamHeader(steamId) : null, first = image ?? steam;
  if (!first) return box;
  const picture = el("img");
  picture.alt = "";
  picture.width = 460; picture.height = 215;
  picture.loading = eager ? "eager" : "lazy";
  picture.decoding = "async";
  picture.referrerPolicy = "no-referrer";
  picture.addEventListener("error", () => { if (steam && picture.src !== steam) picture.src = steam; else picture.remove(); });
  picture.src = first;
  box.append(picture);
  return box;
}
