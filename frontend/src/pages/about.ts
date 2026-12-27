// About us: live numbers, a saying that lights up while it is read, the three steps with real parts of the site, and the verdicts.
import { API, request } from "../api.js";
import { verdictBadge } from "../components/badge.js";
import { gauge } from "../components/gauge.js";
import { rungs } from "../components/gameSheet.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { onSight, reveal, tween } from "../motion/move.js";
import type { Given, Verdict } from "../types.js";
import { byId, el, ltr } from "../utils/dom.js";

const VERDICTS: Verdict[] = ["smooth", "playable", "borderline", "unknown", "poor"], list = byId("legend");
/** The example of the Check page; tests/test_backend.py checks that the site really answers this. */
const EXAMPLE = { fps_low: 43, fps_high: 96, fps_likely: null, verdict: "playable" } as Given, PARTS = [["form.gpu", "GeForce GTX 1650"], ["form.cpu", "Core i7-9750H"], ["form.ram", "16 GB"]] as const;
mountShell();

// ---- how much stands behind the site, counted now
const FIGURES = [["games", "count", "us.n1"], ["gpus?limit=1", "total", "us.n2"], ["cpus?limit=1", "total", "us.n3"], ["requirements?limit=1", "total", "us.n4"]] as const;
let counted: number[] = [];
function drawFigures(play: boolean): void {
  byId("figures").replaceChildren(...counted.map((n, i) => {
    const box = el("div"), number = ltr(n.toLocaleString("en-US"), "strong"), value = el("dd");
    value.append(number);
    box.append(el("dt", "", t(FIGURES[i]![2])), value);
    if (play) onSight(box, () => tween(0, n, (x) => { number.textContent = Math.round(x).toLocaleString("en-US"); }));
    return box;
  }));
}
void Promise.all(FIGURES.map(([path, name]) => request<Record<string, number>>(`${API}/${path}`, undefined, "").then((answer) => answer[name] ?? 0))).then((all) => {
  counted = all;
  drawFigures(true);
  byId("figures").hidden = false;
}).catch(() => undefined);                                 // without the numbers the page still says everything

function draw(): void {
  // every word lights up as it is reached (styles/pages.css); without that all of them are bright
  byId("saying").replaceChildren(...t("us.say").split(" ").flatMap((word) => [el("span", "", word), " "]));
  const chosen = el("dl", "picks"), dial = gauge(EXAMPLE), end = el("div", "stack");
  chosen.append(...PARTS.map(([key, name]) => { const row = el("div"); row.append(el("dt", "", t(key)), ltr(name, "strong")); const value = el("dd"); value.append(row.lastChild!); row.append(value); return row; }));
  end.append(verdictBadge("playable"), rungs(EXAMPLE));
  byId("show-1").replaceChildren(chosen);
  byId("show-2").replaceChildren(dial);
  byId("show-3").replaceChildren(end);
  list.replaceChildren(...VERDICTS.map((verdict) => {
    const item = el("li");
    item.append(verdictBadge(verdict, true), el("span", "", t(`legend.${verdict}.p`)));
    return item;
  }));
}
draw();
reveal(list.children);
onLang(() => { draw(); drawFigures(false); });
