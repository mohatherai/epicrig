// "Reservations" on the shop's page: one field for the buyer's code, and the list. The list never shows a code: the buyer has to bring it.
import { onLang, t } from "../i18n.js";
import { day, price, stateBadge } from "../market/parts.js";
import { notify } from "../state.js";
import { byId, el, ltr, named } from "../utils/dom.js";
import { confirmSale, giveReward, notSold, reservations, type ShopReservation, type ShopReservations } from "./api.js";
import { feeRow } from "./fees.js";
import { attempt, onSubmit, pressing, value } from "./form.js";
import { date, iqd } from "./parts.js";

export function mountReservations(): void {
  const list = byId("reservations"), money = byId("rs-money"), form = byId<HTMLFormElement>("code-form");
  let all: ShopReservations | null = null;

  function row(one: ShopReservation): HTMLElement {
    const item = el("li", "panel invite"), text = el("div"), buttons = el("div", "actions"), waits = one.state === "open" || one.state === "wait_shop";
    text.append(named("h3", one.title), ltr(price(one.price_iqd), "strong", "own__price"), el("p", "fine", waits ? t("rs.until", { date: date(one.expires_at) }) : date(one.created_at)));
    if (one.commission_iqd > 0) text.append(el("p", "fine", t("rs.commission", { n: iqd(one.commission_iqd) })));
    if (waits) {
      if (one.buyer_phone) {
        const link = el("a", "btn", t("rs.write"));
        text.append(ltr(`+${one.buyer_phone}`, "span", "fine"), el("p", "fine", t("rs.check")));
        link.href = `https://wa.me/${one.buyer_phone}`;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        buttons.append(link);
      }
      pressing(buttons, "rs.not", async () => { put(await notSold(one.reservation_id)); notify("good", t("rs.closed")); });
    }
    if (one.buyer_reward) {
      text.append(el("p", "fine", t("rw.row", { r: one.buyer_reward })));
      if (one.reward_given) text.append(el("p", "fine", t("rw.given")));
      else if (one.state === "sold") pressing(buttons, "rw.give", async () => { put(await giveReward(one.reservation_id)); notify("good", t("rw.given")); });
    }
    item.append(text, stateBadge(one.state), buttons);
    return item;
  }
  function draw(): void {
    if (!all) return;
    money.hidden = all.plan !== "commission" && all.charged_iqd === 0;
    money.textContent = t("rs.money", { all: iqd(all.charged_iqd), paid: iqd(all.paid_iqd), owed: iqd(all.owed_iqd) });
    byId("fees-box").hidden = !all.fees.length;
    byId("fees").replaceChildren(...all.fees.map((fee) => feeRow(fee, ...(fee.state === "due" ? [el("p", "fine", t("fe.before", { date: day(fee.last_day) }))] : fee.state === "late" ? [el("p", "problem", t("fe.hidden"))] : []))));
    list.replaceChildren(...(all.reservations.length ? all.reservations.map(row) : [el("li", "muted", t("rs.none"))]));
  }
  const put = (next: ShopReservations): void => { all = next; draw(); };
  onSubmit(form, async () => { put(await confirmSale(value("code"))); form.reset(); notify("good", t("rs.confirmed")); });
  onLang(draw);
  void attempt(form.querySelector("button")!, form.querySelector<HTMLElement>(".problem")!, async () => put(await reservations()));
}
