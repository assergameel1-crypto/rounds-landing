"""Hadi for customers: the conversation logic only (no network, no channel code).

Separate from the internal Discord Hadi on purpose: this one knows public facts about Rounds and
nothing else. It has no access to company files, costs, or the registrations list.

handle(text, state, channel, llm=None) -> (replies, state)
  1. safety, handoff, opt-out and price are fixed answers: never left to a model
     (owner, 2026-12-23: "he must understand". A fixed answer goes out as is only when the message is that
     one short question, asked for the first time. A longer or mixed message, or the same question again,
     goes to Claude, who reads all of it and answers with the approved line as his source)
     (owner, 2026-12-23, evening: «انا اورليدي سجلت على اللينك» got the link again, because the word «اللينك»
     was read as a choice before Claude saw the message. So when Claude is available, no keyword decides what a
     person MEANS: he reads the message and says what happens next (`step`); the code only carries it out. The
     keyword rules below decide only danger, opt-out, age, the fixed facts, and when Claude is down)
     (owner, 2026-12-24: «مش عايز ردود جاهزة». So with Claude there, no approved line goes out by itself any more,
     not even for the one short question: every message is read and answered by Claude, the approved line is only his
     source, and guard() is the rail. Fixed text is left for danger, opt-out, age, a handover, the sign-up steps and
     Claude being down)
  2. public questions come from FAQ (same facts as the website)
  3. three short questions (role, from/to, time), then the sign-up form link. Consent, birth date and
     gender are taken by the form only, so nothing is registered from the chat
  4. when Claude is available (llm), it writes every other reply in Hadi's voice (PERSONA.md) from the
     approved facts (BUSINESS.md) and may fill in what the person said; its reply must pass guard(),
     and the sign-up link is always added by this code, never by the model. If Claude is down or its
     reply is blocked, the fixed FAQ answers and questions below take over, so nobody is left waiting
"""
import random
import re
import time

FORM = "https://rounds-eg.com/?signup=1&src=hadi_{channel}"
INTRO = "أهلاً بيك 👋 أنا هادي."  # owner, 2026-12-22: just the name. Asked directly, he still says he is automated.
ASK = {
    "role": "معاك عربية وعايز تشارك مشوارك، ولا بتدوّر على مشوار؟",
    "from": "مشوارك بيبدأ منين؟",
    "to": "ورايح فين؟",
    "time": "بتخرج الساعة كام وبترجع الساعة كام تقريباً؟",
}
ORDER = ["role", "from", "to", "time"]
# The same question in other words: the net under Claude, so nobody ever reads one question twice in a row (25 Dec 2026).
AGAIN = {
    "role": "يعني المشوار بعربيتك، ولا مع حد رايح نفس السكة؟",
    "from": "المشوار بيبدأ من أنهي منطقة؟",
    "to": "والمشوار بيخلص في أنهي منطقة؟",
    "time": "خليني أتأكد من الميعادين: الخروج الساعة كام، والرجوع الساعة كام؟",
}
# Answers worded by the owner on 2026-12-22. Fixed text: the model never writes these.
SOCIAL = ("فيسبوك: https://facebook.com/rounds.egypt\n"
          "إنستجرام: https://instagram.com/rounds.egypt\n"
          "تيك توك: https://tiktok.com/@rounds.egypt")
SAY_PRICE = "سعر الاشتراك لسه ما اتعلنش. البحث عن مشوار وإرسال الطلب مجاناً."
# owner, 29 Dec 2026: the amount beside «للكرسي» in the app is what the car owner writes himself, for one trip in one direction. Not our price.
SAY_SEAT = "مبلغ الكرسي في التطبيق صاحب العربية هو اللي بيحدده بنفسه، وهو مساهمة شريك واحد في المشوار الواحد، رايح بس أو راجع بس. ده مش اشتراك راوندز."
# The iPhone app is out in the Egypt store since 29 Dec 2026; Android is not public yet. When it is: change LIVE, SAY_LAUNCH and BUSINESS.md.
APP_IOS = "https://apps.apple.com/eg/app/id6850695557"
APP_ANY = "https://apps.apple.com/app/id6850695557"  # opens the person's own store: for an Apple account outside Egypt (since 30 Dec 2026, not in the EU)
LIVE = f"التطبيق نزل على الآيفون، حمّله من هنا:\n{APP_IOS}\nولو معاك أندرويد، هينزل قريب جداً وهنبلغك."
SAY_LAUNCH = LIVE
# Customer service, owner 29 Dec 2026: everyone who writes to us is told they can reach us at any time. The only two numbers Hadi may write.
CARE_WA, CARE_CALL = "01278301122", "01215559235"
CONTACT = f"وتقدر تتواصل معانا في أي وقت. خدمة العملاء:\nواتساب: {CARE_WA}\nاتصال: {CARE_CALL}"
SAY_INSURANCE = ("التأمين هو التأمين المتعارف عليه على العربية نفسها: التأمين الإجباري، وأي تأمين اختياري "
                 "صاحب العربية عامله مع شركة تأمين.")
SAY_KIDS = "كل مستخدمي راوندز لازم يكونوا 18 سنة أو أكتر، فمش هينفع لمشاوير الأطفال."
SAY_COMPANY = "راوندز منتج من جبريا للتكنولوجيا، شركة مصرية. سجل تجاري 312917، وبطاقة ضريبية 100-938-353."
SAY_OFFERS = "العروض بنعلن عنها على صفحاتنا، تابعنا هناك:\n" + SOCIAL
# owner, 2026-12-22: after the sign-up step, invite the person to follow and share the pages.
FOLLOW = "وتابعنا وشارك صفحاتنا مع اللي رايحين نفس سكتك:\n" + SOCIAL


# «6.30» and «٦٫٣٠» are half past six: read as «6:30» everywhere. It used to be heard as 6, and counted as two hours (QA, 28 Dec 2026). Dates (15.03.1995) stay as they are.
DOT_TIME = re.compile(r"(?<![\d./])([01]?\d|2[0-3])[.,٫](?=[0-5]\d(?![\d./]))")


def fold(s):
    s = re.sub(r"[\u064b-\u0652\u0640]", "", str(s or "").lower())
    s = s.translate(str.maketrans("أإآٱىةؤئ٠١٢٣٤٥٦٧٨٩", "ااااىهوي0123456789".replace("ى", "ي")))
    s = DOT_TIME.sub(r"\1:", s)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s:]", " ", s)).strip()


def rx(*words):
    return re.compile("|".join(fold(w) if not w.startswith("~") else w[1:] for w in words))


# An hour as people write it, in digits or in words, on folded text: «7», «7:30», «سبعه», «الساعه اربع», «وبرجع لخمسه».
# It never decides what time was meant (Claude does, with «سبعه الي ربع» and every other spelling): it only says that an hour was given.
_COUNTED = r"(?!\s*(?:ايام|يوم|مرات|مره|اشخاص|افراد|ناس|شهور|شهر|اسابيع|سنين|سنه|عربيات|عربيه|عيال|ولاد|دقايق|دقيقه|ساعات|كيلو)(?:\s|$))"
HOUR_WORDS = (r"(?<!\S)(?<!يوم )(?<!الا )(?:و|ل|ع)?(?:واحده|اتنين|اثنين|تلاته?|ثلاثه?|اربعه?|خمسه?|سته|سبعه?|تمانيه|تمنيه|تمانه|ثمانيه|تسعه?|عشره?|حداشر|احداشر|اتناشر|اثناشر)"
              r"(?=\s|$)" + _COUNTED)
HOURS = re.compile(r"(?<![\d:])(?:[01]?\d|2[0-4])(?::[0-5]\d)?(?![\d:])" + _COUNTED + "|" + HOUR_WORDS)
ABOUT_TIMES = re.compile(r"الساعه|الصبح|صباحا|الفجر|الضهر|العصر|المغرب|بالليل|مساء|بخرج|بنزل|بتحرك|برجع|راجع|رجوع|مواعيد|ميعاد")
WAY_BACK = re.compile(r"راجع|رجوع|ارجع|برجع|بروح")
CLOCK = re.compile(r"(?:[01]\d|2[0-3]):[0-5]\d")


DANGER = rx("تحرش", "اتحرش", "خطف", "بيهددني", "هددني", "ضربني", "عملت حادثه", "عملنا حادثه", "في خطر", "الحقوني", "سرقني")
HUMAN = rx("اكلم حد", "اكلم انسان", "اكلم بني ادم", "اكلم موظف", "اكلم مسؤول", "خدمه العملا", "حد يكلمني", r"~(?:^|\s)و?كلموني", "رقم المدير", "3ayez akalem", "talk to (?:a )?(?:human|person|agent)")
ANGRY = rx(r"~(?:^|\s)(?:نصب|نصاب\w*|زفت)(?:\s|$)", "حراميه", "شكوى", "اشتكي", "وحش جدا", "بتستهبل", "زهقت")
ACCUSES = rx(r"~(?:^|\s)(?:نصب|نصاب\w*)(?:\s|$)", "حراميه", "شكوى", "شكوي", "اشتكي")
STOP = rx("متبعتوش", "ماتبعتوش", "مش عايز رسايل", "وقف الرسايل", "~^(stop|وقف|الغاء)$")
PRICE = rx("السعر", "سعر", "اسعار", "بكام", "كام جنيه", "الاشتراك كام", "قيمه الاشتراك", "كام في الشهر", "تكلفه", "تكلفت", "بتاخدوا كام", "هدفع كام", "رسوم", "how much", "price", "bkam", "be kam")
SEAT = rx("كرسي", "كراسي", "seat")
SUBSCRIPTION = rx("اشتراك", "اشترك", "عضويه", "subscription")
PRICE_MORE = rx("كام", "تقريبا", "حدود", "رقم")
MINOR = re.compile(r"(?:سني|عمري)\s*(\d{1,2})(?!\d)|(?:عندي|انا)\s*(\d{1,2})\s*(?:سنه|سنين)")
KIDS = rx("ولادي", "عيالي", "ابني", "بنتي", r"~(?:^|\s)ولاد(?:\s|$)", "اطفال")
COMPANY = rx("مين انتو", "انتو مين", "شركه ايه", "سجل تجاري", "مرخص", "تبع مين", "شركه مين", "صاحب الشركه", "صاحب راوندز", "المالك", "المؤسس", "مين عمل", "مين وراه", "المدير")
LAUNCH = rx(r"~ينزل ?امتي|امتي ?ينزل|هينزل|التطبيق ?نزل|نزل ?التطبيق|احمل|تحميل|انزل التطبيق|فين التطبيق|لينك التطبيق|download|when.*launch")
OFFERS = rx(r"~(?:^|\s)(?:ال)?(?:عرض|عروض|خصم|خصومات|كوبون|برومو)(?:\s|$)|offer|promo|discount")
INSURANCE = rx("تامين", "حادثه", "حوادث", "insurance", "accident")
BOT = rx("انت بوت", "انت روبوت", "انت انسان", "انت حقيقي", "ذكاء اصطناعي")

FAQ = [
    (rx("مسابقه", "تخمين", "سنه مجان", "شهر مجان"),
     "المسابقة: خمّن سعر الاشتراك في كومنت على بوست المسابقة في صفحتنا. النتيجة هتتعلن يوم إعلان السعر الرسمي."),
    (rx("تاكسي", "توصيله", "سواق", "اوبر", "طلب عربيه"),
     "راوندز مش تاكسي. صاحب العربية رايح مشواره أصلاً، وبيشارك الطريق والمصاريف مع ناس رايحين نفس السكة."),
    (rx("امان", "امن", "اضمن", "ثقه", "اثق", "خايف", "خايفه"),
     "فريق راوندز بيراجع هوية صاحب العربية ورخصه قبل أول راوند. وفي التطبيق تقدر تبعت رابط مشوارك لحد تثق فيه، وتبلّغ عن أي مستخدم أو تحظره."),
    (rx("بنات بس", "سيدات", "ستات", "للبنات"),
     "أيوه، فيه راوندات للسيدات بس."),
    (rx("عموله", r"~(?:^|\s)نسبه", "بتكسبوا", "بتاخدوا ايه"),
     "راوندز مش بياخد عمولة على مصاريف المشوار. شريك المشوار بيحتاج عضوية قبل التأكيد النهائي، وسعرها لسه ما اتعلنش."),
    (rx("نتقاسم", "البنزين", "المصاريف", "ادفع لمين"),
     "صاحب العربية بيوضّح مساهمة كل شريك قبل ما تنضم، وبتتفقوا على الدفع بينكم مباشرة."),
    (rx("بياناتي", "خصوصيه", "رقمي يظهر", "تليفوني"),
     "قبل التأكيد بيظهر المسار التقريبي والمواعيد واسمك الأول وتقييماتك، وصورتك لو ضفتها. التفاصيل في سياسة الخصوصية على rounds-eg.com"),
    (rx("مين انتو", "انتو مين", "شركه ايه", "سجل تجاري", "مرخص"),
     "راوندز منتج من جبريا للتكنولوجيا، شركة مصرية. سجل تجاري 312917، وبطاقة ضريبية 100-938-353."),
    (rx("يعني ايه راوندز", "ايه راوندز", "بتعملو ايه", "ايه الفكره", "التفاصيل", "تفاصيل", "بيشتغل ازاي"),
     "راوندز بيوصّلك بناس رايحين نفس سكتك في نفس ميعادك، فتشاركوا المشوار ومصاريف البنزين."),
]
WANT_FORM = rx("اسجل", "نسجل", "تسجيل", "اللينك", "لينك", "فورم", "اشترك ازاي", "register", "sign ?up", "link")
NO_CAR = rx("معنديش عربيه", "ماعنديش", "معيش", "مش معايا", "من غير عربيه", "مفيش عربيه", "ma3andeesh", "ma3nd")
OWNER = rx("3andy 3arab", "ma3aya 3arab", "have a car", r"~(?:عندي|معايا) \d+ عربي", "معايا عربيه", "عندي عربيه", "صاحب عربيه", "صاحبه عربيه", "بعربيتي", "عربيتي", "~^(عربيه|معايا|عندي)$")
PARTNER = rx("بدور", "ادور", "badawar", "need a ride", "عايز اركب", "عايز مشوار", "محتاج مشوار", "محتاجه مشوار", "عايزه مشوار", "عاوز مشوار", "عاوزه مشوار", "شريك")
TIME = re.compile(r"(?:الساعه\s*)?\b(\d{1,2})(?::(\d{2}))?\s*(ونص|وربع)?\s*(الصبح|صباحا|ص|الضهر|العصر|المغرب|بالليل|مساء|م)?")
THANKS = rx(r"~^(?:شكرا.*|متشكر.*|تسلم.*|تمام|ماشي|اوك|ok|thanks.*|thank you)$")
NOT_PLACE = rx(r"~^(?:لا|لأ|اه|ايوه|نعم|تمام|ماشي|مش .*|معرفش|مواعيدي.*|عادي|اي مكان)$", "بكام", "كام", "ليه", "ازاي", "ايه", "امتي", "بوت", "هل ", "ممكن")
# The third opening button, or the same said by hand: they have a question and have not asked it yet.
HAS_QUESTION = rx(r"~^(?:(?:انا )?(?:عندي|ليا|لي|عايز اسال|عاوز اسال|حابب اسال|ممكن اسال|ممكن) )?(?:سوال|استفسار|اسال)(?: تاني| بس)?$")
MENU = ("معايا عربية", "بدوّر على مشوار", "عندي سؤال")  # the opening buttons; each is 20 characters or fewer (WhatsApp's limit)
MENU_WORDS = {fold(x) for x in MENU[:2]}
GREET = rx("~^(السلام عليكم.*|سلام.*|هاي|اهلا.*|مرحبا|صباح.*|مساء.*|hi|hello|ازيك.*)$")

BAD = re.compile(r"سواق|سائق|راكب|ركاب|ركوب|(?:^|\s)[اتيهن]?[تي]?ركب|نقل ذكي|كاربول|carpool|اوبر|uber|كريم|careem|اندرايف|in ?drive|ديدي|didi", re.I)
MONEY = re.compile(r"\d[\d,.]*\s*(?:جنيه|ج\.م|egp|%|في الميه|دولار)", re.I)
CURRENCY = re.compile(r"(?:^|\s)(?:ب|ال)?(?:جنيه|جنيهات|قرش|دولار|ريال)(?:\s|$)")  # Hadi has no amount to say, in digits or in words
NUMBERS = re.compile(r"\d|(?:^|\s)ب?(?:عشره|عشرين|تلاتين|اربعين|خمسين|ستين|سبعين|تمانين|تسعين|ميه|ميتين|(?:تلت|ربع|خمس|ست|سبع|تمن|تسع)ميه)(?:\s|$)")
DATES = re.compile(r"\d|يناير|فبراير|مارس|ابريل|مايو|يونيو|يوليو|اغسطس|سبتمبر|اكتوبر|نوفمبر|ديسمبر|بكره|النهارده"
                   r"|(?:الاسبوع|الشهر|السنه|الايام) (?:ده|دي|الجاي|الجايه|اللي جاي|اللي جايه)|(?:خلال|بعد) (?:يوم|اسبوع|شهر|ايام|كام)")
COVER = re.compile(r"غطي|تغطيه|تعويض|تعوض|يعوض|هندفع|هيدفع|بيدفع|مومن علي|وثيق|وثاق")
PEOPLE = re.compile(r"(?:^|\s)اسر(?:\s|$)|عصام|يونس|المؤسس اسمه|صاحب الشركه اسمه")
PROMISE = re.compile(r"اضمن لك|نضمن|مضمون|اكيد هتلاقي|اول 100|3 شهور"
                     r"|(?:بلغت|هبلغ|كلمت|هكلم) (?:فريق|الفريق|حد)"  # nobody was told anything: only hand() does that
                     r"|(?:هنكلمك|هنتواصل معاكي?|هيكلمك|هيكلموك) (?:النهارده|بكره|خلال|بعد|الاسبوع|في خلال)")
LINK = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|net|org|io|me|ly|co|app|link|gl|cc|xyz|info|site|online)\b\S*|\b[\w-]+\.[a-z]{2,6}/\S*", re.I)


OUR_PAGES = re.compile(r"(?:https?://)?(?:www\.)?(?:facebook\.com/rounds\.egypt|instagram\.com/rounds\.egypt|tiktok\.com/@rounds\.egypt)/?", re.I)


def without_care(text):
    """The text without our own two customer-service numbers: they are neither a price, a date nor someone's phone."""
    return re.sub(rf"(?<!\d)(?:{CARE_WA}|{CARE_CALL})(?!\d)", " ", str(text or ""))


def guard(text):
    """Return the reason a model reply must not be sent, or None if it is fine."""
    t = str(text or "").strip()
    f = fold(t)
    if not t:
        return "empty"
    if len(t) > 450:
        return "too long"
    if BAD.search(f):
        return "forbidden word"
    if CURRENCY.search(f) or MONEY.search(t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))):
        return "price or number"
    if PROMISE.search(f):
        return "promise"
    if PEOPLE.search(f):
        return "personal detail"
    for u in LINK.findall(t.replace("info@rounds-eg.com", "")):
        u = u.rstrip(".,،؛!؟?)»\"'")
        if OUR_PAGES.fullmatch(u) or u.rstrip("/") in (APP_IOS, APP_ANY):
            continue
        if not re.match(r"^(?:https?://)?(?:www\.)?rounds-eg\.com(?:[/?#]|$)", u, re.I):
            return "foreign link"
    if re.search(r"01[0125]\d{8}", without_care(t)):
        return "phone number"
    return None


ARRIVED = re.compile(r"تسجيلك (?:خلاص |كده |عندنا |بقي |كله )?(?:وصل|واصل|موجود|متسجل|اتسجل|تمام|سليم|كامل|مظبوط|متاكد)|(?:^|\s)(?:انت|انتي) (?:خلاص )?مسجله?(?:\s|$)"
                     r"|(?<!ما )(?:^|\s)لقيت(?:ه|ها)?(?: تسجيلك|$|\s*:)|متاكدين من تسجيلك")


TOLD_TEAM = re.compile(r"(?:^|\s)(?:وصلت|هوصل|بوصل|بعت|هبعت|حولت|هحول)\S*\s(?:\S+\s){0,3}(?:لل?فريق|لفريق|للدعم|لخدمه)")


def nobody_told(turn):
    """He says the team was told, and did not mark it: nobody would hear (alerts.py sends only what is marked)."""
    return "nobody told" if TOLD_TEAM.search(fold(turn.get("reply"))) and turn.get("team") not in ("tech", "care") else None


def false_arrival(text, st):
    """We looked, the registration is not there, and the reply says it is. «If the screen showed it» and a question are fine."""
    if st.get("reg_status") is not False:
        return None
    for part in re.split(r"(?<=[.!؟?])\s+|\n+", str(text or "")):
        f = fold(part)
        if ARRIVED.search(f) and not re.search(r"[؟?]\s*$", part.strip()) and not re.search(r"(?:^|\s)لو\s", f):
            return "not registered"
    return None


# 1 Jan 2027, a real chat: «التطبيق نازل قريب جداً» to someone who only wanted to follow the idea. It has been out on the iPhone since
# 29 Dec (BUSINESS.md); only Android is still to come. A reply that says the app is coming and names neither phone is refused.
APP_SOON = re.compile(r"(?:التطبيق|الابلكيشن|البرنامج)\s(?:\S+\s){0,2}?(?:نازل|هينزل|هيتنزل)\s(?:\S+\s){0,2}?قريب"
                      r"|(?:التطبيق|الابلكيشن|البرنامج)\s(?:\S+\s){0,2}?قريب\S*\s(?:\S+\s){0,2}?(?:نازل|هينزل|هيتنزل)")
WHICH_PHONE = re.compile(r"اندر|andro|ايفون|iphone|ios")


def app_soon(text, said=""):
    """He says the app is still to come and names neither phone, to someone who did not say which phone they have."""
    f = fold(text)
    return "app soon" if APP_SOON.search(f) and not WHICH_PHONE.search(f) and not WHICH_PHONE.search(fold(said)) else None


def slot_value(v, limit):
    """What Claude heard about the trip, in the person's words. Never sent to anyone as a reply, so guard() is not the test: a long
    or oddly worded answer is shortened, not dropped (25 Dec 2026: the two times written in words were over the old limit of 25
    letters, thrown away without a trace, and she was asked for them three times). A link, a phone number or a price is refused."""
    v = re.sub(r"\s+", " ", str(v or "")).strip()
    if not v or LINK.search(v) or MONEY.search(v.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))) or re.search(r"\d{7,}", v):
        return None
    return v[:limit].strip()


def questions(text):
    """The questions in a reply, folded, without the «تمام» in front: what «the same question again» is judged by."""
    parts = re.split(r"(?<=[.!؟?…])\s+|\n+", str(text or "").strip())
    return [re.sub(r"^(?:(?:تمام|حلو|ماشي|جميل|اوك|عظيم|ممتاز|طيب|معلش)\s+)+", "", fold(p)) for p in parts if re.search(r"[؟?]\W*$", p)]


def asked_before(text, st):
    return any(q and q in (st.get("last_q") or []) for x in address([str(text or "")], st) for q in questions(x))


def no_repeat(out, st):
    """The last net: a trip question that went out in the previous reply does not go out again word for word."""
    if st.get("reg") or st.get("handoff") or st.get("stopped"):
        return out  # the sign-up steps come back on purpose after a question of theirs
    missing, lines = next((k for k in ORDER if not st["slots"].get(k)), None), []
    for line in out:
        if asked_before(line, st):
            kept = [p for p in re.split(r"(?<=[.!؟?…])\s+|\n+", line.strip()) if p.strip() and not asked_before(p, st)]
            if missing and not st.get("form_sent") and not questions(" ".join(kept)):
                kept.append(ASK[missing] if asked_before(AGAIN[missing], st) else AGAIN[missing])
            line = " ".join(kept) or line
        lines.append(line)
    return lines


def price_line(f):
    """Which money the question is about: the seat amount that the car owner writes, or our subscription."""
    return SAY_SEAT if SEAT.search(f) and not SUBSCRIPTION.search(f) else SAY_PRICE


def topic_guard(text, approved):
    """The extra rail when the message is about something not announced yet: no number after a price question, no date after a launch one, no word on who is covered or who pays after an insurance one."""
    f = re.sub(r"312917|100 938 353|18 سنه|راوند\S*", " ", fold(without_care(text).replace(APP_IOS, " ").replace(APP_ANY, " ")))  # the company papers and the age rule are not prices or dates
    if SAY_PRICE in approved and NUMBERS.search(f):
        return "price or number"
    if SAY_LAUNCH in approved and DATES.search(f):
        return "date"
    if SAY_INSURANCE in approved and COVER.search(f):
        return "cover claim"
    return None


# ---- Who Hadi is talking to: a man or a woman (owner, 2026-12-22) ----
# Strongest first: their answer to «ذكر ولا أنثى؟» or their own registration (gender_sure, never changed by a
# later word), what they say about themselves, the name they wrote, their profile name. Unknown stays unknown.
FEM_SELF = rx(r"~(?:^|\s)(?:عايزه|عاوزه|محتاجه|رايحه|راجعه|نازله|ساكنه|جايه|حابه|مسجله|متسجله|موظفه|طالبه|مهندسه|دكتوره|مدرسه|صاحبه عربيه|خايفه|مهتمه|متاكده|شغاله|مستنيه|بنت|انسه|مدام)(?:\s|$)")
MASC_SELF = rx(r"~(?:^|\s)(?:عايز|عاوز|محتاج|رايح|راجع|نازل|ساكن|جاي|حابب|مسجل|متسجل|موظف|طالب|مهندس|خايف|مهتم|متاكد|شغال|مستني)(?:\s|$)")
ABOUT_OTHERS = rx(r"~(?:^|\s)(?:مراتي|زوجتي|جوزي|زوجي|اختي|اخويا|بنتي|ابني|امي|ابويا|ماما|بابا|صاحبي|صاحبتي|خطيبتي|خطيبي|هي|هو|ليها|ليه هو)(?:\s|$)")


def said_gender(f):
    """"f" / "m" when the person speaks about themselves in a clearly feminine or masculine form, else None."""
    if ABOUT_OTHERS.search(f):
        return None  # "مراتي رايحة..." says nothing about the person writing
    fem, masc = bool(FEM_SELF.search(f)), bool(MASC_SELF.search(f))
    return "f" if fem and not masc else "m" if masc and not fem else None


# First person for certain: «أنا ...», or the message opens with it. رايحة / جاية may describe the car or the road.
FIRST_PERSON = re.compile(r"(?:^|\s)(?:انا|اني)\s|^(?:(?:السلام عليكم|سلام عليكم|مساء الخير|صباح الخير|هاي|هلا|لو سمحت)\s)?"
                          r"(?:عايز|عاوز|محتاج|حاب|مهتم|خايف|مسجل|متسجل|موظف|طالب|مهندس)")


def hear_gender(st, f):
    """Update who Hadi is talking to from one message. «موافقه» or a word about the road never turns a man into a woman."""
    g = said_gender(f)
    if not g or st.get("gender_sure") or f in READY_MADE:
        return
    if st.get("name_g") and st["name_g"] != g and not FIRST_PERSON.search(f):
        return  # a clear name (أحمد) is not overruled by a loose word
    st["gender"], st["gender_said"] = g, True


def hear_name(st, name, typed=False):
    """A clear first name is a hint. The name they typed for the registration beats the profile name."""
    g = name_gender(name)
    if not g or st.get("gender_sure") or (st.get("name_g") and not typed):
        return
    if typed and st.get("name_g") and st["name_g"] != g and not st.get("gender_said"):
        st["names_differ"] = True  # a man's name typed from «Sumaya»'s WhatsApp (real chat, 27 Dec 2026): someone else's phone, or a slip
    st["name_g"] = g
    if not st.get("gender_said"):
        st["gender"] = g
    elif typed and st.get("gender") != g:
        st["gender_said"] = False  # words and name disagree: «ذكر ولا أنثى؟» is asked, never guessed


def first_name(name):
    """«أحمد سمير» -> « يا أحمد» when the first name is a clear Arabic one, else nothing."""
    first = (str(name or "").split() or [""])[0]
    return f" يا {first}" if name_gender(first) and re.fullmatch(r"[\u0621-\u064A]{3,}", first) and fold(first) != "عبد" else ""


FEMININE = [(re.compile(a), b) for a, b in [
    (r"حمّله من هنا", "حمّليه من هنا"), (r"أهلاً بيك(?!ي)", "أهلاً بيكي"), (r"معاك عربية وعايز تشارك", "معاكي عربية وعايزة تشاركي"), (r"بتدوّر(?!ي)", "بتدوّري"), (r"ورايح فين", "ورايحة فين"), (r"رايح منين", "رايحة منين"),
    (r"بتتحرك(?!ي)", "بتتحركي"), (r"بتخرج(?!ي) الساعة", "بتخرجي الساعة"), (r"بترجع(?!ي) الساعة", "بترجعي الساعة"), (r"تحب تكمّل", "تحبي تكمّلي"), (r"تحب نكمّل", "تحبي نكمّل"), (r"قولّي", "قوليلي"), (r"تسجّل بنفسك", "تسجّلي بنفسك"), (r"سجّل (من هنا|بياناتك)", r"سجّلي \1"),
    (r"اكتبلي", "اكتبيلي"), (r"اكتبه", "اكتبيه"), (r"اكتب(?= )", "اكتبي"), (r"اتفضل، اسأل", "اتفضلي، اسألي"),
    (r"تابعنا وشارك(?= )", "تابعينا وشاركي"), (r"استنانا وتابعنا", "استنينا وتابعينا"), (r"تابعنا هناك", "تابعينا هناك"),
    (r"لو حابب تكلم", "لو حابة تكلمي"), (r"موافق(?![ةهت])", "موافقة"), (r"غيّرت رأيك", "غيّرتي رأيك"), (r"متقلقش", "متقلقيش"), (r"تقدر تتواصل(?!ي)", "تقدري تتواصلي"), (r"تقدر(?= )", "تقدري"),
    (r"معاك(?![ي\w])", "معاكي"), (r"(?<![\w])إنت(?= )", "إنتي"), (r"ليك(?= )", "ليكي"), (r"هتبقى من أول", "هتبقي من أول"),
    (r"ابعتله", "ابعتيله"), (r"عشان تعرف أول واحد(?!ة)", "عشان تعرفي أول واحدة"), (r"خمّن(?= )", "خمّني"), (r"هتلاقيهم", "هتلاقيهم"), (r"قبل ما تنضم(?!ي)", "قبل ما تنضمي"), (r"لو ضفتها", "لو ضفتيها"),
    (r"خد بالك", "خدي بالك"), (r"لو سجّلت(?!ي)", "لو سجّلتي"), (r"تعمل حاجة", "تعملي حاجة"), (r"محتاج(?![\w])", "محتاجة"), (r"لسه عايز (?=حد)", "لسه عايزة "),
    (r"«عايز أكلم حد»", "«عايزة أكلم حد»"), (r"اتصل بالنجدة", "اتصلي بالنجدة"), (r"تبعت رابط مشوارك", "تبعتي رابط مشوارك"),
    (r"وتبلّغ عن أي مستخدم أو تحظره", "وتبلّغي عن أي مستخدم أو تحظريه"), (r"ممكن تكتبهالي", "ممكن تكتبيهالي"),
]]

# A first name is used when the person has not shown it themselves. Clear, common names only;
# a name that both men and women carry (نور، رضا، آلاء...) is left out on purpose.
FEM_NAMES = set(fold("""مريم مريام ساره اسراء منه منة ندي ندى هبه دينا رنا ريم سلمي سلمى ياسمين نورهان فاطمه زينب مها ميرا ميار هدي هدى اميره شيماء دعاء
ايمان نهي نهى رحاب غاده هاله مني منى سماح رضوي رضوى روان جني جنى ملك حبيبه شهد بسمه نسمه مروه ولاء اسماء خلود سهي نادين لمياء رانيا داليا نهال يارا
سلوي عبير امل هاجر ريهام نرمين كريمه ليلي لينا فرح جميله سمر نجلاء وفاء حنان هند عزه نعمه بسنت ايه
mariam maryam sara sarah esraa israa aya menna nada heba dina rana reem salma yasmin yasmine nourhan fatma fatima zeinab maha mira mayar hoda amira
shaimaa doaa eman iman noha rehab ghada hala mona radwa rawan jana malak habiba shahd basma marwa walaa asmaa nadine rania dalia yara hagar reham
nermeen nermin karima laila lina farah samar hanan hend neama passant
سحر هيام هدير نوران ناديه ميرفت ناريمان كنزي كارولين سوسن سميه شيرين هناء هايدي غدير جيهان بسمله علياء عليا مي امنيه اماني ابتسام ابتهال الهام امال امينه انجي ايناس بثينه بشري
تسنيم تغريد تهاني جودي جومانا حنين خديجه دنيا ديما رحمه رزان رقيه رغد روضه ريماس ريتاج زهره زهراء زينه سالي سجده سعاد سعديه سميره سناء سندس سهير سهيله سوزان شاهندا شروق شهيره
صابرين صفيه عاليه عائشه عايده فاتن فايزه فاديه فيروز فريده كاميليا كوثر لبني لطيفه ليليان ماجده مادونا مارتينا مارينا ماري مشيره منار مهره مياده ميرنا ميريهان ناهد نبيله نجوي نرجس
نسرين نشوي نعيمه نوال نيره نيفين هانيا هويدا وداد ياسمينا يسرا يسريه رويدا رؤي
zainab veronia veronica somaya sumaya sumayya somayya soumaya somia sumaia sohaila soha shereen sherin sherine sahar mirna mennatuallah menatallah menna menan hanaa haidy hadeer ghadeer gehan jehan jihan basmala asma alyaa alya aliaa
amal amany amina omnia may mai nadia nahed nevine neveen nivine inji engy ingy enas inas ebtesam tasneem tasnim rahma salwa abeer hayam marina martina mary maria merna mirette lobna loubna
nagwa naglaa nagla nesma nesreen nourhane nouran noran nada sally suzan shahenda shorouk yomna youmna manar randa rasha roqaya rokaya hanin haneen fayrouz feryal dalal donia dunia carol
caroline karoline christina christine sandra yasmeen yasmina kenzy farida heidi huda soad samira samia sanaa wafaa""").split())
MASC_NAMES = set(fold("""محمد احمد محمود مصطفي مصطفى علي عمر عمرو خالد حسن حسين ابراهيم يوسف كريم طارق هشام حسام اسلام عبدالله عبدالرحمن مينا بيشوي ابانوب
رامي هاني وليد ايهاب امجد سامح شريف تامر ياسر اشرف عادل ماجد مجدي سيد بدر حازم زياد مازن مروان سيف ادهم باسم معتز عصام اسر جورج مايكل كيرلس
فادي نادر وايل ايمن صلاح جمال سعيد فتحي عبد
mohamed mohammed muhammad ahmed mahmoud mostafa mustafa ali aly omar amr khaled hassan hussein ibrahim youssef yousef karim kareem tarek hesham
hossam eslam islam abdullah abdallah abdelrahman mina bishoy abanoub ramy rami hany walid ehab amgad sameh sherif tamer yasser ashraf adel maged
magdy badr hazem ziad mazen marwan seif adham bassem moataz essam asser george michael kirollos fady nader wael ayman salah gamal said saeed
انس اندرو بيتر جون ديفيد مارك ماركو كيرو اسامه نبيل مراد مؤمن مومن عامر عمار حمزه حمدي حماده حامد جابر جرجس رامز روماني رافت رجب رشاد رشدي رمضان ريمون زكريا سالم سامي سعد سلامه سلطان
سليم سليمان سمير شادي شعبان شوقي صابر صالح صبحي صبري طه طلال عاصم عاطف عباس عثمان عزالدين علاء عوض عيد عيسي غريب فارس فاروق فايز فرج فؤاد فواد فهد فهمي فوزي فيصل قاسم كامل كمال
لؤي لوي لطفي مالك ماهر محسن مختار مدحت مسعد معاذ ممدوح منتصر منصور منير مهاب مهند موسي ناجي ناصر هيثم وحيد وسيم ياسين يحيي يونس السيد اياد اكرم انور ايوب بسام بلال بهاء بهجت توفيق
ثروت جلال جوزيف حاتم حسني خليل خيري داود درويش راضي زاهر زهير شاكر شهاب صفوت طاهر عبده عدنان عزت عماد غسان غالب مصعب معتصم مهدي نصر وجدي عبدالحميد عبدالعزيز عبدالقادر عبدالسلام
عبدالمجيد عبدالمنعم عبدالفتاح عبدالناصر عبدالهادي عبدالوهاب عبدالحليم عبدالباسط عبدالخالق عبدالرحيم عبدالغني عبدالكريم عبدالمحسن امير ادم
beshoy andrew anas abdelrhman abdulrahman abdo zeyad zyad ziyad sayed elsayed osama usama nabil mourad murad momen moamen amer ammar yousif yusuf yehia yahia yahya yasir waleed shady
samy sami samir saad remon ramadan ramez raafat poula bola mustapha moustafa muhammed mohsen mohanad mohanned mohammad magid loay khalid kero karem kamal hussam hussain hosam hamza hamdi
hamdy hamada hamed fawzy fares faris fahmy ezz eyad emad emam ebrahim david bassel atef amir adam abdelzaher abdelsalam abdelmoneim abdelhamid abdelaziz abdallah abdalla abanob peter john
mark marco nasser medhat mamdouh taha tawfik safwat sobhy sabry salem saleh selim soliman shawky noureldin haitham hatem ihab ismail ismael khalil maher mansour mohab moussa nagy othman
omer radwan romany shehab tony younis younes zakaria mohamad mouhamed eissa""").split())
# Names that both carry, or that are written the same for both, stay out: نور، رضا، آلاء / علاء in Latin letters (alaa)، احسان، وسام، نهاد، جهاد.
TITLES = set("د م دكتور دكتوره مهندس مهندسه استاذ استاذه مدام انسه السيده السيد الحاج الحاجه حاج حاجه dr eng mr mrs ms miss".split())  # «د احمد»: the name is the next word


def name_gender(name):
    """"f" / "m" from a clear first name, else None. Only a hint: what the person says about themselves wins."""
    words = [w.strip(".") for w in fold(name).split()]
    first = next((w for w in words[:2] if w not in TITLES), "")
    return "f" if first in FEM_NAMES else "m" if first in MASC_NAMES else None


def feminine(text):
    """A fixed line reworded for a woman. Links are left untouched."""
    parts = re.split(r"(https?://\S+)", str(text))
    for i in range(0, len(parts), 2):
        for pat, rep in FEMININE:
            parts[i] = pat.sub(rep, parts[i])
    return "".join(parts)


def address(out, st):
    return [feminine(x) for x in out] if st.get("gender") == "f" else out


# ---- Registration inside the chat (owner, 2026-12-22: the person chooses the chat or the form) ----
# The same fields the website form saves. Nothing is saved before the person writes «موافق».
POLICY_VERSION = "2026-12-30"  # the newer of the dates on the privacy and terms pages, as in site/main.js; test_register.py checks they agree
DONE_REG = rx("~^(?:انا |خلاص |تم )*(?:سجلت|اتسجلت|مسجل|مسجله)(?: |$)", "انا سجلت", "انا اتسجلت", "انا مسجل", "خلصت التسجيل", "مليت الفورم",
              r"~(?:^|\s)(?:انا|اورليدي|اوريدي|already|فعلا|بالفعل|لسه)(?: (?!مش|ما|لو)\S+){0,2} (?:سجلت|اتسجلت|مسجل|مسجله|متسجل|متسجله)(?:\s|$)")
# "Did my registration go through?" (real chat, 2026-12-23: sent to the team, then silence). Hadi cannot look a person up,
# but the site itself says it: the success screen is titled «تم التسجيل».
_REG = r"(?:سجلت|اتسجلت|مسجل|مسجله)"
SAY_HERE = f"أنا معاك وهساعدك، قولّي محتاج إيه؟ وخدمة العملاء موجودة في أي وقت، اتصال {CARE_CALL} أو واتساب {CARE_WA}."
REG_CHECK = re.compile(rf"\b{_REG}(?: كده)? (?:صح|ولا لا|ولا لسه|ولا ايه)\b|\b(?:كده|هل) (?:انا )?{_REG}\b"
                       rf"|(?:تتاكد|تشوف|تاكد|اتاكد)\w*(?: \S+){{0,3}} (?:{_REG}|تسجيلي)\b|\b(?:التسجيل|تسجيلي) (?:تم|وصل|نجح|اتقبل)\b")
SAY_REG_CHECK = "لو ظهرتلك شاشة «تم التسجيل» يبقى تسجيلك وصل. " + LIVE
SAY_DONE = "تمام ✅ شكراً لتسجيلك. " + LIVE
# Real chat, 2026-12-23: «أنا سجلت اللينك ومفيش حد تواصل معايا» got the thank-you line above. The owner's own words for it:
SAY_WAITING = "متقلقش، إحنا مش ناسيينك. " + LIVE
WAITING = re.compile(r"(?:محدش|ماحدش|مفيش حد|مافيش حد|ولا حد|لسه محدش).{0,25}(?:تواصل|اتواصل|كلم|رد|اتصل|بعت|عبر)|(?:مستني|منتظر)|(?:متكلمتش|مجاليش|مجانيش|ماجاليش|موصلنيش|ماوصلنيش)")
# Not a name, though it is made of letters only: «مش عايز اكمل دلوقتي» was about to be saved as one.
NOT_NAME = rx(r"~(?:^|\s)(?:مش|عايز|عايزه|عاوز|عاوزه|سجلت|مسجل|مسجله|متسجل|متسجله|ليه|ازاي|ايه|اللينك|لينك|بعدين|دلوقتي|هنا|لا|لأ|كده|التطبيق|راوندز|استني|ثواني|طيب|بس|هو|ممكن|محتاج|محتاجه)(?:\s|$)")
# The ready-made messages behind our own ads and links. They say nothing about who is writing.
READY_MADE = {"اهلا عايز اسجل مشواري في راوندز", "اهلا شفت فيديو راوندز وعايز اسجل مشواري"}
AD_BUTTONS = READY_MADE | {"اهلا عايزه اسجل في راوند للسيدات بس ومعنديش عربيه"}  # what our ads write for the person: the same words again mean a new press
JUST_DONE = rx("~^(?:(?:انا|خلاص|تم|ايوه|اه|تمام|كده|بالفعل|فعلا) )*(?:سجلت|اتسجلت|مسجل|مسجله)(?: (?:خلاص|اهو|فعلا|بالفعل|قبل كده|الحمد لله|من اللينك|من الموقع|علي الموقع|شكرا))*$", "~^(?:خلصت التسجيل|مليت الفورم)$")
CHOICE_Q = "تحب تكمّل معايا هنا وأسجّلك أنا، ولا تسجّل بنفسك من اللينك؟"
CONSENT_SHOWN = "موافق إن راوندز يتواصل معاك على الرقم ده بخصوص الإطلاق، وموافق على سياسة الخصوصية والشروط والأحكام؟"
REG_ASK = {
    "name": "تمام 👌 اسمك إيه؟",
    "birth": "تاريخ ميلادك؟ اكتبه يوم/شهر/سنة، زي 15/3/1995",
    "gender": "ذكر ولا أنثى؟",
    "phone": "رقم موبايلك المصري؟",
    "consent": "آخر خطوة: " + CONSENT_SHOWN + "\nhttps://rounds-eg.com/privacy/\nhttps://rounds-eg.com/terms/\nلو موافق اكتب «موافق».",
}
REG_ORDER = ["name", "birth", "gender", "phone", "consent"]
WANT_LINK = rx("لينك", "اللينك", "فورم", "بنفسي", "لوحدي", "الموقع", "link", "form")
WANT_CHAT = rx("معاك", "هنا", "كمل", "سجلني", "سجلي", "انت", "~^(?:اه|ايوه|ايوا|تمام|ماشي|اوك|ok|yes|يلا|نعم)$")
# "whichever" is an answer, not a miss: stay in the chat instead of asking the same thing again (owner, 2026-12-22)
EITHER = rx("اي حاجه", "اي واحده", "اي طريقه", "اي حل", "اللي تشوفه", "اللي يريحك", "اللي تحبه", "زي ما تحب", "زي ما تشوف", "براحتك",
            "مش فارقه", "مش هتفرق", "مش مهم", "الاسهل", "اللي اسهل", "الاسرع", "اللي اسرع", "~^(?:عادي|الاتنين|اي حاجه)$")
YES = rx("~^(?:انا )?(?:موافق|موافقه|اوافق|اه|ايوه|ايوا|تمام|ماشي|اوك|ok|yes|نعم)(?: .*)?$")
TROUBLE = rx("مش راضي", "مش بيفتح", "مبيفتحش", "مش شغال", "مش عارف", "مشكله", "بيعلق", "واقف", "ايرور", "error", "مش بيكمل", "مش قادر")
RETRY_WITHIN = 2  # seconds: the channel gives up on us after 10, so only a quick refusal is worth a second try
MALE = rx("~^(?:ذكر|راجل|رجل|ولد|male|m)$")
FEMALE = rx("~^(?:انثي|انثى|بنت|ست|سيده|انسه|female|f)$")


MONTHS = {m: i + 1 for i, ms in enumerate(("يناير", "فبراير", "مارس", "ابريل", "مايو", "يونيو يونيه", "يوليو يوليه", "اغسطس", "سبتمبر", "اكتوبر", "نوفمبر", "ديسمبر"))
          for m in ms.split()}


def read_birth(f):
    """day/month/year, year-month-day or «15 مارس 1995» -> ISO date, or None."""
    f = re.sub(r"\s*\b(" + "|".join(MONTHS) + r")\b\s*(?:سنه\s*)?", lambda m: f"/{MONTHS[m.group(1)]}/", f)
    m = re.search(r"\b(\d{1,2})\s*[/\-. ]\s*(\d{1,2})\s*[/\-. ]\s*(\d{4})\b", f)
    d, mo, y = (m.group(1), m.group(2), m.group(3)) if m else (None, None, None)
    if not m:
        m = re.search(r"\b(\d{4})\s*[/\-. ]\s*(\d{1,2})\s*[/\-. ]\s*(\d{1,2})\b", f)
        if not m:
            return None
        y, mo, d = m.group(1), m.group(2), m.group(3)
    import datetime
    try:
        return datetime.date(int(y), int(mo), int(d)).isoformat() if int(y) >= 1900 else None
    except ValueError:
        return None


def is_adult(iso, today=None):
    import datetime
    today = today or (datetime.datetime.utcnow() + datetime.timedelta(hours=2)).date()  # Cairo
    y, m, d = (int(x) for x in iso.split("-"))
    return (today.year - y - ((today.month, today.day) < (m, d))) >= 18


def read_phone(f):
    digits = re.sub(r"\D", "", f)
    digits = re.sub(r"^(?:0020|20)(?=1)", "0", digits)
    return digits if re.fullmatch(r"01[0125]\d{8}", digits) else None


def read_name(text):
    text = re.sub(r"[\u064b-\u0652\u0640]", "", re.sub(r"[./،,!_-]", " ", text))  # «سميّة», «م/ سمية»
    n = re.sub(r"\s+", " ", re.sub(r"^\s*(?:(?:انا|أنا|(?:ال)?[اإ]سم[يى]?)\s+)+", "", text)).strip()
    return n if 2 <= len(n) <= 80 and len(n.split()) <= 5 and re.fullmatch(r"[^\W\d_]+(?: [^\W\d_]+)*", n) else None


def depart_hour(t):
    """Hadi's free-text time -> the form's whole hour ("07:00"), only when morning/evening was said."""
    m = re.match(r"(\d{1,2})", str(t or ""))
    if not m:
        return None
    h, f = int(m.group(1)), fold(t)
    if h > 24:
        return None
    if h > 12:
        return f"{h % 24:02d}:00"
    if re.search(r"الصبح|صباحا", f):
        return f"{h % 12:02d}:00"
    if re.search(r"الضهر|العصر|المغرب|بالليل|مساء", f):
        return f"{(h % 12) + 12:02d}:00"
    return None


# Owner, 2026-12-24: the times are the reason we ask at all (accounts and Rounds are made from them). Hadi asks for both
# in one question, keeps the person's own words, and asks once for the way back if a new registration still lacks it.
ASK_BACK = "وبترجع الساعة كام؟ عشان نوفّقك مع ناس راجعين في نفس الوقت."
ASK_OUT = "وبتخرج الساعة كام؟ عشان نوفّقك مع ناس نازلين في نفس الوقت."


def says_back(said):
    f = fold(said or "")
    return len(HOURS.findall(f)) >= 2 or bool(WAY_BACK.search(f) and HOURS.search(f))


def hear_times(turn, st, text, had=False):
    """Both times as Claude understood them, checked, with the person's own words kept for times.py. -> True if something was learned.

    "depart" and "back" count only as a real clock time, and only when the person did write an hour somewhere in this chat.
    The words are theirs: this message when it holds an hour, else the earlier one it points to («اهوه», «ما انا قلتلك»)."""
    s, clock = st["slots"], st.get("clock") or {}
    hour = st.get("hour_msg")
    new = {k: turn[k] for k in ("depart", "back") if hour and isinstance(turn.get(k), str) and CLOCK.fullmatch(turn[k])}
    if new.get("depart") and new.get("depart") == new.get("back"):
        new.pop("back")
    words = slot_value(turn.get("time"), 150)
    # One of the two came in an earlier message and the other one now (QA, 28 Dec 2026: «وبرجع 4» at the name question was
    # answered «ميعاد الرجوع اتسجّل», never saved, and asked for again after the sign-up).
    late = had and not st.get("back_ref")
    if had and not (any(k not in clock for k in new) and (not late or HOURS.search(fold(text)))):
        return False  # their times are known since before this message
    if not new and not words:
        return False
    st["clock"] = {**new, **clock} if late else {**clock, **new}
    s["time"] = s.get("time") or words or " / ".join(new.values())
    said = text[:300] if HOURS.search(fold(text)) or not hour else hour
    before = st.get("times_raw") if late else None  # both messages go to the reader of times
    st["times_raw"] = f"{before} / {said}"[:300] if before and said not in before else said
    return True


def hear_trip(turn, st, text, had_time=False):
    """What Claude heard about the trip goes into the slots. What is there already stays."""
    s = st["slots"]
    if not s.get("role") and turn.get("role") in ("car_owner", "partner"):
        s["role"] = turn["role"]
    for k in ("from", "to"):
        v = slot_value(turn.get(k), 80)
        if not s.get(k) and v and place(v, 80):
            s[k] = place(v, 80)
    hear_times(turn, st, text, had_time)


def recall(st, said):
    """What they told us in earlier messages of this chat, also in one that a fixed step answered: never asked for again."""
    s = st["slots"]
    if st.get("reg") or st.get("registered") or (s.get("role") and s.get("from") and s.get("to")):
        return
    for t in said:
        if "؟" in t or "?" in t or fold(t) in READY_MADE:
            continue
        old = {"slots": {**s, "time": s.get("time") or "-"}, "asked": None}
        fill(t, old, loose=False)
        s.update({k: old["slots"][k] for k in ("role", "from", "to") if old["slots"].get(k)})


def keep_words(st, words):
    """An hour was given and nobody could read it: their words are kept as they are (times.py and a person look at them), never asked again."""
    st["slots"]["time"], st["times_raw"] = words[:150], words[:300]


def times_missing(st, said):
    """After a registration: "back", "depart" or None, whichever of the two times we still do not have."""
    clock = st.get("clock") or {}
    if clock.get("depart") or clock.get("back"):
        if clock.get("depart") and clock.get("back") or not clock.get("back") and BACK_ANY.search(fold(said or "")):
            return None
        return "depart" if clock.get("back") else "back"
    return None if says_back(said) or no_fixed_times(said or st["slots"].get("time")) else "back"


NO_TIMES = re.compile(r"(?:مفيش|مافيش|ماليش|مليش|معنديش|مش|غير|ملهاش|مالهاش) (?:ليا |ليها |في |فيه )?(?:مواعيد|ميعاد|منتظم|ثابت|محدد)|مختلف|متغير|حسب")


# «وارجع في اي وقت», «والرجوع على حسب الشغل»: the way back was answered, there is just no hour in it
BACK_ANY = re.compile(r"(?:راجع|رجوع|[اب]رجع)\S*(?: \S+){0,3} (?:اي وقت|اي ساعه|حسب|متغير|مختلف|(?:مش|غير|ملهوش|مالوش) (?:ميعاد|ثابت|محدد))")


def no_fixed_times(said):
    """«لا مفيش مواعيد منتظمة»: asking when she comes back would only show we did not listen (real chat, 2026-12-24)."""
    f = fold(said or "")
    return bool(NO_TIMES.search(f)) and not HOURS.search(f)


def new_ref():
    return "".join(random.SystemRandom().choice("abcdefghijkmnpqrstuvwxyz23456789") for _ in range(6))


def reg_payload(st, channel):
    s, r = st["slots"], st["reg"]
    return {"name": r["name"], "phone": r["phone"], "birth_date": r["birth"], "gender": r["gender"], "role": s["role"],
            "from_place": s["from"], "to_place": s["to"], "depart_time": (st.get("clock") or {}).get("depart") or depart_hour(s.get("time")), "return_time": (st.get("clock") or {}).get("back"),
            "is_adult": True, "consent": True, "consent_text": f"{CONSENT_SHOWN} ({POLICY_VERSION}, في محادثة هادي)",
            "language": "ar", "source": f"hadi_{channel}", "ref_code": new_ref()}


def link_line(channel):
    return f"سجّل من هنا، وبتاخد دقيقة:\n{FORM.format(channel=channel)}"


OFFER_START = "أو أسجّلك أنا هنا في المحادثة"
OFFER_HERE = OFFER_START + "، نبدأ؟"  # the trip is known already: only a yes is missing


def offer_here(st):
    """The offer carries its first question, so the choice buttons go out with it, not one message later (owner, 2026-12-25)."""
    missing = next((k for k in ORDER if not st["slots"].get(k)), None)
    if not missing:
        return OFFER_HERE
    st["asked"] = missing
    return f"{OFFER_START}. {ASK[missing]}"


def start_here(st):
    """They said yes to signing up in the chat: the next thing we do not know, or their name when the trip is complete."""
    missing = next((k for k in ORDER if not st["slots"].get(k)), None)
    st["offer"] = None
    st.pop("link_at", None)  # signing up here now: no reminder about the link
    if not missing:
        st["reg"], st["asked"] = {"stage": "name"}, None
        return [REG_ASK["name"]]
    st["reg"], st["form_sent"], st["chat_ok"], st["asked"] = None, False, True, missing
    return ["تمام 👌 " + ASK[missing]]
NAMES_LINK = rx("لينك", "فورم", "الموقع", "بنفسي", "link")  # they asked for the link itself: nothing to choose


def first_link(st, channel, register):
    """The first time the link goes out, the other way is offered with it (owner, 2026-12-24: «ليه مش بيخيّره يسجّل معاه؟»)."""
    if not register or st.get("offered"):
        return link_line(channel)
    st["offer"], st["offered"] = "first", True  # "first" counts for their next message only
    return f"{link_line(channel)}\n\n{offer_here(st)}"


SAME_PHONE = rx("نفس الرقم", "نفس رقمي", "الرقم ده", "رقمي ده", "اللي بكلمك منه", "اللي بكلمكم منه", "اللي بكتب منه", "رقم الواتس")


# «اهوه», «ما انا كتبت»: they point at something they wrote before, often by quoting it. The quote itself never reaches us.
POINTS = rx(r"~^(?:ما |يا )?(?:انا )?(?:اهو|اهوه|اهي|اهيه|فوق|اللي فوق|قلتلك|قولتلك|قلت|كتبت|كتبتلك|كتبته|كتبتها|بعته|بعتها|بعتلك|رديت)(?: (?:اهو|اهوه|فوق|قبل كده|خلاص|لك|كده|والله))*$")


def plain_answer(stage, text, f):
    """Is this message simply the answer to the step we are at? Anything else is read by Claude first."""
    if "؟" in text or "?" in text or stage == "choice":
        return False
    if stage == "name":
        return bool(read_name(text)) and not NOT_NAME.search(f) and not POINTS.search(f)
    if stage == "gender":
        return bool(MALE.search(f) or FEMALE.search(f))
    if stage in ("phone", "consent") and (fix_gender(f) or (stage == "consent" and (OTHER_PHONE.search(f) or read_phone(f)))):
        return True
    if stage == "consent":  # consent is only ever a clear, short yes or no in their own words
        return len(f.split()) <= 3 and bool(YES.search(f) or BARE_NO.search(f) or REFUSES.search(f)) and not re.search(r"(?:^|\s)(?:بس|لحظه|ثواني|استني|ليه|لو|لما)(?:\s|$)", f)
    if stage == "birth":
        return bool(read_birth(f))
    return len(re.sub(r"\D", "", f)) >= 8 or bool(SAME_PHONE.search(f))  # phone: a wrong one is answered by the step itself


# Owner, 2026-12-24, on a real chat: «رحاب» was asked «ذكر ولا أنثى؟», twice, by a Hadi already saying «اكتبيه» to her,
# and then for the number she was writing from: «مش عاوزين غباوة». What is already clear is not asked. It is said back in
# the last step instead, where one word puts it right. The names list agreed with all 591 registrations it covers.
GENDER_WORDS = {**dict.fromkeys("ذكر راجل رجل ولد شاب".split(), "male"), **dict.fromkeys("انثي انثه بنت ست سيده انسه مدام واحده".split(), "female")}
SMALL_WORDS = set("لا لأ انا غلط مش صح اصلا بس يا فندم و ده دي ايه معلش سوري اه ايوه عشان لان انتي انت النوع الجنس no".split())


def fix_gender(f):
    """«لا ذكر», «انا بنت مش ولد», «مش ذكر» -> "male" / "female". Any word beyond these: None, and Claude reads it."""
    yes, no, words = set(), set(), f.split()
    for i, w in enumerate(words):
        g = GENDER_WORDS.get(w)
        if g:
            (no if i and words[i - 1] in ("مش", "ولا") else yes).add(g)
        elif w not in SMALL_WORDS and w != "ولا":
            return None
    if len(yes) == 1:
        return yes.pop()
    return {"male": "female", "female": "male"}[no.pop()] if not yes and len(no) == 1 else None


# Owner, 2026-12-27, on a real chat: the last step said «هسجّلك «ذكر»» to a woman and asked for consent in the same message. Her «لا» was
# about «ذكر»; Hadi took it for a refusal and dropped her registration. A bare no there is asked about once. Only clear words refuse.
BARE_NO = re.compile(r"^(?:(?:لا|لأ|no|غلط|خطا|مش صح|مش مظبوط|ده غلط|دي غلط)(?: |$))+$")
REFUSES = rx("مش موافق", "غير موافق", "مش هسجل", "مش هكمل", r"~^(?:لا |لأ )?(?:مش|مو) (?:عايز|عاوز|حابب|حابه|مهتم)\S*(?: (?:اسجل|اكمل|خلاص|شكرا|دلوقتي))*$", "~^(?:لا|لأ|no) (?:شكرا|خلاص|متشكر|متشكره|thanks|thank you)$")
RIGHT = rx("~^(?:اه|ايوه|ايوا|نعم|صح|بالظبط|بالضبط|اكيد|yes|غلط)(?: .{0,12})?$")
OTHER_PHONE = rx("رقم تاني", "رقم غير", "غير الرقم", "غيرلي الرقم", "مش الرقم ده", "مش ده الرقم", "الرقم غلط", "الرقم ده غلط", "مش رقمي")


def already_known(st, r, key, channel):
    if key == "gender":
        named, heard = r.get("name_g"), st.get("gender")
        if st.get("gender_sure") and heard:
            return {"f": "female", "m": "male"}[heard]  # they told us themselves: a name never overrules it
        if st.get("names_differ") or (named and heard and named != heard):
            return None  # the name and their own words disagree: asked, never guessed
        g = named or (heard if st.get("gender_said") else None)
        return {"f": "female", "m": "male"}.get(g)
    if key == "phone" and channel == "wa" and not st.get("registered"):
        return st.get("own_phone")
    return None


def set_gender(st, r, g):
    """They corrected it themselves («لا، ذكر»)."""
    r["gender"] = g
    r["filled"] = [k for k in r.get("filled") or [] if k != "gender"]
    st["gender"], st["gender_said"], st["gender_sure"] = r["gender"][0], True, True


def ask_doubt(r):
    what, right = ("«ذكر»" if r["gender"] == "male" else "«أنثى»", "«أنثى»" if r["gender"] == "male" else "«ذكر»") if r["doubt"] == "gender" else ("الرقم", "الرقم الصح")
    return f"معلش، قصدك إن {what} غلط؟ لو كده اكتبلي {right} وأصلّحها.\n\nولو مش موافق على التسجيل نفسه، اكتبلي «مش موافق»."


def reg_fix(st, fix):
    """What Claude heard them correct at the last step (their name, birth date or gender). It goes through the same readers, and never counts as consent."""
    r, done = st["reg"], False
    n = read_name(str(fix.get("name") or ""))
    if n and n != r.get("name"):
        r["name"], r["name_g"], done = n, name_gender(n), True
        if r["name_g"] and "gender" in (r.get("filled") or []):  # we had read it from the wrong name
            r["gender"], st["gender"], st["name_g"] = {"f": "female", "m": "male"}[r["name_g"]], r["name_g"], r["name_g"]
    g = {"ذكر": "male", "انثي": "female"}.get(fold(fix.get("gender")))
    if g and (g != r.get("gender") or "gender" in (r.get("filled") or [])):
        set_gender(st, r, g)
        done = True
    b = read_birth(fold(str(fix.get("birth") or "").replace("-", "/")))
    if b and b != r.get("birth"):
        r["birth"], done = b, True
    if done:
        r["tries"] = 0
        r.pop("doubt", None)
    return done


def reg_ask(st):
    """The question for the step we are at; the last one first says what was filled in without asking."""
    r = st["reg"]
    if r["stage"] != "consent":
        return REG_ASK[r["stage"]]
    filled = r.get("filled") or []
    said = " ".join(([{"female": "«أنثى»", "male": "«ذكر»"}[r["gender"]]] if "gender" in filled else []) + (["برقم الواتساب ده"] if "phone" in filled else []))
    if not said:
        return REG_ASK["consent"]
    return f"آخر خطوة، هسجّلك {said}. لو حاجة غلط اكتبلي الصح.\n\n" + REG_ASK["consent"].split(": ", 1)[1]


def reg_step(text, f, st, channel, register):
    """One answer inside the chat registration. Returns replies, or None when the message is not an answer."""
    r = st["reg"]
    stage = r["stage"]

    def done(*msgs):
        st["reg"], st["form_sent"], st["asked"] = None, True, None
        return list(msgs)

    def retry(msg):
        r["tries"] = r.get("tries", 0) + 1
        if r["tries"] >= 2:  # twice not understood: the form is the safe way out
            return done("خلّينا نسهّلها عليك. " + link_line(channel), FOLLOW)
        return [msg]

    def advance(key, value):
        r[key], r["tries"] = value, 0
        r["stage"] = REG_ORDER[REG_ORDER.index(stage) + 1]
        while r["stage"] in ("gender", "phone"):
            known = already_known(st, r, r["stage"], channel)
            if not known:
                break
            if r["stage"] == "phone" or not st.get("gender_said"):  # their own words need no saying back
                r.setdefault("filled", []).append(r["stage"])
            r[r["stage"]] = known
            r["stage"] = REG_ORDER[REG_ORDER.index(r["stage"]) + 1]
        return [reg_ask(st)]

    if stage == "choice":
        if WANT_LINK.search(f):
            return done(link_line(channel), FOLLOW)
        asking = "؟" in text or "?" in text
        if WANT_CHAT.search(f):
            r["stage"], r["tries"] = "name", 0
            return [REG_ASK["name"]]
        if not asking and (EITHER.search(f) or r.get("tries", 0) >= 1):
            r["stage"], r["tries"] = "name", 0  # no preference, or a second unclear answer: carry on here, never ask twice
            return ["تمام، نكمّل هنا وأسجّلك أنا 👌 اسمك إيه؟"]
        if not asking:
            r["tries"] = r.get("tries", 0) + 1
        return None
    if "؟" in text or "?" in text:
        return None  # a question in the middle: answered by the normal path, then the same step is asked again
    if stage == "name":
        n = None if POINTS.search(f) else read_name(text)
        hear_name(st, n, typed=True)
        r["name_g"] = name_gender(n)
        return advance("name", n) if n else retry("اكتبلي اسمك بس، من غير أرقام.")
    if stage == "birth":
        b = read_birth(f)
        if not b:
            return retry("مش واضح. اكتبه يوم/شهر/سنة، زي 15/3/1995")
        if not is_adult(b):
            st["stopped"] = True
            return done("شكراً لاهتمامك. راوندز لسن 18 سنة أو أكتر بس.")
        return advance("birth", b)
    if stage == "gender":
        g = "male" if MALE.search(f) else "female" if FEMALE.search(f) else None
        if g:
            st["gender"], st["gender_said"], st["gender_sure"] = g[0], True, True
        return advance("gender", g) if g else retry("اكتب «ذكر» أو «أنثى».")
    if stage == "phone":
        if fix_gender(f):
            set_gender(st, r, fix_gender(f))
            return [REG_ASK["phone"]]
        p = read_phone(f) or (st.get("own_phone") if SAME_PHONE.search(f) else None)
        return advance("phone", p) if p else retry("الرقم مش واضح. اكتبه 11 رقم يبدأ بـ 01.")
    if stage == "consent":
        fix, digits = fix_gender(f), len(re.sub(r"\D", "", f)) >= 8
        doubt = r.pop("doubt", None)  # we asked what their «لا» was about
        if doubt == "gender" and not fix and RIGHT.search(f):
            fix = "female" if r["gender"] == "male" else "male"
        elif doubt == "phone" and not digits and RIGHT.search(f):
            r["filled"], r["stage"] = [k for k in r.get("filled") or [] if k != "phone"], "phone"
            return [REG_ASK["phone"]]
        if fix or digits or OTHER_PHONE.search(f):  # what we filled in ourselves is put right here
            key = "gender" if fix else "phone"
            r["filled"] = [k for k in r.get("filled") or [] if k != key]
            if fix and fix == r.get("gender") and not doubt:  # he says back what we wrote: agreed, nothing was wrong (QA, 28 Dec 2026)
                set_gender(st, r, fix)
                return ["تمام 👌 لو موافق على التسجيل اكتب «موافق»."]
            if fix:
                set_gender(st, r, fix)
            elif read_phone(f):
                r["phone"] = read_phone(f)
            else:
                r["stage"] = "phone"
                return [REG_ASK["phone"]]
            return ["تمام، صلّحتها 👌", reg_ask(st)]
        if BARE_NO.search(f) and not doubt and r.get("filled"):
            r["doubt"] = "gender" if "gender" in r["filled"] else "phone"
            return [ask_doubt(r)]
        if REFUSES.search(f) or BARE_NO.search(f):
            return done("تمام، من غير موافقتك مش هسجّلك. لو غيّرت رأيك، " + link_line(channel))
        if not YES.search(f):
            return retry("لو موافق اكتب «موافق».")
        r["phone"] = r.get("phone") or st.get("own_phone")
        if not r["phone"]:
            r["stage"] = "phone"
            return [REG_ASK["phone"]]
        who = first_name(r.get("name"))
        row = reg_payload(st, channel)
        try:
            result = register(row)
        except Exception:
            result = "fail"
        if result in ("ok", "dup"):
            st["registered"] = st["reg_status"] = True  # maybe with another number than this chat's: never asked again
            st["gender"], st["gender_sure"] = row["gender"][0], True  # confirmed by them: no later word changes it
        if result == "ok":
            said = st.pop("times_raw", None)
            if said:
                st["times_out"] = [row["ref_code"], said]  # engine.py hands it to times.py, which reads both times from it
            lacks = times_missing(st, said)
            if not lacks:
                return done(f"تم تسجيلك{who} ✅ " + LIVE, FOLLOW)
            st["back_ref"], st["back_what"] = row["ref_code"], "بيخرج الساعة كام" if lacks == "depart" else None
            return done(f"تم تسجيلك{who} ✅ " + LIVE, FOLLOW, ASK_OUT if lacks == "depart" else ASK_BACK)
        if result == "dup":
            return done("رقمك متسجّل عندنا قبل كده ✅ " + LIVE, FOLLOW)
        return done("حصلت مشكلة عندنا في التسجيل. " + link_line(channel))
    return None


def finish(st, channel, register):
    """All trip details known: offer the chat or the form (owner, 2026-12-22); without a writer, the form only."""
    if not register:
        return [closing(st, channel), FOLLOW]
    if st.pop("chat_ok", None):  # they already said yes to registering here
        st["reg"], st["asked"] = {"stage": "name"}, None
        return [REG_ASK["name"]]
    st["reg"], st["asked"] = {"stage": "choice"}, None
    return ["تمام 👌 " + CHOICE_Q]  # owner, 2026-12-23: no recap of what the person just said


# Owner, 2026-12-23: ten minutes after the form link, if no registration came from it, Hadi asks once.
# Real chat, 2026-12-23: a woman who had registered from an ad 16 minutes earlier was told «خد بالك، تسجيلك لسه ماوصلناش».
# So the line never claims a registration is missing (we cannot see every way in) and never warns.
SAY_NOT_YET = "لو سجّلت خلاص، يبقى تمام ومش محتاج تعمل حاجة. ولو لسه، أقدر أسجّلك أنا هنا في دقيقة، تحب نكمّل؟"
SAY_FOUND = "أيوه، تسجيلك وصل ✅ " + LIVE
OFFER_YES = rx("~^(?:اه|ايوه|ايوا|تمام|ماشي|اوك|ok|yes|يلا|نعم|ياريت|اكيد|احب|حابب|حابه)(?: (?:يا هادي|شكرا|ماشي|يلا))?$",
               "نكمل", "كمل معايا", "اكمل معاك", "سجلني", "سجلي انت", "سجلهالي", "~^(?:هنا|معاك|انت)(?: (?:هنا|معاك|انت))?$", "~^(?:يلا )?(?:نبدا|ابدا)$")
MAYBE_OK = rx("~^(?:تمام|ماشي|اوك|ok)(?: |$)")  # right after the link it can also mean «I will use the link»: Claude judges
_NOT_NOW = ("بعدين", "مش دلوقتي", "بكره", "وقت تاني", "لما افضي", "مش مهتم", "هفكر")
NOT_NOW = rx(*_NOT_NOW)
LATER = rx(*_NOT_NOW, "مش عايز", "مش عاوز", "مش محتاج", "لا شكرا", "مش هسجل")


def reg_question(st):
    return CHOICE_Q if st["reg"]["stage"] == "choice" else reg_ask(st)


def new_state():
    return {"greeted": False, "slots": {}, "asked": None, "handoff": None, "stopped": False, "form_sent": False, "misses": 0}


def next_question(st):
    for k in ORDER:
        if not st["slots"].get(k):
            st["asked"] = k
            return ASK[k]
    st["asked"] = None
    return None


def closing(st, channel):
    st["form_sent"] = True
    return f"تمام 👌 فاضل خطوة واحدة: سجّل بياناتك هنا، وبتاخد دقيقة:\n{FORM.format(channel=channel)}"


# ---- No echo (owner, 2026-12-23): «تمام انت رايح المعادي، هتروح المعادي من فين؟» is tiresome ----
# The model is told not to repeat what the person said; this is the net under it. An opening sentence
# that only says back a place or time we already hold is dropped (its first word stays: «تمام،»), and a
# question that carries such a value is replaced by the plain question.
ACK = re.compile(r"^(تمام|حلو|ماشي|جميل|اوك|أوك|عظيم|ممتاز|يبقى|يعني|كده|سجّلت|سجلت|فهمت|فاهم)(?=[\s،,.!]|$)")
KEEP_ACK = {"تمام", "حلو", "ماشي", "جميل", "عظيم", "ممتاز"}


def trim_echo(reply, slots, missing):
    vals = [fold(slots[k]) for k in ("from", "to", "time") if slots.get(k) and len(fold(slots[k])) >= 2]
    if not vals:
        return reply
    parts = [p.strip() for p in re.split(r"(?<=[.!؟?…])\s+|\n+", reply.strip()) if p.strip()]
    has = lambda p: any(v in fold(p) for v in vals)
    kept, ack, changed = [], "", False
    for i, p in enumerate(parts):
        asks = bool(re.search(r"[؟?]", p))
        if asks and has(p) and missing and i == len(parts) - 1:
            m = ACK.match(p)
            ack = ack or (m.group(1) if m and m.group(1) in KEEP_ACK else "")
            kept.append(ASK[missing])
            changed = True
        elif not asks and has(p) and ACK.match(p):
            w = ACK.match(p).group(1)
            ack = ack or (w if w in KEEP_ACK else "")
            changed = True
        else:
            kept.append(p)
    if not changed:
        return reply
    if not kept:
        return (ack or "تمام") + " 👌"
    out = " ".join(kept)
    return f"{ack}، {out}" if ack and not ACK.match(out) else out


def no_question(reply):
    """The reply without its closing question: another question follows it, and only one is asked at a time."""
    parts = [p for p in re.split(r"(?<=[.!؟?…])\s+|\n+", reply.strip()) if p.strip()]
    while len(parts) > 1 and re.search(r"[؟?]\W*$", parts[-1]):
        parts.pop()
    return " ".join(parts)


def place(s, limit=40):
    s = re.sub(r"\s+", " ", str(s)).strip(" .،,؟!")
    s = re.sub(r"^(?:من|انا من|أنا من|رايح|رايحة|رايحه|الى|إلى|لحد)\s+", "", s)
    return s if 2 <= len(s) <= limit and re.search(r"[^\W\d_]{2}", s) else None


def read_time(f):
    m = TIME.search(f)
    if not m or not 0 < int(m.group(1)) <= 24 or int(m.group(2) or 0) > 59:
        return None
    part = {"ص": "الصبح", "صباحا": "الصبح", "م": "مساءً", "مساء": "مساءً"}.get(m.group(4), m.group(4))
    return m.group(1) + (f":{m.group(2)}" if m.group(2) else "") + (f" {m.group(3)}" if m.group(3) else "") + (f" {part}" if part else "")


def fill(text, st, is_question=False, loose=True):
    """Take answers out of the message. Returns True if something was learned."""
    f, s, got = fold(text), st["slots"], False
    if not s.get("role"):
        # "no car" first, then "I have a car": a car owner may also say he is looking for a partner
        role = "partner" if NO_CAR.search(f) else "car_owner" if OWNER.search(f) else "partner" if PARTNER.search(f) else None
        if role:
            s["role"], got = role, True
    if not (s.get("from") and s.get("to")):
        words = re.sub(r"\s+", " ", text).strip()
        m = re.search(r"(?:^|\s)من\s+(.+?)\s+(?:(?:إلى|الى|لحد|رايحة|رايحه|رايح)\s+|ل(?=ل|ا|م|\S{3}))(.+?)(?:\s+(?:الساعة|الساعه|كل يوم|يوميا|يومياً|الصبح|وراجع|وراجعة|وراجعه|وعايز|وعايزة|وعايزه|ومحتاج).*)?$", words)
        if m and place(m.group(1)) and place(m.group(2)):
            to = m.group(2)
            to = "ا" + to if to.startswith("ل") and not to.startswith("لل") and m.group(0)[m.start(2) - m.start(0) - 1] == "ل" else to
            s["from"], s["to"], got = place(m.group(1)), place(to), True
        elif loose and not is_question and not NOT_PLACE.search(f) and not any(q.search(f) for q, _ in FAQ) and "؟" not in text and "?" not in text and st["asked"] in ("from", "to") and not s.get(st["asked"]) and len(words) <= 40 and place(words):
            s[st["asked"]], got = place(words), True
    if not s.get("time") and (st["asked"] == "time" or ("الساعه" in f and not re.search(r"راجع|رجوع", f))):
        t = read_time(f)
        if t:
            s["time"], got = t, True
            st["times_raw"] = text[:300]
        elif st["asked"] == "time" and re.search(r"مختلف|مش ثابت|متغير|حسب", f):
            s["time"], got = "مواعيد متغيّرة", True
        elif loose and st["asked"] == "time" and not is_question and HOURS.search(f):  # Claude is down: «سبعه الا ربع»: read later, by Claude, from their words
            keep_words(st, text)
            got = True
    return got


OK = "تمام 👌 "


def one_ok(out, st):
    """«تمام 👌» opened three messages in a row (30 Dec 2026). It goes out once, not again in the next reply, and never under an answer of his."""
    lines = [x[len(OK):] if x.startswith(OK) and (i or st.get("ok_said")) else x for i, x in enumerate(out)]
    if out:
        st["ok_said"] = lines[0].startswith("تمام")
    return lines


def handle(text, st, channel="wa", llm=None, register=None, name=None):
    """One customer message -> (replies, state). The wording follows who Hadi is talking to, once known."""
    hear_name(st, name)
    hear_gender(st, fold(text))
    if st.get("reg_status") is True:
        st["offer"] = None  # found in the registrations: a «تمام» after that is no yes to an older offer to sign up (28 Dec 2026)
    just_offered = st.get("offer") == "first"
    f = fold(text)
    if HOURS.search(f) and not st.get("reg") and (st.get("asked") == "time" or ABOUT_TIMES.search(f)):
        st["hour_msg"] = re.sub(r"\+?\d[\d\s-]{7,}\d", " ", str(text))[:300].strip()  # their last words with an hour in them
    out, st = _handle(text, st, channel, llm, register)
    out = address(no_repeat(address(out, st), st), st)
    out = one_ok(out, st)
    if out:
        st["last_q"] = [q for line in out for q in questions(line)]
    if just_offered and st.get("offer") == "first":
        st["offer"] = None  # one message later a «اه» may be about anything; Claude still sees the offer in the chat
    return out, st


# «معاك عربية ولا بتدوّر على مشوار؟» in any wording.
ASKS_ROLE = rx(r"~عربي(?:ه|تك|تكم)\S*(?: \S+){0,4} و?لا ", "صاحب عربيه ولا", "شريك مشوار ولا")


def asks_known(turn, st):
    """Would this turn ask someone whose role we already have whether they have a car? (25 Dec 2026: one model reply in six did.)"""
    if not st["slots"].get("role") or st.get("registered") or (st.get("reg") or {}).get("stage"):
        return False
    return any(ASKS_ROLE.search(q) for q in questions(turn.get("reply")))


def asks_again(turn, st):
    """Would this turn put the question of the previous reply once more, without having heard an answer to it?"""
    if (st.get("reg") or {}).get("stage"):
        return False
    missing = next((k for k in ORDER if not st["slots"].get(k)), None)
    if missing and (turn.get(missing) or (missing == "time" and (turn.get("depart") or turn.get("back")))):
        return False
    line = ASK[missing] if missing and turn.get("step") == "register_here" and not questions(turn.get("reply")) else turn.get("reply")
    return asked_before(line, st)


def _handle(text, st, channel="wa", llm=None, register=None):
    text = str(text or "").strip()[:1000]
    f, out = fold(text), []
    # Owner, 2026-12-23: Hadi answers everything himself. He hands over, and then stays quiet, only when the
    # person asks for someone more than once or things escalate (danger, a complaint). Not knowing is not a reason.
    if st["stopped"] or st["handoff"]:
        return [], st  # a person has taken over, or they asked us to stop
    if not st["greeted"]:
        out.append(INTRO)
        st["greeted"] = True

    def hand(reason, msg):
        st["handoff"] = reason
        return out + [msg], st

    if DANGER.search(f):
        return hand("safety", "سلامتك أهم حاجة. لو في خطر دلوقتي، اتصل بالنجدة 122 فوراً. وأنا بلّغت فريق راوندز عشان يكلمك.")
    if STOP.search(f):
        st["stopped"] = True
        return out + ["تمام، مش هنبعتلك رسايل تاني."], st
    # «زهقت من المواصلات» is not a complaint about us, so with Claude there he judges. A bare accusation or «عايز اشتكي» still goes to the team.
    if ANGRY.search(f) and (not llm or (ACCUSES.search(f) and len(f.split()) <= 3 and "؟" not in text and "?" not in text)):
        return hand("complaint", "حقك علينا. بلّغت فريق راوندز، وحد منهم هيكلمك هنا.")
    m = MINOR.search(f)
    if m and int(m.group(1) or m.group(2)) < 18:
        st["stopped"] = True
        return out + ["شكراً لاهتمامك. راوندز لسن 18 سنة أو أكتر بس."], st
    # Every approved answer this message touches: Claude's source, and the fallback if he is down.
    approved, neutral = [], None
    if HUMAN.search(f) and not (llm and WAITING.search(f)):  # «مفيش حد كلمني» is worry, not a request for a person
        st["human_asks"] = st.get("human_asks", 0) + 1
        if st["human_asks"] >= 2:
            return hand("asked for a person", "حاضر، بلّغت فريق راوندز، وحد منهم هيكلمك هنا.")
        approved.append(SAY_HERE)
    if HAS_QUESTION.search(f) and not llm:
        st["misses"] = 0
        return out + ["اتفضل، اسأل وأنا معاك."], st
    checking, done_reg = REG_CHECK.search(f), DONE_REG.search(f)
    if (checking or done_reg) and (not st.get("reg") or st["reg"].get("stage") == "choice"):
        tail = [] if st["form_sent"] or checking else [FOLLOW]  # the page links go out once, and never under a worried message
        found = st.get("reg_status") is True
        absent = bool(llm) and st.get("reg_status") is False  # we looked and it is not there: Claude says so honestly
        st["reg"], st["form_sent"], st["asked"], st["misses"] = None, True, None, 0
        st["registered"] = st.get("registered") or not absent
        if not absent:
            approved.append(SAY_WAITING if WAITING.search(f) else SAY_FOUND if found else SAY_REG_CHECK if checking else SAY_DONE)
        if absent:
            neutral = SAY_WAITING if WAITING.search(f) else SAY_REG_CHECK  # said only if Claude is down
        if not llm and not absent and not checking and JUST_DONE.search(f) and SAY_DONE not in st.get("said", []):
            st["said"] = st.get("said", []) + [SAY_DONE]
            return out + [SAY_DONE] + tail, st
    if st.get("offer") and not checking and not done_reg and "؟" not in text and "?" not in text and OFFER_YES.search(f) and (not llm or len(f.split()) <= 2) \
            and not (llm and st["offer"] == "first" and MAYBE_OK.search(f)):
        st["offer"] = None
        return out + (start_here(st) if register else [link_line(channel)]), st
    if BOT.search(f):
        approved.append("أنا مساعد آلي. ولو حابب تكلم حد من الفريق، اكتب «عايز أكلم حد».")
        st["human_asks"] = max(1, st.get("human_asks", 0))  # already offered: one request is enough now
    if COMPANY.search(f):
        approved.append(SAY_COMPANY)
    if KIDS.search(f):
        approved.append(SAY_KIDS)
    if PRICE.search(f) or (st.get("price_asked") and st.get("asked") != "time" and PRICE_MORE.search(f)):
        approved.append(price_line(f))
    if INSURANCE.search(f):
        approved.append(SAY_INSURANCE)
    if LAUNCH.search(f):
        approved.append(SAY_LAUNCH)
    if OFFERS.search(f):
        approved.append(SAY_OFFERS)
    st["price_asked"] = SAY_PRICE in approved  # a follow-up ("كام تقريبا؟") counts only right after the price answer
    said = st.get("said", [])
    reads = bool(llm and approved)  # Claude reads and answers; a line never goes out by itself
    fixed = answered = None if reads or not approved else approved[0]
    fallback = approved[0] if reads else neutral
    st["approved"] = [x.split("\nفيسبوك")[0] for x in approved] if reads else []
    st["repeat"] = any(x in said for x in approved)
    st["said"] = (said + [x for x in approved if x not in said])[-12:]
    if fixed == SAY_HERE:
        return out + [fixed], st
    if fixed and st.get("registered") and (checking or done_reg):
        return out + [fixed], st
    if st.get("reg") and not reads:
        if fixed:
            return out + [fixed, reg_question(st)], st
        if not llm or plain_answer(st["reg"]["stage"], text, f):
            step = reg_step(text, f, st, channel, register)
            if step is not None:
                return out + step, st
    had_time = bool(st["slots"].get("time"))
    learned = fill(text, st, is_question=bool(approved), loose=not llm)
    # After the offer to sign up here, a tap on a choice button (or any trip answer while Claude is down) is a yes to it.
    here = bool(register and st.get("offered") and st["form_sent"] and not st.get("reg") and not st.get("registered") and not st.get("claimed")
                and not approved and "؟" not in text and "?" not in text)
    if here and learned and (not llm or f in MENU_WORDS):
        return out + start_here(st), st
    wants_form = bool(WANT_FORM.search(f)) and not learned and not st.get("registered") and not re.search(r"جروب|واتس|تطبيق|ابلكيشن|صفح", f)
    # Without Claude a sign-up word gets the link. With him, he tells a request for the link from «I already used it».
    # The ready-made message from our own ads is a button press, not words of theirs: the link at once, and the offer to sign up here.
    if wants_form and (not llm or (f in READY_MADE and not st["form_sent"])):
        st["form_sent"], st["asked"] = True, None
        return out + ([fixed] if fixed else []) + [link_line(channel) if NAMES_LINK.search(f) else first_link(st, channel, register)], st

    turn, new, usable = None, False, None  # usable: a reply only sent back to be worded better; new: Claude heard something about the trip in this message
    if llm and not fixed:
        st.pop("blocked", None)
        for _ in range(2):  # a reply the guard refuses gets one more try, with the reason shown to the model
            began = time.time()
            try:
                turn = llm(text, st)
            except Exception:  # the model being down must never leave a person without an answer
                turn = None
                if time.time() - began < RETRY_WITHIN:  # refused at once (busy): ask once more before falling back to a fixed line
                    continue
            if isinstance(turn, str):
                turn = {"reply": turn}
            before = dict(st["slots"])
            known = turn and asks_known(turn, st)  # by what we knew before this message
            if turn:  # what he heard counts even when his wording is refused below: it is never asked for again
                hear_trip(turn, st, text, had_time)
                new = new or st["slots"] != before
            why = turn and not turn.get("handoff") and (guard(turn.get("reply")) or topic_guard(turn.get("reply"), approved) or false_arrival(turn.get("reply"), st) or app_soon(turn.get("reply"), text) or nobody_told(turn))
            if known and not why and st.get("blocked") != "known":  # once: if he insists, his reply goes out as it is
                why = "known"
            if turn and not why and not new and asks_again(turn, st):  # with something new heard, no second call: no_repeat() rewords the question
                if st.get("blocked") == "repeat":
                    break  # said it twice: what he heard still counts, and no_repeat() rewords the question
                why = "repeat"
            if not why:
                break
            if why in ("repeat", "known"):
                usable = turn
            turn, st["blocked"] = None, why
        turn = turn or usable  # the second try failed: better his first answer than none
    if turn:
        s = st["slots"]
        if not s.get("time") and st.get("asked") == "time" and st.get("hour_msg") and all(s.get(k) for k in ORDER[:3]) and asks_again(turn, st):
            keep_words(st, st["hour_msg"])
        if turn.get("team") in ("tech", "care"):
            st["team_ask"] = {"team": turn["team"], "note": str(turn.get("team_note") or text)[:250]}
        if turn.get("handoff"):
            st["handoff_note"] = str(turn.get("reason") or "")[:200]
            return hand("escalation", "حقك علينا. بلّغت فريق راوندز، وحد منهم هيكلمك هنا.")
        if turn.get("change") and st.get("reg_status") is True:
            st["change_said"] = str(turn["change"]).strip()[:300]  # this turn only: it goes onto the registration, for the team to correct
        if turn.get("unknown"):
            st["unknown"] = text[:300]  # logged for the owner to answer; the chat goes on
        reply = turn["reply"].strip()
        if "؟" not in text and "?" not in text:  # an answer, not a question of theirs: never say it back to them
            reply = trim_echo(reply, s, next((k for k in ORDER if not s.get(k)), None))
        st["misses"] = 0
        if out == [INTRO] and "هادي" in reply:
            out = []  # the model introduced itself in its own words: one introduction is enough
        # Owner, 30 Dec 2026: «تمام خليني مع حضرتك بس محتاجة اعرف الأسعار» went straight to «اسمك إيه؟»: with no question mark his
        # answer about the price was dropped. What he answers goes out before any step of the sign-up.
        also = bool(approved or turn.get("also") or "؟" in text or "?" in text)
        step = turn.get("step") or "talk"
        stage = (st.get("reg") or {}).get("stage")
        answer = str(turn.get("answer") or "").strip()
        if answer and stage in ("name", "birth", "gender", "phone"):  # their answer was inside a longer message. Consent never comes this way
            got = reg_step(answer, fold(answer), st, channel, register)
            if got is not None:
                return out + ([no_question(reply)] if also else []) + got, st
        if stage == "consent" and isinstance(turn.get("fix"), dict) and reg_fix(st, turn["fix"]):
            if not is_adult(st["reg"]["birth"]):
                st["reg"], st["stopped"] = None, True
                return out + ["شكراً لاهتمامك. راوندز لسن 18 سنة أو أكتر بس."], st
            return out + ([no_question(reply)] if also else []) + ["تمام، صلّحتها 👌", reg_ask(st)], st
        missing = next((k for k in ORDER if not s.get(k)), None)
        again_here = step == "register_here" and st.get("reg_status") is False  # said he had registered, it is not there, and he agrees to do it here
        if (turn.get("says_registered") and not again_here) or st.get("reg_status") is True:
            # They are done, or say they are. No trip questions, no choice, and the link only if Claude asks for it
            # (it is not in our list, or they want to register someone else).
            st["reg"], st["form_sent"], st["asked"] = None, True, None
            st["registered"], st["claimed"] = st.get("registered") or st.get("reg_status") is not False, True
            return out + [reply] + ([link_line(channel)] if step == "send_link" else []), st
        if step == "send_link":
            st["reg"], st["form_sent"], st["asked"] = None, True, None
            link = link_line(channel) if stage == "choice" or NAMES_LINK.search(f) else first_link(st, channel, register)
            return out + [no_question(reply), link] + ([FOLLOW] if stage == "choice" else []), st
        if step == "not_now":
            st["reg"], st["form_sent"], st["asked"] = None, True, None
            return out + [reply], st
        if step == "talk" and here and (new or learned):
            step = "register_here"  # we offered to sign them up here and they answered with their trip
        if step == "register_here" and register and stage in (None, "choice"):
            told = [no_question(reply)] if also else []
            asks = start_here(st)
            if missing and asked_before(ASK[missing], st) and questions(reply):
                return out + [reply], st  # already asked in these words: his own question says what is not clear
            return out + told + asks, st
        st["asked"] = missing
        if st["form_sent"]:
            return out + [reply], st
        if stage == "choice":
            st["reg"]["tries"] = st["reg"].get("tries", 0) + 1
            again = st["reg"]["tries"] < 2 and step == "talk" and not re.search(r"[؟?]", reply)
            return out + [reply] + ([CHOICE_Q] if again else []), st  # the same question is never put a third time
        if stage:
            return out + [no_question(reply), reg_question(st)], st
        if not missing:  # the trip is complete. Something they also asked or said is answered first, never dropped
            told = no_question(reply) if also else ""
            return out + ([told] if told else []) + finish(st, channel, register), st
        if step == "just_reply":
            return out + [reply], st
        return out + [reply], st  # he knows what is still missing and asks when it fits: no question is glued on (owner, 2026-12-24)

    learned = learned or new
    if llm and not learned:  # model unavailable: let the fixed rules read the answer themselves
        learned = fill(text, st, is_question=bool(approved), loose=True)
    if here and learned:
        return out + start_here(st), st
    if fallback:
        answered = fallback
    if not answered and not learned:
        answered = next((a for r, a in FAQ if r.search(f)), None)
    if not answered and st.get("registered") and (WANT_FORM.search(f) or (st.get("reg_status") is True and len(re.sub(r"\D", "", f)) >= 10)):  # or they wrote the number they registered with
        answered = SAY_FOUND if st.get("reg_status") is True else SAY_REG_CHECK
    if not answered and not learned and THANKS.search(f):
        answered = "العفو 🌿"
        if st["form_sent"]:
            return out + [answered], st
    if answered:
        out.append(answered)
    if not answered and not learned and not GREET.search(f):
        st["misses"] += 1
        st["unknown"] = text[:300]
        out.append("معلش، مافهمتش قصدك." if st["misses"] < 2 else "معلش، ممكن تكتبهالي بطريقة تانية؟")
        if st["misses"] >= 2:
            return out, st
    else:
        st["misses"] = 0

    if not st["form_sent"]:
        pending = st.get("asked")
        q = reg_question(st) if st.get("reg") else next_question(st)
        if st.get("reg"):
            out.append(q)
        elif not q:
            out += finish(st, channel, register)
        elif not (answered and pending == st["asked"]):  # owner, 2026-12-22: do not repeat the same question after every answer
            out.append(q)
    return out, st


# ---- Public comments on the Rounds pages (owner, 2026-12-23) ----
# Hadi reads every comment himself: a real question gets a short public answer, a kind word gets a like,
# anything hostile or sensitive goes to the team with no public reply (never argue in public).
# comment(text, llm) -> {"action": "reply" | "like" | "none" | "handoff" | "hide", "text": str, "dm": bool}
NICE = rx("حلو", "حلوه", "جميل", "جميله", "ممتاز", "تحفه", "بالتوفيق", "ربنا يوفق", "موفقين", "عظيم", "برافو", "جامد", "جامده", "رائع", "رائعه",
          "شكرا", "تسلم", "ما شاء الله", "ماشاء الله", "احسنت", "great", "nice", "good luck")
GUESS = re.compile(r"\D{0,15}\d{1,5}\D{0,15}")  # a bare number: a guess in the price contest
COMMENT_MAX = 280
COMMENT_NO_DM = rx("واتس", "رقم", "اتصل", "كلمني", "كلموني")


def comment_rules(text):
    """The answer without a model: used first for what needs no judgement, and as the fallback."""
    f = fold(text)
    if not f or not re.search(r"[^\W\d_]", f):  # emoji, stickers, numbers only
        return {"action": "like", "text": "", "dm": False}
    if DANGER.search(f) or ANGRY.search(f) or BAD_PUBLIC.search(f):
        return {"action": "handoff", "text": "", "dm": False}
    if GUESS.fullmatch(f):
        return {"action": "like", "text": "", "dm": False}
    return None


BAD_PUBLIC = rx("نصب", "نصاب", "حرامي", "كدب", "كداب", "فاشل", "زباله", "~(?:^|\\s)(?:scam|fake)(?:\\s|$)")


def comment_fallback(text):
    """Model down or its reply blocked: a known question still gets its fixed answer, a kind word its like."""
    f = fold(text)
    if PRICE.search(f):
        return {"action": "reply", "text": price_line(f), "dm": False}
    if LAUNCH.search(f):
        return {"action": "reply", "text": f"التطبيق نزل على الآيفون: {APP_IOS} وعلى أندرويد قريب جداً إن شاء الله.", "dm": False}
    for r, a in FAQ:
        if r.search(f) and not guard(a) and len(a) <= COMMENT_MAX:
            return {"action": "reply", "text": a, "dm": False}
    if NICE.search(f) and "؟" not in text and "?" not in text:
        return {"action": "like", "text": "", "dm": False}
    return {"action": "none", "text": "", "dm": False}


WE_WRITE = rx("هبعتلك", "هنبعتلك", "بعتلك", "بعتنالك", "شوف الرسايل", "شوف الخاص", "هكلمك", "هنكلمك في الخاص")


def comment_guard(reply, topics=()):
    """Why a public answer must not be posted, or None. No private message goes out by itself (owner, 2026-12-24), so none is promised."""
    reply = str(reply or "").strip()
    if len(reply) > COMMENT_MAX or "هادي" in reply:
        return "too long or a self-introduction"
    if WE_WRITE.search(fold(reply)):
        return "promises a private message"
    return guard(reply) or topic_guard(reply, topics) or app_soon(reply)


def comment(text, llm=None):
    text = str(text or "").strip()[:1000]
    fixed = comment_rules(text)
    if fixed and fixed["action"] == "handoff" and llm and not DANGER.search(fold(text)):
        try:  # an insult is hidden, a complaint or an accusation waits for the team: only that is asked, never an answer
            turn = llm(text)
            if isinstance(turn, dict) and turn.get("action") == "hide":
                return dict(fixed, action="hide")
        except Exception:
            pass
    if fixed:
        return fixed
    f, turn = fold(text), None
    topics = [line for r, line in ((PRICE, price_line(f)), (LAUNCH, SAY_LAUNCH), (INSURANCE, SAY_INSURANCE)) if r.search(f)]
    for _ in range(2 if llm else 0):  # a reply the rails refuse is written once more before a fixed line is used
        try:
            turn = llm(text)
        except Exception:
            turn = None
            continue
        if not isinstance(turn, dict) or turn.get("action") != "reply" or not comment_guard(turn.get("reply"), topics):
            break
    if not isinstance(turn, dict) or turn.get("action") not in ("reply", "like", "none", "handoff", "hide"):
        return comment_fallback(text)
    action, reply = turn["action"], str(turn.get("reply") or "").strip()
    if action == "reply":
        if comment_guard(reply, topics):
            return comment_fallback(text)
        return {"action": "reply", "text": reply, "dm": bool(turn.get("dm"))}
    return {"action": action, "text": "", "dm": bool(turn.get("dm")) and action == "like"}
