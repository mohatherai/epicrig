// Run after tsc (npm run build). Two jobs:
//  1. Bundle the stylesheets in styles/ into the one file style.css (comments and extra spaces removed).
//  2. Give every built file a version taken from its content and write those versions into index.html,
//     so a browser never mixes a new main.js with an old cached module. Also lists the modules for preloading.
import { createHash } from "node:crypto";
import { readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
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
const preload = ["./js/main.js", ...Object.keys(imports)].map((url) => `  <link rel="modulepreload" href="${versioned(url).slice(2)}">`).join("\n");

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
