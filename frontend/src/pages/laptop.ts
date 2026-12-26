// One laptop of a shop or a private seller: photos, price, specs, strength and the FPS estimate of every game. The address says which one: laptop.html?id=5.
import { onSubmit, value } from "../account/form.js";
import { ApiError, getGameArt, userMessage } from "../api.js";
import { gameCard } from "../components/gameCard.js";
import { mountQuality } from "../components/machineFields.js";
import { failure } from "../components/message.js";
import { firstPart } from "../components/more.js";
import { mountShell } from "../components/shell.js";
import { skeletons } from "../components/skeleton.js";
import { getLang, onLang, t } from "../i18n.js";
import { getListing, getListingFps, getQuality, getShop, keepReservation, myReservation, reservationPage, reserve, shopPage, type Listing, type Shop } from "../market/api.js";
import { day, gallery, gone, power, price, priceTag, specs, whatsapp } from "../market/parts.js";
import { mountTray, pickButton } from "../market/tray.js";
import { reveal } from "../motion/move.js";
import type { CatalogResponse, GameArt } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { scaleMax } from "../utils/format.js";

mountShell();
mountTray();
const page = byId("mk-page"), message = byId("mk-message"), list = byId("mk-fps"), fpsMessage = byId("mk-fps-message"), more = byId<HTMLButtonElement>("mk-more"), quality = mountQuality();
let laptop: Listing | null = null, shop: Shop | null = null, missing = false;
let art: GameArt = {}, games: CatalogResponse = [], strength: { n: number | null; all: number; res: number; set: string } | null = null, all = false, turn = 0, drawn = "";

function draw(): void {
  if (missing) message.replaceChildren(gone());
  if (!laptop) return;
  page.hidden = false;
  byId("mk-photos").replaceChildren(gallery(laptop));
  byId("h1").replaceChildren(el("bdi", "", laptop.title));
  byId("mk-specs").replaceChildren(...specs(laptop));
  byId("mk-words-box").hidden = !laptop.description;
  byId("mk-words").textContent = laptop.description ?? "";
  byId("mk-price").replaceChildren(priceTag(laptop.price_iqd, "strong"));
  byId("mk-pick").replaceChildren(pickButton(laptop, "btn"));
  byId("mk-updated").textContent = t("mk.updated", { date: day(laptop.price_updated_at) });
  if (shop) {
    const link = el("a");
    link.href = shopPage(shop.slug);
    link.append(el("bdi", "", shop.name));
    byId("mk-seller").replaceChildren(`${t("mk.shop")}: `, link, " · ", el("bdi", "", shop.city));
    byId("mk-contact").replaceChildren(whatsapp(shop.whatsapp, `${t("mk.ask", { name: laptop.title, price: price(laptop.price_iqd) })} ${location.href}`, "mk.wa", false));
  }
  const { seller } = laptop;
  if (seller) {
    byId("mk-seller").replaceChildren(`${t("mk.shop")}: `, el("bdi", "", [seller.name, seller.city].filter(Boolean).join(" · ")));
    byId("mk-contact").replaceChildren(whatsapp(seller.whatsapp!, `${t("mk.ask", { name: laptop.title, price: price(laptop.price_iqd) })} ${location.href}`));
    byId("mk-pay").textContent = t("pm.pay");
    byId("mk-words-title").textContent = t("pm.words");
  }
  byId("rv-reward").hidden = !shop?.buyer_reward;
  byId("rv-reward").textContent = shop?.buyer_reward ? t("rv.rewardP", { r: shop.buyer_reward }) : "";
  const mine = myReservation(laptop.listing_id);
  byId("rv-form").hidden = !!mine || !laptop.shop_slug;
  byId("rv-mine").hidden = !mine;
  if (mine) byId("rv-mine").querySelector("a")!.href = reservationPage(mine);
  drawFps();
}
onSubmit(byId("rv-form"), async () => {
  if (!laptop) return;
  const { link } = await reserve(laptop.listing_id, value("rv-phone"), laptop.price_iqd);
  keepReservation(laptop.listing_id, link);
  location.href = reservationPage(link);
});
/** Drawn again only when it says something else, so the number counts up once. */
function drawStrength(): void {
  const now = JSON.stringify([strength, getLang()]);
  if (now === drawn) return;
  drawn = now;
  byId("mk-strength").replaceChildren(...(strength ? [power({ games_at_30: strength.n, games_estimated: strength.all }, true),
    ...(strength.n === null ? [] : [el("p", "fine", t("mk.runsAt", { res: strength.res, set: t(`level.${strength.set}`) }))])] : []));
}
function drawFps(): void {
  drawStrength();
  const max = scaleMax(Math.max(0, ...games.map((g) => g.fps_high ?? 0)));
  if (games.length) list.replaceChildren(...firstPart(games, all, more).map((game) => gameCard({ game, art: art[game.game_key], needs: undefined, notes: game.details }, max)));
}
onLang(draw);
more.addEventListener("click", () => { all = true; drawFps(); });

async function loadFps(): Promise<void> {
  if (!laptop) return;
  const mine = ++turn, { resolution, setting } = quality.read();
  fpsMessage.replaceChildren();
  games = [];
  more.hidden = true;
  list.replaceChildren(...skeletons(8, "card"));
  try {
    const answer = await getListingFps(laptop.listing_id, resolution, setting);
    if (mine !== turn) return;
    games = answer.games;
    strength = { n: answer.games_at_30, all: answer.games_estimated, res: resolution, set: setting };
    if (!games.length) { list.replaceChildren(); byId("mk-quality").hidden = true; }
    drawFps();
    reveal(list.children);
  } catch (err) {
    if (mine !== turn) return;
    list.replaceChildren();
    fpsMessage.replaceChildren(failure(userMessage(err), () => void loadFps()));
  }
}

async function load(): Promise<void> {
  message.replaceChildren();
  try {
    const [found, options] = await Promise.all([getListing(new URLSearchParams(location.search).get("id") ?? ""), getQuality()]);
    laptop = found;
    strength = { n: found.games_at_30, all: found.games_estimated, res: 720, set: "low" };      // the count of the market, until the games arrive
    document.title = `${found.title} | EpicRig`;
    quality.fill({ ...options, gpus: [], cpus: [], games: [] });
    draw();
    void loadFps();
    if (found.shop_slug) { shop = await getShop(found.shop_slug); draw(); }
  } catch (err) {
    missing = err instanceof ApiError && (err.code === "not_found" || err.code === "validation_error");
    if (missing) draw(); else message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
for (const id of ["resolution", "setting"]) byId(id).addEventListener("change", () => void loadFps());
void getGameArt().then((found) => { art = found; drawFps(); });
void load();
