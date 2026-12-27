// The admin's page of reservations, sales and money. Money moves outside the site: here it is only written down.
import * as api from "../account/api.js";
import { mountDesk } from "../account/desk.js";
import { drawCount, drawRows, drawTiles, forgetRows, meter, mountMenu, nameplate, none, waitingRoom, type Entry } from "../account/board.js";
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
    if (one.state !== "not_sold") pressing(buttons, one.state === "sold" ? "sa.undoSale" : "sa.no", decide(false), false, one.state === "sold" ? one.title : undefined);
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
  facts.append(...(shop.monthly_fee_iqd ? [row(t("pl.fee"), money(shop.monthly_fee_iqd))] : []), row(t("sa.open"), String(shop.open)), row(t("sa.sales"), String(shop.sales)), row(t("sa.charged"), money(shop.charged_iqd)), row(t("sa.paid"), money(shop.paid_iqd)), row(t("sa.owed"), money(shop.owed_iqd)));
  item.append(nameplate(shop.name, el("p", "fine", t(`pl.${shop.plan}`))), ...(shop.charged_iqd > 0 ? [meter(shop.paid_iqd, shop.charged_iqd, t("bo.paidOf", { paid: iqd(shop.paid_iqd), all: iqd(shop.charged_iqd) }))] : []), facts, ...(shop.owed_iqd > 0 ? [shopPayment(shop)] : []));
  return item;
}

function fee(one: api.ShopFee): HTMLElement {
  const item = feeRow(one, el("p", "fine", one.shop_name), ...(one.state === "due" ? [el("p", "fine", t("fe.lastDay", { date: day(one.last_day) }))] : one.state === "late" ? [el("p", "fine", t("fe.hiddenNow"))] : [])), buttons = el("div", "actions");
  if (one.owed_iqd > 0) pressing(buttons, "fe.cancel", async () => put(await api.setFee(one.charge_id, false), "fe.done"), false, one.shop_name);
  if (one.state === "cancelled") pressing(buttons, "fe.again", async () => put(await api.setFee(one.charge_id, true), "fe.done"));
  item.append(buttons);
  return item;
}

function payment(one: api.Payment): HTMLElement {
  const item = el("li", "panel invite"), text = el("div"), buttons = el("div", "actions");
  text.append(ltr(price(one.amount_iqd), "strong", "own__price"), line([one.payer, t(`ki.${one.kind}`), day(one.received_on), t(`sa.${one.method}`), one.code && spoken(one.code), one.period_start && t("fe.month", { date: day(one.period_start) }), one.receipt_no]));
  if (!one.is_undo && !one.undone) pressing(buttons, "sa.undo", async () => put(await api.undoPayment(one.payment_id), "sa.undoDone"), false, `${price(one.amount_iqd)}, ${one.payer}`);
  item.append(text, one.is_undo || one.undone ? label(t(one.is_undo ? "sa.isUndo" : "sa.undone")) : badge(t("sa.paid"), "best"), buttons);
  return item;
}

const entry = (one: api.AdminReservation): Entry => ({ id: one.reservation_id, node: reservation(one), mark: `${one.state}${one.settled}` });
function drawList(): void {
  drawRows(byId("reservations"), all!.reservations.filter((r) => !filter.value || r.state === filter.value).map(entry), none("sa.nothing", "calendar"));
}
function draw(): void {
  if (!all) return;
  const { totals } = all, chosen = filter.value, decide = all.reservations.filter((r) => r.needs_decision);
  page.hidden = false;
  fillSelect(filter, [["", t("sa.all")], ...STATES.map((s): [string, string] => [s, t(`rv.${s}`)])]);
  filter.value = chosen;
  drawTiles(byId("totals"), [{ icon: "calendar", key: "sa.open", n: totals.open, href: "#s-list" }, { icon: "check", key: "sa.sales", n: totals.sales, href: "#s-list" }, { icon: "money", key: "sa.paid", n: totals.paid_iqd, money: true, href: "#s-payments" }, { icon: "scale", key: "sa.owed", n: totals.owed_iqd, money: true, href: "#s-money" }]);
  byId("s-decide").hidden = !decide.length;
  drawRows(byId("decide"), decide.map(entry), none("sa.nothing", "scale"));
  drawRows(byId("money"), all.shops.map((one) => ({ id: one.shop_id, node: shopCard(one), mark: `${one.charged_iqd}/${one.paid_iqd}` })), none("sa.noShops", "shop"));
  drawRows(byId("fees"), all.fees.map((one) => ({ id: one.charge_id, node: fee(one), mark: `${one.state}${one.owed_iqd}` })), none("fe.none", "calendar"));
  drawRows(byId("payments"), all.payments.map((one) => ({ id: one.payment_id, node: payment(one), mark: String(one.undone) })), none("sa.noPayments", "money"));
  for (const [id, n] of [["s-decide-t", decide.length], ["s-money-t", all.shops.length], ["s-fees-t", all.fees.length], ["s-list-t", all.reservations.length], ["s-payments-t", all.payments.length]] as const) drawCount(id, n);
  drawList();
}
filter.addEventListener("change", () => { forgetRows(byId("reservations")); drawList(); });
onLang(draw);

async function load(): Promise<void> {
  waitingRoom(message);
  try {
    put(await api.sales());
    message.replaceChildren();
    mountMenu();
    mountDesk({ sales: all });
  } catch (err) {
    if (api.isSignedOut(err)) location.replace("login.html");
    else if (err instanceof ApiError && err.code === "not_allowed") location.replace("dashboard.html");
    else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
void load();
