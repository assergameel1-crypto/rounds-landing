// The app section: how many downloaded it, how many got in, and where they stop. Counts only, kept by the worker behind
// the page's sign-in (/leads/ai/app). The store figures are typed here; the app's own counts are read on the server every
// hour, and once more when the page is opened: what is kept shows at once, the new reading takes its place when it ends.
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const URL_ = '/leads/ai/app';
  // Android is a closed test (Founder, 29 Dec 2026): its figures are kept but not shown. Turn on when it is published.
  const ANDROID = false;
  const OLD = 3 * 36e5; // the reading runs every hour: older than this, something stopped
  const WAITS = [2, 2, 3, 3, 4, 5, 5, 6]; // seconds between looks for the new reading, half a minute in all
  const nf = new Intl.NumberFormat('en-US');
  const MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  const dayAr = (d) => `${Number(d.slice(8, 10))} ${MONTHS[Number(d.slice(5, 7)) - 1]}`;
  const cairo = (iso) => Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Africa/Cairo', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
  const stampAr = (iso) => { const p = cairo(iso), h = Number(p.hour) % 24; return `${dayAr(`${p.year}-${p.month}-${p.day}`)}، ${h % 12 || 12}:${p.minute} ${h < 12 ? 'ص' : 'م'}`; };
  const num = (n) => (n == null ? '<span class="na" aria-label="مش معروف">—</span>' : `<b class="num">${nf.format(n)}</b>`);
  const last = (rows, key) => Object.entries(rows || {}).filter(([, v]) => v[key] != null).pop();
  // 1 person, 2 people, 3 to 10, more
  const people = (n) => (n === 1 ? 'واحد' : n === 2 ? 'اتنين' : nf.format(n));

  function steps(id, list) { // each step against the first one; beside it, the same step for every account
    const top = list[0][1] || 0;
    $(id).innerHTML = top ? list.map(([label, n, all]) => `<div class="bar-row"><span>${label}</span><span class="bar-val">${num(n)}${all == null ? '' : `<small>الكل ${nf.format(all)}</small>`}</span><span class="bar-track">${n ? `<span class="bar" style="width:${Math.min(100, (n / top) * 100)}%"></span>` : ''}</span></div>`).join('')
      : '<p class="nodata">لسه مفيش حد.</p>';
  }

  // What the numbers say, from the numbers alone: where most people stop on each side.
  function say(f) {
    const out = [], did = (n, one, many) => `${people(n)} ${n === 1 ? one : many}`;
    if (f.asked && !f.docs) out.push(`<b>الوقفة عند المستندات.</b> ${people(f.asked)} من ${nf.format(f.started)} ${f.asked === 1 ? 'ضغط' : 'ضغطوا'} «نشر الراوند»، ولسه محدش بعت المستندات.`);
    else if (f.started && !f.asked) out.push(`<b>الوقفة قبل النشر.</b> ${did(f.started, 'بدأ', 'بدأوا')} راوند، ولسه محدش ضغط «نشر الراوند».`);
    else if (f.docs && !f.published) out.push(`<b>مستنيين المراجعة.</b> ${did(f.docs, 'بعت', 'بعتوا')} المستندات، ولسه مفيش راوند اتنشر.`);
    else if (f.published) out.push(`<b>${did(f.published, 'نشر', 'نشروا')} راوند</b> من ${nf.format(f.started)} بدأوا.`);
    if (f.searched && !f.found) out.push(`${did(f.searched, 'دوّر', 'دوّروا')} على راوند، ومحدش لقى حاجة على طريقه.`);
    else if (f.found) out.push(`${people(f.found)} من ${nf.format(f.searched)} ${f.found === 1 ? 'لقى' : 'لقوا'} راوند على طريقهم، و${f.requested ? did(f.requested, 'بعت', 'بعتوا') : 'لسه محدش بعت'} طلب انضمام.`);
    if (f.idle) out.push(`${did(f.idle, 'عمل', 'عملوا')} حساب ${f.idle === 1 ? 'ووقف' : 'ووقفوا'}.`);
    return out;
  }

  function table(id, rows, cols, empty) {
    const days = Object.keys(rows || {}).sort().reverse().slice(0, 30);
    $(id).innerHTML = days.length ? `<table class="dt"><thead><tr><th scope="col">اليوم</th>${cols.map(([, l]) => `<th scope="col">${l}</th>`).join('')}</tr></thead><tbody>` +
      days.map((d) => `<tr><th scope="row">${dayAr(d)}</th>${cols.map(([k]) => `<td>${num(rows[d][k])}</td>`).join('')}</tr>`).join('') + '</tbody></table>' : `<p class="nodata">${empty}</p>`;
  }

  function readLine(x, note) {
    const old = x.read_at && Date.now() - new Date(x.read_at) > OLD && note !== 'busy';
    $('app-read').classList.toggle('old', !!old);
    $('app-read').textContent = !x.read_at ? 'لسه مفيش قراءة لأرقام التطبيق.' : (old ? 'الأرقام قديمة، ' : '') + `آخر قراءة ${stampAr(x.read_at)}` +
      (note === 'busy' ? '. بتتحدث دلوقتي…' : note === 'failed' ? '. التحديث ما كملش المرة دي.' : old ? '. المفروض تتحدث كل ساعة.' : '');
  }
  function render(x, note) {
    const every = x.funnel || {}, onIos = !ANDROID && x.funnel_ios, f = onIos || every, ph = x.phones || {};
    const ios = last(x.store, 'ios_downloads'), and = last(x.store, 'android_devices'), seen = last(x.days, 'in');
    const total = Object.values(x.store || {}).reduce((a, r) => a + (r.ios_downloads || 0), 0);
    $('app-total').textContent = f.accounts == null ? '—' : nf.format(f.accounts);
    $('app-total-l').textContent = onIos ? 'حساب من آيفون، على الأقل' : 'حساب جديد' + (x.since ? ` من ${dayAr(x.since)}` : '');
    // Apple publishes a day's downloads a day or more later: while its total is under the accounts we already count, it is not the total yet
    const late = !!onIos && ios && total < onIos.accounts;
    const item = (l, n, note) => `<li><span>${l}</span>${num(n)}<small>${note}</small></li>`;
    $('app-pace').innerHTML = item('حمّلوا آيفون', ios && !late ? total : null, late ? 'أبل لسه ما نشرتش' : ios ? `أبل، لحد ${dayAr(ios[0])}` : 'لسه') +
      (ANDROID ? item('مركّبينه أندرويد', and ? and[1].android_devices : null, and ? dayAr(and[0]) : 'لسه') : item('حسابات جديدة', every.accounts, x.since ? `من ${dayAr(x.since)}` : '')) +
      item('دخلوا التطبيق', seen ? seen[1].in : null, seen ? `${dayAr(seen[0])}، مع القدام` : 'لسه');
    readLine(x, note);
    const lines = say(f); $('app-say').hidden = !lines.length;
    $('app-say').innerHTML = (onIos ? '<small>من حسابات الآيفون</small>' : '') + lines.map((l) => `<p>${l}</p>`).join('');
    const two = (k) => [f[k], onIos ? every[k] : null];
    steps('app-own', [['بدأوا راوند', ...two('started')], ['ضغطوا «نشر الراوند»', ...two('asked')], ['بعتوا المستندات', ...two('docs')], ['الراوند اتنشر', ...two('published')]]);
    steps('app-par', [['دوّروا على راوند', ...two('searched')], ['لقوا راوند على طريقهم', ...two('found')], ['بعتوا طلب انضمام', ...two('requested')], ['اتأكد مكانهم', ...two('confirmed')]]);
    table('app-days', x.days, [['accounts', 'حسابات'], ['in', 'دخلوا'], ['rounds', 'راوندات'], ['searched', 'دوّروا'], ['requests', 'طلبات']], 'لسه مفيش قراءة.');
    const fact = (l, n, all) => `<div>${num(n)}<span>${l}</span><small>على الأقل${all == null ? '' : `، ومن الأول ${nf.format(all)}`}</small></div>`;
    $('app-ph-t').textContent = ANDROID ? 'آيفون وأندرويد' : 'آيفون'; $('app-l-and').hidden = !ANDROID;
    $('app-phones').hidden = !ANDROID || ph.ios_new == null; // on its own the iPhone number is already the page's first number
    $('app-phones').innerHTML = fact('حساب جديد من آيفون', ph.ios_new, ph.ios_all) + fact('حساب جديد من أندرويد', ph.android_new, ph.android_all);
    const both = {}, shown = ANDROID ? ['ios', 'ios_downloads', 'ios_views', 'android', 'android_devices'] : ['ios', 'ios_downloads', 'ios_views'];
    [x.days, x.store].forEach((rows) => Object.entries(rows || {}).forEach(([d, r]) => { if (shown.some((k) => r[k] != null)) both[d] = { ...both[d], ...r }; }));
    table('app-store', both, [['ios', 'حسابات آيفون'], ['ios_downloads', 'تحميلات آيفون'], ['ios_views', 'فتحوا صفحته']].concat(ANDROID ? [['android', 'حسابات أندرويد'], ['android_devices', 'مركّبين أندرويد']] : []), 'لسه مفيش أرقام متسجّلة.');
  }

  function toast(msg, bad) {
    const t = $('toast'); t.textContent = msg; t.className = 'toast' + (bad ? ' err' : ''); t.hidden = false;
    clearTimeout(toast.h); toast.h = setTimeout(() => { t.hidden = true; }, bad ? 6000 : 2500);
  }
  async function kept() {
    const r = await fetch(URL_, { cache: 'no-store' }); if (!r.ok) throw new Error(String(r.status));
    return r.json();
  }
  let turn = 0; // a second press of «تحديث» takes over from the first
  async function load() {
    const me = ++turn; let x;
    try { x = await kept(); render(x); } catch (e) { $('app-read').textContent = `مقدرتش أجيب أرقام التطبيق (${e.message}).`; return; }
    try {
      const r = await fetch(URL_ + '/refresh', { method: 'POST', headers: { 'X-Rounds': '1' } });
      if (!r.ok || !(await r.json()).asked) return; // read less than a minute ago, or refused: what is shown stands
    } catch (e) { return; }
    if (me === turn) readLine(x, 'busy');
    for (const s of WAITS) {
      await new Promise((ok) => setTimeout(ok, s * 1000)); if (me !== turn) return;
      try { const y = await kept(); if (y.read_at !== x.read_at) { render(y); return; } } catch (e) { /* the next look may work */ }
    }
    if (me === turn) readLine(x, 'failed');
  }
  window.RoundsAppReload = load;

  $('app-f-day').value = new Intl.DateTimeFormat('en-CA', { timeZone: 'Africa/Cairo' }).format(new Date(Date.now() - 864e5));
  $('app-form').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const row = {}, day = $('app-f-day').value;
    [['ios_downloads', 'app-f-ios'], ['ios_views', 'app-f-views'], ['android_devices', 'app-f-and']].forEach(([k, id]) => { if ($(id).value !== '') row[k] = Number($(id).value); });
    if (!day || !Object.keys(row).length) return toast('اكتب رقم واحد على الأقل', true);
    try {
      const r = await fetch(URL_, { method: 'POST', headers: { 'X-Rounds': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ store: { [day]: row } }) });
      if (!r.ok) throw new Error(String(r.status));
      render(await r.json()); ['app-f-ios', 'app-f-views', 'app-f-and'].forEach((id) => { $(id).value = ''; }); toast('اتحفظ');
    } catch (e) { toast('ماتحفظش (' + e.message + ')', true); }
  });
  load();
})();
