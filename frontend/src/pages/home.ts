// Check page: the number, the form, then the answer, every game and how to read it.
import { retry, runAll } from "../actions.js";
import { getGameArt, getOptions, userMessage } from "../api.js";
import { backdrop, cover } from "../components/cover.js";
import { mountCatalog } from "../components/catalog.js";
import { mountFeel } from "../components/feel.js";
import { mountMachineFields, mountQuality } from "../components/machineFields.js";
import { failure } from "../components/message.js";
import { mountNumber } from "../components/number.js";
import { mountRail } from "../components/rail.js";
import { mountResultCard } from "../components/resultCard.js";
import { mountShell } from "../components/shell.js";
import { mountTicker } from "../components/ticker.js";
import { onLang, t } from "../i18n.js";
import { getMarket, type Listing } from "../market/api.js";
import { laptopCard } from "../market/parts.js";
import { mountTray } from "../market/tray.js";
import { reveal } from "../motion/move.js";
import { full } from "../motion/prefs.js";
import { readLink, writeLink } from "../share.js";
import { getState, setState, watch } from "../state.js";
import type { Options } from "../types.js";
import { byId, fillSelect } from "../utils/dom.js";

// sections that have pages of their own: old links still arrive, with the laptop they carried
const MOVED: Record<string, string> = { "#library": "games.html", "#contribute": "protocol.html", "#compare": "compare.html", "#about": "about.html", "#how": "about.html" };
const FIRST_GAME = "apexLegends";                   // chosen until the visitor picks one
const link = readLink(), moved = MOVED[location.hash] ?? (link.other ? "compare.html" : undefined);
if (moved) location.replace(moved + location.search);

mountShell();
const hero = byId("check"), number = mountNumber(hero), machine = mountMachineFields(""), quality = mountQuality();
const game = byId<HTMLSelectElement>("game"), go = byId<HTMLButtonElement>("go"), label = go.querySelector("span")!, answer = byId("answer"), loadError = byId("load-error"), readout = byId("readout");

function send(byHand: boolean): void {
  const me = getState().busy ? null : machine.read();
  if (!me) return;
  const choice = { ...me, game: game.value, ...quality.read() };
  writeLink(choice);
  void runAll(choice);
  if (!byHand) return;
  scrollTo({ top: 0, behavior: full() ? "smooth" : "auto" });       // the number is the answer: be there when it changes
  readout.focus({ preventScroll: true });
}
byId<HTMLFormElement>("form").addEventListener("submit", (event) => { event.preventDefault(); send(true); });

const draw = (): void => { const { slow, busy } = getState(); label.textContent = t(slow ? "form.slow" : busy ? "form.busy" : "form.go"); };
watch((s) => s.busy, (busy) => { go.setAttribute("aria-busy", String(busy)); draw(); });
watch((s) => s.slow, draw);
onLang(draw);
watch((s) => s.estimate, ({ status }) => { answer.hidden = status === "idle"; });

mountResultCard(number, (key) => Array.from(game.options).find((option) => option.value === key)?.text ?? key, (key) => {
  const own = getState().art[key], id = own?.steam_app_id ?? games.find((g) => g.key === key)?.steam_appid ?? null;
  return own?.image || id ? cover("", own?.image ?? null, id, true) : null;
}, retry);
mountCatalog(retry);

// the chosen game: its picture behind the number, its cover marked on the shelf
let rail: ReturnType<typeof mountRail> | null = null, moving = false, games: Options["games"] = [], behind = "";
const art = getGameArt().then((found) => { setState({ art: found }); return found; });
async function dress(): Promise<void> {
  const key = game.value, pictures = await art;
  if (key !== game.value || behind === key) return;
  behind = key;
  rail?.mark(key);
  if (!(navigator as { connection?: { saveData?: boolean } }).connection?.saveData)
    backdrop(byId("hero-art"), pictures[key]?.image ?? null, pictures[key]?.steam_app_id ?? games.find((g) => g.key === key)?.steam_appid ?? null);
}
game.addEventListener("change", () => void dress());
/** A cover was pressed: with a laptop in the form the answer comes at once, without one the form asks for it. */
function pickGame(key: string): void {
  game.value = key;
  void dress();
  scrollTo({ top: 0, behavior: full() ? "smooth" : "auto" });
  if (byId<HTMLInputElement>("gpu").value || byId<HTMLInputElement>("cpu").value) send(true);
}
mountFeel();

// a few laptops from the market; without any the section stays away
let laptops: Listing[] = [];
const drawMarket = (): void => { byId("market").hidden = !laptops.length; byId("home-market").replaceChildren(...laptops.map((laptop) => laptopCard(laptop))); };
async function loadMarket(): Promise<void> {
  try { laptops = (await getMarket()).laptops.slice(0, 4); } catch { return; }
  drawMarket();
  reveal(byId("home-market").children);
}
mountTray();
onLang(drawMarket);

function loadOptions(): void {
  getOptions()
    .then((options) => {
      loadError.replaceChildren();
      machine.fill(options);
      quality.fill(options);
      fillSelect(game, options.games.map(({ key, name }) => [key, name]));
      go.disabled = false;
      games = options.games;
      const { gpu, cpu, ram_gb, game: chosen, resolution, setting } = link.choice;
      quality.set(resolution, setting);
      game.value = options.games.find(({ key }) => key === chosen)?.key ?? FIRST_GAME;
      void art.then((found) => { rail ??= mountRail(games, found, pickGame); rail.mark(game.value); if (!moving) { moving = true; mountTicker(games, found, pickGame); } });
      void dress();
      if (gpu && cpu) {                                // a shared link repeats its check
        machine.set({ gpu, cpu, ...(ram_gb ? { ram_gb } : {}) });
        send(false);
      }
    })
    .catch((err: unknown) => loadError.replaceChildren(failure(userMessage(err), loadOptions)))
    .finally(() => document.documentElement.removeAttribute("data-laptop"));
}
if (!moved) {
  loadOptions();
  void loadMarket();
}
