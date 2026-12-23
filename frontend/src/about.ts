// About page (about.html): plain text, plus the list of verdicts drawn with the real badges.
import { verdictBadge } from "./components/badge.js";
import { mountPage } from "./components/page.js";
import { onLang, t } from "./i18n.js";
import type { Verdict } from "./types.js";
import { byId, el } from "./utils/dom.js";

const VERDICTS: Verdict[] = ["smooth", "playable", "borderline", "unknown", "poor"];

mountPage();
const draw = (): void => byId("legend").replaceChildren(...VERDICTS.map((verdict) => {
  const item = el("li");
  item.append(verdictBadge(verdict, true), el("span", "", t(`legend.${verdict}.p`)));
  return item;
}));
draw();
onLang(draw);
