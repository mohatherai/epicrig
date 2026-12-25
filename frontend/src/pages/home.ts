// Check page: the number, the form, then the answer, every game and how to read it.
import { retry, runAll } from "../actions.js";
import { getGameArt, getOptions, userMessage } from "../api.js";
import { mountCatalog } from "../components/catalog.js";
import { mountMachineFields, mountQuality } from "../components/machineFields.js";
import { failure } from "../components/message.js";
import { mountNumber } from "../components/number.js";
import { mountResultCard } from "../components/resultCard.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { full } from "../motion/prefs.js";
import { readLink, writeLink } from "../share.js";
import { getState, setState, watch } from "../state.js";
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

mountResultCard(number, (key) => Array.from(game.options).find((option) => option.value === key)?.text ?? key, retry);
mountCatalog(retry);

// the reading lesson: the picture follows the step in the middle of the screen
const stage = byId("story-stage"), steps = Array.from(document.querySelectorAll(".story__steps > li"));
const eye = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target } of entries) if (isIntersecting) {
    stage.dataset.step = String(steps.indexOf(target) + 1);
    steps.forEach((step) => step.classList.toggle("is-on", step === target));
  }
}, { rootMargin: "-48% 0px -48% 0px" });
steps.forEach((step) => eye.observe(step));

function loadOptions(): void {
  getOptions()
    .then((options) => {
      loadError.replaceChildren();
      machine.fill(options);
      quality.fill(options);
      fillSelect(game, options.games.map(({ key, name }) => [key, name]));
      go.disabled = false;
      const { gpu, cpu, ram_gb, game: chosen, resolution, setting } = link.choice;
      quality.set(resolution, setting);
      game.value = options.games.find(({ key }) => key === chosen)?.key ?? FIRST_GAME;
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
  void getGameArt().then((art) => setState({ art }));
}
