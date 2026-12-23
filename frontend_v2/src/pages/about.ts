// About: plain text, plus the verdicts drawn with the real badges.
import { verdictBadge } from "../components/badge.js";
import { mountShell } from "../components/shell.js";
import { onLang, t } from "../i18n.js";
import { reveal } from "../motion/move.js";
import type { Verdict } from "../types.js";
import { byId, el } from "../utils/dom.js";

const VERDICTS: Verdict[] = ["smooth", "playable", "borderline", "unknown", "poor"], list = byId("legend");
mountShell();
const draw = (): void => list.replaceChildren(...VERDICTS.map((verdict) => {
  const item = el("li");
  item.append(verdictBadge(verdict, true), el("span", "", t(`legend.${verdict}.p`)));
  return item;
}));
draw();
reveal(list.children);
onLang(draw);
