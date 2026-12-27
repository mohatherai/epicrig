// When the hall behind the page is drawn, and how much it moves: full motion walks, light motion and reduced motion get one still picture.
import { getLang, onLang } from "../i18n.js";
import { full, onMotion } from "../motion/prefs.js";
import type { Hall } from "./hall.js";

export function mountScene(): void {
  const sky = document.querySelector(".sky"), saves = (navigator as { connection?: { saveData?: boolean } }).connection?.saveData;
  if (!sky || saves) return;
  const start = async (): Promise<void> => {
    const { createHall } = await import("./hall.js"), canvas = document.createElement("canvas");
    let hall: Hall | null = null;
    try { hall = createHall(canvas, () => getLang() === "ar"); } catch { /* the painted background stays */ }
    if (!hall) return;
    sky.append(canvas);
    requestAnimationFrame(() => canvas.classList.add("is-on"));
    const decide = (): void => { if (full() && !document.hidden) hall.run(true); else if (document.hidden) hall.run(false); else hall.still(); };
    decide();
    document.addEventListener("visibilitychange", decide);
    onMotion(decide);
    onLang(decide);
  };
  // the page comes first
  const soon = (): void => { ("requestIdleCallback" in window ? requestIdleCallback : (act: () => void) => setTimeout(act, 300))(() => void start().catch(() => undefined)); };
  if (document.readyState === "complete") soon(); else addEventListener("load", soon, { once: true });
}
