// Placeholders shown while the server works, about the size of the real content, so nothing jumps.
import { el } from "../utils/dom.js";
export const skeletons = (count, kind, tag = "li") => Array.from({ length: count }, () => {
    const node = el(tag, `skeleton skeleton--${kind}`);
    node.setAttribute("aria-hidden", "true");
    return node;
});
