// One hand-drawn icon set: 24 x 24, 1.75 px round strokes, drawn in the text colour. No icon library.
// Built with createElementNS from the path data below, never from markup strings.

export type IconName = "gpu" | "cpu" | "game" | "resolution" | "settings" | "fps";

const PATHS: Record<IconName, string[]> = {
  // graphics card: board, fan, bracket and edge connectors
  gpu: [
    "M3 6.5h16v10H3z",
    "M7.5 11.5a2.75 2.75 0 1 0 5.5 0a2.75 2.75 0 1 0-5.5 0",
    "M19 9h2v5h-2",
    "M6 16.5V19 M10 16.5V19 M14 16.5V19",
  ],
  // processor: die with pins on all four sides
  cpu: [
    "M7 7h10v10H7z",
    "M10 10h4v4h-4z",
    "M9 3v4 M15 3v4 M9 17v4 M15 17v4",
    "M3 9h4 M3 15h4 M17 9h4 M17 15h4",
  ],
  // game controller
  game: [
    "M7 8h10a4 4 0 0 1 4 4v1.5a2.5 2.5 0 0 1-4.3 1.7L15.5 14h-7l-1.2 1.2A2.5 2.5 0 0 1 3 13.5V12a4 4 0 0 1 4-4z",
    "M8 10.5v3 M6.5 12h3",
    "M15.5 11h.01 M17.5 13h.01",
  ],
  // resolution: a frame with corner marks
  resolution: [
    "M4 9V5h4 M16 5h4v4 M20 15v4h-4 M8 19H4v-4",
    "M9 10h6v4H9z",
  ],
  // settings: two sliders
  settings: [
    "M4 8h9 M17 8h3 M4 16h3 M11 16h9",
    "M13 8a2 2 0 1 0 4 0a2 2 0 1 0-4 0",
    "M7 16a2 2 0 1 0 4 0a2 2 0 1 0-4 0",
  ],
  // FPS: a speedometer
  fps: [
    "M3.5 17a9 9 0 1 1 17 0",
    "M12 15l4.2-5.2",
    "M10.8 15a1.2 1.2 0 1 0 2.4 0a1.2 1.2 0 1 0-2.4 0",
    "M12 6v1.5 M6.3 9.3l1.1.9 M17.7 9.3l-1.1.9",
  ],
};

const SVG_NS = "http://www.w3.org/2000/svg";

export function icon(name: IconName): SVGSVGElement {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  for (const d of PATHS[name]) {
    const path = document.createElementNS(SVG_NS, "path");
    path.setAttribute("d", d);
    svg.appendChild(path);
  }
  return svg;
}

const isIconName = (name: string | undefined): name is IconName => name !== undefined && name in PATHS;

/** Put an icon inside every `<span data-icon="gpu">` already written in index.html. */
export function mountIcons(root: ParentNode = document): void {
  root.querySelectorAll<HTMLElement>("[data-icon]").forEach((slot) => {
    const name = slot.dataset.icon;
    if (isIconName(name)) slot.replaceChildren(icon(name));
  });
}
