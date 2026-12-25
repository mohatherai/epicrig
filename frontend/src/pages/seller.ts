// A private seller's own page: the state of the account and the laptops.
import { homeOf, isSignedOut, me, signOut, type Me } from "../account/api.js";
import { attempt, mountPassword } from "../account/form.js";
import { mountLaptops } from "../account/laptops.js";
import { userMessage } from "../api.js";
import { badge } from "../components/badge.js";
import { failure } from "../components/message.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { byId, el, ltr } from "../utils/dom.js";

mountShell();
mountPassword();
const page = byId("seller-page"), message = byId("seller-message"), out = byId<HTMLButtonElement>("sign-out");
let who: Me | null = null;

function draw(): void {
  const seller = who?.seller;
  if (!seller) return;
  byId("h1").replaceChildren(el("bdi", "", who!.name));
  byId("seller-state").replaceChildren(...(seller.phone_code
    ? [badge(t("pv.wait"), "warn"), ltr(seller.phone_code, "strong", "code"), el("p", "", t("pv.waitP", { phone: `\u2066+${who!.phone}\u2069` }))]
    : [badge(t("pv.ok"), "best"), el("p", "", t("pv.okP", { n: seller.listing_limit, days: seller.listing_days }))]));
}
onLang(draw);

async function load(): Promise<void> {
  message.replaceChildren();
  try {
    who = await me();
    if (!who.seller) { location.replace(homeOf(who)); return; }
    page.hidden = false;
    draw();
    if (who.seller.status === "active") { byId("seller-laptops").hidden = false; mountLaptops(true, who.seller); }
  } catch (err) {
    if (isSignedOut(err)) location.replace("login.html");
    else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
out.addEventListener("click", () => void attempt(out, byId("out-problem"), async () => { await signOut(); location.replace("login.html"); }));
void load();
