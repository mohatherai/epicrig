// Two languages. Page texts are already in the HTML in both (CSS shows one); scripts ask t() for the rest.
import { TEXT } from "./text.js";
import { PART_WORDS, PATTERNS, REASONS, SERVER } from "./text.server.js";

export type Lang = "en" | "ar";
const KEY = "epicrig-lang";
const root = document.documentElement;
let lang: Lang = root.lang === "ar" ? "ar" : "en";       // set before the first paint by partials/head.html
const listeners: (() => void)[] = [];

export const getLang = (): Lang => lang;

export function t(key: string, vars: Record<string, string | number> = {}): string {
  let text = TEXT[key]?.[lang === "ar" ? 1 : 0] ?? key;
  for (const [name, value] of Object.entries(vars)) text = text.replace(`{${name}}`, String(value));
  return text;
}

/** A server sentence in the page's language, or null when we have no translation for it. */
function translate(sentence: string): string | null {
  if (lang === "en") return sentence;
  const exact = SERVER.find(([en]) => en === sentence);
  if (exact) return exact[1];
  for (const [pattern, arabic] of PATTERNS) if (pattern.test(sentence)) return sentence.replace(pattern, arabic);
  const reason = REASONS.find(([en]) => sentence.startsWith(en));
  if (!reason) return null;
  return `${reason[1]}${sentence.slice(reason[0].length, -1).split(", ").map((part) => PART_WORDS[part] ?? part).join("، ")}.`;
}

/** Put a server sentence into a node; an untranslated one is marked as English so it reads left to right. */
export function setServerText(node: HTMLElement, sentence: string): void {
  const translated = translate(sentence);
  node.textContent = translated ?? sentence;
  if (translated === null) { node.lang = "en"; node.dir = "ltr"; }
}

export function serverList(list: HTMLElement, sentences: string[]): void {
  list.replaceChildren(...sentences.map((sentence) => {
    const item = document.createElement("li");
    setServerText(item, sentence);
    return item;
  }));
}

function apply(): void {
  root.lang = lang;
  root.dir = lang === "ar" ? "rtl" : "ltr";
  const title = document.querySelector("title")!;
  title.dataset.en ??= title.textContent ?? "";
  document.title = (lang === "ar" ? title.dataset.ar : title.dataset.en) ?? "";
  document.querySelectorAll<HTMLElement>("[data-label]").forEach((node) => node.setAttribute("aria-label", t(node.dataset.label!)));
}

export const onLang = (listener: () => void): void => { listeners.push(listener); };

export function mountLanguage(): void {
  apply();
  document.querySelectorAll<HTMLElement>("[data-lang]").forEach((button) => button.addEventListener("click", () => {
    lang = lang === "en" ? "ar" : "en";
    try { localStorage.setItem(KEY, lang); } catch { /* private mode: the choice lasts for this visit */ }
    apply();
    listeners.forEach((listener) => listener());
  }));
}
