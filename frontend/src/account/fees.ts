// One month of a subscription, on the shop's page and on the admin's.
import { t } from "../i18n.js";
import { badge, label } from "../components/badge.js";
import { day, price } from "../market/parts.js";
import type { Tone } from "../types.js";
import { el, ltr } from "../utils/dom.js";
import type { Fee } from "./api.js";
import { iqd } from "./parts.js";

const TONE: Record<Fee["state"], Tone> = { paid: "best", due: "good", late: "fail", cancelled: "neutral" };

/** lines: what this page says about it. */
export function feeRow(fee: Fee, ...lines: HTMLElement[]): HTMLElement {
  const item = el("li", "panel invite"), text = el("div"), mark = fee.state === "cancelled" ? label(t("fe.cancelled")) : badge(t(`fe.${fee.state}`), TONE[fee.state]);
  text.append(el("h3", "", t("fe.month", { date: day(fee.due_on) })), ltr(price(fee.charged_iqd), "strong", "own__price"));
  if (fee.owed_iqd > 0 && fee.paid_iqd > 0) text.append(el("p", "fine", t("fe.left", { n: iqd(fee.owed_iqd) })));
  text.append(...lines);
  item.append(text, mark);
  return item;
}
