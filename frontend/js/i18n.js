// English and Arabic. Static text is marked in the pages with data-i18n; components call t().
// The server answers in English, so its sentences are translated here (the API is unchanged);
// a sentence we do not know is shown as it came.
const TEXT = {
    "page.home": ["EpicRig: will your laptop run it?", "EpicRig: هل يشغّل لابتوبك اللعبة؟"],
    "page.compare": ["Compare two laptops — EpicRig", "قارن بين لابتوبين — EpicRig"],
    "page.about": ["How it works — EpicRig", "كيف يعمل — EpicRig"],
    "optional": ["(optional)", "(اختياري)"],
    "nav.check": ["Check", "الفحص"],
    "nav.about": ["About", "عن الموقع"],
    "nav.give": ["Measure your own FPS", "قِس إطارات لابتوبك"],
    "band.title": ["Your game is not here?", "لعبتك ليست هنا؟"],
    "presets.title": ["Start from a common laptop", "ابدأ من لابتوب شائع"],
    "presets.pick": ["Choose…", "اختر…"],
    "hero.title": ["Will your laptop run it?", "هل يشغّل لابتوبك اللعبة؟"],
    "hero.check": ["Check my laptop", "افحص لابتوبي"],
    "form.ram": ["RAM", "الذاكرة RAM"],
    "result.title": ["Your estimate", "تقديرك"],
    "samples.full": ["{m} for this graphics card in this game ({n} at these settings)", "{m} لهذا الكرت في هذه اللعبة ({n} بهذه الإعدادات)"],
    "results.title": ["Every game on this laptop", "كل الألعاب على هذا اللابتوب"],
    "results.intro": ["Estimates, not measured, best first. The number and the bright band are the most likely range; the dark band is the full range. Open a game for the evidence.",
        "تقديرات غير مُقاسة، الأفضل أولاً. الرقم والجزء المضيء هما المدى الأرجح، والجزء الداكن هو المدى الكامل. افتح أي لعبة لترى الأدلة."],
    "settings.title": ["Best settings for this game", "أفضل الإعدادات لهذه اللعبة"],
    "cmp.sideA": ["First laptop", "اللابتوب الأول"], "cmp.sideB": ["Second laptop", "اللابتوب الثاني"],
    "cmp.result": ["Both laptops, game by game", "اللابتوبان، لعبة بلعبة"],
    "lib.alsoMeasured": ["This game also has an FPS estimate on the Check page.", "لهذه اللعبة أيضاً تقدير إطارات في صفحة الفحص."],
    "how.title": ["How EpicRig works", "كيف يعمل EpicRig"],
    "how.intro": ["Three steps, one honest range.", "ثلاث خطوات ومدى واحد صادق."],
    "legend.title": ["What the verdicts mean", "ماذا تعني الأحكام"],
    "give.title": ["Help us measure real laptops", "ساعدنا في قياس لابتوبات حقيقية"],
    "give.p": ["Real numbers from cheap laptops are what we miss most. The guide shows every step.", "أكثر ما ينقصنا أرقام حقيقية من لابتوبات رخيصة. الدليل يشرح كل خطوة."],
    "give.go": ["Open the guide", "افتح الدليل"],
    "skip": ["Skip to the laptop checker", "انتقل إلى فاحص اللابتوب"],
    "skip.main": ["Skip to the content", "انتقل إلى المحتوى"],
    "page.games": ["Steam games — EpicRig", "ألعاب Steam — EpicRig"],
    "page.guide": ["How to measure FPS — EpicRig", "كيف تقيس الإطارات — EpicRig"],
    "nav.label": ["Main menu", "القائمة الرئيسية"],
    "toast.region": ["Notifications", "التنبيهات"], "toast.close": ["Dismiss message", "أغلق الرسالة"],
    "band.p": ["Look it up among the Steam games and compare its stated requirements with your laptop.", "ابحث عنها في ألعاب Steam وقارن متطلباتها المذكورة بلابتوبك."],
    "band.go": ["Steam games", "ألعاب Steam"],
    "nav.compare": ["Compare", "المقارنة"],
    "nav.library": ["Steam games", "ألعاب Steam"],
    "combo.none": ["No match. Try fewer letters, for example “1650”.", "لا نتيجة. جرّب حروفاً أقل، مثل «1650»."],
    "combo.more": ["{n} more. Keep typing.", "{n} أخرى. تابع الكتابة."],
    "combo.count": ["{n} matches", "عدد النتائج: {n}"],
    "range.alt": ["From {low} to {high} FPS, middle {mid}", "من {low} إلى {high} إطاراً، والوسط {mid}"],
    "range.mid": ["Middle", "الوسط"], "term.range": ["FPS range", "مدى الإطارات"],
    "term.range.p": ["FPS is how many pictures you see each second. The real value should fall between low and high about 8 times in 10.",
        "FPS هو عدد الصور في الثانية. يُتوقع أن تقع القيمة الحقيقية بين الأدنى والأعلى في نحو 8 مرات من 10."],
    "term.likely": ["Most likely", "الأرجح"],
    "term.likely.p": ["About half of the real results fell in this band, on graphics cards the model had not seen. For built-in graphics we could test only 5 chips, so it is not confirmed there.",
        "وقع نحو نصف النتائج الحقيقية في هذا النطاق، على كروت لم يرها النموذج. أما الكروت المدمجة فاختبرنا 5 فقط، لذلك لم يتأكد ذلك فيها."],
    "range.full": ["Full range", "المدى الكامل"],
    "term.tier": ["Game weight", "ثقل اللعبة"],
    "term.tier.p": ["A rough guess from the store page, mostly from the RAM it asks for. In our test it was right for 12 of 15 games. It says nothing about your laptop. Low confidence.",
        "تخمين تقريبي من صفحة المتجر، ومعظمه من الذاكرة المطلوبة. أصاب في 12 من 15 لعبة في اختبارنا. لا يقول شيئاً عن لابتوبك. الثقة منخفضة."],
    "tier.light": ["Light", "خفيفة"], "tier.medium_or_heavier": ["Medium or heavier", "متوسطة أو أثقل"],
    "tier.label": ["Estimated from requirements, not measured. Low confidence.", "تقدير من المتطلبات، غير مُقاس. ثقة منخفضة."],
    "term.confidence": ["Confidence", "الثقة"],
    "term.confidence.p": ["Low or medium, never high: nothing has been checked on a real laptop yet.",
        "منخفضة أو متوسطة، وليست عالية أبداً: لم نختبر أي شيء على لابتوب حقيقي بعد."],
    "term.samples": ["Samples", "العينات"],
    "term.samples.p": ["Trusted results we have from this graphics card in this game, at any resolution and setting. 0 means the range comes only from other hardware and games.",
        "النتائج الموثوقة لدينا لهذا الكرت في هذه اللعبة، بأي دقة وإعداد. الصفر يعني أن المدى مبني على عتاد وألعاب أخرى فقط."],
    "term.needs": ["Steam minimum", "الحد الأدنى على Steam"],
    "term.needs.p": ["What the game’s Steam page asks for. ✓ your part reaches it, ✕ it does not, ? we cannot tell. This is not an FPS prediction.",
        "ما تطلبه صفحة اللعبة على Steam. ✓ قطعتك تحققه، ✕ لا تحققه، ؟ لا يمكننا الجزم. هذا ليس توقعاً للإطارات."],
    "mark.yes": ["reached", "محقق"], "mark.no": ["not reached", "غير محقق"], "mark.unknown": ["cannot tell", "لا يمكن الجزم"],
    "part.gpu": ["Graphics card", "كرت الشاشة"], "part.cpu": ["Processor", "المعالج"], "part.ram": ["RAM", "الذاكرة RAM"],
    "level.minimum": ["Minimum", "الأدنى"], "level.recommended": ["Recommended", "الموصى به"],
    "check.unnamed": ["no model named", "لم يُذكر طراز"],
    "check.recommended": ["Meets recommended", "يحقق الموصى به"], "check.minimum": ["Meets minimum", "يحقق الحد الأدنى"],
    "check.below": ["Below the stated minimum, may still run", "أقل من الحد الأدنى المذكور، وقد تعمل"], "check.cannot_tell": ["Cannot tell", "لا يمكن الجزم"],
    "share": ["Copy link", "انسخ الرابط"], "share.done": ["Link copied", "نُسخ الرابط"],
    "share.manual": ["Copy it from the address bar", "انسخه من شريط العنوان"],
    "cmp.title": ["Compare two laptops", "قارن بين لابتوبين"],
    "cmp.intro": ["Same games, same settings, one scale.", "الألعاب نفسها والإعدادات نفسها على مقياس واحد."],
    "cmp.go": ["Compare", "قارن"],
    "cmp.settings": ["Estimates at {r}p, {s}. Numbers show the full range; the bright band is the most likely part.", "تقديرات عند {r}p، {s}. الأرقام هي المدى الكامل، والجزء المضيء هو الأرجح."],
    "cmp.a": ["A is faster: the ranges do not overlap.", "A أسرع: المديان لا يتداخلان."],
    "cmp.b": ["B is faster: the ranges do not overlap.", "B أسرع: المديان لا يتداخلان."],
    "cmp.aMaybe": ["A is probably faster, but the ranges overlap.", "A أسرع على الأرجح، لكن المديين يتداخلان."],
    "cmp.bMaybe": ["B is probably faster, but the ranges overlap.", "B أسرع على الأرجح، لكن المديين يتداخلان."],
    "cmp.same": ["No clear difference.", "لا فرق واضح."],
    "lib.title": ["Steam games", "ألعاب Steam"],
    "lib.label": ["Requirements check, not an FPS prediction", "فحص متطلبات، وليس توقعاً للإطارات"],
    "lib.intro": ["We compare your parts with the ones named on the game’s Steam page. When the page names no model, we cannot tell.",
        "نقارن قطع لابتوبك بالقطع المذكورة في صفحة اللعبة على Steam. وإذا لم تذكر الصفحة طرازاً فلا يمكننا الجزم."],
    "lib.limit": ["“Below the stated minimum” does not mean it will not run. In the 7 games where we can check, 94% of the measured results below the minimum still reached 30 FPS on low or medium settings. Almost all of them had a separate graphics card; for built-in graphics we have only 31 results (77%).",
        "«أقل من الحد الأدنى المذكور» لا تعني أن اللعبة لن تعمل. في الألعاب السبع التي يمكننا فحصها، 94% من النتائج المُقاسة تحت الحد الأدنى بلغت 30 إطاراً على الإعدادات المنخفضة أو المتوسطة. لكن معظمها بكرت شاشة منفصل؛ وللكروت المدمجة لدينا 31 نتيجة فقط (77%)."],
    "lib.search": ["Search by name", "ابحث بالاسم"], "lib.year": ["On Steam since", "على Steam منذ"], "lib.anyYear": ["Any year", "أي سنة"],
    "lib.sort": ["Order", "الترتيب"], "lib.popular": ["Most reviewed", "الأكثر تقييماً"], "lib.newest": ["Newest", "الأحدث"], "lib.name": ["Name", "الاسم"],
    "lib.filter": ["Filter by answer", "صفِّ حسب النتيجة"], "lib.all": ["All", "الكل"], "lib.more": ["Show more", "اعرض المزيد"],
    "lib.noComputer": ["Check your laptop first to compare it with these games.", "افحص لابتوبك أولاً لمقارنته بهذه الألعاب."],
    "lib.change": ["Change", "غيّره"],
    "lib.for": ["Compared with", "مقارنة مع"],
    "lib.count": ["{n} games, {shown} shown", "{n} لعبة، المعروض {shown}"],
    "lib.empty": ["No game fits. Try a shorter name or another filter.", "لا توجد لعبة مطابقة. جرّب اسماً أقصر أو مرشحاً آخر."],
    "hero.lead": ["Pick your graphics card, processor and game. See the FPS range to expect, and how sure we are.",
        "اختر كرت الشاشة والمعالج واللعبة. شاهد مدى الإطارات المتوقع (FPS) ومدى ثقتنا به."],
    "how.1.t": ["Pick your laptop", "اختر لابتوبك"],
    "how.1.p": ["Choose the graphics card and processor from our lists. Add your RAM if you know it.",
        "اختر كرت الشاشة والمعالج من القوائم. أضف حجم الذاكرة (RAM) إن كنت تعرفه."],
    "how.2.t": ["We estimate a range", "نقدّر مدى الأداء"],
    "how.2.p": ["A model trained on public benchmark results gives a low, middle and high FPS.",
        "نموذج مدرّب على نتائج اختبارات منشورة يعطي حداً أدنى ومتوسطاً وحداً أعلى للإطارات."],
    "how.3.t": ["Read the verdict", "اقرأ الحكم"],
    "how.3.p": ["The verdict uses the low end, to stay cautious. When data is too thin, we say so.",
        "الحكم مبني على الحد الأدنى من باب الحذر. وعندما تكون البيانات قليلة نقول ذلك."],
    "tool.title": ["Check your laptop", "افحص لابتوبك"],
    "form.gpu": ["Graphics card (GPU)", "كرت الشاشة (GPU)"],
    "form.cpu": ["Processor (CPU)", "المعالج (CPU)"],
    "form.game": ["Game", "اللعبة"],
    "form.resolution": ["Resolution", "الدقة"],
    "form.setting": ["Graphics setting", "إعداد الرسوميات"],
    "form.ramNote": ["RAM only triggers a warning below the game's minimum; it does not change the FPS estimate.",
        "الذاكرة تُظهر تحذيراً فقط إذا كانت أقل من الحد الأدنى للعبة؛ ولا تغيّر تقدير الإطارات."],
    "form.ramUnknown": ["Not sure", "لست متأكداً"],
    "form.go": ["Estimate performance", "قدّر الأداء"],
    "form.busy": ["Estimating…", "جارٍ التقدير…"],
    "form.slow": ["Still working…", "ما زلنا نعمل…"],
    "form.empty": ["Pick a graphics card and a processor from the lists to continue.", "اختر كرت الشاشة والمعالج من القوائم للمتابعة."],
    "form.unknown": ["That name is not in our data. Pick it from the list.", "هذا الاسم غير موجود في بياناتنا. اختره من القائمة."],
    "level.low": ["Low", "منخفض"], "level.med": ["Medium", "متوسط"], "level.high": ["High", "عالٍ"], "level.max": ["Max", "الأقصى"],
    "result.slow": ["Still working… the server is taking longer than usual.", "ما زلنا نعمل… الخادم يستغرق وقتاً أطول من المعتاد."],
    "result.ready": ["Estimate ready.", "التقدير جاهز."],
    "result.working": ["Working on your estimate.", "جارٍ إعداد التقدير."],
    "retry": ["Try again", "أعد المحاولة"],
    "label.unmeasured": ["Estimate, not measured", "تقدير، غير مُقاس"],
    "conf.low": ["Low", "منخفضة"], "conf.medium": ["Medium", "متوسطة"],
    "samples.none": ["sample count unavailable", "عدد العينات غير متاح"],
    "verdict.smooth": ["Smooth (60+ FPS expected)", "سلس (المتوقع 60 إطاراً أو أكثر)"],
    "verdict.playable": ["Playable (30+ FPS expected)", "قابل للعب (المتوقع 30 إطاراً أو أكثر)"],
    "verdict.borderline": ["Borderline (may drop below 30 FPS)", "على الحد (قد ينزل تحت 30 إطاراً)"],
    "verdict.unknown": ["Unknown - not enough data", "غير معروف - البيانات غير كافية"],
    "verdict.poor": ["Likely not playable (low end under 20 FPS)", "غالباً غير قابل للعب (الحد الأدنى تحت 20 إطاراً)"],
    "legend.smooth": ["Smooth", "سلس"], "legend.smooth.p": ["low end 60+ FPS", "الحد الأدنى 60 إطاراً أو أكثر"],
    "legend.playable": ["Playable", "قابل للعب"], "legend.playable.p": ["low end 30+ FPS", "الحد الأدنى 30 إطاراً أو أكثر"],
    "legend.borderline": ["Borderline", "على الحد"], "legend.borderline.p": ["low end 20 to 29 FPS", "الحد الأدنى من 20 إلى 29 إطاراً"],
    "legend.unknown": ["Unknown", "غير معروف"], "legend.unknown.p": ["too little data to say", "البيانات قليلة للحكم"],
    "legend.poor": ["Not playable", "غير قابل للعب"], "legend.poor.p": ["low end under 20 FPS", "الحد الأدنى تحت 20 إطاراً"],
    "catalog.empty": ["There are no games in the catalog yet.", "لا توجد ألعاب في القائمة بعد."],
    "card.steam": ["On Steam: {year}", "على Steam: {year}"],
    "settings.intro": ["Best picture quality where both of our models keep at least 30 FPS. Estimates, not a promise.",
        "أفضل جودة صورة يبقى فيها النموذجان عند 30 إطاراً على الأقل. تقديرات وليست وعداً."],
    "settings.ok": ["OK", "مناسب"], "settings.approximate": ["Approximate", "تقريبي"],
    "settings.cautious": ["Cautious (low-end) estimate: {fps} FPS", "تقدير حذر (الحد الأدنى): {fps} إطاراً"],
    "settings.both": ["Settings model low end: {a} FPS; website model low end: {b} FPS",
        "الحد الأدنى لنموذج الإعدادات: {a} FPS؛ ولنموذج الموقع: {b} FPS"],
    "settings.explain": ["None of the 12 menu options keeps 30 FPS in both models. The table shows which model accepts each option.",
        "لا يحقق أي من الخيارات الاثني عشر 30 إطاراً في النموذجين. يبيّن الجدول أي نموذج يقبل كل خيار."],
    "settings.tableNote": ["Yes means that model's low end is at least 30 FPS. Judged before rounding, so a rounded 30 can say no.",
        "«نعم» تعني أن الحد الأدنى في ذلك النموذج 30 إطاراً على الأقل، ويُحكم قبل التقريب."],
    "settings.show": ["Show details", "اعرض التفاصيل"],
    "settings.disagree": ["Our two models disagree about 30 FPS here, so we recommend no setting; start with 720p Low and see how it runs.",
        "يختلف نموذجانا هنا حول بلوغ 30 إطاراً، لذلك لا نوصي بإعداد؛ ابدأ بـ 720p منخفض وجرّب."],
    "settings.neither": ["Neither of our models promises 30 FPS at any setting; start with 720p Low and see how it runs.",
        "لا يَعِد أي من نموذجينا بـ 30 إطاراً في أي إعداد؛ ابدأ بـ 720p منخفض وجرّب."],
    "settings.option": ["Option", "الخيار"], "settings.model": ["Settings model low end", "الحد الأدنى لنموذج الإعدادات"],
    "settings.site": ["Website low end", "الحد الأدنى للموقع"], "yes": ["yes", "نعم"], "no": ["no", "لا"],
    "about.title": ["About the data", "عن البيانات"],
    "about.intro": ["What these numbers can and cannot tell you.", "ما تستطيع هذه الأرقام أن تخبرك به وما لا تستطيع."],
    "about.1.t": ["A range, not a promise", "مدى وليس وعداً"],
    "about.1.p": ["In our tests on graphics cards the model had not seen, about 8 in 10 results fell inside the range.",
        "في اختباراتنا على كروت لم يرها النموذج، وقعت نحو 8 من كل 10 نتائج داخل المدى."],
    "about.2.t": ["Built-in graphics are the weak spot", "الكروت المدمجة هي نقطة الضعف"],
    "about.2.p": ["We have little data for them, so ranges are very wide and the verdict is often “Unknown”.",
        "بياناتنا عنها قليلة، لذلك يكون المدى واسعاً جداً والحكم غالباً «غير معروف»."],
    "about.3.t": ["RAM is not modelled", "الذاكرة RAM ليست في النموذج"],
    "about.3.p": ["The RAM warning is a rule from the game’s store page. It is not a measured effect.",
        "تحذير الذاكرة قاعدة من صفحة اللعبة في المتجر، وليس أثراً مُقاساً."],
    "about.4.t": ["Not tested on real laptops yet", "لم يُختبر على لابتوبات حقيقية بعد"],
    "about.4.p": ["The data comes from public UserBenchmark results published on OpenML. Heat, drivers and power mode can change your FPS.",
        "البيانات من نتائج UserBenchmark المنشورة على OpenML. الحرارة والتعريفات ووضع الطاقة قد تغيّر الإطارات."],
    "give.note": ["The site cannot receive files yet. Keep your file and hand it to the project team.", "الموقع لا يستقبل الملفات بعد. احتفظ بملفك وسلّمه لفريق المشروع."],
    "give.table": ["Get the table (CSV)", "نزّل الجدول (CSV)"],
    "foot.note": ["Estimate, not a measurement.", "تقدير وليس قياساً."],
    "foot.credit": ["Game images: Steam / the game publishers; for a university demo. Some load directly from Steam.", "صور الألعاب: Steam / ناشرو الألعاب؛ لعرض جامعي. بعضها يُحمّل من Steam مباشرة."],
};
// ---- sentences that arrive from the server ----
const SERVER = [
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
const PATTERNS = [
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
const REASONS = [
    ["Below the stated minimum: ", "أقل من الحد الأدنى المذكور: "],
    ["Reaches the minimum. Below the recommended level: ", "يحقق الحد الأدنى. أقل من الموصى به: "],
    ["The store page gives nothing we can compare for: ", "لا تذكر صفحة المتجر ما يمكن مقارنته: "],
    ["We have no benchmark score for your: ", "لا توجد لدينا درجة اختبار لديك لـ: "],
];
const PART_WORDS = { "graphics card": "كرت الشاشة", "processor": "المعالج", "RAM": "الذاكرة RAM" };
const KEY = "epicrig-lang";
const stored = (() => {
    try {
        return localStorage.getItem(KEY);
    }
    catch {
        return null;
    }
})();
let lang = stored === "ar" || stored === "en" ? stored : navigator.language.startsWith("ar") ? "ar" : "en";
const listeners = [];
/** More texts and server sentences, or other words for the same key (full.ts). The page is written again at once. */
export function addTexts(texts, sentences) {
    Object.assign(TEXT, texts);
    SERVER.push(...sentences);
    apply();
    listeners.forEach((listener) => listener());
}
export const getLang = () => lang;
export function t(key, vars = {}) {
    const pair = TEXT[key];
    let text = pair ? pair[lang === "ar" ? 1 : 0] : key;
    for (const [name, value] of Object.entries(vars))
        text = text.replace(`{${name}}`, String(value));
    return text;
}
/** A server sentence in the page's language, or null when we have no translation for it. */
function translate(sentence) {
    if (lang === "en")
        return sentence;
    const exact = SERVER.find(([en]) => en === sentence);
    if (exact)
        return exact[1];
    for (const [pattern, arabic] of PATTERNS) {
        if (pattern.test(sentence))
            return sentence.replace(pattern, arabic);
    }
    const reason = REASONS.find(([en]) => sentence.startsWith(en));
    if (reason) {
        const parts = sentence.slice(reason[0].length, -1).split(", ");
        return `${reason[1]}${parts.map((part) => PART_WORDS[part] ?? part).join("، ")}.`;
    }
    return null;
}
/** Put a server sentence into a node; an untranslated one is marked as English so it reads left to right. */
export function setServerText(node, sentence) {
    const translated = translate(sentence);
    node.textContent = translated ?? sentence;
    if (translated === null) {
        node.lang = "en";
        node.dir = "ltr";
    }
    else {
        node.removeAttribute("lang");
        node.removeAttribute("dir");
    }
}
export function serverList(list, sentences) {
    list.replaceChildren(...sentences.map((sentence) => {
        const item = document.createElement("li");
        setServerText(item, sentence);
        return item;
    }));
}
function apply() {
    const root = document.documentElement;
    root.lang = lang;
    root.dir = lang === "ar" ? "rtl" : "ltr";
    root.classList.remove("wait"); // the words are in place: show the page (partials/head.html)
    document.querySelectorAll("[data-i18n]").forEach((node) => {
        node.textContent = t(node.dataset.i18n ?? "");
    });
    document.querySelectorAll("[data-i18n-label]").forEach((node) => {
        node.setAttribute("aria-label", t(node.dataset.i18nLabel ?? ""));
    });
}
export function onLang(listener) {
    listeners.push(listener);
}
/** The button shows the other language; pressing it switches and redraws. */
export function mountLanguage(button) {
    const label = () => {
        button.textContent = lang === "en" ? "العربية" : "English";
        button.lang = lang === "en" ? "ar" : "en";
    };
    button.addEventListener("click", () => {
        lang = lang === "en" ? "ar" : "en";
        try {
            localStorage.setItem(KEY, lang);
        }
        catch { /* private mode: the choice lasts for this visit */ }
        apply();
        label();
        listeners.forEach((listener) => listener());
    });
    apply();
    label();
}
