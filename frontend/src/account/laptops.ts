// "My laptops": the list and one form for a new or an existing laptop. A shop shows and hides; a private seller sends for approval.
import { getHardware } from "../api.js";
import { badge, label } from "../components/badge.js";
import { mountCombo } from "../components/combo.js";
import { PRESETS } from "../components/presets.js";
import { onLang, t } from "../i18n.js";
import { laptopPage, photoUrl } from "../market/api.js";
import { conditionBadge, stage, price } from "../market/parts.js";
import { notify } from "../state.js";
import { byId, el, fillSelect, ltr, named } from "../utils/dom.js";
import { drawCount, drawRows, none } from "./board.js";
import { addPhoto, laptops, photo, saveLaptop, sendPrivate, showLaptop, type LaptopInput, type OwnLaptop, type SellerRules } from "./api.js";
import { privateMark, privatePart, SENDABLE } from "./private.js";
import { attempt, button, dinars, mark, onSubmit, optional, sure, value, Wrong } from "./form.js";

const KINDS = ["image/jpeg", "image/png", "image/webp"], MOST_BYTES = 5 * 1024 * 1024, MOST_PHOTOS = 8;
const input = (name: string): HTMLInputElement => byId<HTMLInputElement>(name);

/** open: only an active shop may change anything. seller: the rules for a private seller. */
export function mountLaptops(open: boolean, seller: SellerRules | null = null, onChange: (all: OwnLaptop[]) => void = () => undefined): void {
  const list = byId("laptops"), form = byId<HTMLFormElement>("laptop-form"), add = byId<HTMLButtonElement>("laptop-add"), files = input("photos"), step = byId("photos-step"), kept = byId("photos-kept");
  const condition = byId<HTMLSelectElement>("condition"), diskType = byId<HTMLSelectElement>("disk-type"), words = byId<HTMLTextAreaElement>("words");
  let all: OwnLaptop[] = [], editing: OwnLaptop | null = null, waiting: File[] = [], previews: string[] = [];

  // ---- graphics card and processor: any name is allowed, but only ours get an estimate
  const parts = (["gpu", "cpu"] as const).map((name) => ({ name, field: input(name), combo: mountCombo(input(name), PRESETS.map((p) => p[name])), known: new Set<string>() }));
  const drawHint = (): void => {
    const unknown = parts.some((p) => p.known.size > 0 && p.field.value.trim() !== "" && !p.known.has(p.field.value.trim()));
    byId("hint").textContent = t(unknown ? "la.unknown" : "la.pick");
    byId("hint").dataset.tone = unknown ? "warn" : "";
  };
  parts.forEach((p) => ["blur", "pick"].forEach((event) => p.field.addEventListener(event, drawHint)));
  const loadNames = async (): Promise<void> => {
    if (parts[0]!.known.size) return;
    const names = await getHardware();
    parts.forEach((p) => { p.known = new Set(names[`${p.name}s`]); p.combo.fill(names[`${p.name}s`]); });
    drawHint();
  };

  // ---- the list
  const put = (laptop: OwnLaptop): void => {
    all = all.some((l) => l.listing_id === laptop.listing_id) ? all.map((l) => (l.listing_id === laptop.listing_id ? laptop : l)) : [laptop, ...all];
    if (editing?.listing_id === laptop.listing_id) editing = laptop;
    drawList();
  };
  function row(laptop: OwnLaptop): HTMLElement {
    const item = el("li", "panel own"), text = el("div", "stack"), marks = el("div", "actions"), buttons = el("div", "actions"), problem = el("p", "problem"), visible = laptop.status === "active", sold = laptop.status === "sold";
    problem.setAttribute("role", "alert");
    problem.hidden = true;
    marks.append(seller ? privateMark(laptop) : visible ? badge(t("la.visible"), "best") : label(t(sold ? "la.sold" : "la.hidden")), conditionBadge(laptop.condition));
    text.append(marks, named("h3", laptop.title), ltr(price(laptop.price_iqd), "strong", "own__price"), ltr(`${laptop.gpu_name} · ${laptop.cpu_name} · ${laptop.ram_gb} GB`, "span", "fine"));
    if (!laptop.has_estimate) text.append(el("p", "fine", t("mk.noEstimate")));
    if (seller) {
      buttons.append(button("la.edit", () => openForm(laptop)));
      privatePart(laptop, seller, text, buttons, put);
    } else if (open) {
      const change: HTMLButtonElement = button(visible ? "la.hide" : sold ? "la.again" : "la.show", () => void attempt(change, problem, async () => {
        put(await showLaptop(laptop.listing_id, !visible));
        notify("good", t(visible ? "la.gone" : "la.shown"));
      }));
      buttons.append(button("la.edit", () => openForm(laptop)), change);
      if (visible) { const link = el("a", "btn", t("la.see")); link.href = laptopPage(laptop.listing_id); buttons.append(link); }
    }
    text.append(buttons, problem);
    item.append(stage(laptop.photos.slice(0, 1).map((photo) => photo.file_path)), text);
    return item;
  }
  const drawList = (): void => {
    drawRows(list, all.map((one) => ({ id: one.listing_id, node: row(one), mark: JSON.stringify([one.status, one.title, one.price_iqd, one.featured, one.photos]) })), none("la.none", "laptop"));
    drawCount("laptops-title", all.length);
    onChange(all);
  };

  // ---- the form
  const drawPhotos = (): void => {
    kept.replaceChildren(...(editing?.photos ?? []).map((one, i) => {
      const item = el("li", "thumb"), image = el("img"), id = editing!.listing_id, act = (what: "remove" | "first") => (): void => {
        const press = item.querySelectorAll("button")[what === "first" ? 0 : item.querySelectorAll("button").length - 1]!;
        const go = (): void => void attempt(press, form.querySelector<HTMLElement>(".problem")!, async () => { put(await photo(id, one.photo_id, what)); drawPhotos(); });
        if (what === "first") go(); else void sure("la.remove", editing!.title).then((yes) => { if (yes) go(); });
      };
      image.alt = t("mk.photo", { name: editing!.title, n: i + 1 });
      image.src = photoUrl(one.file_path);
      item.append(image, i === 0 ? el("span", "fine", t("la.cover")) : button("la.first", act("first")), button("la.remove", act("remove")));
      return item;
    }), ...previews.map((address) => {
      const item = el("li", "thumb thumb--new"), image = el("img");
      image.alt = "";
      image.src = address;
      item.append(image, el("span", "fine", t("la.new")));
      return item;
    }));
    step.textContent = waiting.length ? t("la.chosen", { n: waiting.length }) : "";
  };
  const drawForm = (): void => {
    const chosen = [condition.value, diskType.value];
    fillSelect(condition, [["", ""], ["new", t("mk.new")], ["used", t("mk.used")]]);
    fillSelect(diskType, [["", t("la.unset")], ["ssd", t("mk.ssd")], ["hdd", t("mk.hdd")], ["both", t("mk.both")]]);
    [condition.value, diskType.value] = chosen as [string, string];
    byId("laptop-form-title").textContent = t(editing ? "la.editT" : "la.add");
    drawPhotos();
    drawHint();
  };
  function openForm(laptop: OwnLaptop | null): void {
    form.reset();
    editing = laptop;
    waiting = [];
    previews = [];
    form.hidden = false;
    form.querySelectorAll("[aria-invalid]").forEach((node) => node.removeAttribute("aria-invalid"));
    form.querySelector<HTMLElement>(".problem")!.hidden = true;
    drawForm();
    if (laptop) {
      const known: Record<string, string | number | null> = { title: laptop.title, price: laptop.price_iqd.toLocaleString("en"), gpu: laptop.gpu_name, cpu: laptop.cpu_name, ram: laptop.ram_gb, disk: laptop.storage_gb,
        inches: laptop.screen_inches, pixels: laptop.screen_resolution, hz: laptop.refresh_hz, warranty: laptop.warranty_months };
      for (const [id, text] of Object.entries(known)) input(id).value = text === null ? "" : String(text);
      condition.value = laptop.condition;
      diskType.value = laptop.storage_type ?? "";
      words.value = laptop.description ?? "";
      input("live").checked = seller !== null || laptop.status === "active";
    }
    void loadNames().then(drawHint).catch(() => undefined);            // without the lists a name can still be typed
    form.scrollIntoView({ block: "start" });
    input("title").focus({ preventScroll: true });
  }
  const close = (): void => { form.hidden = true; editing = null; waiting = []; previews = []; };

  function read(): LaptopInput {
    const pixels = value("pixels").toLowerCase().replace(/[\s*×]+/g, (gap) => (gap.trim() ? "x" : "")), ram = optional(input("ram"), 1, 256);
    mark(input("pixels"), pixels !== "" && !/^\d{3,4}x\d{3,4}$/.test(pixels));
    if (input("pixels").hasAttribute("aria-invalid")) throw new Wrong("la.badPixels");
    return { title: value("title"), condition: condition.value as "new" | "used", gpu_name: value("gpu"), cpu_name: value("cpu"), ram_gb: ram!, storage_gb: optional(input("disk"), 1, 100000), storage_type: diskType.value || null,
      screen_inches: optional(input("inches"), 5, 30, true), screen_resolution: pixels || null, refresh_hz: optional(input("hz"), 24, 1000), warranty_months: optional(input("warranty"), 0, 120),
      description: words.value.trim() || null, price_iqd: dinars(input("price")) };
  }
  files.addEventListener("change", () => {
    const problem = form.querySelector<HTMLElement>(".problem")!, chosen = [...(files.files ?? [])];
    const wrong = chosen.some((f) => !KINDS.includes(f.type)) ? "la.badKind" : chosen.some((f) => f.size > MOST_BYTES) ? "la.badSize" : (editing?.photos.length ?? 0) + chosen.length > MOST_PHOTOS ? "la.badCount" : "";
    waiting = wrong ? [] : chosen;
    if (wrong) { files.value = ""; problem.textContent = t(wrong); }
    problem.hidden = !wrong;
    previews = [];
    drawPhotos();
    // the pictures are read here, nothing is sent before the form is
    void Promise.all(waiting.map((file) => new Promise<string>((done) => {
      const reader = new FileReader();
      reader.onload = () => done(String(reader.result));
      reader.onerror = () => done("");
      reader.readAsDataURL(file);
    }))).then((read) => { if (waiting === chosen) { previews = read.filter(Boolean); drawPhotos(); } });
  });
  for (const [event, on] of [["dragenter", true], ["dragleave", false], ["drop", false]] as const) files.addEventListener(event, () => files.classList.toggle("is-over", on));
  onSubmit(form, async () => {
    const live = input("live").checked;
    // From here on the laptop exists, so a second try after a problem changes it instead of adding it again.
    editing = await saveLaptop(editing?.listing_id ?? null, read());
    put(editing);
    const total = waiting.length;
    while (waiting.length) {
      step.textContent = t("la.sending", { n: total - waiting.length + 1, all: total });
      put(await addPhoto(editing.listing_id, waiting[0]!));
      waiting.shift();
      previews.shift();
      drawPhotos();
    }
    if (seller) { if (live && SENDABLE.has(editing.status)) put(await sendPrivate(editing.listing_id)); }
    else if (editing.status !== "sold" && live !== (editing.status === "active")) put(await showLaptop(editing.listing_id, live));
    close();
    notify("good", t("la.saved"));
    list.scrollIntoView({ block: "nearest" });
  });

  add.hidden = !open;
  add.addEventListener("click", () => openForm(null));
  byId("laptop-close").addEventListener("click", close);
  onLang(() => { drawList(); if (!form.hidden) drawForm(); });
  void attempt(add, byId("laptops-problem"), async () => { all = await laptops(); drawList(); });
}
