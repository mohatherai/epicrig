// Small DOM helpers. Server text always goes in with textContent, never as markup.
export function byId(id) {
    const node = document.getElementById(id);
    if (!node)
        throw new Error(`Missing element #${id} in index.html`);
    return node;
}
export function el(tag, className = "", text = "") {
    const node = document.createElement(tag);
    node.className = className;
    node.textContent = text;
    return node;
}
export function fillList(list, items) {
    list.replaceChildren(...items.map((text) => el("li", "", text)));
}
/** Dynamic geometry goes through CSS variables, so no style attribute is ever written. */
export function setVars(node, vars) {
    for (const [name, value] of Object.entries(vars))
        node.style.setProperty(name, value);
}
/** Steam's own header picture, loaded from Steam by the visitor's browser; we keep no copy. Not every game has one here. */
export const steamHeader = (appid) => `https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/${appid}/header.jpg`;
