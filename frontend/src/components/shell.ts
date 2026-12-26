// What every page shares: header, menu, language, motion mode, messages, explained words.
import { mountLanguage, onLang, t } from "../i18n.js";
import { mountPointer, reveal } from "../motion/move.js";
import { mountPress } from "../motion/press.js";
import { mountPrefs } from "../motion/prefs.js";
import { mountScene } from "../scene/mount.js";
import { carryChoice } from "../share.js";
import { byId, setVars } from "../utils/dom.js";
import { mountTerms } from "./term.js";
import { mountToasts } from "./toast.js";

/** One light under the menu's links: it stands under the page we are on and slides to the link that is pointed at. */
function mountSpot(): void {
  const nav = document.querySelector<HTMLElement>(".nav"), spot = nav?.querySelector<HTMLElement>(".nav__spot");
  if (!nav || !spot) return;
  const rest = (): HTMLElement | null => nav.querySelector("[aria-current]");
  const go = (link: HTMLElement | null): void => {
    spot.classList.toggle("is-on", !!link);
    if (link) setVars(spot, { "--at": `${link.offsetLeft}px`, "--w": `${link.offsetWidth}px` });
  };
  nav.addEventListener("pointerover", (event) => go((event.target as Element).closest("a") ?? rest()));
  nav.addEventListener("pointerleave", () => go(rest()));
  nav.addEventListener("focusin", (event) => go((event.target as Element).closest("a")));
  nav.addEventListener("focusout", () => go(rest()));
  new ResizeObserver(() => go(rest())).observe(nav);       // also when the font arrives or the language changes
}

/** The search opens with its button, with Ctrl+K and with "/". Its code comes with the first use. */
function mountFind(): void {
  const open = (): void => { void import("./finder.js").then(({ openFinder }) => openFinder()).catch(() => undefined); };
  document.querySelectorAll("[data-find]").forEach((button) => button.addEventListener("click", open));
  document.addEventListener("keydown", (event) => {
    const typing = (event.target as Element).closest?.("input, textarea, select, [contenteditable]");
    if (((event.ctrlKey || event.metaKey) && event.code === "KeyK") || (event.key === "/" && !typing && !event.ctrlKey && !event.altKey)) {
      event.preventDefault();
      if (!document.querySelector("dialog[open]")) open();
    }
  });
}

function mountHeader(): void {
  const bar = byId("bar"), here = byId("here"), menu = byId<HTMLDialogElement>("menu");
  let last = scrollY;
  const follow = (): void => {
    const y = Math.max(0, scrollY);
    bar.classList.toggle("is-small", y > 40);
    if (Math.abs(y - last) > 6) { bar.classList.toggle("is-away", y > last && y > 240); last = y; }
  };
  addEventListener("scroll", follow, { passive: true });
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
  mountPress();
  mountSpot();
  mountFind();
  mountScene();
  reveal(document.querySelectorAll("[data-reveal], .section:not(.top) > .wrap > .head > *, .foot__in > *"));
}
