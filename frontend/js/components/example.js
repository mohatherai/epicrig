// The glass panel in the hero: a real answer of the API for one common laptop, clearly marked as an example.
import { getCatalog } from "../api.js";
import { onLang, t } from "../i18n.js";
import { byId, el } from "../utils/dom.js";
import { fpsRange, scaleMax } from "../utils/format.js";
import { PRESETS } from "./presets.js";
import { likelyBand, rangeBar } from "./rangeBar.js";
const SHOWN = 3;
export function mountExample() {
    const box = byId("example");
    const machine = PRESETS[3];
    let cards = [];
    const draw = () => {
        if (cards.length === 0)
            return;
        const max = scaleMax(Math.max(...cards.map((c) => c.fps_high)));
        const title = el("p", "example__title", `${t("example.title")} `);
        title.append(el("bdi", "", machine.short), " · 720p");
        const list = el("ul", "example__list");
        list.append(...cards.map((c) => {
            const item = el("li");
            const name = el("span", "", c.display_name), fps = el("strong", "", fpsRange(c.fps_low, c.fps_high));
            name.dir = "auto";
            fps.dir = "ltr";
            item.append(name, fps, rangeBar(c.fps_low, c.fps_mid, c.fps_high, max, likelyBand(c)));
            return item;
        }));
        box.replaceChildren(title, list, el("p", "fine", t("example.fine")));
        box.hidden = false;
    };
    getCatalog({ gpu: machine.gpu, cpu: machine.cpu, resolution: 720, setting: "low" })
        .then((answer) => { cards = answer.cards.filter((c) => c.fps_low !== null).slice(0, SHOWN); draw(); })
        .catch(() => undefined); // an extra: without it the hero is complete
    onLang(draw);
}
