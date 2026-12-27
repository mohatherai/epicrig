// One answer to every press: what is pressed gives way a little (styles/motion.css) and light spreads from the finger.
import { EASE } from "./move.js";
import { full } from "./prefs.js";

export const PRESSABLE = ".btn, .chip, .tool, .task, a.tile, .nav a, .menu nav a, .jump a, .desk__nav a, .poster, .only, .pickme, .game, .gallery__pick, .shoplist > li, .find__item";

export function mountPress(): void {
  document.addEventListener("pointerdown", (event) => {
    if (event.button !== 0 || !full()) return;
    const node = (event.target as Element).closest<HTMLElement>(PRESSABLE);
    if (!node || node.matches(":disabled, [aria-busy=true]")) return;
    const box = node.getBoundingClientRect(), field = document.createElement("i"), drop = document.createElement("i"), size = 2 * Math.hypot(box.width, box.height);
    field.className = "press";
    field.ariaHidden = "true";
    drop.style.width = drop.style.height = `${size}px`;
    drop.style.left = `${event.clientX - box.left - size / 2}px`;
    drop.style.top = `${event.clientY - box.top - size / 2}px`;
    field.append(drop);
    node.append(field);
    drop.animate([{ scale: 0.05, opacity: 0.34 }, { scale: 0.7, opacity: 0.2, offset: 0.5 }, { scale: 1, opacity: 0 }], { duration: 620, easing: EASE }).finished.finally(() => field.remove()).catch(() => undefined);
  }, { passive: true });
}
