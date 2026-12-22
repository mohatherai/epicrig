// The page's only mutable state. Components never talk to each other: they watch a slice of it.
import type { AppState, Tone } from "./types.js";

let state: AppState = {
  busy: false,
  slow: false,
  lastChoice: null,
  toast: null,
  estimate: { status: "idle" },
  catalog: { status: "idle" },
  settings: { status: "idle" },
  art: {},
  needs: {},
};
const listeners = new Set<(next: AppState) => void>();

let toastId = 0;

export const getState = (): AppState => state;

export function setState(patch: Partial<AppState>): void {
  state = { ...state, ...patch };
  listeners.forEach((listener) => listener(state));
}

/** Draw now, then again whenever the selected slice is replaced by a new object. */
export function watch<T>(select: (s: AppState) => T, render: (slice: T) => void): void {
  let last = select(state);
  render(last);
  listeners.add((next) => {
    const slice = select(next);
    if (slice !== last) {
      last = slice;
      render(slice);
    }
  });
}

/** Show a short message in the corner. */
export function notify(tone: Tone, message: string): void {
  toastId += 1;
  setState({ toast: { id: toastId, tone, message } });
}
