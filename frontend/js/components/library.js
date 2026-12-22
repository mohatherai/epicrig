// "Steam games": search and filter the requirements check. It never shows an FPS number.
import { getRequirements } from "../api.js";
import { onLang, setServerText, t } from "../i18n.js";
import { getState, watch } from "../state.js";
import { byId, el, setVars, steamHeader } from "../utils/dom.js";
import { initials } from "../utils/format.js";
import { checkBadge, checklist } from "./checklist.js";
import { term } from "./term.js";
const PAGE_SIZE = 12;
const TYPING_MS = 250;
/** Steam's header picture over an abstract cover drawn from the game's number; without a picture the cover stays. */
function cover(game) {
    const box = el("div", "cover");
    box.setAttribute("aria-hidden", "true");
    const seed = game.steam_appid;
    setVars(box, { "--turn": `${seed % 180}deg`, "--x": `${15 + (seed % 71)}%`, "--gap": `${10 + (seed % 5) * 4}px` });
    box.append(el("span", "", initials(game.name)));
    const image = el("img");
    image.alt = "";
    image.loading = "lazy";
    image.decoding = "async";
    image.referrerPolicy = "no-referrer";
    image.addEventListener("load", () => image.classList.add("is-loaded"), { once: true });
    image.addEventListener("error", () => image.remove(), { once: true });
    image.src = steamHeader(game.steam_appid);
    box.append(image);
    return box;
}
function card(game, index) {
    const item = el("li", "card card--lift lib-card");
    setVars(item, { "--i": String(index) });
    if (game.status)
        item.dataset.status = game.status;
    const head = el("div", "lib-card__head");
    const title = el("div", "lib-card__title");
    const name = el("h3", "", game.name);
    name.dir = "auto";
    name.tabIndex = -1; // "Show more" moves the focus to the first new game
    title.append(name);
    if (game.steam_release_year)
        title.append(el("p", "fine", t("card.steam", { year: game.steam_release_year })));
    head.append(cover(game), title);
    item.append(head);
    if (game.status)
        item.append(checkBadge(game.status));
    if (game.reason) {
        const reason = el("p", "lib-card__reason");
        setServerText(reason, game.reason);
        item.append(reason);
    }
    if (game.tier) {
        const tier = el("p", "lib-card__tier");
        tier.append(term("tier"), el("strong", "", t(`tier.${game.tier}`)), el("span", "fine", t("tier.label")));
        item.append(tier);
    }
    item.append(checklist(game));
    if (game.measured_game_key)
        item.append(el("p", "fine", t("lib.alsoMeasured")));
    return item;
}
export function mountLibrary() {
    const list = byId("lib-cards"), count = byId("lib-count"), more = byId("lib-more");
    const search = byId("lib-q"), year = byId("lib-year"), sort = byId("lib-sort");
    const chips = Array.from(document.querySelectorAll("#lib-status [data-status]"));
    const computer = byId("lib-computer");
    let status = "", last = null, shown = [], turn = 0, timer = 0, started = false;
    const query = (page) => {
        const me = getState().lastChoice;
        return {
            ...(me ? { gpu: me.gpu, cpu: me.cpu, ...(me.ram_gb ? { ram_gb: me.ram_gb } : {}) } : {}),
            q: search.value.trim(), ...(me && status ? { status } : {}), ...(year.value ? { year_from: Number(year.value) } : {}),
            sort: sort.value, page, page_size: PAGE_SIZE,
        };
    };
    function draw() {
        const me = getState().lastChoice;
        computer.textContent = me ? "" : t("lib.noComputer");
        if (me) {
            const names = el("bdi", "", `${me.gpu} · ${me.cpu}${me.ram_gb ? ` · ${me.ram_gb} GB` : ""}`);
            computer.append(`${t("lib.for")} `, names);
        }
        chips.forEach((chip) => {
            chip.disabled = !me;
            chip.setAttribute("aria-pressed", String(chip.dataset.status === (me ? status : "")));
        });
        if (!last)
            return;
        count.textContent = last.total === 0 ? t("lib.empty") : t("lib.count", { n: last.total.toLocaleString("en"), shown: shown.length });
        list.replaceChildren(...shown.map((game, i) => card(game, i % PAGE_SIZE)));
        more.hidden = last.page >= last.pages;
    }
    const placeholders = () => list.replaceChildren(...Array.from({ length: PAGE_SIZE }, () => el("li", "skeleton skeleton--lib")));
    async function load(page = 1) {
        started = true;
        const mine = ++turn; // an older answer that arrives late is dropped
        if (page === 1)
            placeholders();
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
                list.querySelectorAll("h3")[before]?.focus();
        }
        catch {
            if (mine !== turn)
                return;
            last = null;
            shown = [];
            list.replaceChildren();
            more.hidden = true;
            const again = el("button", "btn btn--secondary", t("retry"));
            again.type = "button";
            again.addEventListener("click", () => void load());
            count.replaceChildren(t("catalog.error"), " ", again);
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
    watch((s) => s.lastChoice, () => { draw(); if (started)
        void load(); });
    onLang(draw);
    placeholders(); // keeps the space, so sections below do not move later
    // the first page is only asked for when the section comes near
    new IntersectionObserver(([entry], observer) => {
        if (!entry?.isIntersecting)
            return;
        observer.disconnect();
        if (!started)
            void load();
    }, { rootMargin: "400px 0px" }).observe(list);
}
