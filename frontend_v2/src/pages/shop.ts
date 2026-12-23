// Market and shop page: the same grid. While the market is closed it shows empty cards, marked as a preview.
import { mountShell } from "../components/shell.js";
import { onLang } from "../i18n.js";
import { filterBar, productCard, whatsapp } from "../market/parts.js";
import { source } from "../market/source.js";
import type { Laptop } from "../market/types.js";
import { reveal } from "../motion/move.js";
import { byId } from "../utils/dom.js";

mountShell();
const cards = byId("mk-cards"), filter = document.getElementById("mk-filter"), contact = document.getElementById("mk-contact");
let items: (Laptop | null)[] = Array.from({ length: 4 }, () => null);
const draw = (): void => {
  if (filter) filterBar(filter, source.open);
  contact?.replaceChildren(whatsapp(null));
  cards.replaceChildren(...items.map(productCard));
};
draw();
reveal(cards.children);
onLang(draw);
void source.laptops({}).then((page) => { if (page.items.length > 0) { items = page.items; draw(); } });
