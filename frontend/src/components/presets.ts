// Common cheap laptops as one-press choices. The pairs are typical; the RAM is a usual size and can be changed.
import { getLang, onLang, t } from "../i18n.js";
import { el } from "../utils/dom.js";

export interface Machine {
  gpu: string;
  cpu: string;
  ram_gb?: number;
}

export const PRESETS: (Machine & { short: string })[] = [
  { short: "HD 520 · i5-6200U", gpu: "Intel HD Graphics 520", cpu: "Intel Core i5-6200U", ram_gb: 8 },
  { short: "HD 5500 · i5-5200U", gpu: "Intel HD Graphics 5500", cpu: "Intel Core i5-5200U", ram_gb: 8 },
  { short: "HD 520 · i3-6006U", gpu: "Intel HD Graphics 520", cpu: "Intel Core i3-6006U", ram_gb: 4 },
  { short: "MX130 · i5-8250U", gpu: "NVIDIA GeForce MX130", cpu: "Intel Core i5-8250U", ram_gb: 8 },
  { short: "Vega 8 · Ryzen 5 3500U", gpu: "AMD Radeon Vega 8", cpu: "AMD Ryzen 5 3500U", ram_gb: 8 },
  { short: "GTX 1650 · i7-9750H", gpu: "NVIDIA GeForce GTX 1650 Mobile", cpu: "Intel Core i7-9750H", ram_gb: 16 },
];

export function mountPresets(box: HTMLElement, onPick: (machine: Machine) => void): void {
  const draw = (): void => {
    box.replaceChildren(...PRESETS.map((preset) => {
      const chip = el("button", "chip");
      chip.type = "button";
      const name = el("span", "", preset.short);
      name.dir = "ltr";
      const ram = el("small", "", `${preset.ram_gb} GB`);
      ram.dir = "ltr";
      chip.append(name, ram);
      chip.addEventListener("click", () => {
        onPick(preset);
        box.querySelectorAll(".chip").forEach((other) => other.setAttribute("aria-pressed", String(other === chip)));
      });
      return chip;
    }));
    box.setAttribute("aria-label", t("presets.label"));
    box.lang = getLang();
  };
  draw();
  onLang(draw);
}
