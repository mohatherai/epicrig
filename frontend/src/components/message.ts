// A sentence in place of content that did not arrive, with a way forward.
import { setServerText, t } from "../i18n.js";
import { el } from "../utils/dom.js";

export function failure(message: string, onRetry: () => void): HTMLElement {
  const box = el("div", "callout callout--warn stack"), text = el("p"), again = el("button", "btn");
  box.setAttribute("role", "alert");
  setServerText(text, message);
  again.type = "button";
  again.append(el("span", "", t("retry")));
  again.addEventListener("click", onRetry);
  const line = el("p");
  line.append(again);
  box.append(text, line);
  return box;
}
