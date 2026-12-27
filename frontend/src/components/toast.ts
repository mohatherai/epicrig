// Short messages in the corner. A failure is announced as an alert, everything else politely.
import { t } from "../i18n.js";
import { icon } from "../icons.js";
import { watch } from "../state.js";
import type { ToastMessage } from "../types.js";
import { byId, el } from "../utils/dom.js";

const SHOW_MS = 6000;
const MAX_VISIBLE = 3;

function createToast({ tone, message }: ToastMessage): HTMLElement {
  const toast = el("div", "toast");
  toast.dataset.tone = tone;
  toast.setAttribute("role", tone === "fail" ? "alert" : "status");
  const close = el("button", "toast__close", "×");
  close.type = "button";
  close.setAttribute("aria-label", t("toast.close"));
  const leave = (): void => { toast.classList.add("is-out"); window.setTimeout(() => toast.remove(), 260); };
  close.addEventListener("click", leave);
  toast.append(icon(tone), el("span", "", message), close);
  window.setTimeout(leave, SHOW_MS);
  return toast;
}

export function mountToasts(): void {
  const region = byId("toasts");
  watch((s) => s.toast, (toast) => {
    if (!toast) return;
    region.append(createToast(toast));
    while (region.children.length > MAX_VISIBLE) region.firstElementChild?.remove();
  });
}
