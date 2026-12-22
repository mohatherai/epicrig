// "Best settings for this game": the recommendation card, or the 12-option table when nothing passes.
import { onLang, serverList, setServerText, t } from "../i18n.js";
import { getState, watch } from "../state.js";
import type { OptionRow, Remote, SettingsResponse, SettingsView, Tone } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { countUp } from "../utils/motion.js";
import { badge } from "./badge.js";
import { settingsSkeleton } from "./skeleton.js";

const STATUS_TONES: Record<SettingsResponse["status"], Tone> = { ok: "good", approximate: "warn", no_solution: "fail" };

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

function settingsCard({ answer: r, options }: SettingsView): HTMLElement {
  const none = r.status === "no_solution";
  const card = el("div", `card settings-card${none ? " settings-card--none" : ""}`);
  let both: HTMLElement | null = null;
  const solved = !none && r.setting !== null && r.fps_low_estimate !== null;
  card.append(el("p", "figure", solved ? `${r.resolution}p, ${levelLabel(r.setting ?? "")}` : t("settings.none")));
  if (solved && r.fps_low_estimate !== null) {
    const cautious = el("p");
    countUp(cautious, [r.fps_low_estimate], ([fps]) => t("settings.cautious", { fps: (fps ?? 0).toFixed(1) }), 1);
    card.append(cautious);
    both = el("p", "fine", t("settings.both", { a: r.fps_low_estimate.toFixed(1), b: r.website_low_fps ?? 0 }));
  }
  card.append(badge(t(`settings.${r.status}`), STATUS_TONES[r.status]));
  const details = el("details", "options");
  details.append(el("summary", "", t("settings.show")));
  if (both) details.append(both);
  if (none) {
    // some option passes one model only: they disagree; otherwise both say no
    const split = options.some((o) => o.equation_ok || o.website_ok);
    card.replaceChildren(el("p", "settings-card__plain", t(split ? "settings.disagree" : "settings.neither")));
  }
  if (none && options.length > 0) {
    const scroll = el("div", "table-scroll");
    scroll.append(optionTable(options));
    details.append(el("p", "explain", t("settings.explain")), scroll, el("p", "table-note", t("settings.tableNote")));
  }
  const notes = el("ul", "notes");
  serverList(notes, r.notes);
  details.append(notes);
  card.append(details);
  return card;
}

/** A recommendation is only shown when the website's own low end agrees (30 FPS or more). */
export const isConsistent = (r: SettingsResponse): boolean =>
  r.status === "no_solution" || (r.website_low_fps ?? 0) >= 30;

export function mountSettings(onRetry: () => void): void {
  const section = byId("settings");
  const body = byId("settings-body");
  const showMessage = (text: string): void => body.replaceChildren(el("p", "note", text));

  const render = (settings: Remote<SettingsView>): void => {
    section.hidden = settings.status === "hidden";
    switch (settings.status) {
      case "ready":
        body.replaceChildren(settingsCard(settings.data));
        break;
      case "loading":
        body.replaceChildren(settingsSkeleton());
        break;
      case "error": {
        const retry = el("button", "btn btn--secondary", t("retry"));
        retry.type = "button";
        retry.addEventListener("click", onRetry);
        const message = el("p", "note");
        setServerText(message, settings.message);
        body.replaceChildren(message, retry);
        break;
      }
      case "idle":
        showMessage(t("settings.idle"));
        break;
      default:                                    // hidden: the section is off, nothing to draw
        break;
    }
  };
  watch((s) => s.settings, render);
  onLang(() => render(getState().settings));
}
