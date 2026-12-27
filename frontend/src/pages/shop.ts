// One shop: who it is, how to reach it, and its visible laptops. The address says which one: shop.html?shop=name.
import { ApiError, userMessage } from "../api.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { skeletons } from "../components/skeleton.js";
import { onLang, t } from "../i18n.js";
import { getShop, type Shop } from "../market/api.js";
import { gone, laptopCard, whatsapp } from "../market/parts.js";
import { mountTray } from "../market/tray.js";
import { reveal } from "../motion/move.js";
import { byId, el } from "../utils/dom.js";

mountShell();
mountTray();
const slug = new URLSearchParams(location.search).get("shop") ?? "", cards = byId("mk-cards"), message = byId("mk-message"), head = byId("mk-head");
let shop: Shop | null = null, missing = false;

function draw(): void {
  if (missing) message.replaceChildren(gone());
  if (!shop) return;
  head.hidden = false;
  byId("mk-crest").textContent = [...shop.name][0]?.toUpperCase() ?? "";
  byId("h1").replaceChildren(el("bdi", "", shop.name));
  byId("mk-place").replaceChildren(el("bdi", "", [shop.city, shop.address].filter(Boolean).join(" · ")));
  byId("mk-contact").replaceChildren(whatsapp(shop.whatsapp));
  cards.replaceChildren(...shop.listings.map((laptop) => laptopCard(laptop)));
  byId("mk-at").textContent = shop.listings.length ? t("mk.scale") : "";
  message.replaceChildren(...(shop.listings.length ? [] : [el("p", "callout", t("mk.noLaptops"))]));
}
onLang(draw);

async function load(): Promise<void> {
  message.replaceChildren();
  cards.replaceChildren(...skeletons(4, "card"));
  try {
    shop = await getShop(slug);
    document.title = `${shop.name} | EpicRig`;
    draw();
    reveal(cards.children);
  } catch (err) {
    cards.replaceChildren();
    missing = err instanceof ApiError && (err.code === "not_found" || err.code === "validation_error");
    if (missing) draw(); else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
void load();
