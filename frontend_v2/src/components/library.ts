// "Steam games": search and filter the requirements check. It never shows an FPS number.
import { getRequirements, userMessage, wasRejected } from "../api.js";
import { onLang, setServerText, t } from "../i18n.js";
import type { RequirementGame, RequirementPage, RequirementQuery } from "../types.js";
import { reveal } from "../motion/move.js";
import { byId, el, fillSelect, named } from "../utils/dom.js";
import { cover } from "./cover.js";
import { checkBadge, checklist } from "./checklist.js";
import { failure } from "./message.js";
import { machineText, type Machine } from "./presets.js";
import { skeletons } from "./skeleton.js";
import { term } from "./term.js";

const PAGE_SIZE = 12;
const TYPING_MS = 250;

const FILTERS: [status: string, text: string][] = [["", "lib.all"], ["recommended", "check.recommended"], ["minimum", "check.minimum"], ["below", "check.below"], ["cannot_tell", "check.cannot_tell"]];
const ORDERS: [value: string, text: string][] = [["popular", "lib.popular"], ["newest", "lib.newest"], ["name", "lib.name"]];
const YEARS = ["2024", "2020", "2015", "2010"];

function card(game: RequirementGame): HTMLLIElement {
  const item = el("li"), box = el("article", "panel lib");
  box.dataset.tilt = "";
  const head = el("div", "lib__head"), title = el("div"), answer = el("div", "stack"), extra = el("div", "fine");
  const name = named("h2", game.name);
  name.tabIndex = -1;                                 // "Show more" moves the focus to the first new game
  title.append(name);
  if (game.steam_release_year) title.append(el("p", "fine", t("card.steam", { year: game.steam_release_year })));
  head.append(cover(game.name, null, game.steam_appid), title);
  if (game.status) {
    const line = el("p");
    line.append(checkBadge(game.status));
    answer.append(line);
  }
  if (game.reason) {
    const reason = el("p", "hint");
    setServerText(reason, game.reason);
    answer.append(reason);
  }
  if (game.tier) {
    const tier = el("p");
    tier.append(term("tier"), ": ", el("strong", "", t(`tier.${game.tier}`)), `. ${t("tier.label")}`);
    extra.append(tier);
  }
  if (game.measured_game_key) extra.append(el("p", "", t("lib.alsoMeasured")));
  box.append(head, answer, checklist(game), extra);
  item.append(box);
  return item;
}

/** me: the visitor's laptop, or null: then it is a plain list without answers. */
export function mountLibrary(me: Machine | null): void {
  const list = byId("lib-cards"), count = byId("lib-count"), more = byId<HTMLButtonElement>("lib-more");
  const search = byId<HTMLInputElement>("lib-q"), year = byId<HTMLSelectElement>("lib-year"), sort = byId<HTMLSelectElement>("lib-sort");
  const chips = FILTERS.map(([value]) => { const chip = el("button", "chip"); chip.type = "button"; chip.dataset.status = value; return chip; });
  byId("lib-status").replaceChildren(...chips);
  const words = (): void => {
    chips.forEach((chip, i) => { chip.textContent = t(FILTERS[i]![1]); });
    const [y, o] = [year.value, sort.value || "popular"];
    fillSelect(year, [["", t("lib.anyYear")], ...YEARS.map((n): [string, string] => [n, n])]);
    fillSelect(sort, ORDERS.map(([value, text]) => [value, t(text)]));
    year.value = y; sort.value = o;
  };
  words();
  const computer = byId("lib-computer"), message = byId("lib-message");
  let status = "", last: RequirementPage | null = null, shown: RequirementGame[] = [], turn = 0, timer = 0;

  const query = (page: number): RequirementQuery => {
    return {
      ...(me ? { gpu: me.gpu, cpu: me.cpu, ...(me.ram_gb ? { ram_gb: me.ram_gb } : {}) } : {}),
      q: search.value.trim(), ...(me && status ? { status } : {}), ...(year.value ? { year_from: Number(year.value) } : {}),
      sort: sort.value, page, page_size: PAGE_SIZE,
    };
  };

  function draw(): void {
    const change = el("a", "", t(me ? "lib.change" : "hero.check"));
    change.href = `./${me ? location.search : ""}`;
    computer.replaceChildren(me ? `${t("lib.for")} ` : `${t("lib.noComputer")} `);
    if (me) computer.append(el("bdi", "", machineText(me)), " ");
    computer.append(change);
    document.documentElement.toggleAttribute("data-laptop", me !== null);   // without a laptop there is nothing to filter or explain
    chips.forEach((chip) => chip.setAttribute("aria-pressed", String(chip.dataset.status === status)));
    if (!last) return;
    count.textContent = last.total === 0 ? t("lib.empty") : t("lib.count", { n: last.total.toLocaleString("en"), shown: shown.length });
    list.replaceChildren(...shown.map(card));
    more.hidden = last.page >= last.pages;
  }

  async function load(page = 1): Promise<void> {
    const mine = ++turn;                              // an older answer that arrives late is dropped
    message.replaceChildren();
    if (page === 1) list.replaceChildren(...skeletons(PAGE_SIZE, "lib"));
    more.disabled = true;
    try {
      const answer = await getRequirements(query(page));
      if (mine !== turn) return;
      last = answer;
      const before = page === 1 ? 0 : shown.length;
      shown = page === 1 ? answer.items : [...shown, ...answer.items];
      draw();
      reveal([...list.children].slice(before));
      if (before) list.querySelectorAll<HTMLElement>("h2")[before]?.focus();
    } catch (err) {
      if (mine !== turn) return;
      if (me && wasRejected(err)) {                   // the address names a part we do not know: show the plain list
        me = null;
        status = "";
        draw();
        void load();
        return;
      }
      last = null;
      shown = [];
      list.replaceChildren();
      more.hidden = true;
      count.textContent = "";
      message.replaceChildren(failure(userMessage(err), () => void load()));
    } finally {
      if (mine === turn) more.disabled = false;
    }
  }

  search.addEventListener("input", () => { clearTimeout(timer); timer = window.setTimeout(() => void load(), TYPING_MS); });
  byId<HTMLFormElement>("lib-form").addEventListener("submit", (event) => { event.preventDefault(); clearTimeout(timer); void load(); });
  year.addEventListener("change", () => void load());
  sort.addEventListener("change", () => void load());
  chips.forEach((chip) => chip.addEventListener("click", () => { status = chip.dataset.status ?? ""; draw(); void load(); }));
  more.addEventListener("click", () => void load((last?.page ?? 0) + 1));

  onLang(() => { words(); draw(); });
  draw();
  void load();
}
