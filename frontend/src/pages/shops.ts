// The market: every laptop for sale in one place, from shops and private sellers. Choose a game and each card answers for it.
import { getGames, predict, userMessage } from "../api.js";
import { noEstimate, verdictBadge } from "../components/badge.js";
import { failure } from "../components/message.js";
import { rangeBar } from "../components/rangeBar.js";
import { mountShell } from "../components/shell.js";
import { skeletons } from "../components/skeleton.js";
import { onLang, t } from "../i18n.js";
import { getMarket, laptopPage, shopPage, type Listing, type ShopCard } from "../market/api.js";
import { arrow, laptopCard, power, priceTag, stage, tags } from "../market/parts.js";
import { mountTray } from "../market/tray.js";
import { morph, reveal } from "../motion/move.js";
import { isGiven, type Estimate } from "../types.js";
import { byId, el, fillSelect, ltr } from "../utils/dom.js";
import { fpsRange } from "../utils/format.js";

mountShell();
mountTray();
const form = byId("mk-filter"), list = byId("mk-cards"), message = byId("mk-message"), game = byId<HTMLSelectElement>("mk-game"), search = byId<HTMLInputElement>("mk-q"), budget = byId<HTMLSelectElement>("mk-budget"), sort = byId<HTMLSelectElement>("mk-sort");
const PRICES = [500_000, 750_000, 1_000_000, 1_500_000, 2_000_000, 3_000_000], SCALE = 144;
type Kind = "all" | "new" | "used" | "shops" | "private";
const KINDS: [Kind, string, (l: Listing) => boolean][] = [["all", "mk.all", () => true], ["new", "mk.new", (l) => l.condition === "new"], ["used", "mk.used", (l) => l.condition === "used"], ["shops", "mk.fromShops", (l) => !l.seller], ["private", "mk.private", (l) => !!l.seller]];
let shops: ShopCard[] = [], laptops: Listing[] = [], kind: Kind = "all", loaded = false, names = new Map<string, string>();

// ---- one game on every laptop. The same parts are asked for once
const answers = new Map<string, Estimate | "failed">(), asked = new Set<string>();
const key = (l: Listing): string => [game.value, l.gpu_name, l.cpu_name].join("|");
const answerOf = (l: Listing): Estimate | "failed" | undefined => (l.games_at_30 === null ? "failed" : answers.get(key(l)));
async function askAll(): Promise<void> {
  const chosen = game.value, open = laptops.filter((l) => l.games_at_30 !== null && !asked.has(key(l)));
  const wanted = [...new Map(open.map((l) => [key(l), l])).entries()];
  wanted.forEach(([id]) => asked.add(id));
  await Promise.all([1, 2, 3, 4].map(async () => {
    for (let next = wanted.shift(); next; next = wanted.shift()) {
      const [id, l] = next;
      try { answers.set(id, await predict({ gpu: l.gpu_name, cpu: l.cpu_name, game: chosen, resolution: 1080, setting: "med" })); }
      catch { answers.set(id, "failed"); asked.delete(id); }
    }
  }));
  if (game.value === chosen) draw();
}
function runs(laptop: Listing): HTMLElement {
  const box = el("div", "runs"), line = el("div", "game__line"), found = answerOf(laptop);
  box.append(el("p", "muted", t("mk.at", { game: names.get(game.value) ?? "" })));
  if (!found) box.append(...skeletons(1, "line", "div"));
  else if (found === "failed" || !isGiven(found)) { line.append(noEstimate()); box.append(line); }
  else { line.append(ltr(`${fpsRange(found.fps_low, found.fps_high)} FPS`, "strong"), verdictBadge(found.verdict, true)); box.append(line, rangeBar(found, Math.max(SCALE, found.fps_high))); }
  return box;
}
const low = (l: Listing): number => { const found = answerOf(l); return found && found !== "failed" ? found.fps_low ?? -1 : -1; };

// ---- what is shown, and in which order
const ORDERS: Record<string, (a: Listing, b: Listing) => number> = {
  new: () => 0,                                      // as they arrive: featured first, then the newest
  cheap: (a, b) => a.price_iqd - b.price_iqd,
  strong: (a, b) => (b.games_at_30 ?? -1) - (a.games_at_30 ?? -1),
  value: (a, b) => (b.games_at_30 ?? 0) / b.price_iqd - (a.games_at_30 ?? 0) / a.price_iqd,
  game: (a, b) => low(b) - low(a),
};
function fitting(): Listing[] {
  const words = search.value.toLowerCase().split(/\s+/).filter(Boolean), limit = Number(budget.value) || Infinity, test = KINDS.find(([k]) => k === kind)![2];
  return laptops.filter((l) => test(l) && l.price_iqd <= limit && words.every((w) => [l.title, l.gpu_name, l.cpu_name, l.shop_name, l.seller?.name, l.seller?.city, `${l.ram_gb}gb`].join(" ").toLowerCase().includes(w)))
    .sort(ORDERS[sort.value] ?? ORDERS.new);
}

const chips = KINDS.map(([value]) => { const chip = el("button", "chip"); chip.type = "button"; chip.addEventListener("click", () => { kind = value; change(); }); return chip; });
byId("mk-kind").append(...chips);
function words(): void {
  const keep = [game.value, budget.value, sort.value] as const;
  fillSelect(game, [["", t("mk.anyGame")], ...[...names].sort((a, b) => a[1].localeCompare(b[1]))]);
  fillSelect(budget, [["", t("mk.anyPrice")], ...PRICES.map((p): [string, string] => [String(p), t("mk.upTo", { p: p.toLocaleString("en") })])]);
  [game.value, budget.value] = keep;
  fillSelect(sort, ["new", "cheap", "strong", "value", ...(game.value ? ["game"] : [])].map((value) => [value, t(`mk.s.${value}`)]));
  sort.value = keep[2] || "new";
  if (!sort.value) sort.value = "new";
}

function shopCard(shop: ShopCard): HTMLElement {
  const item = el("li", "panel"), text = el("div"), link = el("a"), city = el("p", "muted"), crest = el("span", "crest", [...shop.name][0]?.toUpperCase() ?? "");
  crest.setAttribute("aria-hidden", "true");
  link.href = shopPage(shop.slug);
  link.append(el("bdi", "", shop.name));
  city.append(el("bdi", "", shop.city));
  text.append(link, city);
  item.append(crest, text, arrow());
  return item;
}
/** The featured laptop, or the newest one, large beside the title. */
function drawSpot(): void {
  const box = byId("mk-spot"), laptop = laptops.find((l) => l.photos.length);
  box.hidden = !laptop;
  if (!laptop) return;
  const card = el("article", "panel spot__card game"), bar = el("div", "spot__bar"), name = el("h2"), link = el("a");
  link.href = laptopPage(laptop.listing_id);
  link.append(el("bdi", "", laptop.title));
  name.append(link);
  bar.append(name, priceTag(laptop.price_iqd), power(laptop));
  card.append(stage(laptop.photos, true), tags(laptop, laptop.featured ? undefined : t("mk.latest")), bar);
  box.replaceChildren(card);
}
function draw(): void {
  if (!loaded) return;
  const shown = fitting();
  chips.forEach((chip, i) => { chip.textContent = t(KINDS[i]![1]); chip.setAttribute("aria-pressed", String(KINDS[i]![0] === kind)); });
  byId("mk-count").textContent = t("mk.count", { n: shown.length });
  list.replaceChildren(...shown.map((laptop) => {
    const card = laptopCard(laptop, game.value ? runs(laptop) : undefined);
    card.style.viewTransitionName = `laptop-${laptop.listing_id}`;       // on a new order each card walks to its new place
    return card;
  }));
  byId("mk-scale").hidden = game.value !== "";
  byId("mk-private-note").hidden = !shown.some((l) => l.seller);
  if (shown.length) message.replaceChildren();
  else {
    const box = el("div", "panel stack"), clear = el("button", "btn", t("mk.clear"));
    clear.type = "button";
    clear.addEventListener("click", () => { search.value = budget.value = game.value = ""; kind = "all"; change(); });
    box.append(el("p", "", t(laptops.length ? "mk.nothing" : "mk.empty")), ...(laptops.length ? [clear] : []));
    message.replaceChildren(box);
  }
}
const change = (): void => { morph(draw); if (game.value) void askAll(); };
let typing = 0;
search.addEventListener("input", () => { clearTimeout(typing); typing = window.setTimeout(change, 200); });
form.addEventListener("submit", (event) => event.preventDefault());
for (const field of [budget, sort]) field.addEventListener("change", change);
game.addEventListener("change", () => { sort.value = game.value ? sort.value : sort.value === "game" ? "new" : sort.value; words(); if (game.value) sort.value = "game"; change(); });
onLang(() => { words(); if (loaded) { drawSpot(); draw(); } });

async function load(): Promise<void> {
  message.replaceChildren();
  list.replaceChildren(...skeletons(3, "product"));
  try {
    const [market, games] = await Promise.all([getMarket(), getGames().catch(() => [])]);
    ({ shops, laptops } = market);
    names = new Map(games.map((g) => [g.key, g.name]));
    loaded = true;
    form.hidden = !laptops.length;
    byId("shops").hidden = !shops.length;
    byId("mk-shops").replaceChildren(...shops.map(shopCard));
    words();
    drawSpot();
    draw();
    reveal(list.children);
    reveal(byId("mk-shops").children);
  } catch (err) {
    list.replaceChildren();
    message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
void load();
