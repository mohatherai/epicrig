// Words of the site's search, [English, Arabic]. They come with it.
import { TEXT, type Pair } from "../text.js";

const FIND: Record<string, Pair> = {
  "find.hint": ["A game, a laptop or a page", "لعبة أو لابتوب أو صفحة"],
  "find.pages": ["Pages", "الصفحات"], "find.games": ["Games", "الألعاب"], "find.laptops": ["Laptops for sale", "لابتوبات معروضة"], "find.admin": ["Admin", "الإدارة"],
  "find.none": ["Nothing found. Try a shorter word.", "لم نجد شيئاً. جرّب كلمة أقصر."], "find.count": ["Results: {n}", "النتائج: {n}"],
  "find.move": ["move", "تنقّل"], "find.open": ["open", "افتح"], "find.shut": ["close", "أغلق"],
  "find.guide": ["Measuring guide", "دليل القياس"], "find.sell": ["Sell your laptop", "بع لابتوبك"], "find.login": ["Sign in", "تسجيل الدخول"], "find.market": ["Market", "السوق"],
  "find.a1": ["Shops and settings", "المتاجر والإعدادات"], "find.a2": ["Sales and money", "المبيعات والمال"], "find.a3": ["Private sellers", "البائعون الأفراد"],
};
Object.assign(TEXT, FIND);
