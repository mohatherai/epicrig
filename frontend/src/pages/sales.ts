// The admin's page of reservations, sales and money. Money moves outside the site: here it is only written down.
import * as api from "../account/api.js";
import { feeRow } from "../account/fees.js";
import { dinars, pressing } from "../account/form.js";
import { date, iqd, row } from "../account/parts.js";
import { field, paymentForm } from "../account/payment.js";
import { ApiError, userMessage } from "../api.js";
import { badge, label } from "../components/badge.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import type { ReservationState } from "../market/api.js";
import { day, price, spoken, stateBadge } from "../market/parts.js";
import { notify } from "../state.js";
import { byId, el, fillSelect, ltr, named } from "../utils/dom.js";

mountShell();
const page = byId("sales-page"), message = byId("sales-message"), filter = byId<HTMLSelectElement>("filter");
const STATES: ReservationState[] = ["open", "wait_buyer", "wait_shop", "sold", "not_sold", "dispute", "cancelled", "expired"];
let all: api.Sales | null = null;
const put = (next: api.Sales, done?: string): void => { all = next; draw(); if (done) notify("good", t(done)); };

function tile(key: string, text: string): HTMLElement {
  const box = el("div", "score__tile");
  box.append(ltr(text, "strong"), el("span", "fine", t(key)));
  return box;
}

/** Each part keeps its own direction, so an English shop name does not scramble an Arabic date. */
function line(parts: (string | null)[]): HTMLElement {
  const box = el("p", "fine");
  parts.filter((part): part is string => !!part).forEach((part, n) => box.append(...(n ? [" · "] : []), el("bdi", "", part)));
  return box;
}

function reservation(one: api.AdminReservation): HTMLElement {
  const item = el("li", "panel invite"), text = el("div"), buttons = el("div", "actions"), said = el("p", "fine");
  said.textContent = `${t("sa.shopSays")}: ${t(`sa.${one.shop_answer ?? "silent"}`)} · ${t("sa.buyerSays")}: ${t(`sa.${one.buyer_answer ?? "silent"}`)}${one.settled ? ` · ${t("sa.byYou")}` : ""}`;
  text.append(named("h3", one.title), ltr(`${spoken(one.code)} · ${price(one.price_iqd)}`, "strong"), line([one.shop_name, date(one.created_at)]), said);
  if (one.commission_iqd > 0) text.append(el("p", "fine", t("rs.commission", { n: iqd(one.commission_iqd) })));
  if (one.buyer_phone) text.append(ltr(`+${one.buyer_phone}`, "span", "fine"));
  if (one.shop_answer || one.buyer_answer) {
    const decide = (sold: boolean) => async (): Promise<void> => put(await api.settle(one.reservation_id, sold), "sa.decided");
    if (one.state !== "sold") pressing(buttons, "sa.count", decide(true), one.needs_decision);
    if (one.state !== "not_sold") pressing(buttons, one.state === "sold" ? "sa.undoSale" : "sa.no", decide(false));
  }
  item.append(text, stateBadge(one.state), buttons);
  return item;
}

function shopPayment(shop: api.ShopBalance): HTMLElement {
  const amount = el("input");
  amount.inputMode = "numeric";
  amount.dir = "ltr";
  amount.required = true;
  return paymentForm(t("sa.record"), t("sa.oldest"), [field("sa.amount", amount)], async (how) => put(await api.recordPayment(shop.shop_id, { ...how, amount_iqd: dinars(amount) }), "sa.saved"));
}
function shopCard(shop: api.ShopBalance): HTMLElement {
  const item = el("li", "panel stack"), facts = el("dl", "facts"), money = (n: number): HTMLElement => ltr(price(n));
  facts.append(row(t("pl.plan"), t(`pl.${shop.plan}`)), ...(shop.monthly_fee_iqd ? [row(t("pl.fee"), money(shop.monthly_fee_iqd))] : []), row(t("sa.open"), String(shop.open)), row(t("sa.sales"), String(shop.sales)), row(t("sa.charged"), money(shop.charged_iqd)), row(t("sa.paid"), money(shop.paid_iqd)), row(t("sa.owed"), money(shop.owed_iqd)));
  item.append(named("h3", shop.name), facts, ...(shop.owed_iqd > 0 ? [shopPayment(shop)] : []));
  return item;
}

function fee(one: api.ShopFee): HTMLElement {
  const item = feeRow(one, el("p", "fine", one.shop_name), ...(one.state === "due" ? [el("p", "fine", t("fe.lastDay", { date: day(one.last_day) }))] : one.state === "late" ? [el("p", "fine", t("fe.hiddenNow"))] : [])), buttons = el("div", "actions");
  if (one.owed_iqd > 0) pressing(buttons, "fe.cancel", async () => put(await api.setFee(one.charge_id, false), "fe.done"));
  if (one.state === "cancelled") pressing(buttons, "fe.again", async () => put(await api.setFee(one.charge_id, true), "fe.done"));
  item.append(buttons);
  return item;
}

function payment(one: api.Payment): HTMLElement {
  const item = el("li", "panel invite"), text = el("div"), buttons = el("div", "actions");
  text.append(ltr(price(one.amount_iqd), "strong", "own__price"), line([one.payer, t(`ki.${one.kind}`), day(one.received_on), t(`sa.${one.method}`), one.code && spoken(one.code), one.period_start && t("fe.month", { date: day(one.period_start) }), one.receipt_no]));
  if (!one.is_undo && !one.undone) pressing(buttons, "sa.undo", async () => put(await api.undoPayment(one.payment_id), "sa.undoDone"));
  item.append(text, one.is_undo || one.undone ? label(t(one.is_undo ? "sa.isUndo" : "sa.undone")) : badge(t("sa.paid"), "best"), buttons);
  return item;
}

const some = (nodes: HTMLElement[], none: string): HTMLElement[] => (nodes.length ? nodes : [el("li", "muted", t(none))]);
function drawList(): void {
  byId("reservations").replaceChildren(...some(all!.reservations.filter((r) => !filter.value || r.state === filter.value).map(reservation), "sa.nothing"));
}
function draw(): void {
  if (!all) return;
  const { totals } = all, chosen = filter.value, decide = all.reservations.filter((r) => r.needs_decision);
  page.hidden = false;
  fillSelect(filter, [["", t("sa.all")], ...STATES.map((s): [string, string] => [s, t(`rv.${s}`)])]);
  filter.value = chosen;
  byId("totals").replaceChildren(tile("sa.open", iqd(totals.open)), tile("sa.sales", iqd(totals.sales)), tile("sa.paid", price(totals.paid_iqd)), tile("sa.owed", price(totals.owed_iqd)));
  byId("s-decide").hidden = !decide.length;
  byId("decide").replaceChildren(...decide.map(reservation));
  byId("money").replaceChildren(...some(all.shops.map(shopCard), "sa.noShops"));
  byId("fees").replaceChildren(...some(all.fees.map(fee), "fe.none"));
  byId("payments").replaceChildren(...some(all.payments.map(payment), "sa.noPayments"));
  drawList();
}
filter.addEventListener("change", drawList);
onLang(draw);

async function load(): Promise<void> {
  message.replaceChildren();
  try {
    put(await api.sales());
  } catch (err) {
    if (api.isSignedOut(err)) location.replace("login.html");
    else if (err instanceof ApiError && err.code === "not_allowed") location.replace("dashboard.html");
    else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
void load();
