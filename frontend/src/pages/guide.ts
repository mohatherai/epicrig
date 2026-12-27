// Measuring guide: the text is built from docs/MEASUREMENT_PROTOCOL.md; this adds the list of its chapters.
import { mountShell } from "../components/shell.js";
import { getLang, onLang } from "../i18n.js";
import { byId, el } from "../utils/dom.js";

mountShell();
const toc = byId("toc");
const eye = new IntersectionObserver((entries) => {
  for (const { isIntersecting, target } of entries) if (isIntersecting) toc.querySelectorAll("a").forEach((a) =>
    a.hash === `#${target.id}` ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current"));
}, { rootMargin: "-15% 0px -75% 0px" });
function draw(): void {
  eye.disconnect();
  toc.replaceChildren(...Array.from(document.querySelectorAll<HTMLElement>(`article.${getLang()} h2`), (heading) => {
    const item = el("li"), link = el("a", "", heading.textContent ?? "");
    link.href = `#${heading.id}`;
    item.append(link);
    eye.observe(heading);
    return item;
  }));
}
draw();
onLang(draw);
