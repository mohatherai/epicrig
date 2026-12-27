# How to measure FPS for EpicRig

You need about 45 minutes, your laptop, one or more of the games below, and one free tool. Three runs per game and setting are enough.

## Which laptops and games help most

- Laptops with built-in graphics (Intel HD or UHD, Radeon Vega) or a GeForce MX card. We have almost no data for them.
- Start with Minecraft, Counter-Strike, League of Legends, Dota 2 and Grand Theft Auto V. Any other game in the site's list is also welcome.
- One game measured well is worth more than five measured in a hurry.

## Before you start

1. Plug the charger in and choose the best performance power mode in Windows.
2. Close browsers, downloads and other programs. Let the laptop rest for 5 minutes.
3. Look in Task Manager, Performance, and write down the processor, the graphics card and the RAM size. On the Memory page, "Slots used" helps you count the sticks: one stick is 1 channel, two equal sticks are normally 2 channels. If you are not sure, the free program CPU-Z shows the channels.
4. In the game, turn off V-Sync and every frame limit. A result stuck at 60 only tells us the limit.
5. Set the resolution inside the game to 1280x720, 1920x1080 or 2560x1440, full screen. If your screen is 1366x768, choose 1280x720. Turn off any upscaling (FSR, DLSS, XeSS) and dynamic resolution.
6. Choose one of the game's own presets: Low, Medium, High or the highest one. Do not mix settings.
7. Minecraft only: write the edition (Java or Bedrock), the version, the render distance and any mods in the notes. Without mods is best.

## The three runs

1. Play for 5 minutes first, so the laptop is warm. A cold laptop is faster than it will stay.
2. Choose a normal part of the game: a match against bots, or a walk through a busy place. Not a menu, and not a cutscene.
3. Record 60 seconds. Do the same thing in the same place each time.
4. Record 3 runs. If the averages differ by more than 10%, do 2 more. Keep all of them: do not delete the slow ones.
5. If you want to test another setting, change only that and record 3 runs again.

## With CapFrameX

1. Install it from [capframex.com](https://www.capframex.com) and open it before the game.
2. On the Capture page, see which key starts a recording and set the capture time to 60 seconds.
3. Start the game. Press the key when you are ready; it stops by itself.
4. On the Analysis page, open each recording. Copy "Average" to `avg_fps` and "1% Low Average" to `low_1pct_fps`.

## With MSI Afterburner

1. Install it from [msi.com](https://www.msi.com/Landing/afterburner/graphics-cards), together with RivaTuner Statistics Server, which it offers.
2. In Settings, on the Benchmark tab, choose one key to begin and one key to end a recording, and see where the results file is saved.
3. In the game, press the first key, play for 60 seconds, then press the second key.
4. Open the results file. Copy the average framerate to `avg_fps` and the 1% low framerate to `low_1pct_fps`.

## Write it down

1. Get the empty table, `template.csv`. Use one line per run, so 3 runs are 3 lines.
2. Write the full names, for example `Intel Core i5-8250U` and `Intel UHD Graphics 620`.
3. Write the date as `2026-12-23`, the resolution as `720`, `1080` or `1440`, and the setting as `low`, `med`, `high` or `max`.
4. In the notes, write anything unusual: running on battery, a hot room, an old driver. Do not write your name or other personal details.
5. Give the file to the project team. The website cannot receive files yet.

---

# كيف تقيس الإطارات (FPS) لموقع EpicRig

تحتاج إلى نحو 45 دقيقة، ولابتوبك، ولعبة أو أكثر من الألعاب أدناه، وأداة مجانية واحدة. ثلاث جولات لكل لعبة وإعداد تكفي.

## أي اللابتوبات والألعاب أنفع لنا

- اللابتوبات ذات الكرت المدمج (Intel HD أو UHD أو Radeon Vega) أو كرت GeForce MX. بياناتنا عنها شبه معدومة.
- ابدأ بـ Minecraft وCounter-Strike وLeague of Legends وDota 2 وGrand Theft Auto V. وأي لعبة أخرى في قائمة الموقع مرحّب بها.
- لعبة واحدة مقيسة بعناية أفضل من خمس على عجل.

## قبل أن تبدأ

1. وصّل الشاحن، واختر وضع الطاقة «أفضل أداء» في Windows.
2. أغلق المتصفح والتنزيلات والبرامج الأخرى، واترك اللابتوب يرتاح 5 دقائق.
3. افتح إدارة المهام (Task Manager) ثم الأداء، واكتب اسم المعالج وكرت الشاشة وحجم الذاكرة. في صفحة الذاكرة يساعدك عدد الفتحات المستخدمة: قطعة واحدة تعني قناة واحدة، وقطعتان متساويتان تعنيان عادةً قناتين. إن لم تكن متأكداً فبرنامج CPU-Z المجاني يعرض عدد القنوات.
4. داخل اللعبة أوقف V-Sync وأي حد للإطارات. النتيجة الثابتة عند 60 لا تخبرنا إلا بالحد.
5. اجعل الدقة داخل اللعبة 1280x720 أو 1920x1080 أو 2560x1440 وبملء الشاشة. إن كانت شاشتك 1366x768 فاختر 1280x720. أوقف رفع الدقة (FSR وDLSS وXeSS) والدقة المتغيرة.
6. اختر أحد إعدادات اللعبة الجاهزة: منخفض أو متوسط أو عالٍ أو الأعلى. لا تخلط الإعدادات.
7. في Minecraft فقط: اكتب في الملاحظات النسخة (Java أو Bedrock) ورقم الإصدار ومسافة الرؤية وأي إضافات. الأفضل بلا إضافات.

## الجولات الثلاث

1. العب 5 دقائق أولاً حتى يسخن اللابتوب. اللابتوب البارد أسرع مما سيبقى عليه.
2. اختر جزءاً عادياً من اللعبة: مباراة ضد الكمبيوتر أو جولة في مكان مزدحم. لا القوائم ولا المشاهد السينمائية.
3. سجّل 60 ثانية. افعل الشيء نفسه في المكان نفسه كل مرة.
4. سجّل 3 جولات. إن اختلفت المتوسطات بأكثر من 10% فأضف جولتين. احتفظ بها كلها ولا تحذف البطيئة.
5. إن أردت تجربة إعداد آخر فغيّره وحده وسجّل 3 جولات من جديد.

## باستخدام CapFrameX

1. ثبّته من [capframex.com](https://www.capframex.com) وافتحه قبل اللعبة.
2. في صفحة Capture اعرف الزر الذي يبدأ التسجيل، واجعل مدة التسجيل 60 ثانية.
3. شغّل اللعبة واضغط الزر عندما تكون جاهزاً؛ يتوقف التسجيل وحده.
4. في صفحة Analysis افتح كل تسجيل. انقل «Average» إلى `avg_fps` و«1% Low Average» إلى `low_1pct_fps`.

## باستخدام MSI Afterburner

1. ثبّته من [msi.com](https://www.msi.com/Landing/afterburner/graphics-cards) مع RivaTuner Statistics Server الذي يعرضه عليك.
2. في الإعدادات، في تبويب Benchmark، اختر زراً لبدء التسجيل وزراً لإنهائه، واعرف مكان حفظ ملف النتائج.
3. داخل اللعبة اضغط الزر الأول، والعب 60 ثانية، ثم اضغط الزر الثاني.
4. افتح ملف النتائج. انقل متوسط الإطارات (average framerate) إلى `avg_fps` و(1% low framerate) إلى `low_1pct_fps`.

## اكتب النتائج

1. خذ الجدول الفارغ `template.csv`. سطر واحد لكل جولة، أي 3 جولات في 3 أسطر.
2. اكتب الأسماء كاملة، مثل `Intel Core i5-8250U` و`Intel UHD Graphics 620`.
3. اكتب التاريخ بالشكل `2026-12-23`، والدقة `720` أو `1080` أو `1440`، والإعداد `low` أو `med` أو `high` أو `max`.
4. اكتب في الملاحظات أي شيء غير عادي: العمل على البطارية أو غرفة حارة أو تعريف قديم. لا تكتب اسمك أو أي معلومات شخصية.
5. سلّم الملف لفريق المشروع. الموقع لا يستقبل الملفات بعد.
