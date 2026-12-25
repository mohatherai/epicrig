// A buyer's reservation: reservation.html#link. The part after # never reaches a server log.
import { pressing } from "../account/form.js";
import { date, row } from "../account/parts.js";
import { ApiError, userMessage } from "../api.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { answerReservation, keepReservation, laptopPage, openReservation, shopPage, type BuyerReservation } from "../market/api.js";
import { price, spoken, stateBadge, whatsapp } from "../market/parts.js";
import { notify } from "../state.js";
import { byId, el, ltr } from "../utils/dom.js";

mountShell();
const link = location.hash.slice(1), page = byId("rv-page"), message = byId("rv-message"), copy = byId<HTMLButtonElement>("rv-copy");
let found: BuyerReservation | null = null;

function draw(): void {
  if (!found) return;
  const { state } = found, valid = ["open", "wait_shop", "wait_buyer"].includes(state), shop = el("a"), answers = el("div", "actions");
  page.hidden = false;
  byId("h1").hidden = !valid;
  byId("rv-code").replaceChildren(ltr(spoken(found.code), "strong", valid ? "code" : "code code--off"));
  byId("rv-state").replaceChildren(stateBadge(state), el("p", "", t(`rv.b.${state}`)), ...(state === "sold" && found.buyer_reward ? [el("p", "callout", t(found.reward_given ? "rv.rewardGiven" : "rv.rewardNow"))] : []));
  const say = (bought: boolean) => async (): Promise<void> => { found = await answerReservation(link, bought); forget(); draw(); notify("good", t("rv.thanks")); };
  if (found.can_say_bought) pressing(answers, "rv.bought", say(true), state === "wait_buyer");
  if (state === "open" || state === "wait_buyer") pressing(answers, state === "open" ? "rv.cancel" : "rv.notBought", say(false));
  byId("rv-answers").replaceChildren(answers);
  shop.href = shopPage(found.shop_slug);
  shop.append(el("bdi", "", found.shop_name));
  const laptop = found.listed ? el("a") : el("span");
  if (laptop instanceof HTMLAnchorElement) laptop.href = laptopPage(found.listing_id);
  laptop.append(el("bdi", "", found.title));
  byId("rv-facts").replaceChildren(row(t("rv.laptop"), laptop), row(t("mk.price"), ltr(price(found.price_iqd))), row(t("mk.shop"), shop),
    row(t("rv.where"), [found.city, found.address].filter(Boolean).join(" · ")), row(t("rv.reserved"), date(found.created_at)), ...(state === "open" ? [row(t("rv.until"), date(found.expires_at))] : []), ...(found.buyer_reward ? [row(t("rv.reward"), found.buyer_reward)] : []));
  byId("rv-contact").replaceChildren(...(valid ? [whatsapp(found.whatsapp, t("rv.message", { name: found.title, price: price(found.price_iqd), code: spoken(found.code) }), "rv.wa", state === "open")] : []));
  byId("rv-keep").hidden = !valid;
}
onLang(draw);
copy.addEventListener("click", () => void navigator.clipboard.writeText(location.href).then(() => notify("good", t("share.done")), () => notify("warn", t("share.manual"))));

/** A closed code must not stand in the way of a new one on the laptop's page. */
function forget(): void {
  if (found && ["cancelled", "expired", "not_sold"].includes(found.state)) keepReservation(found.listing_id, null);
}
async function load(): Promise<void> {
  message.replaceChildren();
  try {
    found = await openReservation(link.padEnd(20, "-"));
    forget();
    draw();
  } catch (err) {
    if (err instanceof ApiError && (err.code === "no_reservation" || err.code === "validation_error")) byId("rv-bad").hidden = false;
    else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
void load();
