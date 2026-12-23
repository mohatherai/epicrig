// "Best settings for this game": the recommendation card, or the 12-option table when nothing passes.
import { onLang, serverList, t } from "../i18n.js";
import { getState, watch } from "../state.js";
import type { OptionRow, SettingsResponse, SettingsView } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { badge } from "./badge.js";
import { failure } from "./message.js";
import { skeletons } from "./skeleton.js";

const levelLabel = (setting: string): string => t(`level.${setting}`);

// The 12 menu options and which model accepts each one.
function optionTable(rows: OptionRow[]): HTMLElement {
  const table = el("table", "table");
  table.append(el("caption", "sr-only", t("settings.explain")));
  const addRow = (tag: "th" | "td", cells: [string, string][]): void => {
    const row = el("tr");
    cells.forEach(([text, className]) => {
      const cell = el(tag, className, text);
      if (tag === "th") cell.scope = "col";
      row.append(cell);
    });
    table.append(row);
  };
  const verdict = (fps: string, ok: boolean): [string, string] => [`${fps} FPS · ${t(ok ? "yes" : "no")}`, ok ? "yes" : "no"];
  addRow("th", [[t("settings.option"), ""], [t("settings.model"), ""], [t("settings.site"), ""]]);
  for (const o of rows) {
    addRow("td", [
      [`${o.resolution}p, ${levelLabel(o.setting)}`, ""],
      verdict(o.equation_low_fps.toFixed(1), o.equation_ok),
      verdict(String(o.website_low_fps), o.website_ok),
    ]);
  }
  return table;
}

function settingsCard({ answer: r, options }: SettingsView): Node[] {
  const details = el("details"), inside = el("div", "stack"), notes = el("ul", "notes");
  serverList(notes, r.notes);
  details.append(el("summary", "", t("settings.show")), inside);
  if (r.status === "no_solution" || r.setting === null || r.fps_low_estimate === null) {
    // some option passes one model only: they disagree; otherwise both say no
    const split = options.some((o) => o.equation_ok || o.website_ok);
    if (options.length > 0) {
      const scroll = el("div", "scroll");
      scroll.append(optionTable(options));
      inside.append(el("p", "hint", t("settings.explain")), scroll, el("p", "hint", t("settings.tableNote")));
    }
    inside.append(notes);
    return [el("p", "", t(split ? "settings.disagree" : "settings.neither")), details];
  }
  const state = el("p");
  state.append(badge(t(`settings.${r.status}`), r.status === "ok" ? "good" : "warn"));
  inside.append(el("p", "hint", t("settings.both", { a: r.fps_low_estimate.toFixed(1), b: r.website_low_fps ?? 0 })), notes);
  return [el("p", "figure figure--word", `${r.resolution}p, ${levelLabel(r.setting)}`),
    el("p", "", t("settings.cautious", { fps: r.fps_low_estimate.toFixed(1) })), state, details];
}

/** A recommendation is only shown when the website's own low end agrees (30 FPS or more). */
export const isConsistent = (r: SettingsResponse): boolean =>
  r.status === "no_solution" || (r.website_low_fps ?? 0) >= 30;

export function mountSettings(onRetry: () => void): void {
  const box = byId("settings"), body = byId("settings-body");
  const draw = (): void => {
    const { settings } = getState();
    box.hidden = settings.status === "hidden";
    if (settings.status === "ready") body.replaceChildren(...settingsCard(settings.data));
    else if (settings.status === "loading") body.replaceChildren(...skeletons(3, "line", "div"));
    else if (settings.status === "error") body.replaceChildren(failure(settings.message, onRetry));
  };
  watch((s) => s.settings, draw);
  onLang(draw);
}
