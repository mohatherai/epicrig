// What the account forms share: marked empty fields, one line for the problem, and a button that waits.
import { userMessage } from "../api.js";
import { setServerText, t } from "../i18n.js";
import { byId, el } from "../utils/dom.js";
import { changePassword, isSignedOut } from "./api.js";
import { notify } from "../state.js";

/** A problem the page finds itself, before anything is sent. The text is a key of text.ts. */
export class Wrong extends Error {}

export const value = (id: string): string => byId<HTMLInputElement>(id).value.trim();

const latin = (text: string): string => text.replace(/[\u0660-\u0669]/g, (c) => String(c.charCodeAt(0) - 0x660));

/** A field that may stay empty: null then. Outside the limits it is a problem. */
export function optional(input: HTMLInputElement, least: number, most: number, decimals = false): number | null {
  const plain = latin(input.value).trim().replace("\u066B", ".");
  if (!plain) return null;
  const ok = (decimals ? /^\d{1,3}(\.\d{1,2})?$/ : /^\d{1,6}$/).test(plain) && Number(plain) >= least && Number(plain) <= most;
  mark(input, !ok);
  if (!ok) throw new Wrong("la.badNumber");
  return Number(plain);
}

/** "25,000" or Arabic digits -> 25000; anything unclear is a problem, never a guess. */
export function dinars(input: HTMLInputElement): number {
  const plain = latin(input.value).replace(/[,\u060C\u066C\s]/g, "");
  const ok = /^[1-9]\d{0,9}$/.test(plain);
  mark(input, !ok);
  if (!ok) throw new Wrong("ac.number");
  return Number(plain);
}

export function mark(input: HTMLElement, wrong: boolean): void {
  if (wrong) input.setAttribute("aria-invalid", "true"); else input.removeAttribute("aria-invalid");
}

/** Run a change that a button started; its problem goes into `problem`. */
export async function attempt(button: HTMLButtonElement, problem: HTMLElement, action: () => Promise<void>): Promise<void> {
  if (button.getAttribute("aria-busy") === "true") return;
  problem.hidden = true;
  button.setAttribute("aria-busy", "true");
  try {
    await action();
  } catch (err) {
    if (isSignedOut(err)) { location.replace("login.html"); return; }
    problem.removeAttribute("lang");
    problem.removeAttribute("dir");
    if (err instanceof Wrong) problem.textContent = t(err.message); else setServerText(problem, userMessage(err));
    problem.hidden = false;
  } finally {
    button.removeAttribute("aria-busy");
  }
}

/** The form's own <button type=submit> and its .problem line are used. */
export function onSubmit(form: HTMLFormElement, action: () => Promise<void>): void {
  const button = form.querySelector<HTMLButtonElement>("button[type=submit]")!, problem = form.querySelector<HTMLElement>(".problem")!;
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    void attempt(button, problem, async () => {
      const empty = [...form.querySelectorAll<HTMLInputElement>("[required]")].filter((input) => {
        const wrong = !input.closest("[hidden]") && (input.type === "checkbox" ? !input.checked : !input.value.trim());
        mark(input, wrong);
        return wrong;
      });
      if (empty[0]) { empty[0].focus(); throw new Wrong(empty[0].type === "checkbox" ? "jo.box" : "ac.fill"); }
      await action();
    });
  });
  form.addEventListener("input", (event) => mark(event.target as HTMLElement, false));
}

/** Password fields with a box to see what was typed. */
export function mountShow(box: HTMLInputElement, ...inputs: string[]): void {
  box.addEventListener("change", () => inputs.forEach((id) => { byId<HTMLInputElement>(id).type = box.checked ? "text" : "password"; }));
}

/** partials/password.html, on the shop's page and on the admin's. */
export function mountPassword(): void {
  const form = byId<HTMLFormElement>("password-form");
  onSubmit(form, async () => {
    const next = byId<HTMLInputElement>("pw-new").value;
    if (next !== byId<HTMLInputElement>("pw-again").value) throw new Wrong("ac.differ");
    await changePassword(byId<HTMLInputElement>("pw-current").value, next);
    form.reset();
    notify("good", t("sh.changed"));
  });
}

/** Steps that take something away are asked about once: what will happen, then one deliberate press. True when the person agrees. */
export function sure(key: string, name: string): Promise<boolean> {
  return new Promise((answer) => {
    const box = el("dialog", "sure"), title = el("h2"), actions = el("div", "actions"), what = t(key);
    title.id = "sure-t";
    title.append(what, ": ", el("bdi", "", name));
    box.setAttribute("role", "alertdialog");
    box.setAttribute("aria-labelledby", title.id);
    const no = button("sure.no", () => box.close()), yes = button(key, () => { box.returnValue = "yes"; box.close("yes"); }, true);
    actions.append(yes, no);
    box.append(title, el("p", "", t(`sure.${key}`)), actions);
    box.addEventListener("click", (event) => { if (event.target === box) box.close(); });
    box.addEventListener("close", () => { answer(box.returnValue === "yes"); setTimeout(() => box.remove(), 400); });
    document.body.append(box);
    box.showModal();
    no.focus();
  });
}

/** A button with its own line for a problem; both go into `box`. name: what is lost, so the step is asked about first. */
export function pressing(box: HTMLElement, key: string, act: () => Promise<void>, main = false, name?: string): void {
  const problem = el("p", "problem");
  problem.setAttribute("role", "alert");
  problem.hidden = true;
  const press: HTMLButtonElement = button(key, () => void (async () => { if (name === undefined || await sure(key, name)) await attempt(press, problem, act); })(), main);
  box.append(press, problem);
}

export const button = (key: string, act: () => void, main = false): HTMLButtonElement => {
  const node = el("button", main ? "btn btn--main" : "btn");
  node.type = "button";
  node.append(el("span", "", t(key)));
  node.addEventListener("click", act);
  return node;
};
