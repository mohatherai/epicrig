// How money was received: the same fields for a shop's payment and for a featured place.
import { t } from "../i18n.js";
import { el, fillSelect } from "../utils/dom.js";
import type { PaidHow } from "./api.js";
import { onSubmit } from "./form.js";

const WAYS = ["cash", "transfer", "other"] as const;

export function field(key: string, input: HTMLInputElement | HTMLSelectElement, optional = false): HTMLElement {
  const box = el("div", "field"), name = el("label", "", t(key));
  input.className = "control";
  input.id = name.htmlFor = `field-${crypto.randomUUID()}`;
  if (optional) name.append(" ", el("small", "", t("optional")));
  box.append(name, input);
  return box;
}

/** A form that opens on a press. first: fields that stand before "how", with their labels already on. */
export function paymentForm(title: string, note: string | null, first: HTMLElement[], act: (how: PaidHow) => Promise<void>): HTMLElement {
  const box = el("details", "ending"), form = el("form", "stack form"), how = el("select"), when = el("input"), receipt = el("input"), problem = el("p", "problem"), go = el("button", "btn btn--main"), pairs = el("div", "pairs");
  const now = new Date(), today = new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10);
  form.noValidate = true;
  receipt.dir = "ltr";
  when.required = true;
  when.type = "date";
  when.value = when.max = today;
  receipt.maxLength = 60;
  problem.setAttribute("role", "alert");
  problem.hidden = true;
  go.type = "submit";
  go.append(el("span", "", t("sa.save")));
  pairs.append(...first, field("sa.how", how), field("sa.day", when), field("sa.receipt", receipt, true));
  fillSelect(how, WAYS.map((way) => [way, t(`sa.${way}`)]));
  form.append(...(note ? [el("p", "fine", note)] : []), pairs, problem, go);
  onSubmit(form, () => act({ method: how.value, received_on: when.value, ...(receipt.value.trim() ? { receipt_no: receipt.value.trim() } : {}) }));
  box.append(el("summary", "", title), form);
  return box;
}
