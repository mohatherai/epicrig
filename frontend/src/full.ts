// The full-coverage model on the pages. Loaded only when the server runs with EPICRIG_FULL_MODEL=on
// (then /api/v1/options says full_model: true); otherwise the browser never asks for this file.
// Every answer is a range with a confidence level. One likely number is shown for high confidence only.
import { ApiError, post, request } from "./api.js";
import { addTexts } from "./i18n.js";
import type { CatalogRequest, CatalogResponse, Confidence, GameCard, Options, PredictRequest, PredictResponse, SettingsResponse, Verdict } from "./types.js";

const SITE = "/api/v1/full/site";

interface Lists {
  gpus: string[]; cpus: string[]; resolutions: number[]; settings: string[];
  games: { game_key: string; name: string; steam_release_year: number | null }[];
}
interface Result {
  game_key: string; game_name: string; confidence: Confidence | "none"; verdict: Verdict | null;
  fps_low: number | null; fps_high: number | null; fps_likely: number | null;
  tests_of_card_in_game: number | null; tests_of_card: number | null; details: string[]; ram_note: string | null;
}

let years = new Map<string, number | null>();

export async function getOptions(): Promise<Options> {
  const lists = await request<Lists>(`${SITE}/options`, undefined, "Could not load options from the server.");
  years = new Map(lists.games.map((g) => [g.game_key, g.steam_release_year]));
  addTexts(TEXTS, SENTENCES);
  return {
    gpus: lists.gpus, cpus: lists.cpus, resolutions: lists.resolutions, settings: lists.settings,
    games: lists.games.map((g) => ({ key: g.game_key, name: g.name })).sort((a, b) => a.name.localeCompare(b.name)),
  };
}

async function ask(body: CatalogRequest | PredictRequest): Promise<Result[]> {
  return (await request<{ results: Result[] }>(`${SITE}/predict`, post(body), "Please check your choices.")).results;
}

/** What both kinds of answer share. The middle is the likely number, so it is missing below high confidence. */
const shared = (r: Result) => ({
  fps_mid: r.fps_likely, likely_low: null, likely_high: null, verdict_label: "", sample_count: null,
  game_sample_count: r.tests_of_card_in_game, confidence: r.confidence === "none" ? null : r.confidence,
  estimate_label: "Estimate, not measured", ram_warning: r.ram_note, full: { tests_of_card: r.tests_of_card },
});

export async function predict(req: PredictRequest): Promise<PredictResponse> {
  const r = (await ask(req))[0];
  if (!r) throw new ApiError("http", "Please check your choices.");
  return {
    ...shared(r), fps_low: r.fps_low, fps_high: r.fps_high, verdict: r.verdict, warnings: r.details,
    gpu_sample_count: r.tests_of_card, model: "full", is_estimate: true,
  };
}

export async function getCatalog(req: CatalogRequest): Promise<CatalogResponse> {
  return (await ask(req)).map((r): GameCard => ({
    ...shared(r), game_key: r.game_key, display_name: r.game_name, steam_release_year: years.get(r.game_key) ?? null,
    status: r.fps_low === null ? "no_estimate" : "ok", fps_low: r.fps_low, fps_high: r.fps_high, verdict: r.verdict, notes: r.details,
  }));
}

/** The best-settings answer still comes from the current model, so it must not speak of "the estimate on this page". */
export const reword = (answer: SettingsResponse): SettingsResponse =>
  ({ ...answer, notes: answer.notes.map((note) => (note.startsWith("A setting is recommended only if") ? BOTH[0] : note)) });
const BOTH: [string, string] = ["A setting is recommended only if this model and the site's current FPS model both put its low end at 30 FPS or more.",
  "لا نوصي بإعداد إلا إذا وضع هذا النموذج ونموذج الإطارات الحالي في الموقع حدّه الأدنى عند 30 إطاراً أو أكثر."];

// ---- texts that are different, or only needed, with this model: [English, Arabic] ----
const TEXTS: Record<string, [string, string]> = {
  "conf.high": ["High", "عالية"],
  "conf.low": ["Low: a rough guess", "منخفضة: تخمين تقريبي"],
  "confidence.high": ["High confidence", "ثقة عالية"],
  "confidence.medium": ["Medium confidence", "ثقة متوسطة"],
  "confidence.low": ["Low confidence", "ثقة منخفضة"],
  "term.confidence.p": ["How far off we usually were on tests kept aside, never used for training: about 9% for high, 15% for medium and 21% for low. Most of them were on desktops.",
    "مقدار خطئنا المعتاد في اختبارات تركناها جانباً ولم نستخدمها في التدريب: نحو 9% للعالية و15% للمتوسطة و21% للمنخفضة. ومعظمها على حواسيب مكتبية."],
  "term.likely.p": ["The single most likely FPS. We show it only when confidence is high.", "الرقم الأرجح للإطارات. لا نعرضه إلا عندما تكون الثقة عالية."],
  "term.samples.p": ["Independent tests we have of this graphics card in this game, at any resolution and setting. 0 means the range comes only from other hardware and games.",
    "الاختبارات المستقلة لدينا لهذا الكرت في هذه اللعبة، بأي دقة وإعداد. الصفر يعني أن المدى مبني على عتاد وألعاب أخرى فقط."],
  "samples.full": ["{m} for this graphics card in this game ({n} in all games)", "{m} لهذا الكرت في هذه اللعبة ({n} في كل الألعاب)"],
  "range.altOnly": ["From {low} to {high} FPS", "من {low} إلى {high} إطاراً"],
  "result.none": ["No estimate", "لا يوجد تقدير"],
  "results.intro": ["Estimates, not measured, best first. The number and the bright band are the full range. With high confidence, a mark shows the most likely FPS. Open a game for the evidence.",
    "تقديرات غير مُقاسة، الأفضل أولاً. الرقم والجزء المضيء هما المدى الكامل. ومع الثقة العالية تبيّن علامة الرقم الأرجح. افتح أي لعبة لترى الأدلة."],
  "catalog.empty": ["We have no estimate for any game on this laptop.", "لا يوجد لدينا تقدير لأي لعبة على هذا اللابتوب."],
  "catalog.without": ["Games without an estimate for this laptop: {n}. Our results for them are missing or disagree too much.",
    "ألعاب بلا تقدير لهذا اللابتوب: {n}. نتائجنا عنها ناقصة أو متضاربة جداً."],
  "cmp.settings": ["Estimates at {r}p, {s}. The numbers and the bright bands show the full range.", "تقديرات عند {r}p، {s}. الأرقام والأجزاء المضيئة هي المدى الكامل."],
  "settings.intro": ["From the site’s current settings model, not from the estimate beside it, so the two can disagree. Estimates, not a promise.",
    "من نموذج الإعدادات الحالي في الموقع، وليس من التقدير المجاور، لذلك قد يختلفان. تقديرات وليست وعداً."],
};
const SENTENCES: [string, string][] = [
  BOTH,
  ["No measurement of this graphics card: estimated from its benchmark score.", "لا يوجد قياس لهذا الكرت: قُدّر من درجة اختباره."],
  ["Our results for this game disagree too much for a useful number.", "نتائجنا لهذه اللعبة متضاربة جداً ولا تعطي رقماً مفيداً."],
  ["This graphics card is weaker than every card we have measurements of.", "هذا الكرت أضعف من كل الكروت التي لدينا قياسات لها."],
  ["Our estimates for setups like this one have been far off.", "كانت تقديراتنا لأجهزة مشابهة بعيدة عن الواقع."],
  ["This answer comes from the site's current model: the full-coverage model has no certain match for this game or hardware.",
    "هذه الإجابة من نموذج الموقع الحالي: لا يوجد في نموذج التغطية الكاملة تطابق مؤكد لهذه اللعبة أو العتاد."],
  ["The benchmark score of this graphics card is approximate: versions with different memory share one score.",
    "درجة اختبار هذا الكرت تقريبية: نسخ بذاكرة مختلفة تشترك في درجة واحدة."],
  ["We have no certain match for this hardware, so there is no estimate for this game.", "لا يوجد لدينا تطابق مؤكد لهذا العتاد، لذلك لا تقدير لهذه اللعبة."],
];
