"""Hadi for customers: the conversation logic only (no network, no channel code).

Separate from the internal Discord Hadi on purpose: this one knows public facts about Rounds and
nothing else. It has no access to company files, costs, or the registrations list.

handle(text, state, channel, llm=None) -> (replies, state)
  1. safety, handoff, opt-out and price are fixed answers: never left to a model
  2. public questions come from FAQ (same facts as the website)
  3. three short questions (role, from/to, time), then the sign-up form link. Consent, birth date and
     gender are taken by the form only, so nothing is registered from the chat
  4. when Claude is available (llm), it writes every other reply in Hadi's voice (PERSONA.md) from the
     approved facts (BUSINESS.md) and may fill in what the person said; its reply must pass guard(),
     and the sign-up link is always added by this code, never by the model. If Claude is down or its
     reply is blocked, the fixed FAQ answers and questions below take over, so nobody is left waiting
"""
import re

FORM = "https://rounds-eg.com/?signup=1&src=hadi_{channel}"
INTRO = "أهلاً بيك 👋 أنا هادي."  # owner, 2026-12-22: just the name. Asked directly, he still says he is automated.
ASK = {
    "role": "معاك عربية وعايز تشارك مشوارك، ولا بتدوّر على مشوار؟",
    "from": "مشوارك بيبدأ منين؟",
    "to": "ورايح فين؟",
    "time": "بتتحرك الساعة كام تقريباً؟",
}
ORDER = ["role", "from", "to", "time"]
# Answers worded by the owner on 2026-12-22. Fixed text: the model never writes these.
SOCIAL = ("فيسبوك: https://facebook.com/rounds.egypt\n"
          "إنستجرام: https://instagram.com/rounds.egypt\n"
          "تيك توك: https://tiktok.com/@rounds.egypt")
SAY_PRICE = "سعر الاشتراك لسه ما اتعلنش، وهيتعلن وقت نزول التطبيق. البحث عن مشوار وإرسال الطلب مجاناً."
SAY_LAUNCH = "التطبيق نازل قريب جداً إن شاء الله 🙌 استنانا وتابعنا على صفحاتنا عشان تعرف أول واحد:\n" + SOCIAL
SAY_INSURANCE = ("التأمين هو التأمين المتعارف عليه على العربية نفسها: التأمين الإجباري، وأي تأمين اختياري "
                 "صاحب العربية عامله مع شركة تأمين.")
SAY_COMPANY = "راوندز منتج من جبريا للتكنولوجيا، شركة مصرية. سجل تجاري 312917، وبطاقة ضريبية 100-938-353."
SAY_OFFERS = "العروض بنعلن عنها على صفحاتنا، تابعنا هناك:\n" + SOCIAL
# owner, 2026-12-22: after the sign-up step, invite the person to follow and share the pages.
FOLLOW = "وتابعنا وشارك صفحاتنا مع اللي رايحين نفس سكتك:\n" + SOCIAL


def fold(s):
    s = re.sub(r"[\u064b-\u0652\u0640]", "", str(s or "").lower())
    s = s.translate(str.maketrans("أإآٱىةؤئ٠١٢٣٤٥٦٧٨٩", "ااااىهوي0123456789".replace("ى", "ي")))
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s:]", " ", s)).strip()


def rx(*words):
    return re.compile("|".join(fold(w) if not w.startswith("~") else w[1:] for w in words))


DANGER = rx("تحرش", "اتحرش", "خطف", "بيهددني", "هددني", "ضربني", "عملت حادثه", "عملنا حادثه", "في خطر", "الحقوني", "سرقني")
HUMAN = rx("اكلم حد", "اكلم انسان", "اكلم بني ادم", "اكلم موظف", "اكلم مسؤول", "خدمه العملا", "حد يكلمني", "كلموني", "رقم المدير", "3ayez akalem", "talk to (?:a )?(?:human|person|agent)")
ANGRY = rx(r"~(?:^|\s)(?:نصب|نصاب\w*|زفت)(?:\s|$)", "حراميه", "شكوى", "اشتكي", "وحش جدا", "بتستهبل", "زهقت")
STOP = rx("متبعتوش", "ماتبعتوش", "مش عايز رسايل", "وقف الرسايل", "~^(stop|وقف|الغاء)$")
PRICE = rx("السعر", "سعر", "بكام", "كام جنيه", "الاشتراك كام", "تكلفه", "هدفع كام", "رسوم", "how much", "price", "bkam", "be kam")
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
PARTNER = rx("بدور", "ادور", "badawar", "need a ride", "عايز اركب", "عايز مشوار", "محتاج مشوار", "عايزه مشوار", "شريك")
TIME = re.compile(r"(?:الساعه\s*)?\b(\d{1,2})(?::(\d{2}))?\s*(ونص|وربع)?\s*(الصبح|صباحا|ص|الضهر|العصر|المغرب|بالليل|مساء|م)?")
THANKS = rx(r"~^(?:شكرا.*|متشكر.*|تسلم.*|تمام|ماشي|اوك|ok|thanks.*|thank you)$")
NOT_PLACE = rx(r"~^(?:لا|لأ|اه|ايوه|نعم|تمام|ماشي|مش .*|معرفش|مواعيدي.*|عادي|اي مكان)$", "بكام", "كام", "ليه", "ازاي", "ايه", "امتي", "بوت", "هل ", "ممكن")
GREET = rx("~^(السلام عليكم.*|سلام.*|هاي|اهلا.*|مرحبا|صباح.*|مساء.*|hi|hello|ازيك.*)$")

BAD = re.compile(r"سواق|سائق|راكب|ركاب|ركوب|(?:^|\s)[اتيهن]?[تي]?ركب|نقل ذكي|كاربول|carpool|اوبر|uber|كريم|careem|اندرايف|in ?drive|ديدي|didi", re.I)
MONEY = re.compile(r"\d[\d,.]*\s*(?:جنيه|ج\.م|egp|%|في الميه|دولار)", re.I)
PEOPLE = re.compile(r"(?:^|\s)اسر(?:\s|$)|عصام|يونس|المؤسس اسمه|صاحب الشركه اسمه")
PROMISE = re.compile(r"اضمن لك|نضمن|مضمون|اكيد هتلاقي|اول 100|3 شهور")
LINK = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|net|org|io|me)\b\S*", re.I)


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
    if MONEY.search(t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))):
        return "price or number"
    if PROMISE.search(f):
        return "promise"
    if PEOPLE.search(f):
        return "personal detail"
    for u in LINK.findall(t.replace("info@rounds-eg.com", "")):
        u = u.rstrip(".,،؛!؟?)»\"'")
        if not re.match(r"^(?:https?://)?(?:www\.)?rounds-eg\.com(?:[/?#]|$)", u, re.I):
            return "foreign link"
    if re.search(r"01[0125]\d{8}", t):
        return "phone number"
    return None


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
    s = st["slots"]
    to = "لل" + s["to"][2:] if s["to"].startswith("ال") else "ل" + s["to"]
    t = s["time"]
    line = f"تمام، مشوارك من {s['from']} {to}" + (f"، و{t}." if t.startswith("مواعيد") else f" الساعة {t}.")
    return f"{line}\nفاضل خطوة واحدة: سجّل بياناتك هنا، وبتاخد دقيقة:\n{FORM.format(channel=channel)}"


def place(s):
    s = re.sub(r"\s+", " ", str(s)).strip(" .،,؟!")
    s = re.sub(r"^(?:من|انا من|أنا من|رايح|رايحة|رايحه|الى|إلى|لحد)\s+", "", s)
    return s if 2 <= len(s) <= 40 and re.search(r"[^\W\d_]{2}", s) else None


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
        elif st["asked"] == "time" and re.search(r"مختلف|مش ثابت|متغير|حسب", f):
            s["time"], got = "مواعيد متغيّرة", True
    return got


def handle(text, st, channel="wa", llm=None):
    text = str(text or "").strip()[:1000]
    f, out = fold(text), []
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
    if ANGRY.search(f):
        return hand("complaint", "حقك علينا. بلّغت فريق راوندز، وحد منهم هيكلمك هنا.")
    if HUMAN.search(f):
        return hand("asked for a person", "حاضر، بلّغت فريق راوندز، وحد منهم هيكلمك هنا.")
    m = MINOR.search(f)
    if m and int(m.group(1) or m.group(2)) < 18:
        st["stopped"] = True
        return out + ["شكراً لاهتمامك. راوندز لسن 18 سنة أو أكتر بس."], st

    answered = None
    if BOT.search(f):
        answered = "أنا مساعد آلي. ولو حابب تكلم حد من الفريق، اكتب «عايز أكلم حد»."
    elif COMPANY.search(f):
        answered = SAY_COMPANY
    elif KIDS.search(f):
        answered = "كل مستخدمي راوندز لازم يكونوا 18 سنة أو أكتر، فمش هينفع لمشاوير الأطفال."
    elif PRICE.search(f) or (st.get("price_asked") and st.get("asked") != "time" and PRICE_MORE.search(f)):
        answered = SAY_PRICE
    elif INSURANCE.search(f):
        if st.get("insurance_asked"):  # asked again: the fixed line did not settle it, a person should answer
            return hand("insurance asked twice", "حاضر، بلّغت فريق راوندز، وحد منهم هيرد عليك هنا.")
        st["insurance_asked"] = True
        answered = SAY_INSURANCE
    elif LAUNCH.search(f):
        answered = SAY_LAUNCH
    elif OFFERS.search(f):
        answered = SAY_OFFERS
    st["price_asked"] = answered == SAY_PRICE  # a follow-up ("كام تقريبا؟") counts only right after the price answer
    fixed = answered
    learned = fill(text, st, is_question=bool(fixed), loose=not llm)
    if WANT_FORM.search(f) and not learned and not re.search(r"جروب|واتس|تطبيق|ابلكيشن|صفح", f):
        st["form_sent"], st["asked"] = True, None
        return out + ([fixed] if fixed else []) + [f"سجّل من هنا، وبتاخد دقيقة:\n{FORM.format(channel=channel)}"], st

    turn = None
    if llm and not fixed:
        try:
            turn = llm(text, st)
        except Exception:  # the model being down must never leave a person without an answer
            turn = None
        if isinstance(turn, str):
            turn = {"reply": turn}
        if turn and guard(turn.get("reply")):
            st["blocked"] = guard(turn.get("reply"))
            turn = None
    if turn:
        s = st["slots"]
        if not s.get("role") and turn.get("role") in ("car_owner", "partner"):
            s["role"] = turn["role"]
        for k in ("from", "to"):
            if not s.get(k) and turn.get(k) and place(turn[k]) and not guard(turn[k]):
                s[k] = place(turn[k])
        t = str(turn.get("time") or "").strip()
        if not s.get("time") and 0 < len(t) <= 25 and not guard(t):
            s["time"] = t
        if turn.get("handoff"):
            st["handoff_note"] = str(turn.get("reason") or "")[:200]
            return hand("model asked for the team", "مش عايز أقولك معلومة غلط. بلّغت فريق راوندز، وحد منهم هيكلمك هنا.")
        reply = turn["reply"].strip()
        st["misses"] = 0
        if out == [INTRO] and "هادي" in reply:
            out = []  # the model introduced itself in its own words: one introduction is enough
        missing = next((k for k in ORDER if not s.get(k)), None)
        st["asked"] = missing
        if st["form_sent"]:
            return out + [reply], st
        if not missing:
            return out + [closing(st, channel), FOLLOW], st
        return out + ([reply] if re.search(r"[؟?]", reply) else [reply, ASK[missing]]), st

    if llm and not learned:  # model unavailable: let the fixed rules read the answer themselves
        learned = fill(text, st, is_question=bool(fixed), loose=True)
    if not answered and not learned:
        answered = next((a for r, a in FAQ if r.search(f)), None)
    if not answered and not learned and THANKS.search(f):
        answered = "العفو 🌿"
        if st["form_sent"]:
            return out + [answered], st
    if answered:
        out.append(answered)
    if not answered and not learned and not GREET.search(f):
        st["misses"] += 1
        st["missed_text"] = text[:300]
        if st["misses"] >= 2:
            return hand("not understood twice", "مش عايز أقولك معلومة غلط. بلّغت فريق راوندز، وحد منهم هيكلمك هنا.")
        out.append("معلش، مافهمتش قصدك.")
    else:
        st["misses"] = 0

    if not st["form_sent"]:
        pending = st.get("asked")
        q = next_question(st)
        if not q:
            out += [closing(st, channel), FOLLOW]
        elif not (answered and pending == st["asked"]):  # owner, 2026-12-22: do not repeat the same question after every answer
            out.append(q)
    return out, st
