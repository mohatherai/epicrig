// Texts that only stand in the pages (the build writes both languages into the HTML; no script carries them).
import type { Pair } from "./text.js";

export const PAGES: Record<string, Pair> = {
  "t.home": ["EpicRig: will your laptop run it?", "EpicRig: هل يشغّل لابتوبك اللعبة؟"],
  "t.compare": ["Compare two laptops | EpicRig", "قارن بين لابتوبين | EpicRig"],
  "t.games": ["Steam games | EpicRig", "ألعاب Steam | EpicRig"],
  "t.about": ["How it works | EpicRig", "كيف يعمل | EpicRig"],
  "t.guide": ["How to measure FPS | EpicRig", "كيف تقيس الإطارات | EpicRig"],
  "t.shops": ["Market | EpicRig", "السوق | EpicRig"],
  "t.shop": ["Shop | EpicRig", "متجر | EpicRig"],
  "t.laptop": ["Laptop | EpicRig", "لابتوب | EpicRig"],
  "t.dashboard": ["My shop | EpicRig", "متجري | EpicRig"],
  "t.login": ["Sign in | EpicRig", "تسجيل الدخول | EpicRig"], "t.join": ["Join EpicRig | EpicRig", "انضم إلى EpicRig | EpicRig"], "t.admin": ["Admin | EpicRig", "الإدارة | EpicRig"],

  "t.sell": ["Sell your laptop | EpicRig", "بع لابتوبك | EpicRig"], "t.seller": ["My laptops | EpicRig", "لابتوباتي | EpicRig"], "t.sellers": ["Private sellers | EpicRig", "البائعون الأفراد | EpicRig"],
  "t.reservation": ["Your reservation | EpicRig", "حجزك | EpicRig"], "t.sales": ["Sales and money | EpicRig", "المبيعات والمال | EpicRig"],

  "nav.market": ["Market", "السوق"], "nav.menu": ["Menu", "القائمة"], "nav.close": ["Close", "إغلاق"],
  "nav.motion": ["Motion", "الحركة"], "motion.full": ["Full", "كاملة"], "motion.light": ["Light", "خفيفة"],
  "motion.hint": ["Light motion keeps the page still and saves battery.", "الحركة الخفيفة تُبقي الصفحة ثابتة وتوفّر البطارية."],

  "hero.kicker": ["FPS check for more than 200 games", "فحص الإطارات لأكثر من 200 لعبة"],
  "hero.h1a": ["Will your laptop", "هل يشغّل لابتوبك"], "hero.h1b": ["run it?", "اللعبة؟"],
  "hero.p": ["Pick your laptop and a game. See the FPS you can expect before you play or buy.", "اختر لابتوبك ولعبتك، وشاهد الإطارات المتوقعة قبل أن تلعب أو تشتري."],
  "idle.t": ["30 FPS", "30 إطاراً"], "idle.p": ["The line we call playable. Yours goes here.", "الحد الذي نعدّه قابلاً للعب. رقمك يظهر هنا."],
  "console.common": ["Common laptops", "لابتوبات شائعة"], 

  "games.t": ["Every game on this laptop", "كل الألعاب على هذا اللابتوب"],
  "games.p": ["Expected FPS, best first. Open a game for the details.", "الإطارات المتوقعة، الأفضل أولاً. افتح أي لعبة لترى التفاصيل."],

  "band.t": ["Your game is not here?", "لعبتك ليست هنا؟"], "band.p": ["Search the Steam games and compare what each one asks for with your laptop.", "ابحث في ألعاب Steam وقارن ما تطلبه كل لعبة بلابتوبك."],

  "about.k": ["How it works", "كيف يعمل"], "about.h": ["Built on real tests", "مبني على اختبارات حقيقية"], "about.p": ["Every estimate starts from published benchmark results.", "كل تقدير يبدأ من نتائج اختبارات منشورة."],
  "limits.t": ["Good to know", "معلومات مفيدة"],

  "guide.k": ["Measuring guide", "دليل القياس"], "guide.on": ["On this page", "في هذه الصفحة"],

  "foot.shops": ["Shop sign-in", "دخول المتاجر"],
  "foot.t": ["Know before you buy.", "اعرف قبل أن تشتري."],
  "rail.t": ["Pick your game", "اختر لعبتك"],
  "rail.back": ["Earlier games", "الألعاب السابقة"],
  "rail.next": ["More games", "المزيد من الألعاب"],
  "home.market": ["From the market", "من السوق"],
  "home.marketP": ["Laptops for sale now, with what each one can play.", "لابتوبات معروضة الآن، ومعها ما يشغّله كل واحد."],
  "home.marketGo": ["Open the market", "افتح السوق"],
  "feel.t": ["Feel the FPS", "جرّب الإطارات بعينك"],
  "feel.p": ["Move the slider and watch the target. 30 is playable, 60 is smooth.", "حرّك المؤشر وراقب الهدف. 30 قابل للعب، و60 سلس."],
  "feel.ex": ["Example: Grand Theft Auto V on a GeForce GTX 1650 laptop, 720p, Low: 43–96 FPS expected.", "مثال: Grand Theft Auto V على لابتوب بكرت GeForce GTX 1650، بدقة 720p وإعداد منخفض: المتوقع 43–96 إطاراً."],
  "feel.note": ["Your screen shows at most its own refresh rate, usually 60 Hz.", "شاشتك تعرض معدل تحديثها كحد أقصى، وهو عادة 60 هرتز."],
};
