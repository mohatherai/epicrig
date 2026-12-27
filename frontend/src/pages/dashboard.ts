// The shop's own page: its state, its details and the agreement it accepted.
import { endAgreement, homeOf, isSignedOut, me, saveReward, signOut, type Me, type OwnLaptop, type ShopReservations } from "../account/api.js";
import { drawTiles, mountMenu, waitingRoom } from "../account/board.js";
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
let who: Me | null = null, laptops: OwnLaptop[] | null = null, booked: ShopReservations | null = null;

/** What the shop wants to know first. Each part appears when its answer is here. */
function drawNumbers(): void {
  const of = (...states: string[]): number => booked?.reservations.filter(({ state }) => states.includes(state)).length ?? 0;
  if (!laptops || !booked) return;
  drawTiles(byId("tiles"), [
    { icon: "calendar", key: "bo.waits", n: of("open", "wait_shop"), href: "#d-reservations", wants: true },
    { icon: "check", key: "sa.sales", n: of("sold"), href: "#d-reservations" },
    { icon: "laptop", key: "bo.visible", n: laptops.filter(({ status }) => status === "active").length, href: "#d-laptops" },
    { icon: "money", key: "sa.owed", n: booked.owed_iqd, money: true, href: booked.fees.length ? "#fees-box" : "#d-reservations" },
  ]);
}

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
onLang(() => { draw(); drawNumbers(); });

async function load(): Promise<void> {
  if (page.hidden) waitingRoom(message); else message.replaceChildren();
  try {
    who = await me();
    if (!who.shop) { location.replace(homeOf(who)); return; }
    const first = page.hidden;
    message.replaceChildren();
    page.hidden = false;
    draw();
    if (first) { byId<HTMLInputElement>("reward").value = who.shop.buyer_reward ?? ""; mountLaptops(stateOf(who.shop) === "active", null, (all) => { laptops = all; drawNumbers(); }); mountReservations((all) => { booked = all; drawNumbers(); }); mountMenu(); }
  } catch (err) {
    if (isSignedOut(err)) location.replace("login.html");
    else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
onSubmit(byId("reward-form"), async () => { await saveReward(value("reward") || null); notify("good", t("rw.saved")); });
out.addEventListener("click", () => void attempt(out, byId("out-problem"), async () => { await signOut(); location.replace("login.html"); }));
void load();
