// Motion helpers. Everything here switches itself off for people who ask for reduced motion.

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const DURATION_MS = 550;                       // the brief: under 600 ms

export const prefersReducedMotion = (): boolean => reduceMotion.matches;

interface Running {
  frame: number;
  timer: number;
}
const running = new WeakMap<HTMLElement, Running>();

function stop(node: HTMLElement): void {
  const current = running.get(node);
  if (!current) return;
  cancelAnimationFrame(current.frame);
  clearTimeout(current.timer);
  running.delete(node);
}

/**
 * Count from 0 up to the real values. The text always ends on exactly `targets`:
 * a timer sets it even if the browser pauses animation frames (a hidden tab).
 */
export function countUp(
  node: HTMLElement,
  targets: number[],
  format: (values: number[]) => string,
  decimals = 0,
): void {
  stop(node);
  const finish = (): void => {
    stop(node);
    node.textContent = format(targets);
  };
  if (prefersReducedMotion()) {
    finish();
    return;
  }
  const factor = 10 ** decimals;
  const start = performance.now();
  const step = (now: number): void => {
    const progress = Math.min(1, (now - start) / DURATION_MS);
    const eased = 1 - (1 - progress) ** 3;
    node.textContent = format(targets.map((value) => Math.round(value * eased * factor) / factor));
    if (progress < 1) {
      const current = running.get(node);
      if (current) current.frame = requestAnimationFrame(step);
    }
  };
  running.set(node, {
    frame: requestAnimationFrame(step),
    timer: window.setTimeout(finish, DURATION_MS + 50),
  });
}
