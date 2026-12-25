// Laptop page: an empty listing, and an FPS section that already asks the real API for a pair of parts.
import { getCatalog, getGameArt, userMessage } from "../api.js";
import { gameCard } from "../components/gameCard.js";
import { failure } from "../components/message.js";
import { PRESETS } from "../components/presets.js";
import { mountShell } from "../components/shell.js";
import { skeletons } from "../components/skeleton.js";
import { onLang } from "../i18n.js";
import { laptopDetail } from "../market/parts.js";
import { source } from "../market/source.js";
import type { Laptop } from "../market/types.js";
import { reveal } from "../motion/move.js";
import { isGiven, type CatalogResponse, type GameArt } from "../types.js";
import { byId, el } from "../utils/dom.js";
import { scaleMax } from "../utils/format.js";

mountShell();
const detail = byId("mk-detail"), chips = byId("mk-parts"), list = byId("mk-fps"), message = byId("mk-fps-message");
let laptop: Laptop | null = null, code: string | null = null, art: GameArt = {}, games: CatalogResponse = [], chosen = 3, turn = 0;

const draw = (): void => {
  detail.replaceChildren(...laptopDetail(laptop, code));
  const max = scaleMax(Math.max(0, ...games.map((g) => g.fps_high ?? 0)));
  if (games.length) list.replaceChildren(...games.slice(0, 8).map((game) => gameCard({ game, art: art[game.game_key], needs: undefined, notes: game.details }, max)));
};
async function load(): Promise<void> {
  const mine = ++turn, { gpu, cpu, ram_gb } = laptop ?? PRESETS[chosen]!;
  Array.from(chips.children).forEach((chip, i) => chip.setAttribute("aria-pressed", String(i === chosen)));
  message.replaceChildren();
  games = [];
  list.replaceChildren(...skeletons(8, "card"));
  try {
    const answer = await getCatalog({ gpu, cpu, resolution: 720, setting: "low", ...(ram_gb ? { ram_gb } : {}) });
    if (mine !== turn) return;
    games = answer.filter(isGiven);
    draw();
    reveal(list.children);
  } catch (err) {
    if (mine !== turn) return;
    list.replaceChildren();
    message.replaceChildren(failure(userMessage(err), () => void load()));
  }
}
chips.replaceChildren(...PRESETS.map((preset, i) => {
  const chip = el("button", "chip", preset.short);
  chip.type = "button";
  chip.dir = "ltr";
  chip.addEventListener("click", () => { chosen = i; void load(); });
  return chip;
}));
draw();
onLang(draw);
void getGameArt().then((found) => { art = found; draw(); });
const id = new URLSearchParams(location.search).get("id");
if (id) void Promise.all([source.laptop(id), source.saleCode(id)]).then(([found, itsCode]) => { if (found) { laptop = found; code = itsCode; chips.hidden = true; draw(); void load(); } });
void load();
