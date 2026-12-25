// Compare page (compare.html): two laptops, the same games and settings.
import { getCatalog, getOptions, userMessage } from "../api.js";
import { duels } from "../components/compare.js";
import { mountMachineFields, mountQuality } from "../components/machineFields.js";
import { failure } from "../components/message.js";
import { firstPart } from "../components/more.js";
import { mountShell } from "../components/shell.js";
import { reveal } from "../motion/move.js";
import { skeletons } from "../components/skeleton.js";
import { onLang, t } from "../i18n.js";
import { readLink, writeLink } from "../share.js";
import type { GameCard } from "../types.js";
import { byId } from "../utils/dom.js";

mountShell();
const a = mountMachineFields(""), b = mountMachineFields("2"), quality = mountQuality();
const go = byId<HTMLButtonElement>("go"), answer = byId("answer"), rows = byId("cmp-rows"), score = byId("cmp-score");
const message = byId("cmp-message"), more = byId<HTMLButtonElement>("cmp-more"), settings = byId("cmp-settings"), loadError = byId("load-error");
const link = readLink();
let shown: { first: GameCard[]; second: GameCard[]; resolution: number; setting: string } | null = null, busy = false, all = false;

function draw(): void {
  settings.textContent = busy ? t("result.working") : "";
  more.hidden = true;
  if (shown) {
    const answer = duels(shown.first, shown.second);
    settings.textContent = [t("cmp.settings", { r: shown.resolution, s: t(`level.${shown.setting}`) }),
      ...(answer.unsure ? [t("cmp.unsure", { n: answer.unsure })] : []), ...(answer.without ? [t("cmp.without", { n: answer.without })] : [])].join(" ");
    score.replaceChildren(...answer.score);
    rows.replaceChildren(...firstPart(answer.rows, all, more));
  }
}
onLang(draw);
more.addEventListener("click", () => {
  const before = rows.children.length;
  all = true;
  draw();
  const next = rows.children[before]?.querySelector<HTMLElement>("h3");
  if (next) { next.tabIndex = -1; next.focus(); }
});

async function run(): Promise<void> {
  if (busy) return;
  const second = b.read(), first = a.read();           // A last, so a mistake in A gets the focus first
  if (!first || !second) return;
  const how = quality.read();
  writeLink({ ...first, ...how, ...(link.choice.game ? { game: link.choice.game } : {}) }, second);
  busy = true;
  shown = null;
  all = false;
  go.setAttribute("aria-busy", "true");
  message.replaceChildren();
  score.replaceChildren();
  rows.replaceChildren(...skeletons(15, "duel"));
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
  reveal(rows.children);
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
