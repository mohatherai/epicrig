// A searchable picker (ARIA combobox with a list). Type any part of a name: "hd520", "i5 6200u", "gtx 1650".
import { t } from "../i18n.js";
import { el } from "../utils/dom.js";
const MAX_SHOWN = 40;
/** Letters and digits only, without the words people leave out, so "hd520" finds "Intel HD Graphics 520". */
const squash = (text) => text.toLowerCase().replace(/graphics|geforce|[^a-z0-9 ]/g, "");
const key = (name) => squash(name).replace(/ /g, "");
export function mountCombo(input, popular) {
    const list = el("ul", "combo__list");
    list.id = `${input.id}-options`;
    list.setAttribute("role", "listbox");
    list.dir = "ltr";
    list.hidden = true;
    const count = el("span", "sr-only");
    count.setAttribute("role", "status");
    input.after(list, count);
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-autocomplete", "list");
    input.setAttribute("aria-controls", list.id);
    input.setAttribute("aria-expanded", "false");
    let names = [];
    let active = -1;
    const close = () => {
        list.hidden = true;
        active = -1;
        input.setAttribute("aria-expanded", "false");
        input.removeAttribute("aria-activedescendant");
    };
    const activate = (index) => {
        const options = Array.from(list.querySelectorAll("[role=option]"));
        if (options.length === 0)
            return;
        active = (index + options.length) % options.length;
        options.forEach((option, i) => option.setAttribute("aria-selected", String(i === active)));
        const current = options[active];
        input.setAttribute("aria-activedescendant", current.id);
        current.scrollIntoView({ block: "nearest" });
    };
    const pick = (name) => {
        input.value = name;
        close();
        input.dispatchEvent(new CustomEvent("pick", { bubbles: true }));
    };
    const open = (query) => {
        const words = squash(query).split(" ").filter(Boolean);
        const found = words.length === 0
            ? [...names.filter((n) => popular.includes(n.name)), ...names.filter((n) => !popular.includes(n.name))]
            : names.filter((n) => words.every((word) => n.key.includes(word)));
        const shown = found.slice(0, MAX_SHOWN).map(({ name }, i) => {
            const option = el("li", "combo__option", name);
            option.id = `${list.id}-${i}`;
            option.setAttribute("role", "option");
            option.setAttribute("aria-selected", "false");
            option.addEventListener("pointerdown", (event) => event.preventDefault()); // keep the focus in the field
            option.addEventListener("click", () => pick(name));
            return option;
        });
        list.replaceChildren(...shown);
        if (found.length === 0 || found.length > shown.length) {
            const more = el("li", "combo__more", found.length === 0 ? t("combo.none") : t("combo.more", { n: found.length - shown.length }));
            more.setAttribute("role", "presentation");
            more.dir = "auto";
            list.append(more);
        }
        count.textContent = found.length === 0 ? t("combo.none") : t("combo.count", { n: found.length });
        active = -1;
        input.removeAttribute("aria-activedescendant");
        list.hidden = false;
        input.setAttribute("aria-expanded", "true");
    };
    input.addEventListener("input", () => open(input.value));
    // a finished name opens the full list, so it is easy to change
    const browse = () => { if (list.hidden)
        open(names.some((n) => n.name === input.value) ? "" : input.value); };
    input.addEventListener("click", () => { input.select(); browse(); });
    input.addEventListener("blur", close);
    input.addEventListener("keydown", (event) => {
        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
            event.preventDefault();
            browse();
            activate(event.key === "ArrowDown" ? active + 1 : active < 0 ? -1 : active - 1);
        }
        else if (event.key === "Enter" && !list.hidden && active >= 0) {
            event.preventDefault();
            pick(list.querySelectorAll("[role=option]")[active]?.textContent ?? "");
        }
        else if (event.key === "Escape" && !list.hidden) {
            event.preventDefault();
            close();
        }
    });
    return { fill(all) { names = all.map((name) => ({ name, key: key(name) })); } };
}
