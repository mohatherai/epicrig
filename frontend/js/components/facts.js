// The evidence behind a range, in the same words everywhere: full range, middle, confidence, samples.
import { t } from "../i18n.js";
import { el, ltr } from "../utils/dom.js";
import { fpsRange } from "../utils/format.js";
import { term } from "./term.js";
export function facts(r) {
    const list = el("dl", "facts");
    const row = (name, value) => {
        const pair = el("div"), title = el("dt"), text = el("dd");
        title.append(name);
        text.append(value);
        pair.append(title, text);
        list.append(pair);
    };
    row(term("range", t("range.full")), ltr(`${fpsRange(r.fps_low, r.fps_high)} FPS`));
    row(t("range.mid"), ltr(`${r.fps_mid} FPS`));
    row(term("confidence"), t(`conf.${r.confidence}`));
    row(term("samples"), r.sample_count === null || r.game_sample_count === null
        ? t("samples.none") : t("samples.full", { m: r.game_sample_count, n: r.sample_count }));
    return list;
}
