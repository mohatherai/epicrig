// The shop's own page: its state, its details and the agreement it accepted.
import { isSignedOut, me, signOut, type Me } from "../account/api.js";
import { attempt, mountPassword } from "../account/form.js";
import { date, planRows, row, termsText, TONE } from "../account/parts.js";
import { userMessage } from "../api.js";
import { badge } from "../components/badge.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { byId, el, ltr } from "../utils/dom.js";

mountShell();
mountPassword();
const page = byId("shop-page"), message = byId("shop-message"), out = byId<HTMLButtonElement>("sign-out");
let who: Me | null = null;

function draw(): void {
  const shop = who?.shop;
  if (!shop) return;
  byId("h1").replaceChildren(el("bdi", "", shop.name));
  byId("shop-status").replaceChildren(badge(t(`sh.${shop.status}`), TONE[shop.status]));
  byId("shop-status-text").textContent = t(`sh.${shop.status}P`);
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
    if (!who.shop) { location.replace("admin.html"); return; }
    page.hidden = false;
    draw();
  } catch (err) {
    if (isSignedOut(err)) location.replace("login.html");
    else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
out.addEventListener("click", () => void attempt(out, byId("out-problem"), async () => { await signOut(); location.replace("login.html"); }));
void load();
