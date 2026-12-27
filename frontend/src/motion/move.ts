// The moves themselves. One curve, three lengths, 60 ms between members of a group (ART_DIRECTION.md).
import { full } from "./prefs.js";

export const EASE = "cubic-bezier(.2,.8,.2,1)", QUICK = 160, ENTER = 420, COUNT = 1100, STAGGER = 60;

/** Elements rise as they come into view. They are never hidden in CSS, so nothing is lost without a script. */
const seen = "IntersectionObserver" in window ? new IntersectionObserver((entries) => {
  let place = 0;
  for (const { isIntersecting, target } of entries) {
    if (!isIntersecting) continue;
    seen!.unobserve(target);
    if (full()) target.animate([{ opacity: 0, translate: "0 28px" }, {}], { duration: ENTER, delay: Math.min(place++, 7) * STAGGER, easing: EASE, fill: "backwards" });
  }
}, { rootMargin: "0px 0px 48px 0px" }) : null;
export const reveal = (nodes: Iterable<Element>): void => { for (const node of nodes) seen?.observe(node); };

/** Run `play` once, when the node is first on screen: gauges and bars fill in front of the visitor, not before. */
export function onSight(node: Element, play: () => void): void {
  if (!full()) return play();
  const eye = new IntersectionObserver(([entry]) => { if (entry?.isIntersecting) { eye.disconnect(); play(); } }, { threshold: 0.3 });
  eye.observe(node);
}

const eased = (x: number): number => 1 - (1 - x) ** 4;
/** Calls `step` with values from one number to another. Returns a function that stops it. */
export function tween(from: number, to: number, step: (value: number) => void, length = COUNT): () => void {
  if (!full() || from === to) { step(to); return () => undefined; }
  let id = 0;
  const start = performance.now(), frame = (now: number): void => {
    const x = Math.min(1, (now - start) / length);
    step(from + (to - from) * eased(x));
    if (x < 1) id = requestAnimationFrame(frame);
  };
  id = requestAnimationFrame(frame);
  return () => cancelAnimationFrame(id);
}

/** Old and new state of the page melt into each other (list to detail). Without support or in light mode it just changes. */
export function morph(change: () => void): void {
  if (!full() || !("startViewTransition" in document)) { change(); return; }
  const { ready, finished } = document.startViewTransition(change);
  for (const step of [ready, finished]) step.catch(() => undefined);      // a newer change or a hidden tab skips the move, not the change
}

/** Pointer effects, for a mouse only: cards tilt, main buttons lean in, a light follows, a sight locks onto what can be pressed. */
export function mountPointer(): void {
  if (!matchMedia("(hover: hover) and (pointer: fine)").matches) return;
  const light = document.createElement("i"), sight = document.createElement("i");
  light.className = "light"; sight.className = "sight";
  light.ariaHidden = sight.ariaHidden = "true";
  const corners = [0, 1, 2, 3].map(() => sight.appendChild(document.createElement("i")));
  document.body.append(light, sight);
  let x = 0, y = 0, target: Element | null = null, waiting = false, moved: HTMLElement | null = null;

  const rest = (): void => { ["--rx", "--ry", "--gx", "--gy", "--tx", "--ty"].forEach((name) => moved?.style.removeProperty(name)); moved = null; };
  function frame(): void {
    waiting = false;
    light.style.translate = `${x}px ${y}px`;
    const active = target?.closest<HTMLElement>("[data-tilt], [data-magnet]") ?? null;
    if (active !== moved) rest();
    if (active) {
      const box = active.getBoundingClientRect(), px = (x - box.left) / box.width - 0.5, py = (y - box.top) / box.height - 0.5;
      const set = (name: string, value: string): void => active.style.setProperty(name, value);
      if (active.hasAttribute("data-magnet")) { set("--tx", `${px * 10}px`); set("--ty", `${py * 8}px`); }
      else { set("--ry", `${px * 9}deg`); set("--rx", `${-py * 9}deg`); set("--gx", `${(px + 0.5) * 100}%`); set("--gy", `${(py + 0.5) * 100}%`); }
      moved = active;
    }
    const press = target?.closest<HTMLElement>("a[href], button:not(:disabled), select, .combo input, [data-tilt]") ?? null;
    sight.classList.toggle("is-on", press !== null);
    if (press) {
      const b = press.getBoundingClientRect(), gap = 5, size = 10;
      [[b.left - gap, b.top - gap], [b.right + gap - size, b.top - gap], [b.right + gap - size, b.bottom + gap - size], [b.left - gap, b.bottom + gap - size]]
        .forEach(([cx, cy], i) => { corners[i]!.style.translate = `${cx}px ${cy}px`; });
    }
  }
  const ask = (): void => { if (!waiting && full()) { waiting = true; requestAnimationFrame(frame); } };
  document.addEventListener("pointermove", (event) => { ({ clientX: x, clientY: y } = event); target = event.target as Element; ask(); }, { passive: true });
  document.addEventListener("scroll", ask, { passive: true, capture: true });
  document.documentElement.addEventListener("pointerleave", () => { target = null; ask(); });
}

/** A range bar opens from its start when it is first seen. */
export function openBar(bar: Element): void {
  onSight(bar, () => {
    if (!full()) return;
    bar.querySelectorAll(".range__band").forEach((part, i) =>
      part.animate([{ scale: "0 1" }, { scale: "1 1" }], { duration: COUNT * 0.7, delay: i * 120, easing: EASE, fill: "backwards" }));
  });
}
