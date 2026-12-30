// Arabic lives in index.html. Cache it once for switching back from English.
(function () {
  'use strict';
  const root = document.documentElement;
  const english = {
    "meta.title": "Rounds: easier on your pocket, easier on your mind",
    "meta.desc": "Share your daily commute with people going your way, anywhere in Egypt. Agree on fixed days and split the trip costs between you.",
    "meta.locale": "en_GB",
    "skip": "Skip to content",
    "brand.home": "Rounds — back to top",
    "nav.label": "Main navigation",
    "nav.how": "How it works",
    "nav.safety": "Safety",
    "nav.faq": "FAQ",
    "nav.cta": "Sign up",
    "nav.ios": "For iPhone",
    "nav.android": "For Android",
    "nav.bottom": "Register",
    "nav.menu": "Menu",
    "hero.title": "Easier on your pocket,",
    "hero.sub": "Meet people already heading your way at similar times. Pick the days that work for everyone and share the costs directly.",
    "hero.cta": "How it works",
    "hero.cta2": "Try a demo",
    "round.c1.t": "A regular Round",
    "round.c1.d": "A Round is a trip you share on days and at times you agree on.",
    "round.c2.t": "People going your way",
    "round.c2.d": "The car owner already makes this trip in their own car.",
    "round.c3.t": "Shared expenses",
    "round.c3.d": "You split expenses directly. Rounds takes no commission on them.",
    "how.eyebrow": "How it works",
    "how.title": "How will you share your commute?",
    "how.lead": "Use one account to join a Round as a commute partner or start one as a car owner.",
    "how.tabs": "Choose your role",
    "how.tabR": "Commute partner",
    "how.tabD": "Car owner",
    "how.r.h": "Commute partner",
    "how.r.s1.t": "Plan your commute",
    "how.r.s1.d": "Set your route, days and times for the way there, the way back or both.",
    "how.r.s2.t": "Compare Rounds",
    "how.r.s2.d": "Check the days in common, arrival time and your share of expenses for each Round.",
    "how.r.s3.t": "Ask to join",
    "how.r.s3.d": "Choose the days that work and send the car owner a request. Searching and requesting are free.",
    "how.r.s4.t": "Confirm your place",
    "how.r.s4.d": "Once the car owner agrees, activate your membership if needed. Rounds checks availability again before confirming.",
    "how.r.note": "No match yet? Save your search to get an alert when a suitable Round appears.",
    "how.d.h": "Car owner",
    "how.d.s1.t": "Create a Round",
    "how.d.s1.d": "Set your route, schedule, how many commute partners can join (up to 3) and each person’s contribution.",
    "how.d.s2.t": "Verify your details",
    "how.d.s2.d": "Before you publish for the first time, submit your ID, driving licence, vehicle licence and photos for review.",
    "how.d.s3.t": "Review requests",
    "how.d.s3.d": "Check each commute partner’s requested days. Accept, suggest a change or decline.",
    "how.d.s4.t": "Coordinate together",
    "how.d.s4.d": "Once participation is confirmed, use the Round chat to agree on where and when to meet.",
    "match.eyebrow": "Inside the app",
    "match.title": "Which days line up?",
    "match.lead": "Say you commute from Maadi to Smart Village from Sunday to Thursday. A car owner takes the same route on Sundays, Mondays and Wednesdays. You can request just the days you have in common.",
    "day.1": "Sun",
    "day.2": "Mon",
    "day.3": "Tue",
    "day.4": "Wed",
    "day.5": "Thu",
    "safe.eyebrow": "Safety",
    "safe.title": "Who sees your trip details?",
    "safe.lead": "What you share with each other changes as you go from searching to travelling together.",
    "safe.priv.t": "Privacy in stages",
    "safe.priv.d": "Your details open up step by step, as the Round moves forward.",
    "safe.priv.before": "Before confirmation",
    "safe.priv.b1": "Approximate route",
    "safe.priv.b2": "Days and times",
    "safe.priv.b3": "First name and public profile",
    "safe.priv.after": "After confirmation",
    "safe.priv.a1": "Exact meeting point",
    "safe.priv.a2": "Full details of the car owner and car",
    "safe.priv.a3": "In-app chat",
    "safe.priv.live": "Live location is shared only during an active trip.",
    "safe.t1.t": "Car owner verification",
    "safe.t1.d": "Our team reviews ID, licences and photos before a car owner can publish a Round.",
    "safe.t2.t": "Reliability and ratings",
    "safe.t2.d": "Reliability and ratings appear on profiles, so you can choose with context.",
    "safe.t3.t": "Share-trip link",
    "safe.t3.d": "Send a trip link to someone you trust so they can follow along.",
    "safe.t4.t": "Trusted contact",
    "safe.t4.d": "Pick someone close to you who's easy to reach from the Safety Center.",
    "safe.t5.t": "Report and block",
    "safe.t5.d": "If something doesn't feel right, you can report or block any user.",
    "safe.t6.t": "Emergency call shortcut",
    "safe.t6.d": "A shortcut in the Safety Center to call emergency services.",
    "safe.age": "You must be at least 18 to use Rounds.",
    "cost.eyebrow": "Membership",
    "cost.title": "How do membership and shared costs work?",
    "cost.lead": "Membership is paid to Rounds. You share trip expenses directly with each other. Rounds doesn’t collect that money or take a commission on it.",
    "cost.r1.t": "Searching and requesting to join",
    "cost.r1.d": "Look around and send requests freely.",
    "cost.r1.tag": "Free",
    "cost.r2.t": "Commute partner membership",
    "cost.r2.d": "After the car owner accepts, activate your membership if needed to finish confirming.",
    "cost.r3.t": "Shared trip expenses",
    "cost.r3.d": "The car owner lists each person’s contribution up front. You agree on how and when to pay each other.",
    "cost.r3.tag": "Settled directly",
    "cost.r4.t": "For car owners",
    "cost.r4.d": "Publish a Round, review requests and coordinate with commute partners.",
    "cost.note": "One membership covers all Rounds and doesn’t renew automatically.",
    "cost.flow.mLabel": "Membership",
    "cost.flow.mTag": "Paid to Rounds",
    "cost.flow.rounds": "Rounds",
    "cost.flow.tLabel": "Trip expenses",
    "cost.flow.tTag": "0% commission",
    "launch.eyebrow": "Where is Rounds?",
    "launch.title": "For any daily commute in Egypt",
    "launch.lead": "Register your commute from anywhere in Egypt. We’re starting from El Shorouk.",
    "launch.badge": "Launching first",
    "launch.cairo.t": "El Shorouk",
    "launch.cairo.d": "The first commutes start from El Shorouk in 3 directions.",
    "launch.cairo.ex": "e.g. Shorouk → Maadi",
    "launch.red.t": "Red Sea Governorate",
    "launch.red.d": "Recurring trips between towns along the coast.",
    "place.hurghada": "Hurghada",
    "place.gouna": "El Gouna",
    "place.safaga": "Safaga",
    "place.sahl": "Sahl Hasheesh",
    "faq.eyebrow": "FAQ",
    "faq.title": "Questions about Rounds",
    "faq.contact.t": "Still have a question?",
    "faq.contact.d": "Write to us by email or chat on WhatsApp.",
    "faq.wa": "WhatsApp",
    "hero.wa": "Chat on WhatsApp",
    "hero.note": "We’ll contact you as soon as the app launches.",
    "foot.social": "Rounds on social media",
    "float.follow": "Follow us",
    "faq.q8": "What happens after I sign up?",
    "faq.a8": "We keep your details, and when the app launches we’ll message and call you.",
    "faq.q10": "What safety tools are in the app?",
    "faq.a10": "The Rounds team reviews car owner details before the first Round. Ratings and reliability show on profiles. You can share a trip link with someone you trust, set a trusted contact, report or block any user, and use a shortcut to call emergency services from the Safety Centre.",
    "faq.q1": "Is Rounds a taxi app?",
    "faq.a1": "No. Rounds connects people who already make the same journey. A private car owner shares their usual commute and expenses with others on a similar schedule.",
    "faq.q2": "Who can publish a Round?",
    "faq.a2": "A private car owner can publish once the team reviews their ID, driving licence, vehicle licence and photos. Everyone on Rounds must be at least 18.",
    "faq.q3": "How do we share trip expenses?",
    "faq.a3": "The car owner shows each commute partner’s contribution before they request to join. You settle directly with each other. Rounds doesn’t collect trip expenses or take a commission on them.",
    "faq.q5": "What do others see about me before I'm confirmed?",
    "faq.a5": "Before confirmation, others see your approximate route, schedule and public profile, including your first name, ratings and optional photo. Confirmation unlocks the meeting point, full car and car owner details and chat. Live location is shared only during the trip.",
    "faq.q6": "Where is Rounds available?",
    "faq.a6": "Rounds is for any daily commute, anywhere in Egypt, and you can register your commute from anywhere.",
    "faq.q7": "How do I contact you?",
    "faq.a7": "Email us at <a class=\"email\" dir=\"ltr\" href=\"mailto:info@rounds-eg.com\">info@rounds-eg.com</a>.",
    "dl.title": "Who else takes your route?",
    "dl.sub": "Register your interest now.",
    "dl.apple": "Download Rounds on the App Store",
    "dl.google": "Get Rounds on Google Play",
    "foot.tag": "Rounds: easier on your pocket, easier on your mind.",
    "foot.links": "On this page",
    "foot.contact": "Contact",
    "foot.copy": "© <span class=\"num\">2026</span> Rounds",
    "nav.about": "About",
    "lang.other": "العربية",
    "hero.label": "Share your daily commute with people going your way",
    "hero.route": "El Shorouk → Smart Village",
    "foot.by": "Rounds is a product of Jabria Technologies",
    "foot.cr": "Commercial Register",
    "foot.tax": "Tax Card",
    "signup.hint": "Tick all three boxes to register.",
    "signup.terms": "I agree to the <a href=\"/privacy/\" target=\"_blank\" rel=\"noopener\">Privacy Policy</a> and the <a href=\"/terms/\" target=\"_blank\" rel=\"noopener\">Terms &amp; Conditions</a>.",
    "cookie.text": "We use Facebook cookies to see whether our ads reach people.",
    "cookie.more": "Details",
    "cookie.yes": "Accept",
    "cookie.no": "Refuse",
    "cookie.settings": "Cookie settings",
    "foot.privacy": "Privacy Policy",
    "foot.terms": "Terms & Conditions",
    "foot.refund": "Membership & refunds",
    "women.badge": "Women only",
    "women.title": "Women-only Rounds",
    "women.lead": "If you’d rather share your daily commute with women only, choose a women-only Round.",
    "women.p1.t": "A verified woman car owner",
    "women.p1.d": "The Rounds team reviews her ID and licence and confirms she is a woman before she can publish a women-only Round.",
    "women.p2.t": "Closed to men",
    "women.p2.d": "Anyone whose account says male cannot join a women-only Round.",
    "women.p3.t": "To be clear",
    "women.p3.d": "Commute partners join based on the gender each one states in her account. Rounds does not review their IDs.",
    "women.cta": "Sign up",
    "women.core": "Women only",
    "hero.focus": "easier on your mind",
    "hero.video": "Rounds intro video (in Arabic)",
    "hero.play": "Play the video",
    "hero.days": "Every Sun, Mon and Wed",
    "demo.hint": "Change your days to see how the match changes.",
    "demo.route": "Maadi → Smart Village",
    "demo.title": "Your schedule",
    "demo.time": "Arrive between 8:00 and 8:30 am",
    "demo.choose": "Your commute days",
    "demo.default": "3 of 5 days in common",
    "demo.days": "Sunday, Monday, Wednesday",
    "demo.note": "This is a demo. Your choices won’t send a request.",
    "foot.top": "Back to top",
    "signup.open": "Sign up",
    "signup.step": "Sign up",
    "signup.title": "Register your daily trip",
    "signup.review": "You’re registered",
    "signup.close": "Close",
    "signup.name": "Name",
    "signup.placeholder": "Enter your name",
    "signup.phone": "Phone number",
    "signup.phonePlaceholder": "e.g. 01012345678",
    "signup.email": "Email",
    "signup.dob": "Date of birth",
    "signup.day": "Day",
    "signup.month": "Month",
    "signup.monthPlaceholder": "Select",
    "signup.year": "Year",
    "signup.age": "You must be at least 18 to use Rounds.",
    "signup.gender": "Gender",
    "signup.female": "Female",
    "signup.male": "Male",
    "signup.reason": "Gender determines who can join women-only Rounds.",
    "signup.next": "Review details",
    "signup.done": "Done",
    "signup.edit": "Edit details",
    "signup.thanks": "You’re registered. We’ll message and call you as soon as Rounds launches.",
    "signup.invited": "You get one free month of membership for signing up through a friend’s invite. It starts when you open your account in the app with the same number.",
    "signup.send": "Register me",
    "signup.consent": "I agree that Rounds may contact me on this number about the launch and the offer.",
    "signup.age18": "I’m 18 or older.",
    "signup.toPh": "e.g. Smart Village",
    "signup.fromPh": "e.g. Maadi",
    "signup.to": "And where does it end?",
    "signup.from": "Where does your commute start?",
    "signup.role": "How will you use Rounds?",
    "signup.depart": "Roughly when do you leave?",
    "signup.return": "And when do you head back?",
    "after.title": "Stay in touch on WhatsApp",
    "after.sub": "Send the ready message so you have our number and don’t miss our message when the app launches.",
    "after.btn": "Continue on WhatsApp",
    "leave.title": "No time to fill in the form?",
    "leave.sub": "Send us a message on WhatsApp and Hadi will sign you up.",
    "leave.btn": "Sign me up on WhatsApp",
    "leave.back": "Back to the form",
    "leave.close": "Close",
    "share.title": "Invite a friend and you both get a free month",
    "share.sub": "When they sign up from your link and open their account in the app, you each get one free month of membership. It counts once. <a href=\"/terms/\" target=\"_blank\" rel=\"noopener\">Terms</a>",
    "share.btn": "Send to a friend on WhatsApp",
    "launch.any.d": "Register your interest and tell us where you go from and to.",
    "launch.any.t": "Commuting from anywhere else in Egypt?",
    "launch.c3": "El Shorouk → New Administrative Capital",
    "launch.c2": "El Shorouk → Smart Village",
    "launch.c1": "El Shorouk → Fifth Settlement",
  };

  const all = selector => Array.from(document.querySelectorAll(selector));
  const languageButton = document.querySelector('.switch-language');
  const fields = all('[data-i18n], [data-i18n-attr]').map(el => {
    const [attr, name] = (el.dataset.i18nAttr || '').split(':');
    return {
      el, attr, key: name || el.dataset.i18n,
      original: attr ? el.getAttribute(attr) : el.innerHTML
    };
  });

  function initialLanguage() {
    const lang = new URLSearchParams(location.search).get('lang');
    if (lang === 'en' || lang === 'ar') return lang;
    try {
      if (localStorage.getItem('rounds-lang') === 'en') return 'en';
    } catch { /* Private browsing can block storage. */ }
    return 'ar';
  }

  function applyLanguage(lang) {
    const arabic = lang === 'ar';
    root.setAttribute('lang', lang);
    root.dir = arabic ? 'rtl' : 'ltr';
    for (const { el, attr, key, original } of fields) {
      const value = arabic ? original : english[key];
      if (attr) el.setAttribute(attr, value);
      else el.innerHTML = value;
    }
    languageButton.querySelector('span').lang = arabic ? 'en' : 'ar';
    populateMonths();
    populateTimes();
    syncGender();
  }

  languageButton.addEventListener('click', () => {
    const lang = root.lang === 'ar' ? 'en' : 'ar';
    applyLanguage(lang);
    try { localStorage.setItem('rounds-lang', lang); } catch {}
    const url = new URL(location.href);
    if (lang === 'ar') url.searchParams.delete('lang'); else url.searchParams.set('lang', lang);
    if (/^https?:$/.test(url.protocol)) history.replaceState(null, '', url);
  });

  const menu = document.querySelector('.menu-btn');
  const nav = document.querySelector('.site-nav');
  const dlWrap = document.querySelector('.header-download');
  const dlBtn = dlWrap && dlWrap.querySelector('.header-cta');
  const dlMenu = dlWrap && dlWrap.querySelector('.download-menu');
  function setDownloadMenu(open) {
    if (!dlBtn || !dlMenu) return;
    dlBtn.setAttribute('aria-expanded', String(open));
    dlMenu.hidden = !open;
  }
  if (dlBtn) {
    dlBtn.addEventListener('click', () => {
      const open = dlBtn.getAttribute('aria-expanded') !== 'true';
      setMenu(false);
      setDownloadMenu(open);
    });
  }
  function setMenu(open) {
    menu.setAttribute('aria-expanded', String(open));
    root.classList.toggle('menu-open', open);
    if (open) setDownloadMenu(false);
  }
  menu.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    setMenu(open);
    if (open) nav.querySelector('a').focus({preventScroll: true});
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      if (root.classList.contains('menu-open')) {
        setMenu(false);
        menu.focus();
      }
      if (dlBtn && dlBtn.getAttribute('aria-expanded') === 'true') {
        setDownloadMenu(false);
        dlBtn.focus();
      }
    }
  });
  document.addEventListener('click', event => {
    if (!menu.contains(event.target)) setMenu(false);
    if (dlWrap && !dlWrap.contains(event.target)) setDownloadMenu(false);
  });
  document.addEventListener('focusin', event => {
    if (!nav.contains(event.target) && !menu.contains(event.target)) setMenu(false);
    if (dlWrap && !dlWrap.contains(event.target)) setDownloadMenu(false);
  });
  matchMedia('(min-width: 1024px)').addEventListener('change', () => setMenu(false));

  // Keep older direct links to the two panels working.
  const tabs = all('[role="tab"]');
  function selectTab(active) {
    tabs.forEach(tab => {
      const selected = tab === active;
      tab.setAttribute('aria-selected', String(selected));
      tab.tabIndex = selected ? 0 : -1;
      document.getElementById(tab.getAttribute('aria-controls')).hidden = !selected;
    });
  }
  function linkedTab() {
    return tabs.find(tab => tab.getAttribute('aria-controls') === location.hash.slice(1));
  }
  function openLinkedTab() {
    if (!linkedTab()) return;
    selectTab(linkedTab());
    document.getElementById('how').scrollIntoView({behavior:'instant'});
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => {
      selectTab(tab);
      if (linkedTab() && /^https?:$/.test(location.protocol)) {
        history.replaceState(null, '', '#' + tab.getAttribute('aria-controls'));
      }
    });
    tab.addEventListener('keydown', event => {
      const delta = root.dir === 'rtl' ? -1 : 1;
      const positions = {ArrowLeft: index - delta, ArrowRight: index + delta, Home: 0, End: tabs.length - 1};
      if (!Object.hasOwn(positions, event.key)) return;
      event.preventDefault();
      const next = tabs[(positions[event.key] + tabs.length) % tabs.length];
      next.focus();
      next.click();
    });
  });
  selectTab(linkedTab() || tabs[0]);
  window.addEventListener('hashchange', openLinkedTab);
  if (linkedTab()) window.addEventListener('load', openLinkedTab);

  // Pre-launch interest form. Posts to the endpoint in <form data-endpoint>.
  const dialog = document.querySelector('#signup');
  const form = dialog.querySelector('form');
  const review = dialog.querySelector('.profile-review');
  const heading = dialog.querySelector('h2');
  const fullName = form.querySelector('#profile-name');
  const phone = form.querySelector('#profile-phone');
  const day = form.querySelector('#birth-day');
  const month = form.querySelector('#birth-month');
  const monthBtn = form.querySelector('#birth-month-btn');
  const monthPop = form.querySelector('#month-pop');
  const year = form.querySelector('#birth-year');
  const gender = form.querySelector('#lead-gender');
  const genderBtn = form.querySelector('#gender-btn');
  const genderPop = form.querySelector('#gender-pop');
  const from = form.querySelector('#lead-from');
  const to = form.querySelector('#lead-to');
  const depart = form.querySelector('#lead-depart');
  const back = form.querySelector('#lead-return');
  const shareBtn = dialog.querySelector('.share-wa');
  const afterBtn = dialog.querySelector('.after-wa .after-wa-btn');
  const leaveBox = dialog.querySelector('.leave-ask');
  let refCode = '';
  const age = form.querySelector('#lead-age');
  const consent = form.querySelector('#lead-consent');
  const terms = form.querySelector('#lead-terms');
  const POLICY_VERSION = '2026-12-30';
  const roles = all('#profile [name="role"]');
  // An ad for one audience opens the form with that choice already made: ?role=partner or ?role=car_owner.
  const askedRole = new URLSearchParams(location.search).get('role');
  roles.forEach(el => { if (el.value === askedRole) el.checked = true; });
  const sendBtn = form.querySelector('.profile-next');
  const choose = (ar, en) => root.lang === 'ar' ? ar : en;
  const toLatin = v => v.replace(/[٠-٩۰-۹]/g, d => d.charCodeAt(0) % 16);

  // Optional commute times: whole hours, 5 AM to 11 PM, stored as "07:00".
  function hourLabel(h) {
    if (root.lang !== 'ar') return (h % 12 || 12) + (h < 12 ? ' AM' : ' PM');
    const part = h < 12 ? 'الصبح' : h < 15 ? 'الضهر' : h < 18 ? 'العصر' : 'بالليل';
    return (h % 12 || 12) + ' ' + part;
  }
  function populateTimes() {
    [depart, back].forEach(sel => {
      const keep = sel.value;
      let html = '<option value="">' + choose('اختار', 'Choose') + '</option>';
      for (let h = 5; h <= 23; h++) {
        const v = String(h).padStart(2, '0') + ':00';
        html += '<option value="' + v + '">' + hourLabel(h) + '</option>';
      }
      sel.innerHTML = html;
      sel.value = keep;
    });
  }
  function newRefCode() {
    const abc = 'abcdefghijkmnpqrstuvwxyz23456789';
    const bytes = new Uint8Array(6);
    (window.crypto || window.msCrypto).getRandomValues(bytes);
    return Array.from(bytes, b => abc[b % abc.length]).join('');
  }
  // "Send to a friend": opens WhatsApp with a ready message and this person's link.
  function setShareLink(code) {
    const link = 'https://rounds-eg.com/?src=' + (code ? 'ref_' + code : 'share') + '&signup=1';
    const text = choose(
      'أنا سجّلت في راوندز. بيجمع الناس اللي رايحين نفس الطريق في مواعيد قريبة، ويقسّموا مصاريف المشوار بينهم. لو سجّلت من اللينك ده، كل واحد فينا ياخد شهر اشتراك ببلاش: ',
      'I signed up for Rounds. It brings together people heading the same way at similar times, and they share the commute costs. Sign up from this link and we each get a free month of membership: ');
    shareBtn.href = 'https://wa.me/?text=' + encodeURIComponent(text + link);
    // "Continue on WhatsApp": the ready message carries the registration code, so Hadi knows who is writing
    // even when WhatsApp hides the number, and asks only for the times that are missing.
    afterBtn.href = 'https://wa.me/201278301122?text=' + encodeURIComponent(
      choose('أهلاً، أنا سجّلت في راوندز.', 'Hi, I signed up for Rounds.') +
      (code ? choose(' كود التسجيل: ', ' Registration code: ') + code : ''));
  }
  shareBtn.addEventListener('click', () => {
    if (typeof window.fbq === 'function') { try { window.fbq('trackCustom', 'ShareWhatsApp'); } catch (_) {} }
  });

  [[afterBtn, 'WhatsAppAfterSignup'], [leaveBox.querySelector('.leave-wa'), 'WhatsAppInsteadOfForm']].forEach(([a, name]) => a.addEventListener('click', () => {
    if (typeof window.fbq === 'function') { try { window.fbq('trackCustom', name); } catch (_) {} }
  }));

  // "Chat with us on WhatsApp" buttons (hero and FAQ): count the click, the link itself opens the chat.
  all('.wa-chat').forEach(a => a.addEventListener('click', () => {
    if (typeof window.fbq === 'function') { try { window.fbq('trackCustom', 'WhatsAppChat'); } catch (_) {} }
  }));

  function fieldError(key, controls, message) {
    form.querySelector('#' + key + '-error').textContent = message;
    controls.forEach(c => message ? c.setAttribute('aria-invalid', 'true') : c.removeAttribute('aria-invalid'));
  }
  function populateMonths() {
    const fmt = new Intl.DateTimeFormat(root.lang === 'ar' ? 'ar-EG' : 'en-GB', {month: 'long'});
    const names = Array.from({length: 12}, (_, i) => fmt.format(new Date(2000, i, 1)));
    monthPop.innerHTML = names.map((n, i) => '<button type="button" role="option" data-m="' + (i + 1) + '" aria-selected="' + (month.value === String(i + 1)) + '">' + n + '</button>').join('');
    monthBtn.textContent = month.value ? names[month.value - 1] : choose('اختار', 'Select');
    monthBtn.classList.toggle('is-empty', !month.value);
  }
  function openMonths(open) {
    monthPop.hidden = !open;
    monthBtn.setAttribute('aria-expanded', String(open));
    if (open) (monthPop.querySelector('[aria-selected="true"]') || monthPop.firstElementChild).focus();
  }
  monthBtn.addEventListener('click', () => openMonths(monthPop.hidden));
  monthPop.addEventListener('click', event => {
    const option = event.target.closest('[data-m]');
    if (!option) return;
    month.value = option.dataset.m;
    populateMonths();
    openMonths(false);
    if (monthBtn.hasAttribute('aria-invalid')) checks.birth();
    (year.value ? monthBtn : year).focus();
  });
  monthPop.addEventListener('keydown', event => {
    const options = Array.from(monthPop.children);
    const i = options.indexOf(document.activeElement);
    const side = root.dir === 'rtl' ? -1 : 1;
    const step = {ArrowDown: 3, ArrowUp: -3, ArrowRight: side, ArrowLeft: -side}[event.key];
    if (step && options[i + step]) { event.preventDefault(); options[i + step].focus(); }
    if (event.key === 'Escape') { event.preventDefault(); openMonths(false); monthBtn.focus(); }
  });
  dialog.addEventListener('cancel', event => { if (!monthPop.hidden) { event.preventDefault(); openMonths(false); monthBtn.focus(); } });
  document.addEventListener('pointerdown', event => { if (!monthPop.hidden && !event.target.closest('#month-pop, #birth-month-btn')) openMonths(false); });
  function syncGender() {
    const picked = genderPop.querySelector('[data-v="' + gender.value + '"]');
    Array.from(genderPop.children).forEach(o => o.setAttribute('aria-selected', String(o === picked)));
    genderBtn.textContent = picked ? picked.textContent : choose('اختار', 'Select');
    genderBtn.classList.toggle('is-empty', !picked);
  }
  function openGender(open) {
    genderPop.hidden = !open;
    genderBtn.setAttribute('aria-expanded', String(open));
    if (open) (genderPop.querySelector('[aria-selected="true"]') || genderPop.firstElementChild).focus();
  }
  genderBtn.addEventListener('click', () => openGender(genderPop.hidden));
  genderPop.addEventListener('click', event => {
    const option = event.target.closest('[data-v]');
    if (!option) return;
    gender.value = option.dataset.v;
    syncGender();
    openGender(false);
    if (genderBtn.hasAttribute('aria-invalid')) checks.gender();
    genderBtn.focus();
  });
  genderPop.addEventListener('keydown', event => {
    const options = Array.from(genderPop.children);
    const i = options.indexOf(document.activeElement);
    const step = {ArrowDown: 1, ArrowUp: -1}[event.key];
    if (step && options[i + step]) { event.preventDefault(); options[i + step].focus(); }
    if (event.key === 'Escape') { event.preventDefault(); openGender(false); genderBtn.focus(); }
  });
  dialog.addEventListener('cancel', event => { if (!genderPop.hidden) { event.preventDefault(); openGender(false); genderBtn.focus(); } });
  document.addEventListener('pointerdown', event => { if (!genderPop.hidden && !event.target.closest('#gender-pop, #gender-btn')) openGender(false); });
  function birthISO() {
    const p = n => String(n).padStart(2, '0');
    return year.value + '-' + p(Number(month.value)) + '-' + p(Number(day.value));
  }
  function checkBirth() {
    const y = Number(year.value), m = Number(month.value), d = Number(day.value);
    if (!day.value || !month.value || year.value.length !== 4) {
      return choose('كمّل اليوم والشهر واكتب السنة من 4 أرقام.', 'Enter the day, month and four-digit year.');
    }
    const date = new Date(y, m - 1, d);
    if (y < 1900 || date.getFullYear() !== y || date.getMonth() !== m - 1 || date.getDate() !== d) {
      return choose('التاريخ ده غير صحيح. راجع اليوم والشهر والسنة.', 'Check the day, month and year. This date is invalid.');
    }
    // Compare calendar dates in Egypt, including the day of the 18th birthday.
    const parts = new Intl.DateTimeFormat('en-GB', {timeZone: 'Africa/Cairo', year: 'numeric', month: 'numeric', day: 'numeric'}).formatToParts(new Date());
    const today = Object.fromEntries(parts.map(p => [p.type, Number(p.value)]));
    const now = today.year * 10000 + today.month * 100 + today.day;
    const birthday = y * 10000 + m * 100 + d;
    if (birthday > now) return choose('تاريخ الميلاد مينفعش يكون في المستقبل.', 'Date of birth cannot be in the future.');
    if (birthday + 180000 > now) return choose('لازم يكون سنّك 18 سنة أو أكتر عشان تسجّل.', 'You must be 18 or older to register.');
    return '';
  }
  function normPhone() {
    let d = toLatin(phone.value).replace(/[\s()-]/g, '');
    d = d.replace(/^(?:\+?20|0020)/, '');
    if (/^1[0125]\d{8}$/.test(d)) d = '0' + d;
    return d;
  }
  const checks = {
    name: () => fieldError('name', [fullName], /\p{L}/u.test(fullName.value) && /^[\p{L}\p{M}\s.'’‐‑-]+$/u.test(fullName.value.trim()) ? '' : choose('اكتب اسمك بالحروف من غير أرقام.', 'Enter your name using letters, without numbers.')),
    phone: () => fieldError('phone', [phone], /^01[0125]\d{8}$/.test(normPhone()) ? '' : choose('اكتب رقم موبايل مصري صحيح (مثال: 01012345678).', 'Enter a valid Egyptian mobile number (e.g. 01012345678).')),
    birth: () => fieldError('birth', [day, monthBtn, year], checkBirth()),
    gender: () => fieldError('gender', [genderBtn], gender.value ? '' : choose('اختار النوع.', 'Choose your gender.')),
    role: () => fieldError('role', roles, form.elements.role.value ? '' : choose('اختار إنت صاحب عربية ولا شريك مشوار.', 'Choose car owner or commute partner.')),
    from: () => fieldError('from', [from], from.value.trim().length >= 2 ? '' : choose('اكتب مشوارك بيبدأ منين.', 'Enter where your commute starts.')),
    to: () => fieldError('to', [to], to.value.trim().length >= 2 ? '' : choose('اكتب رايح فين.', 'Enter where your commute ends.')),
    age: () => fieldError('age', [age], age.checked ? '' : choose('لازم يكون سنّك 18 سنة أو أكتر.', 'You must be 18 or older.')),
    consent: () => fieldError('consent', [consent], consent.checked ? '' : choose('محتاجين موافقتك عشان نقدر نتواصل معاك.', 'We need your consent to contact you.')),
    terms: () => fieldError('terms', [terms], terms.checked ? '' : choose('لازم توافق على سياسة الخصوصية والشروط والأحكام.', 'You need to accept the Privacy Policy and the Terms & Conditions.'))
  };
  phone.addEventListener('input', () => { phone.value = toLatin(phone.value); if (phone.hasAttribute('aria-invalid')) checks.phone(); });
  [[fullName, 'name'], [from, 'from'], [to, 'to']].forEach(([el, k]) => el.addEventListener('input', () => { if (el.hasAttribute('aria-invalid')) checks[k](); }));
  [day, year].forEach(el => el.addEventListener('input', () => { el.value = toLatin(el.value).replace(/\D/g, ''); if (el.hasAttribute('aria-invalid')) checks.birth(); }));
  roles.forEach(el => el.addEventListener('change', checks.role));
  // The times are what we match people by. Missing ones are asked for once; pressing again sends without them.
  const timesError = form.querySelector('#times-error');
  let timesAsked = false;
  function askTimes() {
    if (timesAsked || (depart.value && back.value)) return false;
    timesAsked = true;
    timesError.textContent = choose('محتاجين ميعاد الخروج والرجوع عشان نوفّقك مع ناس في نفس وقتك. لو مواعيدك بتتغيّر، اضغط «سجّلني» تاني وهنكمّل من غيرها.', 'We need your leave and return times to match you with people on the same schedule. If your times vary, press the button again to continue without them.');
    (depart.value ? back : depart).focus();
    return true;
  }
  [depart, back].forEach(el => el.addEventListener('change', () => { if (depart.value && back.value) timesError.textContent = ''; }));
  let sending = false;
  function syncSend() {
    const ready = age.checked && consent.checked && terms.checked;
    sendBtn.disabled = sending || !ready;
    sendBtn.classList.toggle('is-sending', sending);
    form.querySelector('#submit-hint').hidden = ready;
  }
  age.addEventListener('change', () => { checks.age(); syncSend(); });
  consent.addEventListener('change', () => { checks.consent(); syncSend(); });
  terms.addEventListener('change', () => { checks.terms(); syncSend(); });

  // Closing the form without registering: one offer to sign up on WhatsApp instead, then the next close closes.
  let leaveAsked = false;
  function setLeave(show) {
    leaveBox.hidden = !show;
    form.hidden = show;
    heading.hidden = show;
    dialog.scrollTop = 0;
  }
  function askLeave() {
    if (leaveAsked || form.hidden || sending) return false;
    leaveAsked = true;
    setLeave(true);
    leaveBox.querySelector('.leave-wa').focus({preventScroll: true});
    return true;
  }
  function setDone(show) {
    form.hidden = show;
    review.hidden = !show;
    heading.children[0].hidden = show;
    heading.children[1].hidden = !show;
    dialog.scrollTop = 0;
    if (dialog.open) heading.focus({preventScroll: true});
  }
  form.addEventListener('submit', async event => {
    event.preventDefault();
    Object.values(checks).forEach(fn => fn());
    const invalid = form.querySelector('[aria-invalid="true"]');
    if (invalid) { invalid.focus(); return; }
    if (askTimes()) return;
    timesError.textContent = '';
    const errorEl = form.querySelector('#submit-error');
    errorEl.textContent = '';
    if (form.elements.website.value) { setShareLink(''); setDone(true); return; } // bot trap
    const endpoint = form.dataset.endpoint || '/api/leads';
    sending = true; syncSend();
    refCode = newRefCode();
    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          name: fullName.value.trim(),
          phone: normPhone(),
          birth_date: birthISO(),
          gender: gender.value,
          role: form.elements.role.value,
          from_place: from.value.trim(),
          to_place: to.value.trim(),
          depart_time: depart.value || null,
          return_time: back.value || null,
          ref_code: refCode,
          is_adult: true,
          consent: true,
          consent_text: (consent.parentElement.textContent.trim() + ' | ' + terms.parentElement.textContent.trim() + ' (' + POLICY_VERSION + ')').slice(0, 480),
          language: root.lang === 'en' ? 'en' : 'ar',
          source: leadSource()
        })
      });
      if (!res.ok && res.status !== 409) throw new Error(String(res.status));
      // 409: this phone already registered; its code is the one saved then, so share a plain link.
      setShareLink(res.ok ? refCode : '');
      // A new person who came through someone's link sees the free month (granted in the app, by phone number).
      review.querySelector('.invite-gift').hidden = !(res.ok && /^ref_[a-z0-9]{6}$/.test(leadSource()));
      // Meta Pixel: count new sign-ups only (no name, phone or answers are sent).
      if (res.ok && typeof window.fbq === 'function') {
        try {
          if (form.elements.role.value === 'car_owner') window.fbq('track', 'Lead');
          else window.fbq('trackCustom', 'PartnerSignup');
        } catch (_) {}
      }
      setDone(true);
    } catch (e) {
      errorEl.textContent = choose('التسجيل ما وصلش. جرّب تاني بعد شوية، أو ابعت لنا على info@rounds-eg.com.', 'We couldn’t save your registration. Please try again shortly, or email info@rounds-eg.com.');
    } finally {
      sending = false; syncSend();
    }
  });
  function clearForm() {
    form.reset();
    timesAsked = false;
    month.value = '';
    populateMonths();
    populateTimes();
    openMonths(false);
    gender.value = '';
    syncGender();
    openGender(false);
    form.querySelectorAll('[aria-invalid]').forEach(el => el.removeAttribute('aria-invalid'));
    dialog.querySelectorAll('.form-error').forEach(el => { el.textContent = ''; });
    setLeave(false);
    setDone(false);
    syncSend();
  }
  all('.signup-open').forEach(btn => btn.addEventListener('click', () => {
    if (root.classList.contains('menu-open')) document.querySelector('.menu-btn').click();
    dialog.showModal();
    if (btn.classList.contains('women-cta')) { gender.value = 'female'; syncGender(); }
    heading.focus({preventScroll: true});
  }));
  all('.signup-close').forEach(btn => btn.addEventListener('click', () => { if (!askLeave()) dialog.close(); }));
  all('.profile-done, .leave-close').forEach(btn => btn.addEventListener('click', () => dialog.close()));
  leaveBox.querySelector('.leave-back').addEventListener('click', () => { setLeave(false); heading.focus({preventScroll: true}); });
  dialog.addEventListener('click', event => { if (event.target === dialog && !askLeave()) dialog.close(); });
  dialog.addEventListener('cancel', event => { if (!event.defaultPrevented && askLeave()) event.preventDefault(); });
  dialog.addEventListener('close', clearForm);
  // Direct link to the sign-up form: rounds-eg.com/#signup, #profile or ?signup=1 (used by ads).
  if (location.hash === '#signup' || location.hash === '#profile' || new URLSearchParams(location.search).has('signup')) {
    dialog.showModal();
    heading.focus({preventScroll: true});
  }
  populateMonths();
  populateTimes();
  syncGender();
  syncSend();
  if (initialLanguage() === 'en') applyLanguage('en');
  const heroVideo = document.getElementById('hero-video');
  const playBtn = document.querySelector('.video-play');
  if (heroVideo && playBtn) {
    playBtn.addEventListener('click', () => { heroVideo.play(); });
    heroVideo.addEventListener('play', () => playBtn.hidden = true);
    heroVideo.addEventListener('pause', () => { if (!heroVideo.seeking) playBtn.hidden = false; });
    heroVideo.addEventListener('ended', () => playBtn.hidden = false);
  }
  root.classList.replace('no-js', 'js');

  const splash = document.getElementById('intro-splash');
  if (splash) {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      splash.remove();
    } else {
      setTimeout(() => splash.classList.add('is-leaving'), 1450);
      setTimeout(() => splash.remove(), 2050);
    }
  }

  if (!matchMedia('(prefers-reduced-motion: reduce)').matches && 'IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      entries.forEach(({ target, isIntersecting }) => {
        if (!isIntersecting) return;
        target.classList.add('arrived');
        observer.unobserve(target);
      });
    }, { rootMargin: '0px 0px -4% 0px' });
    all('.reveal, .steps, .ledger').forEach(el => observer.observe(el));
  }

  // Highlight the corresponding animated flow track when hovering/focusing a ledger row.
  const costFlow = document.querySelector('.cost-flow');
  if (costFlow) {
    const clearTrack = () => costFlow.removeAttribute('data-active');
    all('.ledger-row[data-track]').forEach(row => {
      const activate = () => costFlow.setAttribute('data-active', row.dataset.track);
      row.addEventListener('pointerenter', activate);
      row.addEventListener('pointerleave', clearTrack);
      row.addEventListener('focusin', activate);
      row.addEventListener('focusout', clearTrack);
    });
  }
})();

// Where the visitor came from: ?src= (our own links per post/group), else utm_*, else fbclid (Facebook adds it to outbound links), else referrer.
// Kept for the browser session so it survives visiting another page and coming back.
function leadSource() {
  var KEY = 'rounds_src';
  var q = new URLSearchParams(location.search);
  var clean = function (v) { return String(v || '').replace(/[^\w\-.:\/ ]/g, '').trim().slice(0, 120); };
  var found = clean(q.get('src'));
  if (!found && q.get('utm_source')) {
    found = clean(q.get('utm_source') + (q.get('utm_campaign') ? ':' + q.get('utm_campaign') : ''));
  }
  if (!found && q.get('fbclid')) found = 'facebook';
  if (!found && document.referrer && document.referrer.indexOf(location.host) === -1) found = clean(document.referrer);
  try {
    if (found) sessionStorage.setItem(KEY, found);
    else found = sessionStorage.getItem(KEY) || '';
  } catch (e) {}
  return found || 'direct';
}
leadSource();

// Floating social bar: tap to open on mobile; fade out when the footer (with the same links) is on screen.
(function () {
  var bar = document.querySelector('.social-float');
  if (!bar) return;
  var btn = bar.querySelector('.sf-toggle');
  function setOpen(open) { bar.classList.toggle('open', open); btn.setAttribute('aria-expanded', open ? 'true' : 'false'); }
  btn.addEventListener('click', function (e) { e.stopPropagation(); setOpen(!bar.classList.contains('open')); });
  document.addEventListener('click', function (e) { if (!bar.contains(e.target)) setOpen(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });
  var foot = document.querySelector('.site-footer');
  if (foot && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { bar.classList.toggle('near-footer', en.isIntersecting); if (en.isIntersecting) setOpen(false); });
    }, { threshold: 0.15 }).observe(foot);
  }
})();

/* Cookie choice (30 Dec 2026): Meta Pixel loads only after «موافق». A refusal, or no answer, sends Meta nothing.
   The choice can be changed from the footer; taking it back stops the tool and removes its cookies. */
(function () {
  var KEY = 'rounds-cookies';
  var PIXEL = '1443726937836607';
  var bar = document.getElementById('cookie-bar');
  if (!bar) return;
  function saved() { try { return localStorage.getItem(KEY); } catch (_) { return null; } }
  function save(answer) { try { localStorage.setItem(KEY, answer); } catch (_) { /* asked again next time */ } }
  function loadPixel() {
    if (window.fbq) return;
    var n = window.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); };
    window._fbq = n; n.push = n; n.loaded = true; n.version = '2.0'; n.queue = [];
    var tag = document.createElement('script');
    tag.async = true;
    tag.src = 'https://connect.facebook.net/en_US/fbevents.js';
    document.head.appendChild(tag);
    window.fbq('init', PIXEL);
    window.fbq('track', 'PageView');
  }
  function forgetPixel() {
    var host = location.hostname.replace(/^www\./, '');
    ['_fbp', '_fbc'].forEach(function (name) {
      ['', '; domain=' + host, '; domain=.' + host].forEach(function (domain) {
        document.cookie = name + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + domain;
      });
    });
  }
  function show(focus) { bar.hidden = false; if (focus) bar.querySelector('button').focus(); }

  if (saved() === 'yes') loadPixel();
  else {
    // Visitors from before this choice existed may still carry the tool's cookies.
    forgetPixel();
    if (saved() !== 'no') setTimeout(function () { show(false); }, document.getElementById('intro-splash') ? 2100 : 0);
  }
  bar.querySelectorAll('[data-cookies]').forEach(function (button) {
    button.addEventListener('click', function () {
      var yes = button.dataset.cookies === 'yes';
      save(yes ? 'yes' : 'no');
      bar.hidden = true;
      if (yes) loadPixel();
      else if (window.fbq) { window.fbq('consent', 'revoke'); forgetPixel(); location.reload(); }
    });
  });
  var settings = document.querySelector('.cookie-settings');
  if (settings) settings.addEventListener('click', function () { show(true); });
})();
