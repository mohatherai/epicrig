// The API answers in English; these are the Arabic versions of its sentences.
import type { Pair } from "./text.js";

// ---- sentences that arrive from the server ----
export const SERVER: Pair[] = [
  ["Minecraft results differ a lot even on the same hardware, and our data does not say which version or mods were used: the range is wide for that reason.",
    "نتائج Minecraft تختلف كثيراً حتى على العتاد نفسه، وبياناتنا لا تذكر النسخة أو الإضافات المستخدمة: لذلك المدى واسع."],
  ["The most likely band is not confirmed for built-in graphics: we could test it on only 5 chips.",
    "نطاق «الأرجح» غير مؤكد للكروت المدمجة: اختبرناه على 5 كروت فقط."],
  ["This is an estimate from similar devices, not a measurement.", "هذا تقدير من أجهزة مشابهة وليس قياساً."],
  ["Sample counts are unavailable right now: treat the range with extra caution.", "عدد العينات غير متاح الآن: تعامل مع المدى بحذر أكبر."],
  ["We have no trusted measurements for this graphics card: the range is widened.", "لا توجد لدينا قياسات موثوقة لهذا الكرت: وُسّع المدى."],
  ["This graphics card was sold in versions with different memory or clocks: the range is widened.", "بيع هذا الكرت بنسخ تختلف في الذاكرة أو التردد: وُسّع المدى."],
  ["Our data has no measurements with this laptop processor; it is rated by a processor benchmark score and the range is widened.", "لا توجد في بياناتنا قياسات بهذا المعالج؛ قُيّم بدرجة اختبار معالجات ووُسّع المدى."],
  ["Our data has no measurements with this laptop processor; it is described by its published specs and the range is widened.", "لا توجد في بياناتنا قياسات بهذا المعالج؛ وُصف بمواصفاته المنشورة ووُسّع المدى."],
  ["No benchmark score for this hardware: the older model was used.", "لا توجد درجة اختبار لهذا العتاد: استُخدم النموذج الأقدم."],
  ["Integrated graphics are underrepresented in our data, so the estimate is less certain.", "الكروت المدمجة قليلة في بياناتنا، لذلك التقدير أقل يقيناً."],
  ["Integrated graphics share the computer's memory; real FPS depends on RAM size and channels, which our data does not contain.", "الكرت المدمج يشارك ذاكرة الحاسوب؛ والأداء الفعلي يعتمد على حجم الذاكرة وقنواتها، وهذا ليس في بياناتنا."],
  ["Estimate from a simple model; the effect of settings is weak in our data.", "تقدير من نموذج بسيط؛ أثر الإعدادات ضعيف في بياناتنا."],
  ["A setting is recommended only if this model and the FPS estimate on this page both put its low end at 30 FPS or more.", "لا نوصي بإعداد إلا إذا وضع هذا النموذج وتقدير الصفحة حدّه الأدنى عند 30 إطاراً أو أكثر."],
  ["Our two models do not both promise 30 FPS at any setting.", "لا يتوقع النموذجان معاً 30 إطاراً في أي إعداد."],
  ["Integrated graphics: the safety margin is wide because data is thin.", "كرت مدمج: هامش الأمان واسع لقلة البيانات."],
  ["Could not reach the server. Is it running?", "تعذّر الوصول إلى الخادم. هل هو يعمل؟"],
  ["The server had a problem. Your choices are fine: try again in a moment.", "حدثت مشكلة في الخادم. اختياراتك سليمة: أعد المحاولة بعد قليل."],
  ["Too many requests. Wait a minute, then try again.", "طلبات كثيرة. انتظر دقيقة ثم أعد المحاولة."],
  ["Could not load options from the server.", "تعذّر تحميل الخيارات من الخادم."],
  ["Please check your choices.", "يرجى مراجعة اختياراتك."],
  ["Graphics card, processor and RAM all reach the recommended level.", "كرت الشاشة والمعالج والذاكرة كلها تحقق الموصى به."],
  ["Reaches the minimum. The recommended level could not be compared in full.", "يحقق الحد الأدنى. لم تكتمل مقارنة الموصى به."],
  ["Add your RAM to get an answer.", "أضف حجم الذاكرة (RAM) لتحصل على إجابة."],
  ["Could not load the games list.", "تعذّر تحميل قائمة الألعاب."],
];
export const PATTERNS: [RegExp, string][] = [
  [/^Only (\d+) trusted measurements for this graphics card in our data: treat the range with extra caution\.$/,
    "لدينا $1 قياسات موثوقة فقط لهذا الكرت: تعامل مع المدى بحذر أكبر."],
  [/^Below the game's minimum RAM \((.+?)\)\. This is a rule from its store page.*$/,
    "ذاكرتك أقل من الحد الأدنى للعبة ($1). هذه قاعدة من صفحة المتجر وليست أثراً مُقاساً، والمدى لا يأخذها بالحسبان."],
  [/^The answer depends on the model: (\d+) of (\d+) versions say (.+) still keeps a cautious 30 FPS low end\.$/,
    "الجواب يعتمد على النموذج: $1 من $2 نسخ ترى أن $3 يبقى عند 30 إطاراً كحد أدنى حذر."],
  [/^Estimates for (.+) are less reliable(?: in our data)?\.$/, "تقديرات $1 أقل موثوقية."],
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
