// Small DOM helpers. Server text always goes in with textContent, never as markup.
export function byId(id) {
    const node = document.getElementById(id);
    if (!node)
        throw new Error(`Missing element #${id} in the page`);
    return node;
}
export function el(tag, className = "", text = "") {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
}
export function fillSelect(select, options) {
    select.replaceChildren(...options.map(([value, label]) => {
        const option = el("option", "", label);
        option.value = value;
        return option;
    }));
}
/** A name in its own direction, without moving the line it stands on. */
export function named(tag, name) {
    const node = el(tag);
    node.append(el("bdi", "", name));
    return node;
}
/** "13–92 FPS": always reads left to right, also inside an Arabic sentence. */
export function ltr(text, tag = "bdi", className = "") {
    const node = el(tag, className, text);
    node.dir = "ltr";
    return node;
}
/** Dynamic geometry goes through CSS variables, so no style attribute is ever written. */
export function setVars(node, vars) {
    for (const [name, value] of Object.entries(vars))
        node.style.setProperty(name, value);
}
/** Steam's own header picture, loaded from Steam by the visitor's browser; we keep no copy. Not every game has one here. */
export const steamHeader = (appid) => `https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/${appid}/header.jpg`;
