// Run after tsc (npm run build). Four jobs:
//  1. Bundle the stylesheets in styles/ into the one file style.css (comments and extra spaces removed).
//  2. Turn docs/MEASUREMENT_PROTOCOL.md into protocol.html and copy the empty CSV table, so the site can link both.
//  3. Put the shared parts (partials/: head, header, footer, laptop fields) into every page.
//  4. Give every built file a version taken from its content and write those versions into the pages, so a
//     browser never mixes a new page with an old cached module. Each page lists only the modules it uses.
import { createHash } from "node:crypto";
import { copyFileSync, readFileSync, writeFileSync } from "node:fs";
import { join, posix } from "node:path";

const root = join(import.meta.dirname, "..");
const version = (file) => createHash("sha1").update(readFileSync(file)).digest("hex").slice(0, 8);

// ---- 1. CSS: tokens first, so every later file can use them ----
const ORDER = ["tokens", "base", "components", "layout", "pages"];
const minify = (css) => css
  .replace(/\/\*[\s\S]*?\*\//g, "")
  .replace(/\s+/g, " ")
  .replace(/\s*([{};,>])\s*/g, "$1")
  .replace(/;}/g, "}")
  .trim();
const bundle = ORDER.map((name) => minify(readFileSync(join(root, "styles", `${name}.css`), "utf8"))).join("\n");
writeFileSync(join(root, "style.css"), bundle + "\n");

// ---- 2. the measurement guide ----
const text = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;")
  .replace(/`([^`]+)`/g, '<code dir="ltr">$1</code>').replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
  .replace(/\[([^\]]+)\]\((https:[^)\s]+)\)/g, '<a href="$2" rel="noopener">$1</a>');
// only what that file uses: headings, lists and paragraphs, one block per empty line
const blocks = (md) => md.trim().split(/\r?\n\s*\r?\n/).map((block) => {
  const lines = block.split(/\r?\n/), heading = /^(#+) (.*)$/.exec(lines[0]);
  if (heading) return `<h${heading[1].length}>${text(heading[2])}</h${heading[1].length}>`;
  const list = /^(-|\d+\.) /.exec(lines[0]);
  if (!list) return `<p>${text(lines.join(" "))}</p>`;
  const tag = list[1] === "-" ? "ul" : "ol";
  return `<${tag}>${lines.map((line) => `<li>${text(line.replace(/^(-|\d+\.) /, ""))}</li>`).join("")}</${tag}>`;
}).join("\n");
const [english, arabic] = readFileSync(join(root, "../docs/MEASUREMENT_PROTOCOL.md"), "utf8").split(/^---$/m);
writeFileSync(join(root, "protocol.html"), `<!doctype html>
<!-- Made by scripts/build.mjs from docs/MEASUREMENT_PROTOCOL.md: change that file, not this one. -->
<html lang="en" dir="ltr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title data-i18n="page.guide">How to measure FPS — EpicRig</title>
  <meta name="description" content="How to measure the FPS of a game on your laptop with a free tool, and write the results down for EpicRig.">
  <!-- build:head --><!-- /build:head -->
  <link rel="stylesheet" href="style.css">
  <!-- build:modules --><!-- /build:modules -->
</head>
<body>
  <a class="skip-link" href="#main" data-i18n="skip.main">Skip to the content</a>

  <!-- build:header --><!-- /build:header -->

  <main id="main" class="wrap guide section">
    <article lang="en" dir="ltr">${blocks(english)}</article>
    <article lang="ar" dir="rtl">${blocks(arabic)}</article>
    <aside class="card stack">
      <p data-i18n="give.note">The site cannot receive files yet. Keep your file and hand it to the project team.</p>
      <p><a class="btn btn--primary" href="assets/measurement-template.csv" download data-i18n="give.table">Get the table (CSV)</a></p>
    </aside>
  </main>

  <!-- build:footer --><!-- /build:footer -->

  <script type="module" src="js/guide.js"></script>
</body>
</html>
`);
copyFileSync(join(root, "../data/measurements/template.csv"), join(root, "assets/measurement-template.csv"));

// ---- 3 and 4. the pages ----
// page: its entry module
const PAGES = { "index.html": "main", "compare.html": "compare", "games.html": "games", "about.html": "about", "protocol.html": "guide" };
const partial = (name) => readFileSync(join(root, "partials", `${name}.html`), "utf8").trim();

/** The modules an entry needs. Ones loaded later with import() are in `all` but not in `first`. */
function modules(entry) {
  const all = new Set(), first = new Set();
  const visit = (url, now) => {
    if (now ? first.has(url) : all.has(url)) return;
    all.add(url);
    if (now) first.add(url);
    const code = readFileSync(join(root, url), "utf8");
    for (const [, path] of code.matchAll(/^(?:import|export)[^;]*?["'](\.[^"']+)["'];/gm)) visit(posix.join(posix.dirname(url), path), now);
    for (const [, path] of code.matchAll(/\bimport\(["'](\.[^"']+)["']\)/g)) visit(posix.join(posix.dirname(url), path), false);
  };
  visit(entry, true);
  return { all: [...all].sort(), first: [...first].sort() };
}
const versioned = (url) => `${url}?v=${version(join(root, url))}`;

for (const [page, name] of Object.entries(PAGES)) {
  const path = join(root, page), entry = `js/${name}.js`, { all, first } = modules(entry);
  let html = readFileSync(path, "utf8");
  const replace = (pattern, text) => {
    if (!pattern.test(html)) throw new Error(`${page} has nothing matching ${pattern}`);
    html = html.replace(pattern, () => text);
  };
  const fill = (slot, text) =>
    replace(new RegExp(`<!-- build:${slot} -->[\\s\\S]*?<!-- /build:${slot} -->`), `<!-- build:${slot} -->\n${text}\n  <!-- /build:${slot} -->`);
  const here = `<a href="${page === "index.html" ? "./" : page}" data-i18n`;
  fill("head", `  ${partial("head")}`);
  fill("header", `  ${partial("header").replace(here, here.replace(" data-i18n", ` aria-current="page" data-i18n`))}`);
  // the laptop fields are written once; {n} is "" for the first laptop on a page and "2" for the second
  for (const [, slot, name, n] of html.matchAll(/<!-- build:((machine|ram)(2?)) -->/g)) fill(slot, `            ${partial(name).replaceAll("{n}", n)}`);
  fill("footer", `  ${partial("footer")}`);
  const imports = Object.fromEntries(all.filter((url) => url !== entry).map((url) => [`./${url}`, `./${versioned(url)}`]));
  // the import map must stay above the preloads
  fill("modules", [`  <script type="importmap">${JSON.stringify({ imports })}</script>`,
    ...first.map((url) => `  <link rel="modulepreload" href="${versioned(url)}">`)].join("\n"));
  replace(/href="style\.css[^"]*"/, `href="${versioned("style.css")}"`);
  replace(new RegExp(`src="js/${name}\\.js[^"]*"`), `src="${versioned(entry)}"`);
  writeFileSync(path, html);
  console.log(`${page}: ${all.length} modules, ${first.length} loaded at once`);
}
