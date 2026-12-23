// How much may move: "full", "light" (the visitor's choice) or "none" (the system asks for reduced motion).
import { onLang, t } from "../i18n.js";

export type Motion = "full" | "light" | "none";
const root = document.documentElement;
const listeners = new Set<(mode: Motion) => void>();
const reduced = matchMedia("(prefers-reduced-motion: reduce)");

export const motion = (): Motion => (root.dataset.motion as Motion | undefined) ?? "none";
export const full = (): boolean => motion() === "full";
export const onMotion = (listener: (mode: Motion) => void): void => { listeners.add(listener); };

export function mountPrefs(): void {
  const buttons = document.querySelectorAll<HTMLButtonElement>("[data-motion-toggle]");
  const draw = (): void => {
    document.querySelectorAll("[data-motion-name]").forEach((node) => { node.textContent = t(`motion.${motion()}`); });
    buttons.forEach((button) => { button.setAttribute("aria-pressed", String(full())); button.disabled = motion() === "none"; });
  };
  const set = (mode: Motion): void => { root.dataset.motion = mode; draw(); listeners.forEach((listener) => listener(mode)); };
  buttons.forEach((button) => button.addEventListener("click", () => {
    const next = full() ? "light" : "full";
    try { localStorage.setItem("epicrig-motion", next); } catch { /* private mode */ }
    set(next);
  }));
  reduced.addEventListener("change", () => set(reduced.matches ? "none" : "full"));
  onLang(draw);
  draw();
  // page changes glide only in full mode
  for (const name of ["pageswap", "pagereveal"]) window.addEventListener(name, (event) => {
    if (!full()) (event as Event & { viewTransition?: { skipTransition(): void } | null }).viewTransition?.skipTransition();
  });
}
