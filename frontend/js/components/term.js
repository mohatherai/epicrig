// Explanations for the words on the cards. One shared bubble; works with mouse, touch and keyboard.
import { onLang, t } from "../i18n.js";
import { el } from "../utils/dom.js";
const bubble = el("div", "tip");
bubble.id = "tip";
bubble.setAttribute("role", "tooltip");
bubble.hidden = true;
let owner = null;
function hide() {
    bubble.hidden = true;
    owner?.removeAttribute("aria-describedby");
    owner = null;
}
function show(node) {
    if (owner === node)
        return;
    hide();
    owner = node;
    bubble.textContent = t(`term.${node.dataset.term ?? ""}.p`);
    bubble.hidden = false;
    node.setAttribute("aria-describedby", bubble.id);
    place(node);
}
function place(node) {
    const at = node.getBoundingClientRect(), size = bubble.getBoundingClientRect(), gap = 8;
    const left = Math.min(Math.max(gap, at.left + at.width / 2 - size.width / 2), document.documentElement.clientWidth - size.width - gap);
    const above = at.top - size.height - gap;
    bubble.style.setProperty("--left", `${left}px`);
    bubble.style.setProperty("--top", `${above > gap ? above : at.bottom + gap}px`);
}
/** A word with a dotted underline. quiet: left out of the tab order (used on every card after the first). */
export function term(name, text = t(`term.${name}`), quiet = false) {
    const button = el("button", "term", text);
    button.type = "button";
    button.dataset.term = name;
    if (quiet)
        button.tabIndex = -1;
    return button;
}
export function mountTerms() {
    document.body.append(bubble);
    const of = (event) => event.target instanceof Element ? event.target.closest("[data-term]") : null;
    document.addEventListener("pointerover", (e) => { const node = of(e); if (node)
        show(node);
    else
        hide(); });
    document.addEventListener("focusin", (e) => { const node = of(e); if (node)
        show(node);
    else
        hide(); });
    document.addEventListener("click", (e) => { const node = of(e); if (node)
        show(node); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape")
        hide(); });
    // moving to a word with the keyboard can scroll the page: the bubble then follows instead of closing
    window.addEventListener("scroll", () => { if (owner && owner === document.activeElement)
        place(owner);
    else
        hide(); }, { passive: true });
    onLang(hide);
}
