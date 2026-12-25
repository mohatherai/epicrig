// Texts of the market: the public pages and a shop's own laptop form, [English, Arabic].
import { TEXT, type Pair } from "../text.js";

export const MARKET: Record<string, Pair> = {
  "sec.list": ["Shops", "المتاجر"], "sec.detail": ["Laptop", "اللابتوب"],
  "mk.k": ["Market", "السوق"], "mk.t": ["Laptops from real shops, with the FPS next to the price", "لابتوبات من متاجر حقيقية، والإطارات بجانب السعر"],
  "mk.p": ["Pick a shop to see its laptops. You pay in the shop, not here.", "اختر متجراً لترى لابتوباته. الدفع في المتجر وليس هنا."],
  "mk.none": ["No shop has joined yet.", "لم ينضم أي متجر بعد."], "mk.noLaptops": ["This shop shows no laptop right now.", "لا يعرض هذا المتجر أي لابتوب حالياً."],
  "mk.gone": ["This page does not exist, or it is hidden now.", "هذه الصفحة غير موجودة أو مخفية الآن."], "mk.back": ["See the shops", "شاهد المتاجر"],
  "mk.list": ["Laptops", "اللابتوبات"], "mk.wa": ["Ask on WhatsApp", "اسأل على واتساب"], "mk.ask": ["Hello, is this laptop still available? {name}, {price}", "مرحباً، هل ما زال هذا اللابتوب متوفراً؟ {name}، {price}"],
  "mk.new": ["New", "جديد"], "mk.used": ["Used", "مستعمل"], "mk.price": ["Price", "السعر"], "mk.pay": ["You pay in the shop. EpicRig takes no money from you.", "الدفع في المتجر. لا يأخذ EpicRig منك أي مال."],
  "mk.updated": ["Price from {date}", "السعر بتاريخ {date}"], "mk.shop": ["Sold by", "البائع"],
  "mk.specs": ["Specs", "المواصفات"], "mk.disk": ["Storage", "التخزين"], "mk.screen": ["Screen", "الشاشة"], "mk.state": ["Condition", "الحالة"], "mk.warranty": ["Warranty", "الضمان"], "mk.months": ["{n} months", "{n} شهراً"], "mk.noWarranty": ["None", "لا يوجد"],
  "mk.ssd": ["SSD", "SSD"], "mk.hdd": ["HDD", "HDD"], "mk.both": ["SSD + HDD", "SSD + HDD"], "mk.words": ["What the shop says", "كلام المتجر"],
  "mk.strength": ["Strength", "القوة"], "mk.runs": ["{n} of {all} games reach 30 FPS", "{n} من {all} لعبة تصل إلى 30 إطاراً"], "mk.runsAt": ["At {res}p {set}, counted from the low end of our estimate.", "على {res}p {set}، محسوبة من الحد الأدنى لتقديرنا."],
  "mk.noEstimate": ["No FPS estimate for these parts", "لا يوجد تقدير إطارات لهذه القطع"],
  "mk.fps": ["What it can play", "ماذا يشغّل"], "mk.fpsp": ["Estimates for these parts, not measured on this laptop.", "تقديرات لهذه القطع، وليست قياسات على هذا اللابتوب."],
  "mk.photo": ["{name}, photo {n}", "{name}، صورة {n}"], "mk.photos": ["Photos", "الصور"],

  "la.t": ["My laptops", "لابتوباتي"], "la.none": ["No laptop yet.", "لا يوجد لابتوب بعد."], "la.add": ["Add a laptop", "أضف لابتوباً"], "la.edit": ["Edit", "عدّل"], "la.editT": ["Edit the laptop", "عدّل اللابتوب"],
  "la.show": ["Show", "أظهر"], "la.hide": ["Hide", "أخفِ"], "la.visible": ["Visible", "ظاهر"], "la.hidden": ["Hidden", "مخفي"], "la.see": ["See its page", "شاهد صفحته"], "la.seeShop": ["See my public page", "شاهد صفحتي العامة"],
  "la.shown": ["Visitors see it now.", "يراه الزوار الآن."], "la.gone": ["Hidden from visitors.", "أُخفي عن الزوار."], "la.saved": ["Laptop saved.", "حُفظ اللابتوب."],
  "la.title": ["Name", "الاسم"], "la.price": ["Price (IQD)", "السعر (دينار)"], "la.disk": ["Storage (GB)", "التخزين (GB)"], "la.diskType": ["Storage type", "نوع التخزين"], "la.inches": ["Screen size (inches)", "حجم الشاشة (بوصة)"],
  "la.pixels": ["Screen resolution", "دقة الشاشة"], "la.hz": ["Refresh rate (Hz)", "معدل التحديث (Hz)"], "la.warranty": ["Warranty (months)", "الضمان (أشهر)"], "la.ram": ["RAM (GB)", "الذاكرة RAM (GB)"], "la.words": ["Description", "الوصف"], "la.unset": ["Not said", "غير محدد"],
  "la.pick": ["Pick from the list, so visitors see the FPS.", "اختر من القائمة ليرى الزوار الإطارات."], "la.unknown": ["Not in our list. You can save it, but its page shows no FPS.", "ليس في قائمتنا. يمكنك حفظه، لكن صفحته لن تعرض الإطارات."],
  "la.photos": ["Add photos", "أضف صوراً"], "la.photosP": ["Your own photos: JPEG, PNG or WebP, at most 5 MB each and 8 in all. The first one is the cover.", "صورك أنت: JPEG أو PNG أو WebP، بحد أقصى 5 MB للصورة و8 صور. الأولى هي الغلاف."],
  "la.chosen": ["New photos: {n}. They are sent when you save.", "صور جديدة: {n}. تُرسل عند الحفظ."], "la.sending": ["Sending photo {n} of {all}…", "إرسال الصورة {n} من {all}…"], "la.first": ["Make cover", "اجعلها الغلاف"], "la.cover": ["Cover", "الغلاف"], "la.remove": ["Remove", "احذف"],
  "la.live": ["Show it to visitors", "أظهره للزوار"], "la.save": ["Save the laptop", "احفظ اللابتوب"], "la.close": ["Close", "أغلق"],
  "la.badNumber": ["One number is missing or not possible. Look at the marked field.", "رقم ناقص أو غير ممكن. راجع الحقل المحدد."], "la.badPixels": ["Write the resolution like 1920x1080.", "اكتب الدقة مثل 1920x1080."],
  "la.badKind": ["Only JPEG, PNG or WebP photos.", "صور JPEG أو PNG أو WebP فقط."], "la.badSize": ["A photo can have at most 5 MB.", "حجم الصورة 5 MB كحد أقصى."], "la.badCount": ["At most 8 photos for one laptop.", "8 صور كحد أقصى للابتوب."],
};
Object.assign(TEXT, MARKET);
