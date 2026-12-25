// The shop's own page: its state, its details and the agreement it accepted.
import { endAgreement, homeOf, isSignedOut, me, saveReward, signOut, type Me } from "../account/api.js";
import { endingForm, endingNotice, stateOf, stateTone } from "../account/ending.js";
import { attempt, mountPassword, onSubmit, value } from "../account/form.js";
import { mountLaptops } from "../account/laptops.js";
import { mountReservations } from "../account/reservations.js";
import { date, planRows, row, termsText } from "../account/parts.js";
import { userMessage } from "../api.js";
import { badge } from "../components/badge.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { shopPage } from "../market/api.js";
import { notify } from "../state.js";
import { byId, el, ltr } from "../utils/dom.js";

mountShell();
mountPassword();
const page = byId("shop-page"), message = byId("shop-message"), out = byId<HTMLButtonElement>("sign-out");
let who: Me | null = null;

function draw(): void {
  const shop = who?.shop;
  if (!shop) return;
  byId("h1").replaceChildren(el("bdi", "", shop.name));
  byId("shop-status").replaceChildren(badge(t(`sh.${stateOf(shop)}`), stateTone(shop)));
  byId("shop-status-text").textContent = t(`sh.${stateOf(shop)}P`);
  const link = byId<HTMLAnchorElement>("shop-link");
  link.hidden = stateOf(shop) !== "active";
  link.href = shopPage(shop.slug);
  const notice = endingNotice(shop);
  byId("shop-ending").replaceChildren(...(notice ? [notice] : shop.status === "waiting" ? [] : [endingForm(who!.notice_days, async () => { await endAgreement(); notify("good", t("en.done")); await load(); })]));
  byId("shop-details").replaceChildren(row(t("ad.owner"), shop.owner_name), row(t("jo.city"), shop.city),
    ...(shop.address ? [row(t("jo.address"), shop.address)] : []), row(t("ac.phone"), ltr(`+${shop.whatsapp}`)));
  byId("shop-plan").replaceChildren(...planRows(shop), row(t("sh.accepted"), date(shop.accepted_at)));
  byId("shop-version").textContent = t("pl.version", { n: shop.terms_version });
  byId("shop-terms").textContent = termsText(shop);
}
onLang(draw);

async function load(): Promise<void> {
  message.replaceChildren();
  try {
    who = await me();
    if (!who.shop) { location.replace(homeOf(who)); return; }
    const first = page.hidden;
    page.hidden = false;
    draw();
    if (first) { byId<HTMLInputElement>("reward").value = who.shop.buyer_reward ?? ""; mountLaptops(stateOf(who.shop) === "active"); mountReservations(); }
  } catch (err) {
    if (isSignedOut(err)) location.replace("login.html");
    else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
onSubmit(byId("reward-form"), async () => { await saveReward(value("reward") || null); notify("good", t("rw.saved")); });
out.addEventListener("click", () => void attempt(out, byId("out-problem"), async () => { await signOut(); location.replace("login.html"); }));
void load();
