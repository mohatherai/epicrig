// Small pure helpers (no page access), so they are easy to test later.

// Bar scale: at least 120 FPS, otherwise the next multiple of 20 above the high end.
export const scaleMax = (fpsHigh: number): number => Math.max(120, Math.ceil(fpsHigh / 20) * 20);

export const percentOf = (fps: number, max: number): number => Math.min(100, (fps / max) * 100);

export const fpsRange = (low: number, high: number): string => `${low}–${high}`;

// "Grand Theft Auto V" -> "GTA"; "Rust" -> "R"; at most three letters.
export function initials(name: string): string {
  const letters = name.split(/[^A-Za-z0-9]+/).filter(Boolean).map((word) => word.charAt(0).toUpperCase());
  return letters.slice(0, 3).join("") || "?";
}
