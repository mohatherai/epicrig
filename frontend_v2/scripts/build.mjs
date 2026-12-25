// npm run build: pages/ + partials/ + src/ + styles/ + public/ -> dist/ (the only folder the server shows).
//  {{key}}        both languages of a text (src/text*.ts); CSS shows the one in use, so Arabic needs no script to appear
//  {{en:key}}     the English words only, for attributes (scripts change them with data-label)
//  {{>name a=b}}  a file of partials/, with {a} replaced
import { build } from "esbuild";
import { cpSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { basename, join } from "node:path";
import { gzipSync } from "node:zlib";

const root = join(import.meta.dirname, ".."), dist = join(root, "dist"), at = (...p) => join(root, ...p);
const read = (...p) => readFileSync(at(...p), "utf8");

// the words, taken from the TypeScript sources
const words = await build({ stdin: { contents: `export { TEXT } from "./text.ts"; export { PAGES } from "./text.pages.ts"; export { ACCOUNT } from "./account/text.ts"; export { MARKET } from "./market/text.ts"; export { PRESETS } from "./components/presets.ts";`, resolveDir: at("src"), loader: "ts" }, bundle: true, format: "esm", write: false });
const { TEXT, PAGES, ACCOUNT, MARKET, PRESETS } = await import("data:text/javascript;base64," + Buffer.from(words.outputFiles[0].text).toString("base64"));
const text = (key) => { const pair = PAGES[key] ?? ACCOUNT[key] ?? MARKET[key] ?? TEXT[key]; if (!pair) throw new Error(`No text "${key}"`); return pair; };
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");

rmSync(dist, { recursive: true, force: true });
mkdirSync(join(dist, "js"), { recursive: true });
cpSync(at("public"), dist, { recursive: true });

const pages = readdirSync(at("pages")).filter((f) => f.endsWith(".html"));
const shared = { bundle: true, minify: true, metafile: true, outdir: dist, entryNames: "js/[name]-[hash]", chunkNames: "js/part-[hash]", absWorkingDir: root };
const js = await build({ ...shared, entryPoints: readdirSync(at("src/pages")).map((f) => `src/pages/${f}`), format: "esm", splitting: true, target: "es2022", legalComments: "none" });
const css = await build({ ...shared, entryPoints: ["styles/site.css"], external: ["assets/*", "../assets/*"], target: ["chrome111", "firefox121", "safari16.4"] });
const outputs = Object.entries(js.metafile.outputs);
const entry = (name) => outputs.find(([, o]) => o.entryPoint === `src/pages/${name}.ts`);
const url = (path) => path.replace(/^dist\//, "");
const style = url(Object.keys(css.metafile.outputs)[0]);
/** Everything a file needs at once (not what it loads later with import()). */
const needs = (path, seen = new Set()) => {
  for (const i of js.metafile.outputs[path].imports) if (i.kind === "import-statement" && !seen.has(i.path)) { seen.add(i.path); needs(i.path, seen); }
  return seen;
};

// the measurement guide, from docs/MEASUREMENT_PROTOCOL.md
const inline = (s) => esc(s).replace(/`([^`]+)`/g, '<code dir="ltr">$1</code>').replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>").replace(/\[([^\]]+)\]\((https:[^)\s]+)\)/g, '<a href="$2" rel="noopener">$1</a>');
const guide = (md, lang) => {
  let n = 0;
  return md.trim().split(/\r?\n\s*\r?\n/).map((block) => {
    const lines = block.split(/\r?\n/), heading = /^(#+) (.*)$/.exec(lines[0]);
    if (heading) return `<h${heading[1].length}${heading[1].length === 2 ? ` id="${lang}-${++n}" tabindex="-1"` : ""}>${inline(heading[2])}</h${heading[1].length}>`;
    const list = /^(-|\d+\.) /.exec(lines[0]);
    if (!list) return `<p>${inline(lines.join(" "))}</p>`;
    const tag = list[1] === "-" ? "ul" : "ol";
    return `<${tag}>${lines.map((l) => `<li>${inline(l.replace(/^(-|\d+\.) /, ""))}</li>`).join("")}</${tag}>`;
  }).join("\n");
};
const [guideEn, guideAr] = readFileSync(join(root, "../docs/MEASUREMENT_PROTOCOL.md"), "utf8").split(/^---$/m);

const chips = PRESETS.map((p) => `<button type="button" class="chip" dir="ltr" aria-pressed="false">${esc(p.short)} · ${p.ram_gb} GB</button>`).join("");
const fill = (html) => {
  while (/\{\{>/.test(html)) html = html.replace(/\{\{>([\w-]+)((?: \w+=[^}\s]*)*)\}\}/g, (_, name, args) => {
    let part = read("partials", `${name}.html`).trim();
    for (const [, k, v] of args.matchAll(/(\w+)=([^\s]*)/g)) part = part.replaceAll(`{${k}}`, v);
    return part;
  });
  return html.replace("{{guide:en}}", () => guide(guideEn, "en")).replaceAll("{{chips}}", chips).replace("{{guide:ar}}", () => guide(guideAr, "ar"))
    .replace(/\{\{en:([\w.]+)\}\}/g, (_, k) => esc(text(k)[0])).replace(/\{\{ar:([\w.]+)\}\}/g, (_, k) => esc(text(k)[1]))
    .replace(/\{\{([\w.]+)\}\}/g, (_, k) => { const [en, ar] = text(k); return en === ar ? esc(en) : `<span class="en" lang="en">${esc(en)}</span><span class="ar" lang="ar">${esc(ar)}</span>`; });
};
const size = (path) => gzipSync(readFileSync(join(dist, path))).length / 1024;
for (const page of pages) {
  const name = basename(page, ".html"), [path] = entry(name === "index" ? "home" : name === "protocol" ? "guide" : name), first = [...needs(path)];
  let html = fill(read("pages", page))
    .replace("<!--assets-->", [`<link rel="stylesheet" href="${style}">`, ...first.map((p) => `<link rel="modulepreload" href="${url(p)}">`), `<script type="module" src="${url(path)}"></script>`].join("\n  "))
    .replaceAll(`data-page="${name}"`, 'aria-current="page"').replace(/ data-page="[\w-]+"/g, "");
  if (/\{\{|\{\w+\}/.test(html.replace(/<script[\s\S]*?<\/script>/g, ""))) throw new Error(`${page}: a slot was left empty`);
  writeFileSync(join(dist, page), html);
  console.log(`${page.padEnd(15)} html ${size(page).toFixed(1)} KB, script ${[path, ...first].reduce((a, p) => a + size(url(p)), 0).toFixed(1)} KB (gzip)`);
}
const late = outputs.filter(([, o]) => o.entryPoint?.includes("three/")).flatMap(([p]) => [p, ...needs(p)]);
console.log(`style ${size(style).toFixed(1)} KB, 3D later ${[...new Set(late)].reduce((a, p) => a + size(url(p)), 0).toFixed(1)} KB (gzip)`);
