// The "Your computer" form: fills the lists, checks the choice, and shows why the button is off.
import { onLang, t } from "../i18n.js";
import { getState, watch } from "../state.js";
import type { Options, PredictRequest } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { mountCombo } from "./combo.js";
import { mountPresets, PRESETS, type Machine } from "./presets.js";


export interface EstimateForm {
  fill(options: Options): void;
  /** Put a choice from a link into the form and send it when it is complete. */
  use(choice: Partial<PredictRequest>): void;
}

function fillSelect<T extends string | number>(
  select: HTMLSelectElement, values: T[], label: (value: T) => string,
): void {
  select.replaceChildren(
    ...values.map((value) => {
      const option = el("option", "", label(value));
      option.value = String(value);
      return option;
    }),
  );
}

export function mountEstimateForm(onSubmit: (choice: PredictRequest) => void): EstimateForm {
  const form = byId<HTMLFormElement>("form");
  const go = byId<HTMLButtonElement>("go");
  const goLabel = byId("go-label");
  const hint = byId("form-hint");
  const input = (id: string) => byId<HTMLInputElement>(id);
  const select = (id: string) => byId<HTMLSelectElement>(id);
  const pickGpu = mountCombo(input("gpu"), PRESETS.map((p) => p.gpu));
  const pickCpu = mountCombo(input("cpu"), PRESETS.map((p) => p.cpu));
  let known = { gpus: new Set<string>(), cpus: new Set<string>() };

  /** The choice is valid when both names are exactly in our lists. Updates the hint and the button. */
  function check(): boolean {
    const gpu = input("gpu").value.trim();
    const cpu = input("cpu").value.trim();
    const gpuOk = known.gpus.has(gpu);
    const cpuOk = known.cpus.has(cpu);
    input("gpu").setAttribute("aria-invalid", String(gpu !== "" && !gpuOk));
    input("cpu").setAttribute("aria-invalid", String(cpu !== "" && !cpuOk));
    const unknownName = (gpu !== "" && !gpuOk) || (cpu !== "" && !cpuOk);
    hint.textContent = gpuOk && cpuOk ? "" : t(unknownName ? "form.unknown" : "form.empty");
    hint.dataset.tone = unknownName ? "fail" : "";
    go.disabled = !(gpuOk && cpuOk);
    return gpuOk && cpuOk;
  }

  const useMachine = (machine: Machine): void => {
    input("gpu").value = machine.gpu;
    input("cpu").value = machine.cpu;
    select("ram").value = machine.ram_gb ? String(machine.ram_gb) : "";
    check();
  };
  mountPresets(byId("presets"), useMachine);

  form.addEventListener("input", check);
  form.addEventListener("pick", check);
  const send = (): void => {
    if (getState().busy || !check()) return;
    onSubmit({
      gpu: input("gpu").value.trim(),
      cpu: input("cpu").value.trim(),
      game: select("game").value,
      resolution: Number(select("resolution").value),
      setting: select("setting").value,
      ...(select("ram").value ? { ram_gb: Number(select("ram").value) } : {}),
    });
  };
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    send();
  });

  // Progress state: the label changes and the button shows a moving bar while the server works.
  const label = (): void => {
    const { busy, slow } = getState();
    goLabel.textContent = t(slow ? "form.slow" : busy ? "form.busy" : "form.go");
  };
  watch((s) => s.busy, (busy) => { go.setAttribute("aria-busy", String(busy)); label(); });
  watch((s) => s.slow, label);
  onLang(() => {
    label();
    for (const option of Array.from(select("setting").options)) option.textContent = t(`level.${option.value}`);
    check();
  });

  return {
    fill(options) {
      known = { gpus: new Set(options.gpus), cpus: new Set(options.cpus) };
      pickGpu.fill(options.gpus);
      pickCpu.fill(options.cpus);
      const names = new Map(options.games.map((game) => [game.key, game.name]));
      fillSelect(select("game"), options.games.map((game) => game.key), (key) => names.get(key) ?? key);
      fillSelect(select("resolution"), options.resolutions, (r) => `${r}p`);
      fillSelect(select("setting"), options.settings, (s) => t(`level.${s}`));
      check();
    },
    use(choice) {
      if (!choice.gpu || !choice.cpu) return;
      useMachine({ gpu: choice.gpu, cpu: choice.cpu, ...(choice.ram_gb ? { ram_gb: choice.ram_gb } : {}) });
      for (const [id, value] of [["game", choice.game], ["resolution", choice.resolution], ["setting", choice.setting]] as const) {
        const known = Array.from(select(id).options).some((option) => option.value === String(value));
        if (known) select(id).value = String(value);
      }
      send();
    },
  };
}
