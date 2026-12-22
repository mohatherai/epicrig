// Run after tsc (npm run build). Three jobs:
//  1. Bundle the stylesheets in styles/ into the one file style.css (comments and extra spaces removed).
//  2. Give every built file a version taken from its content and write those versions into index.html,
//     so a browser never mixes a new main.js with an old cached module. Also lists the modules for preloading.
//  3. Turn docs/MEASUREMENT_PROTOCOL.md into protocol.html and copy the empty CSV table, so the site can link both.
import { createHash } from "node:crypto";
import { copyFileSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { join, relative, sep } from "node:path";

const root = join(import.meta.dirname, "..");
const version = (file) => createHash("sha1").update(readFileSync(file)).digest("hex").slice(0, 8);

// ---- 1. CSS: tokens first, so every later file can use them ----
const ORDER = ["tokens", "base", "components", "layout", "sections", "motion"];
const minify = (css) => css
  .replace(/\/\*[\s\S]*?\*\//g, "")
  .replace(/\s+/g, " ")
  .replace(/\s*([{};,>])\s*/g, "$1")
  .replace(/;}/g, "}")
  .trim();
const bundle = ORDER.map((name) => minify(readFileSync(join(root, "styles", `${name}.css`), "utf8"))).join("\n");
writeFileSync(join(root, "style.css"), bundle + "\n");

// ---- 3. the measurement guide (before the versions: it uses style.css) ----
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
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EpicRig: how to measure FPS</title>
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="style.css?v=${version(join(root, "style.css"))}">
</head>
<body>
<main class="guide">
<p class="guide__links"><a href="./">EpicRig</a> <a href="#ar" lang="ar">العربية</a> <a href="assets/measurement-template.csv" download>CSV</a></p>
<article>${blocks(english)}</article>
<article id="ar" lang="ar" dir="rtl">${blocks(arabic)}</article>
</main>
</body>
</html>
`);
copyFileSync(join(root, "../data/measurements/template.csv"), join(root, "assets/measurement-template.csv"));

// ---- 2. versions in index.html ----
function modules(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? modules(path) : path.endsWith(".js") ? [path] : [];
  });
}
const urls = modules(join(root, "js")).map((file) => "./" + relative(root, file).split(sep).join("/")).sort();
const versioned = (url) => `${url}?v=${version(join(root, url))}`;
const imports = Object.fromEntries(urls.filter((url) => url !== "./js/main.js" && url !== "./js/types.js").map((url) => [url, versioned(url)]));
// the 3D hero is loaded on demand: it must not be preloaded
const preload = ["./js/main.js", ...Object.keys(imports).filter((url) => !url.endsWith("hero3d.js"))].map((url) => `  <link rel="modulepreload" href="${versioned(url).slice(2)}">`).join("\n");

const indexPath = join(root, "index.html");
let html = readFileSync(indexPath, "utf8");
const replace = (pattern, text) => {
  if (!pattern.test(html)) throw new Error(`index.html has nothing matching ${pattern}`);
  html = html.replace(pattern, text);
};
replace(/<script type="importmap">[\s\S]*?<\/script>/, `<script type="importmap">${JSON.stringify({ imports })}</script>`);
replace(/<!-- build:modulepreload -->[\s\S]*?<!-- \/build -->/, `<!-- build:modulepreload -->\n${preload}\n  <!-- /build -->`);
replace(/href="style\.css\?v=[^"]*"/, `href="style.css?v=${version(join(root, "style.css"))}"`);
replace(/src="js\/main\.js\?v=[^"]*"/, `src="js/main.js?v=${version(join(root, "js/main.js"))}"`);
writeFileSync(indexPath, html);
console.log(`style.css: ${ORDER.length} files bundled; stamped ${Object.keys(imports).length + 1} modules`);
