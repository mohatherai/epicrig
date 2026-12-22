// Two laptops side by side: the same games, the same settings, one scale.
import { getCatalog } from "../api.js";
import { onLang, t } from "../i18n.js";
import { getState, notify, watch } from "../state.js";
import { writeLink } from "../share.js";
import type { GameCard, PredictRequest } from "../types.js";
import { byId, el, setVars } from "../utils/dom.js";
import { fpsRange, scaleMax } from "../utils/format.js";
import { verdictBadge } from "./badge.js";
import { mountCombo } from "./combo.js";
import { mountPresets, PRESETS, type Machine } from "./presets.js";
import { likelyBand, rangeBar } from "./rangeBar.js";

/** What the two ranges allow us to say, and no more. */
function finding(a: GameCard, b: GameCard): string {
  if (a.fps_low! > b.fps_high!) return t("cmp.a");
  if (b.fps_low! > a.fps_high!) return t("cmp.b");
  const gap = (b.fps_mid! - a.fps_mid!) / Math.max(1, Math.min(a.fps_mid!, b.fps_mid!));
  return t(Math.abs(gap) < 0.1 ? "cmp.same" : gap > 0 ? "cmp.bMaybe" : "cmp.aMaybe");
}

function row(a: GameCard, b: GameCard, index: number): HTMLLIElement {
  const item = el("li", "duel");
  setVars(item, { "--i": String(index) });
  const max = scaleMax(Math.max(a.fps_high!, b.fps_high!));
  const name = el("h3", "duel__name", a.display_name);
  name.dir = "auto";
  item.append(name);
  for (const [letter, card] of [["A", a], ["B", b]] as const) {
    const line = el("div", "duel__side");
    line.dataset.side = letter;
    const numbers = el("span", "duel__fps", `${fpsRange(card.fps_low!, card.fps_high!)} FPS`);
    numbers.dir = "ltr";
    line.append(el("span", "duel__letter", letter), rangeBar(card.fps_low!, card.fps_mid!, card.fps_high!, max, likelyBand(card)), numbers, verdictBadge(card.verdict!));
    item.append(line);
  }
  item.append(el("p", "fine duel__finding", finding(a, b)));
  return item;
}

export interface Compare {
  fill(gpus: string[], cpus: string[]): void;
  start(machine: Machine): void;
  other(): Machine | null;
}

export function mountCompare(): Compare {
  const gpu = byId<HTMLInputElement>("gpu2"), cpu = byId<HTMLInputElement>("cpu2"), ram = byId<HTMLSelectElement>("ram2");
  const go = byId<HTMLButtonElement>("cmp-go"), rows = byId("cmp-rows"), message = byId("cmp-message"), mine = byId("cmp-mine");
  const pickGpu = mountCombo(gpu, PRESETS.map((p) => p.gpu)), pickCpu = mountCombo(cpu, PRESETS.map((p) => p.cpu));
  let known = { gpus: new Set<string>(), cpus: new Set<string>() };
  let machine: Machine | null = null, b: GameCard[] | null = null, turn = 0;

  const chosen = (): Machine | null => known.gpus.has(gpu.value.trim()) && known.cpus.has(cpu.value.trim())
    ? { gpu: gpu.value.trim(), cpu: cpu.value.trim(), ...(ram.value ? { ram_gb: Number(ram.value) } : {}) } : null;
  const check = (): void => { go.disabled = !chosen() || !getState().lastChoice; };

  function draw(): void {
    const me = getState().lastChoice;
    mine.replaceChildren(me ? el("bdi", "", `${me.gpu} · ${me.cpu}${me.ram_gb ? ` · ${me.ram_gb} GB` : ""}`) : t("cmp.first"));
    check();
    const catalog = getState().catalog;
    if (!b || !machine || catalog.status !== "ready" || !me) {
      if (!b) rows.replaceChildren();
      message.textContent = me ? t("cmp.idle") : "";
      return;
    }
    const other = new Map(b.map((card) => [card.game_key, card]));
    message.textContent = t("cmp.settings", { r: me.resolution, s: t(`level.${me.setting}`) });
    rows.replaceChildren(...catalog.data.cards.filter((a) => a.fps_low !== null && other.has(a.game_key))
      .map((a, i) => row(a, other.get(a.game_key)!, Math.min(i, 8))));
  }

  async function run(): Promise<void> {
    const me = getState().lastChoice;
    if (!machine || !me) return;
    const mineTurn = ++turn;
    go.setAttribute("aria-busy", "true");
    rows.replaceChildren(...Array.from({ length: 4 }, () => el("li", "skeleton skeleton--duel")));
    try {
      const { game: _game, ram_gb: _ram, ...rest } = me satisfies PredictRequest;
      const answer = await getCatalog({ ...rest, ...machine });
      if (mineTurn !== turn) return;
      b = answer.cards;
      writeLink(me, machine);
      draw();
    } catch {
      if (mineTurn !== turn) return;
      b = null;
      draw();
      notify("fail", t("catalog.error"));
    } finally {
      if (mineTurn === turn) go.setAttribute("aria-busy", "false");
    }
  }

  const set = (m: Machine): void => {
    gpu.value = m.gpu;
    cpu.value = m.cpu;
    ram.value = m.ram_gb ? String(m.ram_gb) : "";
    check();
  };
  const form = byId<HTMLFormElement>("cmp-form");
  form.addEventListener("input", check);
  form.addEventListener("pick", check);
  form.addEventListener("submit", (event) => { event.preventDefault(); machine = chosen(); void run(); });
  mountPresets(byId("cmp-presets"), set);
  // a new check of laptop A repeats the comparison with its settings
  watch((s) => s.lastChoice, () => { b = null; draw(); if (machine) void run(); });
  watch((s) => s.catalog, draw);
  onLang(draw);

  return {
    fill(gpus, cpus) {
      known = { gpus: new Set(gpus), cpus: new Set(cpus) };
      pickGpu.fill(gpus);
      pickCpu.fill(cpus);
      check();
    },
    start(m) { set(m); machine = chosen(); },
    other: () => machine,
  };
}
