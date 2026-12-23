// Check page (index.html): the form, then the answer for one game, the best settings and every other game.
import { retry, runAll } from "./actions.js";
import { getGameArt, getOptions, userMessage } from "./api.js";
import { mountCatalog } from "./components/catalog.js";
import { mountMachineFields, mountQuality } from "./components/machineFields.js";
import { failure } from "./components/message.js";
import { mountPage } from "./components/page.js";
import { mountResultCard } from "./components/resultCard.js";
import { mountSettings } from "./components/settingsPanel.js";
import { onLang, t } from "./i18n.js";
import { readLink, writeLink } from "./share.js";
import { getState, setState, watch } from "./state.js";
import { byId, fillSelect } from "./utils/dom.js";

// sections that moved to pages of their own: old links still arrive, with the laptop they carried
const MOVED: Record<string, string> = {
  "#library": "games.html", "#contribute": "protocol.html", "#compare": "compare.html", "#about": "about.html", "#how": "about.html",
};
const link = readLink();
const moved = MOVED[location.hash] ?? (link.other ? "compare.html" : undefined);
if (moved) location.replace(moved + location.search);

mountPage();
const machine = mountMachineFields(""), quality = mountQuality();
const game = byId<HTMLSelectElement>("game"), go = byId<HTMLButtonElement>("go"), answer = byId("answer"), loadError = byId("load-error");

function send(): void {
  const me = getState().busy ? null : machine.read();
  if (!me) return;
  const choice = { ...me, game: game.value, ...quality.read() };
  writeLink(choice);
  void runAll(choice);
  answer.scrollIntoView();
  byId("result-title").focus({ preventScroll: true });
}
byId<HTMLFormElement>("form").addEventListener("submit", (event) => { event.preventDefault(); send(); });

const label = (): void => { go.textContent = t(getState().slow ? "form.slow" : getState().busy ? "form.busy" : "form.go"); };
watch((s) => s.busy, (busy) => { go.setAttribute("aria-busy", String(busy)); label(); });
watch((s) => s.slow, label);
onLang(label);
watch((s) => s.estimate, ({ status }) => { answer.hidden = status === "idle"; });

mountResultCard((key) => Array.from(game.options).find((option) => option.value === key)?.text ?? key, retry);
mountCatalog(retry);
mountSettings(retry);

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
      if (chosen && options.games.some(({ key }) => key === chosen)) game.value = chosen;
      if (gpu && cpu) {                                // a shared link repeats its check
        machine.set({ gpu, cpu, ...(ram_gb ? { ram_gb } : {}) });
        send();
      }
    })
    .catch((err: unknown) => loadError.replaceChildren(failure(userMessage(err), loadOptions)))
    .finally(() => document.documentElement.removeAttribute("data-laptop"));       // see pages.css: nothing more to wait for
}
if (!moved) {
  loadOptions();
  void getGameArt().then((art) => setState({ art }));
}
