// The "Your computer" form: fills the lists, checks the choice, and shows why the button is off.
import { getState, watch } from "../state.js";
import type { Options, PredictRequest } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { capitalize, prettyName } from "../utils/format.js";

// An example GPU so the page can be tried quickly. The CPU stays empty on purpose:
// pre-filling an arbitrary CPU can create a combination that does not exist.
const EXAMPLE_GPU = "Intel HD Graphics 5500";
const HINT_EMPTY = "Pick a graphics card and a processor from the lists to continue.";
const HINT_UNKNOWN = "That name is not in our data. Pick it from the list.";

export interface EstimateForm {
  fill(options: Options): void;
}

/** The suggestion lists hold 1,000+ items, so they are built the first time a field is used, not at page load. */
function fillDatalistOnFirstUse(inputId: string, listId: string, values: string[]): void {
  const fill = (): void => {
    byId<HTMLDataListElement>(listId).replaceChildren(
      ...values.map((value) => {
        const option = el("option");
        option.value = value;
        return option;
      }),
    );
  };
  byId(inputId).addEventListener("focus", fill, { once: true });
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
    hint.textContent = gpuOk && cpuOk ? "" : unknownName ? HINT_UNKNOWN : HINT_EMPTY;
    hint.dataset.tone = unknownName ? "fail" : "";
    go.disabled = !(gpuOk && cpuOk);
    return gpuOk && cpuOk;
  }

  form.addEventListener("input", check);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (getState().busy || !check()) return;
    onSubmit({
      gpu: input("gpu").value.trim(),
      cpu: input("cpu").value.trim(),
      game: select("game").value,
      resolution: Number(select("resolution").value),
      setting: select("setting").value,
      ...(select("ram").value ? { ram_gb: Number(select("ram").value) } : {}),
    });
  });

  // Progress state: the label changes and the button shows a moving bar while the server works.
  watch((s) => s.busy, (busy) => {
    go.setAttribute("aria-busy", String(busy));
    if (!busy) goLabel.textContent = "Estimate performance";
    else goLabel.textContent = "Estimating…";
  });
  watch((s) => s.slow, (slow) => {
    if (slow) goLabel.textContent = "Still working…";
  });

  return {
    fill(options) {
      known = { gpus: new Set(options.gpus), cpus: new Set(options.cpus) };
      fillDatalistOnFirstUse("gpu", "gpu-list", options.gpus);
      fillDatalistOnFirstUse("cpu", "cpu-list", options.cpus);
      fillSelect(select("game"), options.games, prettyName);
      fillSelect(select("resolution"), options.resolutions, (r) => `${r}p`);
      fillSelect(select("setting"), options.settings, capitalize);
      if (options.gpus.includes(EXAMPLE_GPU)) input("gpu").value = EXAMPLE_GPU;
      check();
    },
  };
}
