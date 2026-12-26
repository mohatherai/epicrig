// The icons on the answers: 24 x 24 strokes in the text colour. Built from path data, never from markup strings.
import type { Tone } from "./types.js";

const PATHS: Record<Tone, string> = {
  hot: "M12 3l2.600 6 6.400.6-4.900 4.200 1.500 6.200L12 16.700 6.400 20l1.500-6.200L3 9.600 9.400 9z",      // star
  best: "M2 13l4.5 4.5L16 7 M12 16.500l1.500 1L23 7",       // two ticks
  good: "M4 13l5 5L20 7",                                    // one tick
  warn: "M12 3v11 M12 19v1.500",                             // !
  neutral: "M8 8a4 4 0 1 1 6 3.500c-1.500 1-2 1.500-2 3 M12 19.500v.5",   // ?
  fail: "M5 5l14 14 M19 5L5 19",                             // cross
};
const SVG_NS = "http://www.w3.org/2000/svg";

export function icon(tone: Tone): SVGSVGElement {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(SVG_NS, "path");
  path.setAttribute("d", PATHS[tone]);
  svg.append(path);
  return svg;
}
