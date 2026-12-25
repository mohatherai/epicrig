// The fields that describe one laptop (partials/machine.html and ram.html). Used once on Check and twice on Compare.
import { onLang, t } from "../i18n.js";
import type { Options } from "../types.js";
import { byId, fillSelect } from "../utils/dom.js";
import { mountCombo } from "./combo.js";
import { machineText, PRESETS, type Machine } from "./presets.js";

export interface MachineFields {
  fill(options: Options): void;
  set(machine: Machine): void;
  /** The laptop, or null when a name is missing or not in our lists; then the form says why and goes to that field. */
  read(): Machine | null;
}

/** n: "" for the first laptop on a page, "2" for the second. */
export function mountMachineFields(n: "" | "2"): MachineFields {
  const preset = byId(`preset${n}`), ram = byId<HTMLSelectElement>(`ram${n}`), hint = byId(`hint${n}`);
  const parts = (["gpu", "cpu"] as const).map((part) => {
    const input = byId<HTMLInputElement>(`${part}${n}`);
    return { part, input, combo: mountCombo(input, PRESETS.map((p) => p[part])), known: new Set<string>() };
  });
  type Part = (typeof parts)[number];
  const name = (p: Part): string => p.input.value.trim();
  const ok = (p: Part): boolean => p.known.has(name(p));

  /** Typing is never interrupted: a wrong name is marked when the field is left, a missing one when the form is sent. */
  function check(sent = false): void {
    const wrong = parts.filter((p) => !ok(p) && (sent || (name(p) !== "" && p.known.size > 0 && p.input !== document.activeElement)));
    parts.forEach((p) => p.input.setAttribute("aria-invalid", String(wrong.includes(p))));
    hint.textContent = wrong.length === 0 ? "" : t(wrong.some((p) => name(p) !== "") ? "form.unknown" : "form.empty");
    hint.dataset.tone = wrong.length ? "warn" : "";
    if (sent) wrong[0]?.input.focus();
  }

  const mark = (machine?: Machine): void => Array.from(preset.children).forEach((chip, i) =>
    chip.setAttribute("aria-pressed", String(machine !== undefined && machineText(PRESETS[i]!) === machineText(machine))));

  const set = (machine: Machine): void => {
    parts.forEach((p) => { p.input.value = machine[p.part]; });
    ram.value = machine.ram_gb ? String(machine.ram_gb) : "";
    mark(machine);
    const strip = preset.getBoundingClientRect(), on = preset.querySelector("[aria-pressed=true]")?.getBoundingClientRect();
    if (on && (on.right > strip.right || on.left < strip.left)) preset.scrollBy({ left: on.left - strip.left - 24 });
    check();
  };

  const drawRam = (): void => {
    const chosen = ram.value;
    fillSelect(ram, [["", t("form.ramUnknown")], ...[4, 8, 12, 16, 32].map((gb): [string, string] => [String(gb), `\u200E${gb} GB`])]);
    ram.value = chosen;
  };
  drawRam();
  onLang(() => { drawRam(); check(); });
  // the buttons stand in the page already (scripts/build.mjs), in the order of PRESETS
  Array.from(preset.children).forEach((chip, i) => chip.addEventListener("click", () => set(PRESETS[i]!)));

  ram.addEventListener("change", () => mark());
  for (const p of parts) {
    p.input.addEventListener("blur", () => check());
    p.input.addEventListener("input", () => mark());
    p.input.addEventListener("pick", () => { mark(); check(); });
  }

  return {
    fill(options) {
      parts.forEach((p) => {
        const names = options[`${p.part}s`];
        p.known = new Set(names);
        p.combo.fill(names);
      });
      check();
    },
    set,
    read() {
      check(true);
      const [gpu, cpu] = parts;
      return gpu && cpu && ok(gpu) && ok(cpu) ? { gpu: name(gpu), cpu: name(cpu), ...(ram.value ? { ram_gb: Number(ram.value) } : {}) } : null;
    },
  };
}

/** Resolution and graphics setting: the same two lists on Check and Compare. */
export function mountQuality(): { fill(options: Options): void; set(resolution?: number, setting?: string): void; read(): { resolution: number; setting: string } } {
  const resolution = byId<HTMLSelectElement>("resolution"), setting = byId<HTMLSelectElement>("setting");
  onLang(() => { for (const option of Array.from(setting.options)) option.textContent = t(`level.${option.value}`); });
  return {
    fill(options) {
      fillSelect(resolution, options.resolutions.map((r) => [String(r), `${r}p`]));
      fillSelect(setting, options.settings.map((s) => [s, t(`level.${s}`)]));
    },
    set(r, s) {
      for (const [select, value] of [[resolution, String(r)], [setting, s]] as const) {
        if (value && Array.from(select.options).some((option) => option.value === value)) select.value = value;
      }
    },
    read: () => ({ resolution: Number(resolution.value), setting: setting.value }),
  };
}
