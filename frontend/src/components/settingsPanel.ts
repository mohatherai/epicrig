// "Best settings for this game": the recommendation card, or the 12-option table when nothing passes.
import { watch } from "../state.js";
import type { OptionRow, Remote, SettingsResponse, SettingsView, Tone } from "../types.js";
import { byId, el, fillList } from "../utils/dom.js";
import { countUp } from "../utils/motion.js";
import { badge } from "./badge.js";
import { settingsSkeleton } from "./skeleton.js";

const MESSAGES = {
  idle: "Press “Estimate performance” to see a suggestion for the chosen game.",
};
const STATUS_LABELS = { ok: "OK", approximate: "APPROXIMATE", no_solution: "No setting both models agree on" };
const STATUS_TONES: Record<SettingsResponse["status"], Tone> = { ok: "good", approximate: "warn", no_solution: "fail" };
const LEVEL_LABELS: Record<string, string> = { low: "Low", med: "Medium", high: "High", max: "Max" };
const TABLE_NOTE = "Yes means that model's low end is at least 30 FPS. Judged before rounding, so a rounded 30 can say no.";
const NO_SOLUTION_EXPLAINED = "None of the 12 menu options keeps 30 FPS in both models. "
  + "The table shows which model accepts each option.";

const levelLabel = (setting: string): string => LEVEL_LABELS[setting] ?? setting;

// The 12 menu options and which model accepts each one.
function optionTable(rows: OptionRow[]): HTMLElement {
  const table = el("table", "table");
  table.append(el("caption", "sr-only", "Which model accepts each of the 12 menu options"));
  const addRow = (tag: "th" | "td", cells: [string, string][]): void => {
    const row = el("tr");
    cells.forEach(([text, className]) => {
      const cell = el(tag, className, text);
      if (tag === "th") cell.scope = "col";
      row.append(cell);
    });
    table.append(row);
  };
  const verdict = (fps: string, ok: boolean): [string, string] => [`${fps} FPS · ${ok ? "yes" : "no"}`, ok ? "yes" : "no"];
  addRow("th", [["Option", ""], ["Settings model low end", ""], ["Website low end", ""]]);
  for (const o of rows) {
    addRow("td", [
      [`${o.resolution}p, ${levelLabel(o.setting)}`, ""],
      verdict(o.equation_low_fps.toFixed(1), o.equation_ok),
      verdict(String(o.website_low_fps), o.website_ok),
    ]);
  }
  return table;
}

function settingsCard({ answer: r, options }: SettingsView): HTMLElement {
  const none = r.status === "no_solution";
  const card = el("div", `card settings-card${none ? " settings-card--none" : ""}`);
  const solved = !none && r.setting !== null && r.fps_low_estimate !== null;
  card.append(el("p", "figure", solved ? `${r.resolution}p, ${levelLabel(r.setting ?? "")}` : "No setting to recommend"));
  if (solved && r.fps_low_estimate !== null) {
    const cautious = el("p");
    countUp(cautious, [r.fps_low_estimate], ([fps]) => `Cautious (low-end) estimate: ${(fps ?? 0).toFixed(1)} FPS`, 1);
    card.append(cautious, el("p", "", `Settings model low end: ${r.fps_low_estimate.toFixed(1)} FPS; website model low end: ${r.website_low_fps} FPS`));
  }
  card.append(badge(STATUS_LABELS[r.status], STATUS_TONES[r.status]));
  if (none && options.length > 0) {
    card.append(el("p", "explain", NO_SOLUTION_EXPLAINED), optionTable(options), el("p", "table-note", TABLE_NOTE));
  }
  const notes = el("ul", "notes");
  fillList(notes, r.notes);
  card.append(notes);
  return card;
}

/** A recommendation is only shown when the website's own low end agrees (30 FPS or more). */
export const isConsistent = (r: SettingsResponse): boolean =>
  r.status === "no_solution" || (r.website_low_fps ?? 0) >= 30;

export function mountSettings(onRetry: () => void): void {
  const section = byId("settings");
  const body = byId("settings-body");
  const showMessage = (text: string): void => body.replaceChildren(el("p", "note", text));

  watch((s) => s.settings, (settings: Remote<SettingsView>) => {
    section.hidden = settings.status === "hidden";
    switch (settings.status) {
      case "ready":
        body.replaceChildren(settingsCard(settings.data));
        break;
      case "loading":
        body.replaceChildren(settingsSkeleton());
        break;
      case "error": {
        const retry = el("button", "btn btn--secondary", "Try again");
        retry.type = "button";
        retry.addEventListener("click", onRetry);
        body.replaceChildren(el("p", "note", settings.message), retry);
        break;
      }
      case "idle":
        showMessage(MESSAGES.idle);
        break;
      default:                                    // hidden: the section is off, nothing to draw
        break;
    }
  });
}
