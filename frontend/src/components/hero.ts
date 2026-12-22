// Page chrome: marks the navigation link of the section on screen, reveals cards as they scroll into view,
// and loads the 3D hero object only when it is worth loading.
import { prefersReducedMotion } from "../utils/motion.js";

/** The 3D code is fetched after the page is usable, and not at all for reduced motion or data saving. */
function loadHeroObject(): void {
  const stage = document.getElementById("stage");
  const view = document.getElementById("stage-view");
  const saveData = (navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData;
  if (!stage || !view || prefersReducedMotion() || saveData || !("ResizeObserver" in window)) return;
  const load = (): void => {
    import("./hero3d.js")
      .then(({ mountHero3d }) => mountHero3d(view, stage))
      .catch(() => undefined);                    // the still image is already there
  };
  const whenIdle = (): void => {
    if ("requestIdleCallback" in window) window.requestIdleCallback(load, { timeout: 1500 });
    else setTimeout(load, 200);
  };
  if (document.readyState === "complete") whenIdle();
  else window.addEventListener("load", whenIdle, { once: true });
}

function reveal(): void {
  if (prefersReducedMotion()) return;
  document.documentElement.classList.add("reveals");
  const seen = new IntersectionObserver((entries) => {
    entries.filter((e) => e.isIntersecting).forEach((e) => { e.target.classList.add("is-in"); seen.unobserve(e.target); });
  }, { rootMargin: "0px 0px -10% 0px" });
  document.querySelectorAll("[data-reveal]").forEach((node) => seen.observe(node));
}

/** A soft light under the pointer on cards. Mouse only; touch screens never pay for it. */
function pointerLight(): void {
  if (prefersReducedMotion() || !window.matchMedia("(hover: hover)").matches) return;
  document.addEventListener("pointermove", (event) => {
    const card = event.target instanceof Element ? event.target.closest<HTMLElement>(".card--lift") : null;
    if (!card) return;
    const box = card.getBoundingClientRect();
    card.style.setProperty("--px", `${event.clientX - box.left}px`);
    card.style.setProperty("--py", `${event.clientY - box.top}px`);
  }, { passive: true });
}

/** Gliding over thousands of pixels takes seconds: far links jump, near ones glide. The browser still does the rest. */
function farLinksJump(): void {
  document.addEventListener("click", (event) => {
    const link = event.target instanceof Element ? event.target.closest<HTMLAnchorElement>("a[href^='#']") : null;
    const target = link && document.getElementById(link.hash.slice(1));
    if (!target || Math.abs(target.getBoundingClientRect().top) < 2 * window.innerHeight) return;
    window.setTimeout(() => target.scrollIntoView({ behavior: "instant" }));      // after the browser set the address and focus
  });
}

export function mountHero(): void {
  loadHeroObject();
  farLinksJump();
  pointerLight();
  if (!("IntersectionObserver" in window)) return;
  reveal();

  const links = new Map<string, HTMLAnchorElement>();
  document.querySelectorAll<HTMLAnchorElement>(".topnav a[href^='#']").forEach((link) => {
    links.set(link.hash.slice(1), link);
  });
  const sections = new IntersectionObserver(
    (entries) => entries.filter((e) => e.isIntersecting).forEach((e) => {
      links.forEach((link, id) => {
        if (id === e.target.id) link.setAttribute("aria-current", "true");
        else link.removeAttribute("aria-current");
        link.classList.toggle("is-current", id === e.target.id);
      });
    }),
    { rootMargin: "-45% 0px -50% 0px" },          // the thin band in the middle of the window
  );
  document.querySelectorAll("main section[id]").forEach((section) => sections.observe(section));
}
