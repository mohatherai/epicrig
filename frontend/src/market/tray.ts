// Two laptops side by side: picked on any market page, kept for this visit, opened on the Compare page.
import { onLang, t } from "../i18n.js";
import { el } from "../utils/dom.js";
import type { Listing } from "./api.js";

interface Pick { id: number; title: string; gpu: string; cpu: string; ram: number }
const KEY = "epicrig-compare";
const read = (): Pick[] => { try { return (JSON.parse(sessionStorage.getItem(KEY) ?? "[]") as Pick[]).slice(0, 2); } catch { return []; } };
let picks = read(), bar: HTMLElement | null = null;
const listeners = new Set<() => void>();

const isPicked = (id: number): boolean => picks.some((p) => p.id === id);
function set(next: Pick[]): void {
  picks = next;
  try { sessionStorage.setItem(KEY, JSON.stringify(picks)); } catch { /* private mode: it lasts for this page */ }
  draw();
  listeners.forEach((listener) => listener());
}

function draw(): void {
  if (!picks.length) { bar?.remove(); bar = null; return; }
  if (!bar) { bar = el("section", "tray"); document.body.append(bar); }
  bar.setAttribute("aria-label", t("mk.tray"));
  const inside = el("div", "tray__in"), [a, b] = picks;
  const slot = (pick: Pick | undefined): HTMLElement => {
    const box = el("div", pick ? "tray__slot" : "tray__slot tray__slot--empty", pick ? "" : t("mk.pickOne"));
    if (pick) {
      const drop = el("button", "tool", "✕");
      drop.type = "button";
      drop.setAttribute("aria-label", t("mk.drop", { name: pick.title }));
      drop.addEventListener("click", () => set(picks.filter((p) => p.id !== pick.id)));
      box.append(el("bdi", "", pick.title), drop);
    }
    return box;
  };
  inside.append(slot(a), el("b", "", "VS"), slot(b));
  if (a && b) {
    const go = el("a", "btn btn--main"), q = new URLSearchParams({ gpu: a.gpu, cpu: a.cpu, ram: String(a.ram), gpu2: b.gpu, cpu2: b.cpu, ram2: String(b.ram) });
    go.href = `compare.html?${q}`;
    go.append(el("span", "", t("mk.compare")));
    inside.append(go);
  }
  bar.replaceChildren(inside);
}

/** The button on a laptop. A third pick takes the place of the second. */
export function pickButton(laptop: Listing, className = "pickme"): HTMLButtonElement {
  const button = el("button", className), words = el("span"), NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg"), path = document.createElementNS(NS, "path");
  button.type = "button";
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  path.setAttribute("d", "M8 4v16M8 4L4 8M8 4l4 4M16 20V4M16 20l-4-4M16 20l4-4");
  svg.append(path);
  if (className === "pickme") button.append(svg);
  button.append(words);
  const show = (): void => {
    const on = isPicked(laptop.listing_id);
    button.setAttribute("aria-pressed", String(on));
    button.setAttribute("aria-label", `${t("mk.pick")}: ${laptop.title}`);
    words.textContent = t(on ? "mk.picked" : "mk.pick");
  };
  button.addEventListener("click", () => {
    const { listing_id: id, title, gpu_name: gpu, cpu_name: cpu, ram_gb: ram } = laptop;
    set(isPicked(id) ? picks.filter((p) => p.id !== id) : [...picks.slice(0, 1), { id, title, gpu, cpu, ram }]);
  });
  const listen = (): void => { if (button.isConnected) show(); else listeners.delete(listen); };       // a card that was drawn again
  listeners.add(listen);
  show();
  return button;
}

export function mountTray(): void { draw(); onLang(draw); }
