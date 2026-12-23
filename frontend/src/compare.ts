// Compare page (compare.html): two laptops, the same games and settings.
import { getCatalog, getOptions, userMessage } from "./api.js";
import { duels } from "./components/compare.js";
import { mountMachineFields, mountQuality } from "./components/machineFields.js";
import { failure } from "./components/message.js";
import { mountPage } from "./components/page.js";
import { skeletons } from "./components/skeleton.js";
import { onLang, t } from "./i18n.js";
import { readLink, writeLink } from "./share.js";
import type { GameCard } from "./types.js";
import { byId } from "./utils/dom.js";

mountPage();
const a = mountMachineFields(""), b = mountMachineFields("2"), quality = mountQuality();
const go = byId<HTMLButtonElement>("go"), answer = byId("answer"), rows = byId("cmp-rows");
const message = byId("cmp-message"), settings = byId("cmp-settings"), loadError = byId("load-error");
const link = readLink();
let shown: { first: GameCard[]; second: GameCard[]; resolution: number; setting: string } | null = null, busy = false;

function draw(): void {
  settings.textContent = shown ? t("cmp.settings", { r: shown.resolution, s: t(`level.${shown.setting}`) }) : busy ? t("result.working") : "";
  if (shown) rows.replaceChildren(...duels(shown.first, shown.second));
}
onLang(draw);

async function run(): Promise<void> {
  if (busy) return;
  const second = b.read(), first = a.read();           // A last, so a mistake in A gets the focus first
  if (!first || !second) return;
  const how = quality.read();
  writeLink({ ...first, ...how, ...(link.choice.game ? { game: link.choice.game } : {}) }, second);
  busy = true;
  shown = null;
  go.setAttribute("aria-busy", "true");
  message.replaceChildren();
  rows.replaceChildren(...skeletons(6, "duel"));
  answer.hidden = false;
  draw();
  answer.scrollIntoView();
  byId("result-title").focus({ preventScroll: true });
  try {
    const [one, two] = await Promise.all([getCatalog({ ...first, ...how }), getCatalog({ ...second, ...how })]);
    shown = { first: one, second: two, ...how };
  } catch (err) {
    rows.replaceChildren();
    message.replaceChildren(failure(userMessage(err), () => void run()));
  }
  busy = false;
  go.setAttribute("aria-busy", "false");
  draw();
}
byId<HTMLFormElement>("form").addEventListener("submit", (event) => { event.preventDefault(); void run(); });

function loadOptions(): void {
  getOptions()
    .then((options) => {
      loadError.replaceChildren();
      a.fill(options);
      b.fill(options);
      quality.fill(options);
      go.disabled = false;
      const { gpu, cpu, ram_gb, resolution, setting } = link.choice;
      quality.set(resolution, setting);
      if (gpu && cpu) a.set({ gpu, cpu, ...(ram_gb ? { ram_gb } : {}) });
      if (link.other) b.set(link.other);
      if (gpu && cpu && link.other) void run();
    })
    .catch((err: unknown) => loadError.replaceChildren(failure(userMessage(err), loadOptions)));
}
loadOptions();
