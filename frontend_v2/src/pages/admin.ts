// The admin's page: activate shops, send invites, and the settings (commission amounts, agreement).
import * as api from "../account/api.js";
import { endingForm, endingNotice, stateOf, stateTone } from "../account/ending.js";
import { attempt, button, dinars, mountPassword, onSubmit, value } from "../account/form.js";
import { date, planRows, row } from "../account/parts.js";
import { ApiError, userMessage } from "../api.js";
import { badge } from "../components/badge.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { notify } from "../state.js";
import type { Tone } from "../types.js";
import { byId, el, ltr, named } from "../utils/dom.js";

mountShell();
mountPassword();
const INVITE_TONE: Record<api.InviteRow["status"], Tone> = { open: "good", used: "best", cancelled: "neutral", expired: "neutral" };
const page = byId("admin-page"), message = byId("admin-message"), out = byId<HTMLButtonElement>("sign-out");
const plan = byId<HTMLSelectElement>("plan"), bands = byId("bands"), english = byId<HTMLTextAreaElement>("terms-en"), arabic = byId<HTMLTextAreaElement>("terms-ar");
let lists: Awaited<ReturnType<typeof api.overview>> | null = null, settings: api.Settings | null = null, made: { link: string; shop: string; answer: api.NewInvite } | null = null;

const refresh = async (): Promise<void> => { lists = await api.overview(); drawLists(); };

/** A button on a shop or an invite; its problem stands under it. */
function action(box: HTMLElement, key: string, act: () => Promise<void>, done: string, main = false): void {
  const problem = el("p", "problem");
  problem.setAttribute("role", "alert");
  problem.hidden = true;
  const press: HTMLButtonElement = button(key, () => void attempt(press, problem, async () => { await act(); await refresh(); notify("good", t(done)); }), main);
  box.append(press, problem);
}

function shopCard(shop: api.ShopRow): HTMLElement {
  const item = el("li", "panel stack"), facts = el("dl", "facts"), agreed = el("dl", "facts"), buttons = el("div", "actions");
  item.append(badge(t(`sh.${stateOf(shop)}`), stateTone(shop)), named("h3", shop.name));
  if (shop.status === "waiting") item.append(el("p", "callout callout--warn", t("ad.check", { name: shop.invited_name })));
  facts.append(row(t("ad.owner"), shop.owner_name), row(t("jo.city"), shop.city), ...(shop.address ? [row(t("jo.address"), shop.address)] : []),
    row(t("ac.phone"), ltr(`+${shop.whatsapp}`)), row(t("ad.registered"), date(shop.created_at)));
  agreed.append(...planRows(shop), row(t("sh.accepted"), date(shop.accepted_at)), row(t("jo.3"), t("pl.version", { n: shop.terms_version })), row(t("rw.admin"), shop.buyer_reward ?? t("rw.none")));
  if (!shop.ended && shop.status !== "active") action(buttons, shop.status === "waiting" ? "ad.activate" : "ad.unblock", () => api.activate(shop.shop_id), "ad.activated", true);
  if (shop.status !== "blocked") action(buttons, "ad.block", () => api.block(shop.shop_id), "ad.blockedDone");
  const notice = endingNotice(shop);
  item.append(facts, agreed, ...(notice ? [notice] : []), buttons);
  if (!notice && shop.status !== "waiting") item.append(endingForm(lists!.notice_days, async () => { await api.endShopAgreement(shop.shop_id); await refresh(); notify("good", t("en.done")); }));
  return item;
}

function inviteRow(invite: api.InviteRow): HTMLElement {
  const item = el("li", "panel invite"), text = el("div"), buttons = el("div", "actions");
  text.append(named("h3", invite.shop_name), ltr(`+${invite.whatsapp}`, "span", "fine"),
    el("p", "fine", `${t(`pl.${invite.plan}`)} · ${t("ad.until", { date: date(invite.expires_at) })}`));
  if (invite.status === "open") action(buttons, "ad.cancel", () => api.cancelInvite(invite.invite_id), "ad.cancelled");
  item.append(text, badge(t(`in.${invite.status}`), INVITE_TONE[invite.status]), buttons);
  return item;
}

function drawLists(): void {
  if (!lists) return;
  const order = { waiting: 0, active: 1, blocked: 2 };
  const shops = [...lists.shops].sort((a, b) => order[a.status] - order[b.status]);
  byId("shops").replaceChildren(...(shops.length ? shops.map(shopCard) : [el("li", "muted", t("ad.noShops"))]));
  byId("invites").replaceChildren(...(lists.invites.length ? lists.invites.map(inviteRow) : [el("li", "muted", t("ad.noInvites"))]));
}

// ---- a new invite
const drawPlans = (): void => plan.querySelectorAll("option").forEach((option) => { option.textContent = t(option.dataset.text!); });
const drawFee = (): void => { byId("fee-field").hidden = plan.value !== "subscription"; };
plan.addEventListener("change", drawFee);
function drawMade(): void {
  byId("made").hidden = !made;
  if (!made) return;
  byId("made-link").textContent = made.link;
  byId("made-local").hidden = !/^(localhost|127\.0\.0\.1)$/.test(location.hostname);
  const text = t("ad.message", { shop: made.shop, date: date(made.answer.expires_at), link: made.link });
  byId<HTMLAnchorElement>("made-send").href = `https://wa.me/${made.answer.whatsapp}?text=${encodeURIComponent(text)}`;
}
byId("made-copy").addEventListener("click", () => {
  if (made) navigator.clipboard.writeText(made.link).then(() => notify("good", t("share.done")), () => notify("warn", t("share.manual")));
});
onSubmit(byId("invite-form"), async () => {
  const shop = value("shop"), monthly = plan.value === "subscription" ? { monthly_fee_iqd: dinars(byId("fee")) } : {};
  const answer = await api.invite({ shop_name: shop, whatsapp: value("phone"), plan: plan.value, ...monthly });
  made = { shop, answer, link: new URL(`join.html#${answer.code}`, location.href).href };
  byId<HTMLFormElement>("invite-form").reset();
  drawFee();
  drawMade();
  await refresh();
});

// ---- settings: commission amounts. The last row has no upper price, so every price is covered.
function field(key: string, input: HTMLInputElement, start: string): HTMLElement {
  const box = el("div", "field"), label = el("label", "", t(key));
  input.className = "control";
  input.dir = "ltr";
  input.value = start;
  input.id = label.htmlFor = `band-${crypto.randomUUID()}`;
  box.append(label, input);
  return box;
}
function bandRow(upTo: string | null, amount: string): HTMLElement {
  const item = el("li", "band"), price = el("input"), commission = el("input");
  price.inputMode = commission.inputMode = "numeric";
  price.disabled = upTo === null;
  commission.dataset.amount = "";
  item.append(field("ad.upTo", price, upTo ?? t("ad.higher")), field("ad.amount", commission, amount));
  if (upTo === null) price.dir = "auto"; else { price.dataset.price = ""; item.append(button("ad.remove", () => item.remove())); }
  return item;
}
const typed = (): [string | null, string][] => [...bands.children].map((item) =>
  [item.querySelector<HTMLInputElement>("[data-price]")?.value ?? null, item.querySelector<HTMLInputElement>("[data-amount]")!.value]);
const drawBands = (rows: [string | null, string][]): void => bands.replaceChildren(...rows.map(([price, amount]) => bandRow(price, amount)));
byId("band-add").addEventListener("click", () => {
  const item = bandRow("", "");
  bands.lastElementChild!.before(item);
  item.querySelector("input")!.focus();
});

function drawSettings(): void {
  if (!settings) return;
  byId("commission-none").hidden = settings.commission_bands.length > 0;
  byId("terms-state").textContent = settings.terms ? t("ad.inForce", { n: settings.terms.version, date: date(settings.terms.valid_from) }) : t("ad.draft");
  byId("terms-state").className = settings.terms ? "callout" : "callout callout--warn";
}
function showSettings(answer: api.Settings): void {
  settings = answer;
  const text = answer.terms ?? answer.draft;
  drawBands(answer.commission_bands.length ? answer.commission_bands.map((b) => [b.max_price_iqd === null ? null : String(b.max_price_iqd), String(b.commission_iqd)]) : [[null, ""]]);
  if (text) { english.value = text.text_en; arabic.value = text.text_ar; }
  drawSettings();
}
onSubmit(byId("commission-form"), async () => {
  const rows = [...bands.children].map((item) => {
    const price = item.querySelector<HTMLInputElement>("[data-price]");
    return { max_price_iqd: price ? dinars(price) : null, commission_iqd: dinars(item.querySelector<HTMLInputElement>("[data-amount]")!) };
  });
  const text = { en: english.value, ar: arabic.value };
  showSettings(await api.saveCommission(rows));
  [english.value, arabic.value] = [text.en, text.ar];             // an unfinished agreement stays as it was typed
  notify("good", t("ad.saved"));
});
onSubmit(byId("terms-form"), async () => {
  const rows = typed();
  showSettings(await api.publishTerms(english.value, arabic.value));
  drawBands(rows);
  notify("good", t("ad.published"));
});

drawPlans();
onLang(() => { drawPlans(); drawLists(); drawMade(); drawSettings(); if (settings) drawBands(typed()); });
async function load(): Promise<void> {
  message.replaceChildren();
  try {
    const [first, second] = await Promise.all([api.overview(), api.settings()]);
    lists = first;
    page.hidden = false;
    drawFee();
    drawLists();
    showSettings(second);
  } catch (err) {
    if (api.isSignedOut(err)) location.replace("login.html");
    else if (err instanceof ApiError && err.code === "not_allowed") location.replace("dashboard.html");
    else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
out.addEventListener("click", () => void attempt(out, byId("out-problem"), async () => { await api.signOut(); location.replace("login.html"); }));
void load();
