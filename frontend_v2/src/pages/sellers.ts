// The admin's page for private sellers: check phones, approve laptops, and the paid featured places.
import * as api from "../account/api.js";
import { dinars, mark, onSubmit, optional, pressing, Wrong } from "../account/form.js";
import { date, iqd, row, TONE } from "../account/parts.js";
import { field, paymentForm } from "../account/payment.js";
import { ApiError, userMessage } from "../api.js";
import { badge, label } from "../components/badge.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { photoUrl } from "../market/api.js";
import { conditionBadge, day, price, specs, whatsapp } from "../market/parts.js";
import { notify } from "../state.js";
import { byId, el, ltr, named } from "../utils/dom.js";

mountShell();
const page = byId("sellers-page"), message = byId("sellers-message"), money = byId<HTMLInputElement>("f-price"), days = byId<HTMLInputElement>("f-days");
let all: api.Sellers | null = null;
const put = (next: api.Sellers, done: string): void => { all = next; draw(); notify("good", t(done)); };
const some = (nodes: HTMLElement[], none: string): HTMLElement[] => (nodes.length ? nodes : [el("li", "muted", t(none))]);

function phone(one: api.SellerRow): HTMLElement {
  const item = el("li", "panel stack"), facts = el("dl", "facts"), buttons = el("div", "actions");
  facts.append(row(t("jo.city"), one.city ?? ""), row(t("ac.phone"), ltr(`+${one.phone}`)), row(t("ad.registered"), date(one.created_at)), row(t("pa.code"), ltr(one.phone_code ?? "", "strong", "own__price")));
  buttons.append(whatsapp(one.phone, t("pa.message", { name: one.name }), "pa.write", false));
  pressing(buttons, "pa.checked", async () => put(await api.onSeller(one.user_id, "checked"), "pa.checkedDone"), true);
  pressing(buttons, "pa.remove", async () => put(await api.onSeller(one.user_id, "remove"), "pa.removed"));
  item.append(named("h3", one.name), facts, buttons);
  return item;
}

function waiting(one: api.WaitingLaptop): HTMLElement {
  const item = el("li", "panel stack"), facts = el("dl", "facts"), photos = el("ul", "thumbs"), marks = el("div", "actions"), buttons = el("div", "actions"), no = el("details", "ending"), form = el("form", "stack form"), why = el("input"), problem = el("p", "problem"), go = el("button", "btn", t("pa.send"));
  marks.append(ltr(price(one.price_iqd), "strong", "own__price"), conditionBadge(one.condition));
  photos.append(...one.photos.map((path, i) => {
    const place = el("li", "thumb"), link = el("a"), image = el("img");
    image.alt = t("mk.photo", { name: one.title, n: i + 1 });
    image.src = link.href = photoUrl(path);
    link.target = "_blank";
    link.append(image);
    place.append(link);
    return place;
  }));
  facts.append(...specs(one), row(t("mk.shop"), [one.seller_name, one.seller_city].filter(Boolean).join(" · ")), row(t("ac.phone"), ltr(`+${one.phone}`)));
  pressing(buttons, "pa.approve", async () => put(await api.approve(one.listing_id, one.changed_at), "pa.approved"), true);
  form.noValidate = true;
  why.required = true;
  why.maxLength = 500;
  why.dir = "auto";
  problem.setAttribute("role", "alert");
  problem.hidden = true;
  go.type = "submit";
  form.append(field("pa.reason", why), problem, go);
  onSubmit(form, async () => put(await api.refuse(one.listing_id, why.value.trim()), "pa.refused"));
  no.append(el("summary", "", t("pa.refuse")), form);
  const words = el("p", "words", one.description ?? "");
  words.dir = "auto";
  item.append(named("h3", one.title), marks, one.photos.length ? photos : el("p", "callout callout--warn", t("pa.noPhotos")), facts, ...(one.description ? [words] : []), buttons, no);
  return item;
}

function featured(one: api.FeaturedRow): HTMLElement {
  const item = el("li", "panel stack");
  item.append(one.ends_on ? badge(t("pv.on", { date: day(one.ends_on) }), "best") : badge(t("pa.toPay"), "good"), named("h3", one.title), el("p", "", t("pa.for", { price: price(one.price_iqd), days: one.days })), ltr(`${one.seller_name} · +${one.phone}`, "span", "fine"));
  if (!one.ends_on) item.append(paymentForm(t("pa.paid"), null, [], async (how) => put(await api.featuredPaid(one.featured_id, how), "pa.paidDone")));
  return item;
}

function seller(one: api.SellerRow): HTMLElement {
  const item = el("li", "panel invite"), text = el("div"), buttons = el("div", "actions");
  text.append(named("h3", one.name), ltr(`+${one.phone}`, "span", "fine"), el("p", "fine", one.city ?? ""), el("p", "fine", t("pa.active", { n: one.active })));
  if (one.status === "active") pressing(buttons, "pa.block", async () => put(await api.onSeller(one.user_id, "block"), "pa.blocked"));
  if (one.status === "blocked") pressing(buttons, "pa.unblock", async () => put(await api.onSeller(one.user_id, "unblock"), "pa.unblocked"));
  item.append(text, one.status === "blocked" ? label(t("sh.blocked")) : badge(t(one.status === "active" ? "pv.ok" : "pv.wait"), TONE[one.status]), buttons);
  return item;
}

function draw(): void {
  if (!all) return;
  page.hidden = false;
  byId("phones").replaceChildren(...some(all.sellers.filter((s) => s.status === "waiting").map(phone), "pa.noPhones"));
  byId("waiting").replaceChildren(...some(all.waiting.map(waiting), "pa.noLaptops"));
  byId("featured").replaceChildren(...some(all.featured.map(featured), "pa.noFeatured"));
  byId("sellers").replaceChildren(...some(all.sellers.map(seller), "pa.none"));
  byId("featured-none").hidden = all.featured_price_iqd !== null;
}
const drawPrice = (): void => { money.value = all?.featured_price_iqd ? iqd(all.featured_price_iqd) : ""; days.value = all?.featured_days ? String(all.featured_days) : ""; };
onSubmit(byId("featured-form"), async () => {
  const amount = dinars(money), length = optional(days, 1, 365);
  if (length === null) { mark(days, true); throw new Wrong("ac.fill"); }
  put(await api.saveFeatured(amount, length), "pa.saved");
  drawPrice();
});
onLang(draw);

async function load(): Promise<void> {
  message.replaceChildren();
  try {
    all = await api.sellers();
    draw();
    drawPrice();
  } catch (err) {
    if (api.isSignedOut(err)) location.replace("login.html");
    else if (err instanceof ApiError && err.code === "not_allowed") location.replace("dashboard.html");
    else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
void load();
