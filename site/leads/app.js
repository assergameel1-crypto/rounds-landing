// The app section: how many downloaded it, how many got in, and where they stop. Counts only, kept by the worker behind
// the page's sign-in (/leads/ai/app). The store figures are typed here; the app's own counts come from a reading on the server.
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const URL_ = '/leads/ai/app';
  const nf = new Intl.NumberFormat('en-US');
  const MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  const dayAr = (d) => `${Number(d.slice(8, 10))} ${MONTHS[Number(d.slice(5, 7)) - 1]}`;
  const cairo = (iso) => Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Africa/Cairo', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
  const stampAr = (iso) => { const p = cairo(iso), h = Number(p.hour) % 24; return `${dayAr(`${p.year}-${p.month}-${p.day}`)}، ${h % 12 || 12}:${p.minute} ${h < 12 ? 'ص' : 'م'}`; };
  const num = (n) => (n == null ? '<span class="na" aria-label="مش معروف">—</span>' : `<b class="num">${nf.format(n)}</b>`);
  const last = (rows, key) => Object.entries(rows || {}).filter(([, v]) => v[key] != null).pop();
  // 1 person, 2 people, 3 to 10, more
  const people = (n) => (n === 1 ? 'واحد' : n === 2 ? 'اتنين' : nf.format(n));

  function steps(id, list) { // each step against the first one
    const top = list[0][1] || 0;
    $(id).innerHTML = top ? list.map(([label, n]) => `<div class="bar-row"><span>${label}</span><span class="bar-val">${num(n)}</span><span class="bar-track">${n ? `<span class="bar" style="width:${Math.min(100, (n / top) * 100)}%"></span>` : ''}</span></div>`).join('')
      : '<p class="nodata">لسه مفيش حد.</p>';
  }

  // What the numbers say, from the numbers alone: where most people stop on each side.
  function say(f) {
    const out = [];
    if (f.asked && !f.docs) out.push(`<b>الوقفة عند المستندات.</b> ${people(f.asked)} من ${nf.format(f.started)} ضغطوا «نشر الراوند»، ومحدش فيهم بعت المستندات لحد دلوقتي.`);
    else if (f.started && !f.asked) out.push(`<b>الوقفة قبل النشر.</b> ${people(f.started)} بدأوا راوند، ومحدش ضغط «نشر الراوند».`);
    else if (f.docs && !f.published) out.push(`<b>مستنيين المراجعة.</b> ${people(f.docs)} بعتوا ورقهم، ولسه مفيش راوند اتنشر.`);
    else if (f.published) out.push(`<b>${people(f.published)} نشروا راوند</b> من ${nf.format(f.started)} بدأوا.`);
    if (f.searched && !f.found) out.push(`${people(f.searched)} دوّروا على راوند، ومحدش لقى حاجة على طريقه.`);
    else if (f.found) out.push(`${people(f.found)} من ${nf.format(f.searched)} دوّروا ولقوا راوند، و${f.requested ? `${people(f.requested)} بعتوا طلب انضمام.` : 'محدش بعت طلب انضمام.'}`);
    if (f.idle) out.push(`${people(f.idle)} عملوا حساب ووقفوا.`);
    return out;
  }

  function table(id, rows, cols, empty) {
    const days = Object.keys(rows || {}).sort().reverse().slice(0, 30);
    $(id).innerHTML = days.length ? `<table class="dt"><thead><tr><th scope="col">اليوم</th>${cols.map(([, l]) => `<th scope="col">${l}</th>`).join('')}</tr></thead><tbody>` +
      days.map((d) => `<tr><th scope="row">${dayAr(d)}</th>${cols.map(([k]) => `<td>${num(rows[d][k])}</td>`).join('')}</tr>`).join('') + '</tbody></table>' : `<p class="nodata">${empty}</p>`;
  }

  function render(x) {
    const f = x.funnel || {}, ios = last(x.store, 'ios_downloads'), and = last(x.store, 'android_devices'), seen = last(x.days, 'in');
    const total = Object.values(x.store || {}).reduce((a, r) => a + (r.ios_downloads || 0), 0);
    $('app-total').textContent = f.accounts == null ? '—' : nf.format(f.accounts);
    $('app-total-l').textContent = x.since ? `حساب جديد من ${dayAr(x.since)}` : 'حساب جديد';
    const item = (l, n, note) => `<li><span>${l}</span>${num(n)}<small>${note}</small></li>`;
    $('app-pace').innerHTML = item('حمّلوا آيفون', ios ? total : null, ios ? `لحد ${dayAr(ios[0])}` : 'لسه') +
      item('مركّبينه أندرويد', and ? and[1].android_devices : null, and ? `تجربة، ${dayAr(and[0])}` : 'لسه') +
      item('دخلوا التطبيق', seen ? seen[1].in : null, seen ? `يوم ${dayAr(seen[0])}` : 'لسه');
    $('app-read').textContent = x.read_at ? `أرقام التطبيق اتقرت ${stampAr(x.read_at)}` : 'لسه مفيش قراءة لأرقام التطبيق.';
    const lines = say(f); $('app-say').hidden = !lines.length;
    $('app-say').innerHTML = lines.map((l) => `<p>${l}</p>`).join('');
    steps('app-own', [['بدأوا راوند', f.started], ['ضغطوا «نشر الراوند»', f.asked], ['بعتوا المستندات', f.docs], ['الراوند اتنشر', f.published]]);
    steps('app-par', [['دوّروا على راوند', f.searched], ['لقوا راوند على طريقهم', f.found], ['بعتوا طلب انضمام', f.requested], ['اتأكد مكانهم', f.confirmed]]);
    table('app-days', x.days, [['accounts', 'حسابات'], ['in', 'دخلوا'], ['rounds', 'راوندات'], ['searched', 'دوّروا'], ['requests', 'طلبات']], 'لسه مفيش قراءة.');
    table('app-store', x.store, [['ios_downloads', 'آيفون'], ['ios_views', 'فتحوا صفحته'], ['android_devices', 'أندرويد']], 'لسه مفيش أرقام متسجّلة.');
  }

  function toast(msg, bad) {
    const t = $('toast'); t.textContent = msg; t.className = 'toast' + (bad ? ' err' : ''); t.hidden = false;
    clearTimeout(toast.h); toast.h = setTimeout(() => { t.hidden = true; }, bad ? 6000 : 2500);
  }
  async function load() {
    try {
      const r = await fetch(URL_, { cache: 'no-store' }); if (!r.ok) throw new Error(String(r.status));
      render(await r.json());
    } catch (e) { $('app-read').textContent = `مقدرتش أجيب أرقام التطبيق (${e.message}).`; }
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
