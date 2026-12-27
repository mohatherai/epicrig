// The address of a result: the choices are kept in the page's address, so a copied link repeats the check.
// Only hardware names and menu choices go in; nothing about the person.
import type { Machine } from "./components/presets.js";
import type { PredictRequest } from "./types.js";

const number = (text: string | null): number | undefined => {
  const value = Number(text);
  return text && Number.isInteger(value) && value > 0 && value <= 256 ? value : undefined;
};

export function readLink(): { choice: Partial<PredictRequest>; other: Machine | null } {
  const q = new URLSearchParams(location.search);
  const text = (name: string): string | undefined => q.get(name)?.slice(0, 100) || undefined;
  const ram = number(q.get("ram")), ram2 = number(q.get("ram2")), gpu2 = text("gpu2"), cpu2 = text("cpu2");
  const choice: Partial<PredictRequest> = {};
  const gpu = text("gpu"), cpu = text("cpu"), game = text("game"), setting = text("set");
  if (gpu) choice.gpu = gpu;
  if (cpu) choice.cpu = cpu;
  if (game) choice.game = game;
  if (setting) choice.setting = setting;
  if (q.get("res")) choice.resolution = Number(q.get("res"));
  if (ram) choice.ram_gb = ram;
  return { choice, other: gpu2 && cpu2 ? { gpu: gpu2, cpu: cpu2, ...(ram2 ? { ram_gb: ram2 } : {}) } : null };
}

type Shown = Omit<PredictRequest, "game"> & { game?: string };

/** Put the choice (and on Compare the second laptop) into the address without reloading. */
export function writeLink(choice: Shown, other: Machine | null = null): void {
  const q = new URLSearchParams({ gpu: choice.gpu, cpu: choice.cpu });
  if (choice.game) q.set("game", choice.game);
  q.set("res", String(choice.resolution));
  q.set("set", choice.setting);
  if (choice.ram_gb) q.set("ram", String(choice.ram_gb));
  if (other) {
    q.set("gpu2", other.gpu);
    q.set("cpu2", other.cpu);
    if (other.ram_gb) q.set("ram2", String(other.ram_gb));
  }
  history.replaceState(null, "", `${location.pathname}?${q}`);
  carryChoice();
}

/** Links to our other pages take the laptop along, so nobody has to pick it twice. The second one only matters on Compare. */
export function carryChoice(): void {
  document.querySelectorAll<HTMLAnchorElement>("a[href^='./'], a[href*='.html']").forEach((link) => {
    const path = (link.getAttribute("href") ?? "").split("?")[0] ?? "", q = new URLSearchParams(location.search);
    ["id", "shop"].forEach((name) => q.delete(name));                 // the page of one shop or laptop, not a choice
    if (path !== "compare.html") ["gpu2", "cpu2", "ram2"].forEach((name) => q.delete(name));
    link.setAttribute("href", q.size ? `${path}?${q}` : path);
  });
}

/** The laptop in the address, for pages that only need that. */
export function linkedMachine(): Machine | null {
  const { gpu, cpu, ram_gb } = readLink().choice;
  return gpu && cpu ? { gpu, cpu, ...(ram_gb ? { ram_gb } : {}) } : null;
}

/** Copy the address; false when the browser refuses (then the person can copy it from the address bar). */
export async function copyLink(): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(location.href.replace(/#.*$/, ""));
    return true;
  } catch {
    return false;
  }
}
