// The pieces that show a plan, a date and an agreement: the same on every account page.
import { getLang, t } from "../i18n.js";
import type { Tone } from "../types.js";
import { el, ltr } from "../utils/dom.js";
import type { PlanAmounts, ShopStatus } from "./api.js";

export const iqd = (n: number): string => n.toLocaleString("en");
export const TONE: Record<ShopStatus, Tone> = { waiting: "warn", active: "best", blocked: "fail" };

export const date = (iso: string): string =>
  new Date(iso).toLocaleString(getLang() === "ar" ? "ar-IQ-u-nu-latn" : "en-GB", { dateStyle: "medium", timeStyle: "short" });

export function row(name: string, value: string | HTMLElement): HTMLElement {
  const node = el("div"), dd = el("dd");
  dd.append(typeof value === "string" ? el("bdi", "", value) : value);
  node.append(el("dt", "", name), dd);
  return node;
}

/** The plan and every amount in it. */
export function planRows({ plan, monthly_fee_iqd, commission_bands }: PlanAmounts): HTMLElement[] {
  const rows = [row(t("pl.plan"), t(`pl.${plan}`))];
  if (monthly_fee_iqd !== null) rows.push(row(t("pl.fee"), ltr(`${iqd(monthly_fee_iqd)} IQD`)));
  for (const { min_price_iqd: a, max_price_iqd: b, commission_iqd } of commission_bands ?? []) {
    const what = b !== null ? t("pl.to", { a: iqd(a), b: iqd(b) }) : a > 0 ? t("pl.from", { a: iqd(a) }) : t("pl.all");
    rows.push(row(what, ltr(`${iqd(commission_iqd)} IQD`)));
  }
  return rows;
}

export const termsText = (terms: { text_en: string; text_ar: string }): string => (getLang() === "ar" ? terms.text_ar : terms.text_en);
