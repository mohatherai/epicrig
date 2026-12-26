// The giant number in the hero. Pictures of the digits come first (and stay, where 3D is not wanted or not possible).
import { t } from "../i18n.js";
import { tween } from "../motion/move.js";
import { full, onMotion } from "../motion/prefs.js";
import type { NumberScene } from "../three/number.js";
import type { Verdict } from "../types.js";
import { byId, el } from "../utils/dom.js";

const IDLE = 30;
/** Enough computer for a small 3D scene? Software drawing counts as no. "?gl=any" skips the check, for tests. */
function capable(): boolean {
  const any = new URLSearchParams(location.search).get("gl") === "any";
  if (!any && ((navigator as { deviceMemory?: number }).deviceMemory ?? 8) <= 2) return false;
  try {
    const gl = document.createElement("canvas").getContext("webgl2", { failIfMajorPerformanceCaveat: !any });
    gl?.getExtension("WEBGL_lose_context")?.loseContext();
    return gl !== null;
  } catch { return false; }
}

/** What the number stands for: a text key. */
export type Meaning = "num.likely" | "num.low" | "num.none";
/** The light in the digits: orange while it waits, then the colour of the verdict. */
const LIGHT: Record<Verdict, string> = { smooth: "#74D0FF", playable: "#74D0FF", borderline: "#FFC857", unknown: "#C9D6DF", poor: "#FF6F61" };
const WAITING = "#FF6B2C";
export interface HeroNumber { show(value: number | null, what?: Meaning, verdict?: Verdict | null): void; busy(on: boolean): void }

export function mountNumber(hero: HTMLElement): HeroNumber {
  const box = byId("number"), stillBox = box.querySelector<HTMLElement>(".number__still")!;
  let scene: NumberScene | null = null, shown = IDLE, light = WAITING, stop = (): void => undefined, failed = false, visible = true;

  const still = (value: number): void => {
    const digits = [...String(Math.round(value))];
    stillBox.replaceChildren(...digits.map((digit) => {
      const image = el("img");
      image.alt = ""; image.width = 300; image.height = 420; image.src = `assets/digits/${digit}.webp`;
      return image;
    }));
  };
  const follow = (): void => scene?.scroll(Math.min(1, Math.max(0, scrollY / hero.offsetHeight)));
  const run = (): void => { follow(); scene?.run(visible && !document.hidden); };

  function off(): void {
    scene?.destroy();
    scene = null;
    box.querySelector("canvas")?.remove();
    box.classList.remove("is-3d");
    still(shown);
  }
  async function on(): Promise<void> {
    if (scene || failed || !full() || !capable()) return;
    try {
      const { createNumber } = await import("../three/number.js");
      if (scene || !full()) return;
      const canvas = el("canvas");
      box.append(canvas);
      scene = createNumber({ canvas, box, onSlow: () => { failed = true; off(); } });
      scene.set(shown);
      scene.light(light);
      run();
      box.classList.add("is-3d");
    } catch { failed = true; off(); }
  }

  new IntersectionObserver(([entry]) => { visible = entry?.isIntersecting ?? true; run(); }).observe(box);
  new ResizeObserver(() => scene?.resize()).observe(box);
  document.addEventListener("visibilitychange", run);
  addEventListener("pointermove", (event) => {
    if (visible && event.pointerType === "mouse") scene?.point((event.clientX / innerWidth) * 2 - 1, 1 - (event.clientY / innerHeight) * 2);
  }, { passive: true });
  addEventListener("scroll", () => { if (visible) follow(); }, { passive: true });
  onMotion((mode) => { if (mode === "full") void on(); else if (scene) off(); });
  // after the page is usable, in a quiet moment
  const later = (): void => { if ("requestIdleCallback" in window) requestIdleCallback(() => void on(), { timeout: 2500 }); else setTimeout(() => void on(), 300); };
  // a link with a laptop: the answer comes first, building the 3D would slow it down on a small computer
  let waiting = "laptop" in document.documentElement.dataset;
  const go = (): void => { if (waiting) { waiting = false; later(); } };
  if (waiting) setTimeout(go, 12_000);
  else if (document.readyState === "complete") later(); else addEventListener("load", later, { once: true });

  return {
    show(value, what, verdict) {
      stop();
      const from = shown, to = value ?? IDLE;
      light = verdict ? LIGHT[verdict] : WAITING;
      box.setAttribute("aria-label", value === null ? "30 FPS" : t("num.alt", { n: to, what: t(what ?? "num.low") }));
      scene?.light(light);
      shown = to;
      if (scene) stop = tween(from, to, (n) => scene?.set(n));
      else still(to);
      go();
    },
    busy(on_) { box.classList.toggle("is-busy", on_); },
  };
}
