// Texts that only stand in the pages (the build writes both languages into the HTML; no script carries them).
import type { Pair } from "./text.js";

export const PAGES: Record<string, Pair> = {
  "t.home": ["EpicRig: will your laptop run it?", "EpicRig: هل يشغّل لابتوبك اللعبة؟"],
  "t.compare": ["Compare two laptops | EpicRig", "قارن بين لابتوبين | EpicRig"],
  "t.games": ["Steam games | EpicRig", "ألعاب Steam | EpicRig"],
  "t.about": ["How it works and what the data can’t tell | EpicRig", "كيف يعمل، وما لا تقوله البيانات | EpicRig"],
  "t.guide": ["How to measure FPS | EpicRig", "كيف تقيس الإطارات | EpicRig"],
  "t.shops": ["Market, coming soon | EpicRig", "السوق، قريباً | EpicRig"],
  "t.shop": ["Shop page template | EpicRig", "قالب صفحة المتجر | EpicRig"],
  "t.laptop": ["Laptop page template | EpicRig", "قالب صفحة اللابتوب | EpicRig"],
  "t.dashboard": ["Shop dashboard template | EpicRig", "قالب لوحة المتجر | EpicRig"],

  "nav.market": ["Market", "السوق"], "soon": ["Soon", "قريباً"], "nav.menu": ["Menu", "القائمة"], "nav.close": ["Close", "إغلاق"],
  "nav.motion": ["Motion", "الحركة"], "motion.full": ["Full", "كاملة"], "motion.light": ["Light", "خفيفة"],
  "motion.hint": ["Light motion keeps the page still and saves battery.", "الحركة الخفيفة تُبقي الصفحة ثابتة وتوفّر البطارية."],

  "hero.kicker": ["FPS estimates for cheap laptops", "تقدير الإطارات للابتوبات الرخيصة"],
  "hero.h1a": ["Will your laptop", "هل يشغّل لابتوبك"], "hero.h1b": ["run it?", "اللعبة؟"],
  "hero.p": ["Pick your parts and a game. The number becomes your estimate, with the range around it and how sure we are.", "اختر قطع لابتوبك ولعبة. يتحول الرقم إلى تقديرك، ومعه المدى حوله ومدى ثقتنا به."],
  "idle.t": ["30 FPS", "30 إطاراً"], "idle.p": ["The line we call playable. Yours goes here.", "الحد الذي نعدّه قابلاً للعب. رقمك يظهر هنا."],
  "console.common": ["Common laptops", "لابتوبات شائعة"], "result.more": ["See the full result", "شاهد النتيجة كاملة"],

  "tick.1": ["A range, never a promise", "مدى وليس وعداً"], "tick.2": ["30 FPS: playable", "30 إطاراً: قابل للعب"], "tick.3": ["60 FPS: smooth", "60 إطاراً: سلس"],
  "tick.4": ["Estimate, not measured", "تقدير، غير مُقاس"], "tick.5": ["No account, no tracking", "بلا حساب وبلا تتبّع"], "tick.6": ["Built for cheap laptops", "للابتوبات الرخيصة"],

  "games.t": ["Every game on this laptop", "كل الألعاب على هذا اللابتوب"],
  "games.p": ["Estimates, not measured, best first. The number and the bright band are the full range. With high confidence, a mark shows the most likely FPS. Open a game for the evidence.", "تقديرات غير مُقاسة، الأفضل أولاً. الرقم والجزء المضيء هما المدى الكامل. ومع الثقة العالية تبيّن علامة الرقم الأرجح. افتح أي لعبة لترى الأدلة."],

  "story.k": ["How to read it", "كيف تقرأ النتيجة"], "story.t": ["One bar, four questions", "شريط واحد وأربعة أسئلة"],
  "story.ex": ["Example: Grand Theft Auto V on a GeForce GTX 1650 laptop, 720p, Low. Estimate, not measured.", "مثال: Grand Theft Auto V على لابتوب بكرت GeForce GTX 1650، بدقة 720p وإعداد منخفض. تقدير، غير مُقاس."],
  "story.1.t": ["What FPS should I expect?", "كم إطاراً أتوقع؟"], "story.1.p": ["Something inside the bright band. We set it so that about 8 in 10 results should fall inside.", "رقماً داخل الجزء المضيء. ضبطناه بحيث يُتوقع أن تقع داخله نحو 8 من كل 10 نتائج."],
  "story.2.t": ["Why not one number?", "لماذا ليس رقماً واحداً؟"], "story.2.p": ["Because we would be guessing. Here the top is 2.2 times the bottom; a longer band means we know less. Only with high confidence do we add a mark at the most likely FPS.", "لأننا سنكون نخمّن. هنا الأعلى يساوي 2.2 ضعف الأدنى، وكلما طال الجزء قلّت معرفتنا. ولا نضيف علامة عند الرقم الأرجح إلا مع الثقة العالية."],
  "story.3.t": ["So, can I play?", "إذن، هل يمكنني اللعب؟"], "story.3.p": ["The verdict looks at the low end only. Here the low end is 43, over the 30 line but under 60, so we say “Playable” and not “Smooth”.", "الحكم ينظر إلى الحد الأدنى فقط. هنا الحد الأدنى 43، فوق خط 30 وتحت 60، لذلك نقول «قابل للعب» وليس «سلس»."],
  "story.4.t": ["How sure are you?", "ما مدى ثقتكم؟"], "story.4.p": ["High, medium or low. It depends on how many tests we have and how well we did on similar ones. Here: 12 tests of this card in this game, medium confidence.", "عالية أو متوسطة أو منخفضة. يعتمد ذلك على عدد اختباراتنا وعلى دقتنا في الحالات المشابهة. هنا 12 اختباراً لهذا الكرت في هذه اللعبة، والثقة متوسطة."],

  "band.t": ["Your game is not here?", "لعبتك ليست هنا؟"], "band.p": ["Search the Steam games and compare what each one asks for with your laptop.", "ابحث في ألعاب Steam وقارن ما تطلبه كل لعبة بلابتوبك."],


  "about.k": ["The method", "الطريقة"], "about.h": ["Honest by design", "الصدق أولاً"], "about.p": ["We would rather say “we don’t know” than show a nice number.", "نفضّل أن نقول «لا نعرف» على أن نعرض رقماً جميلاً."],
  "limits.t": ["What the data can’t tell you", "ما لا تقوله البيانات"],

  "guide.k": ["Measuring guide", "دليل القياس"], "guide.on": ["On this page", "في هذه الصفحة"],

  "mk.k": ["Coming soon", "قريباً"], "mk.t": ["Laptops from real shops, with the FPS next to the price", "لابتوبات من متاجر حقيقية، والإطارات بجانب السعر"],
  "mk.p": ["No shop has joined yet. This page shows how the market will look; it holds no real shop, laptop or price.", "لم ينضم أي متجر بعد. تعرض هذه الصفحة شكل السوق لاحقاً؛ وليس فيها متجر أو لابتوب أو سعر حقيقي."],
  "mk.preview": ["Layout preview: nothing here is for sale.", "معاينة للتصميم: لا شيء هنا للبيع."],
  "mk.list": ["Laptops", "اللابتوبات"], "mk.filter": ["Filters open when the market opens.", "تُفتح المرشحات عند افتتاح السوق."],
  "mk.price": ["Price", "السعر"], "mk.game": ["Runs this game", "يشغّل هذه اللعبة"], "mk.city": ["City", "المدينة"], "mk.sort": ["Order", "الترتيب"], "mk.any": ["Any", "الكل"], "mk.best": ["Best FPS for the price", "أفضل إطارات مقابل السعر"],
  "mk.templates": ["See the templates", "شاهد القوالب"], "mk.tshop": ["Shop page", "صفحة المتجر"], "mk.tlaptop": ["Laptop page", "صفحة اللابتوب"], "mk.tdash": ["Shop dashboard", "لوحة المتجر"],
  "mk.shopname": ["Shop name", "اسم المتجر"], "mk.shopabout": ["The shop’s own words, city and opening hours will stand here.", "هنا نبذة المتجر ومدينته وساعات عمله."],
  "mk.fps": ["What it can play", "ماذا يشغّل"], "mk.fpsp": ["This part already works. Pick a pair of parts: the estimate is real, the laptop is not for sale.", "هذا القسم يعمل الآن. اختر قطعتين: التقدير حقيقي، لكن اللابتوب ليس معروضاً للبيع."],
  "mk.code": ["Sale code", "رمز البيع"], "mk.codep": ["Show this code in the shop. The shop writes it down, so both sides know where the sale came from.", "أظهر هذا الرمز في المتجر. يسجّله المتجر ليعرف الطرفان مصدر البيع."],
  "mk.specs": ["Parts", "القطع"], "mk.screen": ["Screen", "الشاشة"], "mk.disk": ["Storage", "التخزين"], "mk.state": ["Condition", "الحالة"],
  "mk.dash": ["Shop dashboard", "لوحة المتجر"], "mk.dashp": ["A shell only. Shops will sign in here to manage their laptops and sale codes.", "هيكل فقط. سيدخل أصحاب المتاجر هنا لإدارة لابتوباتهم ورموز البيع."],
  "mk.d1": ["Laptops listed", "لابتوبات معروضة"], "mk.d2": ["Codes given", "رموز صادرة"], "mk.d3": ["Codes used", "رموز مستخدمة"], "mk.d4": ["WhatsApp taps", "نقرات واتساب"],
  "mk.nav1": ["Overview", "نظرة عامة"], "mk.nav2": ["My laptops", "لابتوباتي"], "mk.nav3": ["Sale codes", "رموز البيع"], "mk.nav4": ["Settings", "الإعدادات"],
  "mk.empty": ["No data yet", "لا توجد بيانات بعد"], "mk.emptyp": ["Laptops, codes and a log of changes will fill this table.", "ستملأ هذا الجدول اللابتوبات والرموز وسجل التغييرات."],

  "foot.t": ["Estimates, not measurements.", "تقديرات وليست قياسات."],
};
