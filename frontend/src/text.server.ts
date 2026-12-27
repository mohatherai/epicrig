// The API answers in English; these are the Arabic versions of its sentences.
import type { Pair } from "./text.js";

// ---- sentences that arrive from the server ----
export const SERVER: Pair[] = [
  ["No measurement of this graphics card: estimated from its benchmark score.", "لا يوجد قياس لهذا الكرت: قُدّر من درجة اختباره."],
  ["Our results for this game disagree too much for a useful number.", "نتائجنا لهذه اللعبة متضاربة جداً ولا تعطي رقماً مفيداً."],
  ["This graphics card is weaker than every card we have measurements of.", "هذا الكرت أضعف من كل الكروت التي لدينا قياسات لها."],
  ["We have no measurements and no store page requirements for this game.", "لا توجد لدينا قياسات لهذه اللعبة ولا متطلبات من صفحة متجرها."],
  ["Our estimates for setups like this one have been far off.", "كانت تقديراتنا لأجهزة مشابهة بعيدة عن الواقع."],
  ["The benchmark score of this graphics card is approximate: versions with different memory share one score.",
    "درجة اختبار هذا الكرت تقريبية: نسخ بذاكرة مختلفة تشترك في درجة واحدة."],
  ["Integrated graphics share the computer's memory; real FPS depends on RAM size and channels, which our data does not contain.", "الكرت المدمج يشارك ذاكرة الحاسوب؛ والأداء الفعلي يعتمد على حجم الذاكرة وقنواتها، وهذا ليس في بياناتنا."],
  ["Could not reach the server. Is it running?", "تعذّر الوصول إلى الخادم. هل هو يعمل؟"],
  ["The server had a problem. Your choices are fine: try again in a moment.", "حدثت مشكلة في الخادم. اختياراتك سليمة: أعد المحاولة بعد قليل."],
  ["Too many requests. Wait a minute, then try again.", "طلبات كثيرة. انتظر دقيقة ثم أعد المحاولة."],
  ["Could not load options from the server.", "تعذّر تحميل الخيارات من الخادم."],
  ["Please check your choices.", "يرجى مراجعة اختياراتك."],
  ["Graphics card, processor and RAM all reach the recommended level.", "كرت الشاشة والمعالج والذاكرة كلها تحقق الموصى به."],
  ["Reaches the minimum. The recommended level could not be compared in full.", "يحقق الحد الأدنى. لم تكتمل مقارنة الموصى به."],
  ["Add your RAM to get an answer.", "أضف حجم الذاكرة (RAM) لتحصل على إجابة."],
  ["Could not load this page.", "تعذّر تحميل هذه الصفحة."],
  ["Could not load the games list.", "تعذّر تحميل قائمة الألعاب."],
];
export const PATTERNS: [RegExp, string][] = [
  [/^No recent tests of this game: estimated from its stated requirements and (\d+) older results from 2020\.$/,
    "لا توجد اختبارات حديثة لهذه اللعبة: قُدّرت من متطلباتها المذكورة ومن $1 نتيجة أقدم من عام 2020."],
  [/^Below the game's minimum RAM \((.+?)\)\. This is a rule from its store page.*$/,
    "ذاكرتك أقل من الحد الأدنى للعبة ($1). هذه قاعدة من صفحة المتجر وليست أثراً مُقاساً، والمدى لا يأخذها بالحسبان."],
  [/^Unknown (GPU|CPU|game): (.+)$/, "غير معروف ($1): $2"],
];

// Requirement reasons: a fixed start, then a list of parts ("graphics card, RAM.")
export const REASONS: Pair[] = [
  ["Below the stated minimum: ", "أقل من الحد الأدنى المذكور: "],
  ["Reaches the minimum. Below the recommended level: ", "يحقق الحد الأدنى. أقل من الموصى به: "],
  ["The store page gives nothing we can compare for: ", "لا تذكر صفحة المتجر ما يمكن مقارنته: "],
  ["We have no benchmark score for your: ", "لا توجد لدينا درجة اختبار لديك لـ: "],
];
export const PART_WORDS: Record<string, string> = { "graphics card": "كرت الشاشة", "processor": "المعالج", "RAM": "الذاكرة RAM" };
