// Compare page (compare.html): two laptops, the same games and settings.
import { getCatalog, getGameArt, getOptions, userMessage } from "../api.js";
import { duel, GROUPS, onlyOn, pairUp, scoreboard, topOf, type Group, type Pair } from "../components/compare.js";
import { mountMachineFields, mountQuality } from "../components/machineFields.js";
import { failure } from "../components/message.js";
import { firstPart } from "../components/more.js";
import { mountShell } from "../components/shell.js";
import { morph, reveal } from "../motion/move.js";
import { skeletons } from "../components/skeleton.js";
import { onLang, t } from "../i18n.js";
import { readLink, writeLink } from "../share.js";
import type { GameArt } from "../types.js";
import { byId, el } from "../utils/dom.js";

mountShell();
const a = mountMachineFields(""), b = mountMachineFields("2"), quality = mountQuality();
const go = byId<HTMLButtonElement>("go"), answer = byId("answer"), rows = byId("cmp-rows"), score = byId("cmp-score");
const message = byId("cmp-message"), more = byId<HTMLButtonElement>("cmp-more"), settings = byId("cmp-settings"), loadError = byId("load-error");
const link = readLink();
const only = byId("cmp-only"), tools = byId("cmp-tools"), groups = byId("cmp-groups"), search = byId<HTMLInputElement>("cmp-q"), empty = byId("cmp-empty");
let shown: { pairs: Pair[]; without: number; names: [string, string]; resolution: number; setting: string } | null = null, art: GameArt = {}, group: Group = "all", busy = false, all = false;

function show(next: Group): void {
  group = next;
  all = false;
  morph(drawRows);
  tools.scrollIntoView({ block: "start" });
}
function drawRows(): void {
  if (!shown) return;
  const { pairs } = shown, wanted = search.value.trim().toLowerCase(), max = topOf(pairs), mixed = pairs.some(({ found }) => found !== "cmp.low");
  const fits = pairs.filter((pair) => GROUPS[group](pair) && pair.a.game_name.toLowerCase().includes(wanted));
  groups.replaceChildren(...(Object.keys(GROUPS) as Group[]).flatMap((name) => {
    const n = pairs.filter(GROUPS[name]).length, chip = el("button", "chip", t(`cmp.g.${name}`));
    if (!n && name !== group) return [];
    chip.type = "button";
    chip.setAttribute("aria-pressed", String(name === group));
    chip.append(el("b", "", String(n)));
    chip.addEventListener("click", () => { group = name; all = false; morph(() => { drawRows(); groups.querySelector<HTMLElement>("[aria-pressed=true]")?.focus({ preventScroll: true }); }); });
    return [chip];
  }));
  empty.textContent = fits.length ? "" : t("cmp.none");
  rows.replaceChildren(...firstPart(fits, all, more).map((pair) => duel(pair, art, max, mixed)));
}
function draw(): void {
  settings.textContent = busy ? t("result.working") : "";
  more.hidden = true;
  tools.hidden = !shown;
  search.placeholder = t("lib.search");
  if (!shown) return;
  const { pairs, without, names, resolution, setting } = shown, unsure = pairs.filter(({ found }) => found === "cmp.low").length;
  settings.textContent = [t("cmp.settings", { r: resolution, s: t(`level.${setting}`) }), ...(unsure ? [t("cmp.unsure", { n: unsure })] : []), ...(without ? [t("cmp.without", { n: without })] : [])].join(" ");
  score.replaceChildren(...scoreboard(pairs, names));
  only.replaceChildren(...onlyOn(pairs, art, show));
  drawRows();
}
onLang(draw);
search.addEventListener("input", () => { all = false; drawRows(); });
more.addEventListener("click", () => {
  const before = rows.children.length;
  all = true;
  drawRows();
  reveal([...rows.children].slice(before));
  const next = rows.children[before]?.querySelector<HTMLElement>("h3");
  if (next) { next.tabIndex = -1; next.focus(); }
});
void getGameArt().then((found) => { art = found; if (shown) draw(); });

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
  score.replaceChildren(...skeletons(2, "score", "div"));
  only.replaceChildren();
  empty.textContent = "";
  group = "all";
  search.value = "";
  rows.replaceChildren(...skeletons(9, "duel"));
  answer.hidden = false;
  draw();
  answer.scrollIntoView();
  byId("result-title").focus({ preventScroll: true });
  try {
    const [one, two] = await Promise.all([getCatalog({ ...first, ...how }), getCatalog({ ...second, ...how })]);
    shown = { ...pairUp(one, two), names: [`${first.gpu} · ${first.cpu}`, `${second.gpu} · ${second.cpu}`], ...how };
  } catch (err) {
    rows.replaceChildren();
    score.replaceChildren();
    message.replaceChildren(failure(userMessage(err), () => void run()));
  }
  busy = false;
  go.setAttribute("aria-busy", "false");
  draw();
  reveal([...only.children, ...rows.children]);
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
