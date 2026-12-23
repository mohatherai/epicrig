// The fields that describe one laptop (partials/machine.html and ram.html). Used once on Check and twice on Compare.
import { onLang, t } from "../i18n.js";
import { byId, el, fillSelect } from "../utils/dom.js";
import { mountCombo } from "./combo.js";
import { machineText, PRESETS } from "./presets.js";
/** n: "" for the first laptop on a page, "2" for the second. */
export function mountMachineFields(n) {
    const preset = byId(`preset${n}`), ram = byId(`ram${n}`), hint = byId(`hint${n}`);
    const parts = ["gpu", "cpu"].map((part) => {
        const input = byId(`${part}${n}`);
        return { part, input, combo: mountCombo(input, PRESETS.map((p) => p[part])), known: new Set() };
    });
    const name = (p) => p.input.value.trim();
    const ok = (p) => p.known.has(name(p));
    /** Typing is never interrupted: a wrong name is marked when the field is left, a missing one when the form is sent. */
    function check(sent = false) {
        const wrong = parts.filter((p) => !ok(p) && (sent || (name(p) !== "" && p.known.size > 0 && p.input !== document.activeElement)));
        parts.forEach((p) => p.input.setAttribute("aria-invalid", String(wrong.includes(p))));
        hint.textContent = wrong.length === 0 ? "" : t(wrong.some((p) => name(p) !== "") ? "form.unknown" : "form.empty");
        hint.dataset.tone = wrong.length ? "warn" : "";
        if (sent)
            wrong[0]?.input.focus();
    }
    const set = (machine) => {
        parts.forEach((p) => { p.input.value = machine[p.part]; });
        ram.value = machine.ram_gb ? String(machine.ram_gb) : "";
        preset.value = String(PRESETS.findIndex((p) => machineText(p) === machineText(machine)));
        if (preset.selectedIndex < 0)
            preset.value = "";
        check();
    };
    const drawPresets = () => {
        const chosen = preset.value, first = el("option", "", t("presets.pick"));
        first.value = "";
        preset.replaceChildren(first, ...PRESETS.map((p, i) => {
            const option = el("option", "", `\u200E${p.short} · ${p.ram_gb} GB`);
            option.value = String(i);
            return option;
        }));
        preset.value = chosen;
    };
    drawPresets();
    onLang(() => { drawPresets(); check(); });
    preset.addEventListener("change", () => { const machine = PRESETS[Number(preset.value)]; if (preset.value && machine)
        set(machine); });
    for (const p of parts) {
        p.input.addEventListener("blur", () => check());
        p.input.addEventListener("input", () => { preset.value = ""; });
        p.input.addEventListener("pick", () => { preset.value = ""; check(); });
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
export function mountQuality() {
    const resolution = byId("resolution"), setting = byId("setting");
    onLang(() => { for (const option of Array.from(setting.options))
        option.textContent = t(`level.${option.value}`); });
    return {
        fill(options) {
            fillSelect(resolution, options.resolutions.map((r) => [String(r), `${r}p`]));
            fillSelect(setting, options.settings.map((s) => [s, t(`level.${s}`)]));
        },
        set(r, s) {
            for (const [select, value] of [[resolution, String(r)], [setting, s]]) {
                if (value && Array.from(select.options).some((option) => option.value === value))
                    select.value = value;
            }
        },
        read: () => ({ resolution: Number(resolution.value), setting: setting.value }),
    };
}
