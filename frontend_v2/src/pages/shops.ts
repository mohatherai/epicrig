// The market: every shop with a public page.
import { userMessage } from "../api.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { getShops, shopPage, type ShopCard } from "../market/api.js";
import { reveal } from "../motion/move.js";
import { byId, el } from "../utils/dom.js";

mountShell();
const list = byId("mk-shops"), message = byId("mk-message");
let shops: ShopCard[] | null = null;

function card(shop: ShopCard): HTMLElement {
  const item = el("li", "panel"), link = el("a"), city = el("p", "muted");
  item.dataset.tilt = "";
  link.href = shopPage(shop.slug);
  link.append(el("bdi", "", shop.name));
  city.append(el("bdi", "", shop.city));
  item.append(link, city);
  return item;
}
const draw = (): void => { if (shops && !shops.length) message.replaceChildren(el("p", "callout", t("mk.none"))); };
onLang(draw);

async function load(): Promise<void> {
  message.replaceChildren();
  try {
    shops = await getShops();
    list.replaceChildren(...shops.map(card));
    draw();
    reveal(list.children);
  } catch (err) {
    message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
void load();
