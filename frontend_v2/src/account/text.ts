// Texts of the account pages only (sign-in, join, my shop, admin), [English, Arabic]. Visitors of the other pages never load them.
import { TEXT, type Pair } from "../text.js";
import { SERVER } from "../text.server.js";

export const ACCOUNT: Record<string, Pair> = {
  "ac.k": ["For shops", "للمتاجر"], "ac.signin": ["Sign in", "تسجيل الدخول"], "ac.signout": ["Sign out", "تسجيل الخروج"],
  "ac.signinP": ["For shops that work with EpicRig. Checking a laptop never needs an account.", "للمتاجر التي تعمل مع EpicRig. فحص اللابتوب لا يحتاج إلى حساب أبداً."],
  "ac.phone": ["WhatsApp number", "رقم واتساب"], "ac.password": ["Password", "كلمة المرور"], "ac.show": ["Show the password", "أظهر كلمة المرور"],
  "ac.noaccount": ["No account? Shops join with an invite link from EpicRig.", "لا حساب لديك؟ تنضم المتاجر برابط دعوة من EpicRig."],
  "ac.forgot": ["Forgot the password? Ask EpicRig on WhatsApp to set a new one.", "نسيت كلمة المرور؟ اطلب من EpicRig عبر واتساب تعيين كلمة جديدة."],
  "ac.fill": ["Fill in the marked fields.", "املأ الحقول المحددة."], "ac.number": ["Write whole numbers in dinars, without letters.", "اكتب أرقاماً صحيحة بالدينار، بلا حروف."],
  "ac.differ": ["The two passwords are different.", "كلمتا المرور مختلفتان."], "ac.wait": ["One moment…", "لحظة…"],
  "ac.failed": ["That did not work. Check what you wrote.", "لم ينجح ذلك. راجع ما كتبته."],

  "jo.k": ["You are invited", "أنت مدعو"], "jo.t": ["Join EpicRig", "انضم إلى EpicRig"],
  "jo.p": ["Three short parts. Your page appears after EpicRig activates it.", "ثلاثة أجزاء قصيرة. تظهر صفحتك بعد أن يفعّلها EpicRig."],
  "jo.until": ["This link works once, until {date}.", "يعمل هذا الرابط مرة واحدة، حتى {date}."],
  "jo.badT": ["This link does not work", "هذا الرابط لا يعمل"], "jo.badP": ["It may be used, cancelled or too old. Ask EpicRig for a new one.", "ربما استُخدم أو أُلغي أو انتهت مدته. اطلب من EpicRig رابطاً جديداً."],
  "jo.1": ["Your shop", "متجرك"], "jo.2": ["Your plan", "خطتك"], "jo.3": ["The agreement", "الاتفاق"],
  "jo.shop": ["Shop name", "اسم المتجر"], "jo.owner": ["Your name", "اسمك"], "jo.city": ["City", "المدينة"], "jo.address": ["Address", "العنوان"],
  "jo.phoneP": ["You sign in with this number. It cannot be changed here.", "تسجّل الدخول بهذا الرقم. لا يمكن تغييره هنا."],
  "jo.new": ["Choose a password", "اختر كلمة مرور"], "jo.newP": ["At least 12 characters. It is stored so that nobody can read it.", "12 حرفاً على الأقل. تُحفظ بشكل لا يستطيع أحد قراءته."], "jo.again": ["The same password again", "كلمة المرور نفسها مرة أخرى"],
  "jo.accept": ["I have read the plan, the amounts and the agreement, and I accept them for this shop.", "قرأت الخطة والمبالغ والاتفاق، وأوافق عليها نيابة عن هذا المتجر."],
  "jo.box": ["Tick the box to accept, or close this page.", "حدّد المربع للموافقة، أو أغلق هذه الصفحة."],
  "jo.go": ["Accept and register", "أوافق وأسجّل"], "jo.saved": ["The date, the amounts and this text are saved with your answer.", "يُحفظ التاريخ والمبالغ وهذا النص مع جوابك."],

  "pl.plan": ["Plan", "الخطة"], "pl.subscription": ["Monthly subscription", "اشتراك شهري"], "pl.commission": ["Commission for each sale", "عمولة على كل عملية بيع"],
  "pl.fee": ["Each month", "كل شهر"], "pl.to": ["Device from {a} to under {b} IQD", "جهاز من {a} إلى أقل من {b} دينار"], "pl.from": ["Device from {a} IQD", "جهاز من {a} دينار فأكثر"],
  "pl.all": ["Any device", "أي جهاز"], "pl.version": ["Agreement version {n}", "نسخة الاتفاق {n}"],

  "sh.t": ["My shop", "متجري"], "sh.waiting": ["Waiting for activation", "بانتظار التفعيل"], "sh.active": ["Active", "مفعّل"], "sh.blocked": ["Blocked", "موقوف"],
  "sh.waitingP": ["You are registered. EpicRig checks your details, then activates the shop. Nothing is visible to visitors yet.", "تم تسجيلك. يراجع EpicRig بياناتك ثم يفعّل المتجر. لا شيء ظاهر للزوار بعد."],
  "sh.activeP": ["Your shop is active. Adding laptops comes in the next version.", "متجرك مفعّل. إضافة اللابتوبات تأتي في النسخة القادمة."],
  "sh.blockedP": ["Your shop is hidden from visitors. Ask EpicRig on WhatsApp.", "متجرك مخفي عن الزوار. تواصل مع EpicRig عبر واتساب."],
  "sh.details": ["Shop details", "بيانات المتجر"], "sh.agreement": ["What you accepted", "ما وافقت عليه"], "sh.accepted": ["Accepted on", "تاريخ الموافقة"], "sh.read": ["Read the agreement", "اقرأ الاتفاق"],
  "sh.change": ["Change the password", "غيّر كلمة المرور"], "sh.current": ["Present password", "كلمة المرور الحالية"], "sh.new": ["New password", "كلمة المرور الجديدة"],
  "sh.save": ["Save the new password", "احفظ كلمة المرور الجديدة"], "sh.changed": ["Password changed. Other devices are signed out.", "تغيّرت كلمة المرور. خرجت الأجهزة الأخرى من الحساب."],

  "ad.k": ["Only for you", "لك وحدك"], "ad.t": ["Admin", "الإدارة"], "ad.nav": ["Admin sections", "أقسام الإدارة"], "ad.shops": ["Shops", "المتاجر"], "ad.invites": ["Invites", "الدعوات"], "ad.settings": ["Settings", "الإعدادات"], "ad.account": ["My account", "حسابي"],
  "ad.noShops": ["No shop has registered yet.", "لم يسجّل أي متجر بعد."], "ad.noInvites": ["No invite yet.", "لا توجد دعوات بعد."],
  "ad.check": ["Compare before you activate: you invited “{name}”.", "قارن قبل التفعيل: أنت دعوت «{name}»."],
  "ad.activate": ["Activate", "فعّل"], "ad.block": ["Block", "أوقف"], "ad.unblock": ["Activate again", "فعّل من جديد"], "ad.activated": ["Shop activated.", "تم تفعيل المتجر."], "ad.blockedDone": ["Shop blocked.", "تم إيقاف المتجر."],
  "ad.owner": ["Owner", "المالك"], "ad.registered": ["Registered on", "تاريخ التسجيل"],
  "ad.make": ["Invite a shop", "ادعُ متجراً"], "ad.makeP": ["You get a link that works once. Send it on WhatsApp yourself.", "تحصل على رابط يعمل مرة واحدة. أرسله بنفسك عبر واتساب."],
  "ad.fee": ["Monthly fee (IQD)", "الاشتراك الشهري (دينار)"], "ad.makeGo": ["Make the link", "أنشئ الرابط"],
  "ad.ready": ["The link is ready", "الرابط جاهز"], "ad.once": ["Copy or send it now: it is shown only once. A new invite for the same number cancels it.", "انسخه أو أرسله الآن: يظهر مرة واحدة فقط. دعوة جديدة للرقم نفسه تلغيه."],
  "ad.local": ["This link opens only on this computer, because the site is not online yet.", "يفتح هذا الرابط على هذا الحاسوب فقط، لأن الموقع ليس على الإنترنت بعد."],
  "ad.copy": ["Copy the link", "انسخ الرابط"], "ad.send": ["Send on WhatsApp", "أرسل عبر واتساب"],
  "ad.message": ["EpicRig invites {shop} to join. This link works once, until {date}: {link}", "يدعو EpicRig متجر {shop} للانضمام. يعمل هذا الرابط مرة واحدة، حتى {date}: {link}"],
  "ad.cancel": ["Cancel", "ألغِ"], "ad.cancelled": ["Invite cancelled.", "أُلغيت الدعوة."], "ad.until": ["Until {date}", "حتى {date}"],
  "in.open": ["Open", "مفتوحة"], "in.used": ["Used", "مستخدمة"], "in.cancelled": ["Cancelled", "ملغاة"], "in.expired": ["Expired", "منتهية"],
  "ad.comT": ["Commission amounts", "مبالغ العمولة"], "ad.comP": ["One fixed amount for each price range. A change applies only to new invites: a shop keeps the amounts it accepted.", "مبلغ ثابت لكل نطاق سعر. يسري التغيير على الدعوات الجديدة فقط: يحتفظ كل متجر بالمبالغ التي وافق عليها."],
  "ad.comNone": ["Not decided yet. Commission invites stay closed until you save amounts here.", "لم تُحدَّد بعد. تبقى دعوات العمولة مغلقة حتى تحفظ المبالغ هنا."],
  "ad.upTo": ["Price under (IQD)", "السعر أقل من (دينار)"], "ad.higher": ["Any higher price", "أي سعر أعلى"], "ad.amount": ["Commission (IQD)", "العمولة (دينار)"], "ad.add": ["Add a price range", "أضف نطاق سعر"], "ad.remove": ["Remove", "احذف"], "ad.save": ["Save the amounts", "احفظ المبالغ"], "ad.saved": ["Amounts saved.", "حُفظت المبالغ."],
  "ad.termsT": ["The agreement", "الاتفاق"], "ad.termsP": ["Shops read and accept this text. Publishing makes a new version; shops that accepted an old one keep it.", "تقرأ المتاجر هذا النص وتوافق عليه. النشر ينشئ نسخة جديدة؛ ومن وافق على نسخة قديمة يبقى عليها."],
  "ad.draft": ["Draft, not published. A local lawyer should read it. Decide the point between [[ and ]] first.", "مسودة غير منشورة. ينبغي أن يقرأها محامٍ محلي. حدّد أولاً النقطة بين [[ و ]]."], "ad.inForce": ["Version {n} is in force since {date}.", "النسخة {n} سارية منذ {date}."],
  "ad.en": ["English text", "النص الإنجليزي"], "ad.ar": ["Arabic text", "النص العربي"], "ad.publish": ["Publish", "انشر"], "ad.published": ["Agreement published.", "نُشر الاتفاق."],
};

// Every "no" of the server (backend_new/business/problems.py).
export const PROBLEMS: Pair[] = [
  ["Please sign in.", "يرجى تسجيل الدخول."],
  ["The phone number or the password is wrong.", "رقم الهاتف أو كلمة المرور غير صحيحة."],
  ["Too many wrong tries. Wait 15 minutes, then try again.", "محاولات خاطئة كثيرة. انتظر 15 دقيقة ثم أعد المحاولة."],
  ["This account is blocked. Ask EpicRig.", "هذا الحساب موقوف. تواصل مع EpicRig."],
  ["You are not allowed to do this.", "غير مسموح لك بهذا."],
  ["Write the phone number like 07701234567 or 9647701234567.", "اكتب رقم الهاتف مثل 07701234567 أو 9647701234567."],
  ["The password needs at least 12 characters.", "يجب ألا تقل كلمة المرور عن 12 حرفاً."],
  ["This link does not work. Ask EpicRig for a new one.", "هذا الرابط لا يعمل. اطلب من EpicRig رابطاً جديداً."],
  ["This phone number already has an account.", "لهذا الرقم حساب بالفعل."],
  ["The agreement has changed. Read it again, then accept.", "تغيّر الاتفاق. اقرأه من جديد ثم وافق."],
  ["Publish the agreement in Settings first.", "انشر الاتفاق في الإعدادات أولاً."],
  ["Set the commission amounts in Settings first.", "حدّد مبالغ العمولة في الإعدادات أولاً."],
  ["Write the monthly fee.", "اكتب الاشتراك الشهري."],
  ["Each price must be higher than the one before, and the last row must have no upper price.", "يجب أن يكون كل سعر أعلى من الذي قبله، وألا يكون للصف الأخير سعر أعلى."],
  ["The agreement still has an open point between [[ and ]].", "ما زالت في الاتفاق نقطة مفتوحة بين [[ و ]]."],
  ["Nothing was changed. Load the page again.", "لم يتغيّر شيء. حمّل الصفحة من جديد."],
];
Object.assign(TEXT, ACCOUNT);
SERVER.push(...PROBLEMS);
