// "Steam games": search and filter the requirements check. It never shows an FPS number.
import { getRequirements, userMessage, wasRejected } from "../api.js";
import { onLang, setServerText, t } from "../i18n.js";
import { byId, el, named, steamHeader } from "../utils/dom.js";
import { initials } from "../utils/format.js";
import { checkBadge, checklist } from "./checklist.js";
import { failure } from "./message.js";
import { machineText } from "./presets.js";
import { skeletons } from "./skeleton.js";
import { term } from "./term.js";
const PAGE_SIZE = 12;
const TYPING_MS = 250;
/** Steam's header picture over the game's initials; without a picture the initials stay. */
function cover(game) {
    const box = el("div", "thumb");
    box.setAttribute("aria-hidden", "true");
    box.append(el("span", "", initials(game.name)));
    const image = el("img");
    image.alt = "";
    image.loading = "lazy";
    image.decoding = "async";
    image.referrerPolicy = "no-referrer";
    image.addEventListener("error", () => image.remove(), { once: true });
    image.src = steamHeader(game.steam_appid);
    box.append(image);
    return box;
}
function card(game) {
    const item = el("li", "card lib-card");
    const head = el("div", "lib-card__head"), title = el("div"), answer = el("div", "stack"), extra = el("div", "fine");
    const name = named("h2", game.name);
    name.tabIndex = -1; // "Show more" moves the focus to the first new game
    title.append(name);
    if (game.steam_release_year)
        title.append(el("p", "fine", t("card.steam", { year: game.steam_release_year })));
    head.append(cover(game), title);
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
    if (game.measured_game_key)
        extra.append(el("p", "", t("lib.alsoMeasured")));
    item.append(head, answer, checklist(game), extra);
    return item;
}
/** me: the visitor's laptop, or null: then it is a plain list without answers. */
export function mountLibrary(me) {
    const list = byId("lib-cards"), count = byId("lib-count"), more = byId("lib-more");
    const search = byId("lib-q"), year = byId("lib-year"), sort = byId("lib-sort");
    const chips = Array.from(document.querySelectorAll("#lib-status [data-status]"));
    const computer = byId("lib-computer"), message = byId("lib-message");
    let status = "", last = null, shown = [], turn = 0, timer = 0;
    const query = (page) => {
        return {
            ...(me ? { gpu: me.gpu, cpu: me.cpu, ...(me.ram_gb ? { ram_gb: me.ram_gb } : {}) } : {}),
            q: search.value.trim(), ...(me && status ? { status } : {}), ...(year.value ? { year_from: Number(year.value) } : {}),
            sort: sort.value, page, page_size: PAGE_SIZE,
        };
    };
    function draw() {
        const change = el("a", "", t(me ? "lib.change" : "hero.check"));
        change.href = `./${me ? location.search : ""}`;
        computer.replaceChildren(me ? `${t("lib.for")} ` : `${t("lib.noComputer")} `);
        if (me)
            computer.append(el("bdi", "", machineText(me)), " ");
        computer.append(change);
        document.documentElement.toggleAttribute("data-laptop", me !== null); // without a laptop there is nothing to filter or explain
        chips.forEach((chip) => chip.setAttribute("aria-pressed", String(chip.dataset.status === status)));
        if (!last)
            return;
        count.textContent = last.total === 0 ? t("lib.empty") : t("lib.count", { n: last.total.toLocaleString("en"), shown: shown.length });
        list.replaceChildren(...shown.map(card));
        more.hidden = last.page >= last.pages;
    }
    async function load(page = 1) {
        const mine = ++turn; // an older answer that arrives late is dropped
        message.replaceChildren();
        if (page === 1)
            list.replaceChildren(...skeletons(PAGE_SIZE, "lib"));
        more.disabled = true;
        try {
            const answer = await getRequirements(query(page));
            if (mine !== turn)
                return;
            last = answer;
            const before = page === 1 ? 0 : shown.length;
            shown = page === 1 ? answer.items : [...shown, ...answer.items];
            draw();
            if (before)
                list.querySelectorAll("h2")[before]?.focus();
        }
        catch (err) {
            if (mine !== turn)
                return;
            if (me && wasRejected(err)) { // the address names a part we do not know: show the plain list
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
        }
        finally {
            if (mine === turn)
                more.disabled = false;
        }
    }
    search.addEventListener("input", () => { clearTimeout(timer); timer = window.setTimeout(() => void load(), TYPING_MS); });
    byId("lib-form").addEventListener("submit", (event) => { event.preventDefault(); clearTimeout(timer); void load(); });
    year.addEventListener("change", () => void load());
    sort.addEventListener("change", () => void load());
    chips.forEach((chip) => chip.addEventListener("click", () => { status = chip.dataset.status ?? ""; draw(); void load(); }));
    more.addEventListener("click", () => void load((last?.page ?? 0) + 1));
    onLang(draw);
    draw();
    void load();
}
