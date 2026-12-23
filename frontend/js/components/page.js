// What every page shares: language, links that carry the laptop, messages and explained words.
import { mountLanguage } from "../i18n.js";
import { carryChoice } from "../share.js";
import { byId } from "../utils/dom.js";
import { mountTerms } from "./term.js";
import { mountToasts } from "./toast.js";
export function mountPage() {
    carryChoice();
    mountLanguage(byId("lang"));
    mountToasts();
    mountTerms();
}
