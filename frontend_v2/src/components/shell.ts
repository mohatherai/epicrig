// What every page shares: header, menu, language, motion mode, messages, explained words.
import { mountLanguage, onLang, t } from "../i18n.js";
import { mountPointer, reveal } from "../motion/move.js";
import { mountPrefs } from "../motion/prefs.js";
import { carryChoice } from "../share.js";
import { byId } from "../utils/dom.js";
import { mountTerms } from "./term.js";
import { mountToasts } from "./toast.js";

function mountHeader(): void {
  const bar = byId("bar"), here = byId("here"), menu = byId<HTMLDialogElement>("menu");
  let last = scrollY, waiting = false;
  const follow = (): void => {
    waiting = false;
    const y = Math.max(0, scrollY);
    bar.classList.toggle("is-small", y > 40);
    if (Math.abs(y - last) > 6) { bar.classList.toggle("is-away", y > last && y > 240); last = y; }
  };
  addEventListener("scroll", () => { if (!waiting) { waiting = true; requestAnimationFrame(follow); } }, { passive: true });
  bar.addEventListener("focusin", () => bar.classList.remove("is-away"));
  follow();

  let current = "";
  const draw = (): void => { here.textContent = current ? t(current) : ""; here.hidden = !current; };
  const spy = new IntersectionObserver((entries) => {
    for (const { isIntersecting, target } of entries) if (isIntersecting) current = (target as HTMLElement).dataset.section ?? "";
    draw();
  }, { rootMargin: "-45% 0px -50% 0px" });
  document.querySelectorAll("[data-section]").forEach((node) => spy.observe(node));
  onLang(draw);

  byId("menu-open").addEventListener("click", () => menu.showModal());
  byId("menu-close").addEventListener("click", () => menu.close());
  menu.addEventListener("click", (event) => { if (event.target === menu) menu.close(); });
}

export function mountShell(): void {
  carryChoice();
  mountLanguage();
  mountPrefs();
  mountHeader();
  mountToasts();
  mountTerms();
  mountPointer();
  reveal(document.querySelectorAll("[data-reveal]"));
}
