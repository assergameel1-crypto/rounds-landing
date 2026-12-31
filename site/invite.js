// The invitation page, /i/<code>. The code comes from the address, so it only ever goes in as text, and only in the right form.
(function () {
  'use strict';
  // Android is not public yet (Founder, 29 Dec 2026). When it is: true shows the Google Play button in place of «قريبًا جدًا».
  const ANDROID = false;

  // The one main button is the store of the phone in hand; a computer gets both, quieter (invite.css). An iPad calls itself a Mac.
  const ua = navigator.userAgent;
  document.documentElement.dataset.on = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) ? 'iphone' : /Android/.test(ua) ? 'android' : 'computer';

  const root = document.documentElement;
  const $ = id => document.getElementById(id);
  const found = /^\/i\/([A-Za-z0-9]{7})\/?$/.exec(location.pathname);
  const code = found ? found[1].toUpperCase() : null;

  const words = [...document.querySelectorAll('[data-en]')].map(el => ({ el, ar: el.textContent, en: el.dataset.en }));
  const home = document.querySelector('[data-en-label]');
  const homeLabel = { ar: home.getAttribute('aria-label'), en: home.dataset.enLabel };
  const title = { ar: document.title, en: 'Your friend invites you to Rounds' };
  const copied = { ar: 'تم النسخ', en: 'Copied' };
  let back;

  function rest() {
    clearTimeout(back);
    $('copy').classList.remove('done');
    $('said').textContent = '';
  }

  function show(lang) {
    root.lang = lang;
    root.dir = lang === 'ar' ? 'rtl' : 'ltr';
    document.title = title[lang];
    home.setAttribute('aria-label', homeLabel[lang]);
    rest();
    for (const w of words) w.el.textContent = w[lang];
    $('language').textContent = lang === 'ar' ? 'English' : 'العربية';
    $('language').lang = lang === 'ar' ? 'en' : 'ar';
  }

  // The same choice as the rest of the site (main.js).
  function saved() {
    const asked = new URLSearchParams(location.search).get('lang');
    if (asked === 'en' || asked === 'ar') return asked;
    try { return localStorage.getItem('rounds-lang') === 'en' ? 'en' : 'ar'; } catch (_) { return 'ar'; }
  }

  $('language').hidden = false;
  $('language').addEventListener('click', () => {
    const lang = root.lang === 'ar' ? 'en' : 'ar';
    show(lang);
    try { localStorage.setItem('rounds-lang', lang); } catch (_) { /* Private browsing can block storage. */ }
  });

  $('play').hidden = !ANDROID;
  $('android-soon').hidden = ANDROID;
  show(saved());
  const bare = yes => document.body.classList.toggle('no-code', yes);
  bare(!code);
  if (!code) return;

  $('code').textContent = code;
  $('code-box').hidden = false;

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      return true;
    } catch (_) {
      // Older phones, and the browsers inside other apps.
      const range = document.createRange();
      range.selectNodeContents($('code'));
      const chosen = getSelection();
      chosen.removeAllRanges();
      chosen.addRange(range);
      const done = document.execCommand('copy');
      if (done) chosen.removeAllRanges(); // otherwise the code stays selected, ready to copy by hand
      return done;
    }
  }
  $('copy').addEventListener('click', async () => {
    if (!(await copy())) return;
    const word = words.find(w => w.el === $('copy-word'));
    rest();
    $('copy').classList.add('done');
    $('copy-word').textContent = $('said').textContent = copied[root.lang];
    back = setTimeout(() => {
      rest();
      $('copy-word').textContent = word[root.lang];
    }, 2500);
  });

  // A code that is nobody's is taken away. Without a clear «no» (an older server, no network) it stays: the app checks it anyway.
  fetch('/i/' + code + '/known', { headers: { Accept: 'application/json' } })
    .then(answer => (answer.ok ? answer.json() : null))
    .then(answer => { if (answer && answer.known === false) bare($('code-box').hidden = true); })
    .catch(() => {});
})();
