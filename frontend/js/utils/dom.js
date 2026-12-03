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
