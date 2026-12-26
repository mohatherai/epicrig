// "Feel the FPS": a target crosses the lane, drawn only as many times a second as the slider says.
import { onLang } from "../i18n.js";
import { full, onMotion } from "../motion/prefs.js";
import type { Verdict } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { verdictBadge } from "./badge.js";
import { fillRange } from "./rangeBar.js";

const STEPS = [15, 30, 60, 120], CROSSING_MS = 2600;
/** The lines of the verdicts, as on the About page. */
const verdictOf = (fps: number): Verdict => (fps >= 60 ? "smooth" : fps >= 30 ? "playable" : fps >= 20 ? "borderline" : "poor");
const TONE: Record<Verdict, string> = { smooth: "var(--ice)", playable: "var(--ice)", borderline: "var(--warn)", unknown: "var(--muted)", poor: "var(--bad)" };

export function mountFeel(): void {
  const input = byId<HTMLInputElement>("feel-fps"), number = byId("feel-n"), verdict = byId("feel-verdict"), lane = byId("feel-lane"), target = lane.querySelector("i")!, box = lane.closest<HTMLElement>(".feel__box")!;
  const chips = STEPS.map((fps) => { const chip = el("button", "chip", `${fps} FPS`); chip.type = "button"; chip.addEventListener("click", () => { input.value = String(fps); draw(); }); return chip; });
  byId("feel-chips").append(...chips);
  let seen = false, id = 0, last = "";

  function draw(): void {
    const fps = Number(input.value), now = verdictOf(fps);
    number.textContent = String(fps);
    chips.forEach((chip, i) => chip.setAttribute("aria-pressed", String(STEPS[i] === fps)));
    box.style.setProperty("--tone", TONE[now]);
    if (last !== now) { last = now; verdict.replaceChildren(verdictBadge(now, true)); }
  }
  function frame(time: number): void {
    id = requestAnimationFrame(frame);
    const step = 1000 / Number(input.value), x = ((Math.floor(time / step) * step) % CROSSING_MS) / CROSSING_MS;
    target.style.translate = `${x * (lane.clientWidth + 60) - 54}px 0`;
  }
  const run = (): void => {
    cancelAnimationFrame(id);
    if (seen && full()) id = requestAnimationFrame(frame);
    else target.style.translate = `${lane.clientWidth / 2 - 24}px 0`;
  };
  input.addEventListener("input", draw);
  new IntersectionObserver(([entry]) => { seen = entry?.isIntersecting ?? false; run(); }).observe(lane);
  onMotion(run);
  onLang(() => { last = ""; draw(); });
  fillRange(byId("feel-example"), { fps_low: 43, fps_high: 96, fps_likely: null }, 120);
  draw();
}
