// Top bar and hero: mark the navigation link of the section on screen, and pause the hero's endless
// animations while the hero is out of view (saves battery and frames).
const CURRENT = "is-current";

export function mountHero(): void {
  if (!("IntersectionObserver" in window)) return;
  const hero = document.getElementById("top");
  if (hero) {
    new IntersectionObserver(
      ([entry]) => hero.classList.toggle("is-offscreen", !entry?.isIntersecting),
    ).observe(hero);
  }

  const links = new Map<string, HTMLAnchorElement>();
  document.querySelectorAll<HTMLAnchorElement>(".topnav a[href^='#']").forEach((link) => {
    links.set(link.hash.slice(1), link);
  });
  const mark = (id: string): void => {
    links.forEach((link, linkId) => {
      if (linkId === id) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
      link.classList.toggle(CURRENT, linkId === id);
    });
  };
  const sections = new IntersectionObserver(
    (entries) => entries.filter((e) => e.isIntersecting).forEach((e) => mark(e.target.id)),
    { rootMargin: "-45% 0px -50% 0px" },              // the thin band in the middle of the window
  );
  links.forEach((_, id) => {
    const section = document.getElementById(id);
    if (section) sections.observe(section);
  });
}
