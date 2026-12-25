// Rounds registrations page. Reads /leads/api/leads (nginx adds the reader token behind the
// page's password) and can only mark a person as contacted or save a note.
// Three views over the same rows and the same filter: the summary, the routes, the names.
(() => {
  'use strict';
  const API = '/leads/api/leads';
  const COLS = 'id,created_at,name,phone,birth_date,gender,role,from_place,to_place,depart_time,return_time,times_said,ref_code,language,source,contacted_at,notes';
  const ROLE = { car_owner: ['صاحب عربية', 'صاحبة عربية'], partner: ['شريك مشوار', 'شريكة مشوار'] };
  const AGE_BANDS = [[18, 24], [25, 34], [35, 44], [45, 54], [55, 200]];
  const SAME_TIME = 30; // minutes between two departures that still count as «the same time»
  const PAGE = 40, ROUTES = 10;
  const $ = (id) => document.getElementById(id);
  const nf = new Intl.NumberFormat('en-US');
  const P = window.RoundsPlaces;
  let all = [];
  // the filter shared by every view; the fields of the names view are read from the page itself
  const st = { tab: 'sum', g: '', r: '', route: '', kind: 'both', rows: PAGE, routes: ROUTES };

  // ---- dates, all in Cairo ----
  const cairoDay = (d) => new Intl.DateTimeFormat('en-CA', { timeZone: 'Africa/Cairo' }).format(d); // YYYY-MM-DD
  const cairoStamp = (iso) => {
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Africa/Cairo', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
    return `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}`;
  };
  const MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  const dayAr = (day) => `${Number(day.slice(8))} ${MONTHS[Number(day.slice(5, 7)) - 1]}`;
  const ageOf = (birth, onDay) => {
    if (!birth) return null;
    const [by, bm, bd] = birth.split('-').map(Number), [y, m, d] = onDay.split('-').map(Number);
    return y - by - ((m < bm || (m === bm && d < bd)) ? 1 : 0);
  };
  const part = (h) => (h < 12 ? 'الصبح' : h < 15 ? 'الضهر' : h < 18 ? 'العصر' : 'بالليل');
  const hourAr = (t) => { // "07:00" -> "7 الصبح", "07:50" -> "7:50 الصبح"
    if (!t) return '';
    const h = Number(t.slice(0, 2));
    return (h % 12 || 12) + (t.slice(3, 5) === '00' ? '' : ':' + t.slice(3, 5)) + ' ' + part(h);
  };
  const mins = (t) => (t ? Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5)) : null);
  const addDays = (day, n) => { const t = new Date(day + 'T12:00:00Z'); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); };

  // ---- small helpers ----
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const norm = (s) => String(s ?? '').trim().replace(/\s+/g, ' ').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').toLowerCase();
  const digits = (s) => String(s ?? '').replace(/[٠-٩]/g, (d) => '٠١٢٣٤٥٦٧٨٩'.indexOf(d));
  const pct = (n, t) => { if (!t || !n) return '0%'; const p = Math.round((n / t) * 100); return p ? p + '%' : '<1%'; };
  const num = (n) => `<b class="num">${nf.format(n)}</b>`;
  const isW = (x) => x.gender === 'female';
  const isO = (x) => x.role === 'car_owner';
  function toast(msg, isErr) {
    const t = $('toast'); t.textContent = msg; t.className = 'toast' + (isErr ? ' err' : ''); t.hidden = false;
    clearTimeout(toast.h); toast.h = setTimeout(() => { t.hidden = true; }, isErr ? 6000 : 2500);
  }

  // ---- where a registration came from: the raw ?src= value -> one channel, and the ad's own name ----
  const CHANNELS = [
    ['meta', 'إعلانات ميتا'], ['wa', 'واتساب مع هادي'], ['social', 'فيسبوك وإنستجرام من غير إعلان'],
    ['direct', 'دخلوا الموقع على طول'], ['google', 'بحث جوجل'], ['ref', 'دعوة من حد مسجّل'], ['other', 'مصادر تانية'],
  ];
  const CH = Object.fromEntries(CHANNELS);
  const ADS = { fuel: 'البنزين', selfie_partner: 'السيلفي', partner: 'الشركاء (الأول)', partner_v17: 'الشركاء (التاني)', dailypost_ig: 'البوست اليومي', dailypost: 'البوست اليومي', seat: 'الكرسي الفاضي', '5min': '5 دقايق', ironing: 'المكواة' };
  function channel(src) {
    const s = String(src || '');
    if (/^(meta_ad_|ad_comment)/.test(s)) return 'meta';
    if (/^hadi_/.test(s)) return 'wa';
    if (/^ref_|^share$/.test(s)) return 'ref';
    if (!s || s === 'direct') return 'direct';
    if (/google/i.test(s)) return 'google';
    if (/^(fb_|facebook|meta_|c\d+_fb|ig_|instagram)|facebook\.com|instagram\.com/i.test(s)) return 'social';
    return 'other';
  }
  const adName = (src) => (/^ad_comment/.test(src) ? 'كومنت تحت إعلان' : ADS[String(src).replace(/^meta_ad_/, '')] || String(src).replace(/^meta_ad_/, ''));

  // ---- areas: the rules in places.js first; Claude's answer (api.place_ai) only for what they miss ----
  let aiPlaces = new Map();
  const aiKey = (s) => digits(s).replace(/\s+/g, ' ').trim().slice(0, 120);
  async function loadAiPlaces() {
    try {
      const r = await fetch('/leads/api/place_ai?select=place,area,confidence', { headers: { Accept: 'application/json' }, cache: 'no-store' });
      if (r.ok) aiPlaces = new Map((await r.json()).filter((x) => x.area && x.area !== 'غير واضح' && x.confidence >= 0.5).map((x) => [x.place, x.area]));
    } catch (e) { /* the page works without it */ }
  }
  const areaOf = (raw) => { const a = P.area(raw); return a !== P.UNKNOWN ? a : (aiPlaces.get(aiKey(raw)) || P.UNKNOWN); };

  // ---- load ----
  window.RoundsLeadsReload = () => load();
  async function load() {
    $('refresh').disabled = true; $('refresh').classList.add('spin'); $('error').hidden = true;
    try {
      const r = await fetch(`${API}?select=${COLS}&order=created_at.desc`, { headers: { Accept: 'application/json' }, cache: 'no-store' });
      if (r.status === 401) { location.href = '/leads/login'; return; }
      if (!r.ok) throw new Error(String(r.status));
      const list = await r.json(), today = cairoDay(new Date());
      await loadAiPlaces();
      all = list.map((x) => {
        const source = (x.source || '').replace(/^(hadi_[a-z]{2})_[a-z0-9]{8}$/, '$1'), fromA = areaOf(x.from_place), toA = areaOf(x.to_place);
        return { ...x, source, ch: channel(source), day: cairoDay(new Date(x.created_at)), age: ageOf(x.birth_date, today), fromA, toA,
          route: fromA === P.UNKNOWN || toA === P.UNKNOWN ? '' : `${fromA} ← ${toA}`, noTime: !x.depart_time || !x.return_time };
      });
      // Who brought whom: ?src=ref_<code> points to the person whose WhatsApp link was used.
      const byCode = new Map(all.filter((x) => x.ref_code).map((x) => [x.ref_code, x]));
      all.forEach((x) => { x.brought = 0; });
      all.forEach((x) => { const m = /^ref_([a-z0-9]{6})$/.exec(x.source), by = m && byCode.get(m[1]); x.refBy = m ? (by ? by.name : 'حد سجّل قبل كده') : ''; if (by) by.brought++; });
      fillSelects();
      $('updated').textContent = cairoStamp(new Date().toISOString()).slice(11);
      $('main').setAttribute('aria-busy', 'false');
      render();
    } catch (e) {
      $('error').innerHTML = `مقدرتش أجيب التسجيلات (${esc(e.message)}). <button type="button" class="link" data-retry>جرّب تاني</button>`; $('error').hidden = false;
    } finally { $('refresh').disabled = false; $('refresh').classList.remove('spin'); }
  }

  // ---- filter ----
  const FIELDS = ['q', 'f-times', 'f-contacted', 'f-area', 'f-src', 'f-from', 'f-to'];
  function filtered(skip) { // skip: parts of the shared filter that one block must not obey, e.g. the matrix shows both genders always
    const no = new Set(skip || []), v = (id) => $(id).value, q = norm(digits(v('q')));
    const c = v('f-contacted'), t = v('f-times'), area = v('f-area'), src = v('f-src'), from = v('f-from'), to = v('f-to');
    return all.filter((x) =>
      (no.has('r') || !st.r || x.role === st.r) && (no.has('g') || !st.g || x.gender === st.g) && (!st.route || x.route === st.route) &&
      (!c || (c === 'yes') === !!x.contacted_at) && (!t || (t === 'no') === x.noTime) &&
      (!src || x.ch === src) && (!from || x.day >= from) && (!to || x.day <= to) &&
      (!area || x.fromA === area || x.toA === area) &&
      (!q || norm(`${x.name} ${x.phone} ${x.from_place} ${x.to_place} ${x.fromA} ${x.toA} ${x.notes || ''}`).includes(q)));
  }
  function fillSelects() {
    const put = (id, first, opts) => { const s = $(id), keep = s.value; s.innerHTML = `<option value="">${first}</option>` + opts.map(([v, l]) => `<option value="${esc(v)}">${esc(l)}</option>`).join(''); s.value = opts.some(([v]) => v === keep) ? keep : ''; };
    put('f-area', 'كل المناطق', [...new Set(all.flatMap((x) => [x.fromA, x.toA]))].sort((a, b) => a.localeCompare(b, 'ar')).map((n) => [n, n]));
    put('f-src', 'الكل', CHANNELS.filter(([k]) => all.some((x) => x.ch === k)));
  }
  function clearAll() { st.g = st.r = st.route = ''; FIELDS.forEach((id) => { $(id).value = ''; }); }

  // ---- what is filtered now, in words, always in sight; each part is removed on its own ----
  function activeBar(n) {
    const sel = (id) => $(id).options[$(id).selectedIndex].text, chips = [];
    // what a control on this view already shows is not said twice
    if (st.g && st.tab === 'sum') chips.push(['g', st.g === 'female' ? 'سيدات' : 'رجالة']);
    if (st.r && st.tab !== 'names') chips.push(['r', st.r === 'car_owner' ? 'معاهم عربية' : 'شركاء مشوار']);
    if (st.route) chips.push(['route', st.route]);
    if ($('f-times').value) chips.push(['f-times', $('f-times').value === 'no' ? 'ناقصهم ميعاد' : 'مواعيدهم كاملة']);
    if ($('f-contacted').value) chips.push(['f-contacted', sel('f-contacted')]);
    if ($('f-area').value) chips.push(['f-area', sel('f-area')]);
    if ($('f-src').value) chips.push(['f-src', sel('f-src')]);
    if ($('f-from').value) chips.push(['f-from', 'من ' + dayAr($('f-from').value)]);
    if ($('f-to').value) chips.push(['f-to', 'لحد ' + dayAr($('f-to').value)]);
    if ($('q').value.trim()) chips.push(['q', `«${$('q').value.trim()}»`]);
    const el = $('active'); el.hidden = !chips.length;
    el.innerHTML = chips.length ? `<div class="active-in"><span class="active-n">${num(n)} من ${nf.format(all.length)}</span>` +
      chips.map(([k, l]) => `<button type="button" class="chip" data-drop="${k}" aria-label="شيل ${esc(l)}">${esc(l)}<span aria-hidden="true">✕</span></button>`).join('') +
      (chips.length > 1 ? '<button type="button" class="link" data-clear>امسح الكل</button>' : '') + '</div>' : '';
  }

  // ---- render ----
  function render() {
    if (!all.length && $('main').getAttribute('aria-busy') === 'true') return;
    const rows = filtered();
    activeBar(rows.length);
    segments();
    if (st.tab === 'sum') { matrix(); pace(rows); ladies(); days(rows); sources(rows); bars('c-age', ages(rows), rows.length, { keep: true }); todo(rows); }
    if (st.tab === 'routes') { routes(); bars('c-from', count(rows, (x) => x.fromA), rows.length); bars('c-to', count(rows, (x) => x.toA), rows.length); hours(rows); unknown(rows); }
    if (st.tab === 'names') table(rows);
  }
  function show(tab, keepScroll) {
    st.tab = tab; st.rows = PAGE; st.routes = ROUTES;
    document.querySelectorAll('[role=tab]').forEach((b) => { const on = b.dataset.tab === tab; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; });
    document.querySelectorAll('.view').forEach((v) => { v.hidden = v.id !== 'v-' + tab; });
    if (location.hash !== '#' + tab) history.replaceState(null, '', '#' + tab);
    render(); if (!keepScroll) window.scrollTo(0, 0);
  }

  // ---- the head: how many, and who they are. The numbers are the filter. ----
  function matrix() {
    const base = filtered(['g', 'r']), n = (g, r) => base.filter((x) => (!g || x.gender === g) && (!r || x.role === r)).length;
    $('total').textContent = nf.format(base.length);
    const cell = (g, r, label) => { const v = n(g, r), on = st.g === g && st.r === r && (g || r); return `<td><button type="button" class="mx-b${on ? ' on' : ''}" data-g="${g}" data-r="${r}" aria-pressed="${!!on}" aria-label="${label}: ${nf.format(v)}"><span class="num">${nf.format(v)}</span></button></td>`; };
    const line = (g, name, cls) => `<tr class="${cls}"><th scope="row">${name}${g ? `<small><bdi dir="ltr">${esc(pct(n(g, ''), base.length))}</bdi></small>` : ''}</th>` +
      cell(g, 'car_owner', `${name}، معاهم عربية`) + cell(g, 'partner', `${name}، شركاء مشوار`) + (g ? cell(g, '', `كل ال${name}`) : '<td class="mx-none"></td>') + '</tr>';
    $('mx-body').innerHTML = line('female', 'سيدات', 'mx-w') + line('male', 'رجالة', 'mx-m') + line('', 'المجموع', 'mx-t');
  }
  function pace(rows) {
    const today = cairoDay(new Date()), on = (a, b) => rows.filter((x) => x.day >= a && x.day <= b).length;
    const wk = on(addDays(today, -6), today), before = on(addDays(today, -13), addDays(today, -7));
    const w = (a, b) => rows.filter((x) => isW(x) && x.day >= a && x.day <= b).length, y = addDays(today, -1);
    const item = (l, n, women, extra) => `<li><span>${l}</span>${num(n)}<small>${extra || (st.g ? '&nbsp;' : `منهم ${nf.format(women)} سيدات`)}</small></li>`;
    $('pace').innerHTML = item('النهارده', on(today, today), w(today, today)) + item('امبارح', on(y, y), w(y, y)) +
      item('آخر 7 أيام', wk, 0, `الـ 7 اللي قبلهم ${nf.format(before)}`);
  }

  // ---- routes: same start area and same end area. «Same time» = a car owner and a partner who leave within SAME_TIME ----
  function corridors(rows) {
    const m = new Map();
    for (const x of rows) { if (!x.route) continue; const e = m.get(x.route) || { k: x.route, o: [], p: [] }; (isO(x) ? e.o : e.p).push(x); m.set(x.route, e); }
    return [...m.values()].map((e) => {
      const near = (a, list) => a.depart_time && list.some((b) => b.depart_time && Math.abs(mins(a.depart_time) - mins(b.depart_time)) <= SAME_TIME);
      e.ready = e.o.filter((a) => near(a, e.p)).length + e.p.filter((a) => near(a, e.o)).length;
      e.noTime = [...e.o, ...e.p].filter((a) => !a.depart_time).length;
      e.kind = e.o.length && e.p.length ? 'both' : e.p.length ? 'noowner' : 'nopartner';
      return e;
    });
  }
  const byNeed = { both: (a, b) => b.ready - a.ready || Math.min(b.o.length, b.p.length) - Math.min(a.o.length, a.p.length), noowner: (a, b) => b.p.length - a.p.length, nopartner: (a, b) => b.o.length - a.o.length };
  const pick = (list, kind) => list.filter((c) => c.kind === kind).sort(byNeed[kind]);

  function ladies() {
    const rows = filtered(['g', 'r']).filter(isW), list = corridors(rows), el = $('ladies');
    if (!rows.length) { el.hidden = true; return; } el.hidden = false;
    const both = pick(list, 'both'), need = pick(list, 'noowner'), ready = both.reduce((s, c) => s + c.ready, 0);
    const top = need.slice(0, 3);
    el.innerHTML = `<div class="ladies-head"><h2>راوند للسيدات بس</h2><button type="button" class="link" data-go="ladies-routes">كل مشاويرهم</button></div>
      <ul class="facts"><li>${num(both.length)}<span>مشوار فيه صاحبة عربية وشريكة</span></li><li>${num(ready)}<span>سيدة ليها حد في نفس الميعاد</span></li><li class="need">${num(need.length)}<span>مشوار ناقصه صاحبة عربية</span></li></ul>` +
      (top.length ? `<h3>أكتر مشاوير محتاجة صاحبة عربية</h3><ul class="mini-list">` + top.map((c) => `<li><button type="button" data-route="${esc(c.k)}" data-g="female"><span>${esc(c.k)}</span><span class="mini-n">${c.p.length === 1 ? 'شريكة مستنية' : c.p.length === 2 ? 'شريكتين مستنيين' : `${num(c.p.length)} شريكات مستنيين`}</span></button></li>`).join('') + '</ul>' : '');
  }

  function routes() {
    const list = corridors(filtered(['r'])), w = st.g === 'female', by = { both: pick(list, 'both'), noowner: pick(list, 'noowner'), nopartner: pick(list, 'nopartner') };
    const ready = by.both.reduce((s, c) => s + c.ready, 0);
    $('route-sum').innerHTML = by.both.length ? `${num(by.both.length)} مشوار فيه الطرفين، و${num(ready)} ${w ? 'سيدة ليها' : 'شخص ليهم'} حد على نفس السكة وفي نفس الميعاد.` : 'مفيش مشوار فيه الطرفين بالفلتر ده.';
    seg('seg-kind', [['both', `فيه الطرفين (${by.both.length})`], ['noowner', `ناقصه عربية (${by.noowner.length})`], ['nopartner', `ناقصه شريك (${by.nopartner.length})`]], st.kind, 'kind');
    const cur = by[st.kind], shown = cur.slice(0, st.routes);
    const state = (c) => (c.kind !== 'both' ? '' : c.ready ? `<span class="tag tag-ok">${nf.format(c.ready)} في نفس الميعاد</span>` : c.noTime ? `<span class="tag">ناقص مواعيد</span>` : '<span class="tag">مواعيدهم مختلفة</span>');
    $('route-list').innerHTML = shown.length ? shown.map((c) => `<li><button type="button" class="route" data-route="${esc(c.k)}"><span class="route-k">${esc(c.k)}</span>${state(c)}
      <span class="route-n">${c.o.length ? `${w ? 'صاحبات عربيات' : 'معاهم عربية'} ${num(c.o.length)}` : ''}${c.o.length && c.p.length ? '<i aria-hidden="true"></i>' : ''}${c.p.length ? `${w ? 'شريكات' : 'شركاء'} ${num(c.p.length)}` : ''}</span></button></li>`).join('') : '<li class="nodata">مفيش مشاوير هنا.</li>';
    $('route-more').hidden = cur.length <= st.routes; $('route-more').textContent = `اعرض كمان (فاضل ${nf.format(cur.length - st.routes)})`;
  }

  // ---- charts ----
  function count(rows, keyOf) {
    const m = new Map();
    for (const x of rows) { const raw = String(keyOf(x) ?? '').trim(); if (!raw) continue; const k = norm(raw), e = m.get(k) || { label: raw, n: 0 }; e.n++; m.set(k, e); }
    return [...m.values()].sort((a, b) => b.n - a.n);
  }
  const ages = (rows) => AGE_BANDS.map(([a, b]) => ({ label: b >= 200 ? `${a} وأكبر` : `${a} لـ ${b}`, n: rows.filter((x) => x.age != null && x.age >= a && x.age <= b).length }));
  function bars(id, items, total, o = {}) {
    const el = $(id), top = o.keep ? items : items.slice(0, 7), rest = o.keep ? 0 : items.slice(7).reduce((s, x) => s + x.n, 0);
    const list = rest ? [...top, { label: `باقي الأماكن (${nf.format(items.length - 7)})`, n: rest }] : top;
    if (!total) { el.innerHTML = '<p class="nodata">مفيش بيانات بالفلتر ده.</p>'; return; }
    const max = Math.max(1, ...list.map((x) => x.n));
    el.innerHTML = list.map((x) => {
      const inner = `<span class="bar-label">${esc(x.label)}</span><span class="bar-val">${num(x.n)}<small><bdi dir="ltr">${esc(pct(x.n, total))}</bdi></small></span><span class="bar-track"><span class="bar" style="width:${(x.n / max) * 100}%"></span></span>`;
      return x.key ? `<button type="button" class="bar-row" data-src="${esc(x.key)}">${inner}</button>` : `<div class="bar-row">${inner}</div>`;
    }).join('');
  }
  function sources(rows) {
    bars('c-src', CHANNELS.map(([key, label]) => ({ key, label, n: rows.filter((x) => x.ch === key).length })).filter((x) => x.n).sort((a, b) => b.n - a.n), rows.length, { keep: true });
    const ads = rows.filter((x) => x.ch === 'meta'); $('ads-box').hidden = !ads.length;
    bars('c-ads', count(ads, (x) => adName(x.source)), ads.length, { keep: true });
  }
  function hours(rows) {
    const timed = rows.filter((x) => x.depart_time), by = new Map();
    timed.forEach((x) => { const h = Number(x.depart_time.slice(0, 2)); by.set(h, (by.get(h) || 0) + 1); });
    bars('c-hour', [...by].sort((a, b) => a[0] - b[0]).filter(([, n]) => n >= Math.max(1, timed.length * 0.01)).map(([h, n]) => ({ label: `${h % 12 || 12} ${part(h)}`, n })), timed.length, { keep: true });
  }
  let dayList = [];
  function days(rows) {
    const el = $('c-days'), today = cairoDay(new Date()), by = new Map();
    for (const x of rows) { const e = by.get(x.day) || [0, 0]; e[isW(x) ? 0 : 1]++; by.set(x.day, e); }
    dayList = []; for (let i = 29; i >= 0; i--) { const d = addDays(today, -i), [w, m] = by.get(d) || [0, 0]; dayList.push({ d, w, n: w + m }); }
    const max = Math.max(1, ...dayList.map((x) => x.n)), h = (n) => (n / max) * 100;
    el.innerHTML = dayList.map((x, i) => `<span class="col" data-i="${i}"><i class="k-m" style="height:${h(x.n - x.w)}%"></i><i class="k-w" style="height:${h(x.w)}%"></i></span>`).join('');
    $('days-axis').innerHTML = [0, 14, 29].map((i) => `<span>${dayAr(dayList[i].d)}</span>`).join('');
    const top = dayList.reduce((a, b) => (b.n > a.n ? b : a));
    el.setAttribute('aria-label', `التسجيل كل يوم في آخر 30 يوم. أعلى يوم ${dayAr(top.d)}: ${top.n}`);
    readDay(dayList.indexOf(top), true);
  }
  function readDay(i, isTop) {
    const x = dayList[i]; if (!x) return;
    document.querySelectorAll('#c-days .col').forEach((c, k) => c.classList.toggle('on', k === i));
    $('day-read').innerHTML = `${isTop ? 'أعلى يوم: ' : ''}${dayAr(x.d)}، ${num(x.n)} تسجيل${st.g || !x.n ? '' : `، منهم ${num(x.w)} سيدات`}`;
  }
  const pointDay = (ev) => { const c = $('c-days').getBoundingClientRect(); readDay(Math.max(0, Math.min(29, Math.floor(((ev.clientX - c.left) / c.width) * 30)))); };
  $('c-days').addEventListener('pointerdown', pointDay);
  $('c-days').addEventListener('pointermove', pointDay);

  function todo(rows) {
    const t = rows.filter((x) => x.noTime).length, u = new Set(rows.flatMap((x) => [x.fromA === P.UNKNOWN && norm(x.from_place), x.toA === P.UNKNOWN && norm(x.to_place)]).filter(Boolean)).size;
    const line = (n, l, go) => (n ? `<button type="button" class="todo-row" data-go="${go}">${num(n)}<span>${l}</span></button>` : '');
    $('todo').innerHTML = line(t, 'ناقصهم ميعاد الخروج أو الرجوع', 'no-times') + line(u, 'مكان مش معروف تبع أنهي منطقة', 'places') || '<p class="nodata">مفيش حاجة ناقصة.</p>';
  }
  function unknown(rows) {
    const raw = count(rows.flatMap((x) => [x.fromA === P.UNKNOWN ? x.from_place : null, x.toA === P.UNKNOWN ? x.to_place : null].filter(Boolean).map((v) => ({ v }))), (y) => y.v);
    $('c-unknown').innerHTML = raw.length ? '<ul class="chips">' + raw.map((x) => `<li>${esc(x.label)}${x.n > 1 ? ` ${num(x.n)}` : ''}</li>`).join('') + '</ul>' : '<p class="nodata">كل الأماكن اتصنّفت.</p>';
  }

  // ---- segmented choices ----
  function seg(id, opts, cur, key) {
    $(id).innerHTML = opts.map(([v, l]) => `<button type="button" data-seg="${key}" data-v="${v}" aria-pressed="${v === cur}">${l}</button>`).join('');
  }
  function segments() {
    seg('seg-g', [['', 'الكل'], ['female', 'سيدات'], ['male', 'رجالة']], st.g, 'g');
    seg('seg-r', [['', 'الكل'], ['car_owner', 'معاهم عربية'], ['partner', 'شركاء مشوار']], st.r, 'r');
    seg('seg-g-routes', [['', 'كل الناس'], ['female', 'سيدات بس'], ['male', 'رجالة بس']], st.g, 'g');
  }

  // ---- the names ----
  function table(rows) {
    $('count').textContent = `${nf.format(rows.length)} ${rows.length >= 3 && rows.length <= 10 ? 'أشخاص' : 'شخص'}`;
    $('csv').disabled = !rows.length;
    $('empty').hidden = rows.length > 0; $('rows').closest('table').hidden = !rows.length;
    $('rows-more').hidden = rows.length <= st.rows; $('rows-more').textContent = `اعرض كمان (فاضل ${nf.format(rows.length - st.rows)})`;
    $('rows').innerHTML = rows.slice(0, st.rows).map((x) => {
      const intl = '2' + x.phone, w = isW(x) ? 1 : 0; // 01xxxxxxxxx -> 201xxxxxxxxx
      const place = (raw, a) => `${esc(raw)}${a !== raw && a !== P.UNKNOWN ? `<small class="area">${esc(a)}</small>` : ''}`;
      const time = (l, t) => `<span class="time"><small>${l}</small>${t ? hourAr(t) : '<em>ناقص</em>'}</span>`;
      return `<tr data-id="${esc(x.id)}">
        <td class="td-name"><b>${esc(x.name)}</b><span class="who-line"><span class="tag${isO(x) ? ' tag-ok' : ''}">${ROLE[x.role] ? ROLE[x.role][w] : esc(x.role)}</span>${x.age != null ? `<span class="muted">${x.age} سنة</span>` : ''}${x.brought ? `<span class="muted">${w ? 'جابت' : 'جاب'} ${nf.format(x.brought)}</span>` : ''}</span></td>
        <td class="td-route"><span class="leg"><small>من</small><span>${place(x.from_place, x.fromA)}</span></span><span class="leg"><small>إلى</small><span>${place(x.to_place, x.toA)}</span></span></td>
        <td class="td-times">${time('بيخرج', x.depart_time)}${time('بيرجع', x.return_time)}${x.noTime && x.times_said ? `<small class="said">قال: ${esc(x.times_said)}</small>` : ''}</td>
        <td class="td-phone"><a class="btn btn-ghost num" href="tel:+${esc(intl)}">${esc(x.phone)}</a><a class="btn btn-ghost" href="https://wa.me/${esc(intl)}" target="_blank" rel="noopener noreferrer" aria-label="واتساب ${esc(x.name)}">واتساب</a></td>
        <td class="td-when"><span>${dayAr(x.day)}، <bdi class="num">${cairoStamp(x.created_at).slice(11)}</bdi></span><small>${x.refBy ? `دعوة من ${esc(x.refBy)}` : x.ch === 'meta' ? `إعلان ${esc(adName(x.source))}` : esc(CH[x.ch])}</small></td>
        <td class="td-follow"><label class="check"><input type="checkbox" ${x.contacted_at ? 'checked' : ''} data-act="contacted"><span>اتكلمنا</span></label><input type="text" maxlength="500" value="${esc(x.notes || '')}" placeholder="اكتب ملاحظة" aria-label="ملاحظة عن ${esc(x.name)}" data-act="note"></td>
      </tr>`;
    }).join('');
  }

  // ---- changes: contacted and notes only ----
  async function patch(id, body) {
    const r = await fetch(`${API}?id=eq.${encodeURIComponent(id)}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json', Prefer: 'return=minimal' }, body: JSON.stringify(body) });
    if (!r.ok) throw new Error(String(r.status));
  }
  $('rows').addEventListener('change', async (ev) => {
    const el = ev.target, tr = el.closest('tr'), row = tr && all.find((x) => x.id === tr.dataset.id); if (!row) return;
    if (el.dataset.act === 'contacted') {
      const value = el.checked ? new Date().toISOString() : null;
      try { await patch(row.id, { contacted_at: value }); row.contacted_at = value; toast(value ? 'اتسجّل إننا اتكلمنا' : 'اتشالت العلامة'); }
      catch (e) { el.checked = !el.checked; toast('ماتحفظش (' + e.message + ')', true); }
    } else if (el.dataset.act === 'note') {
      const value = el.value.trim() || null;
      try { await patch(row.id, { notes: value }); row.notes = value; toast('الملاحظة اتحفظت'); }
      catch (e) { el.value = row.notes || ''; toast('الملاحظة ماتحفظتش (' + e.message + ')', true); }
    }
  });

  // ---- Excel (CSV, UTF-8 with BOM): the people shown by the filter ----
  function csvCell(v) {
    let s = String(v ?? '');
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; // never let a cell run as a formula
    return '"' + s.replace(/"/g, '""') + '"';
  }
  $('csv').addEventListener('click', () => {
    const rows = filtered();
    const head = ['التسجيل (القاهرة)', 'الاسم', 'الموبايل', 'تاريخ الميلاد', 'السن', 'النوع', 'الدور', 'من', 'إلى', 'اللغة', 'المصدر', 'اتكلمنا', 'ملاحظات', 'منطقة البداية', 'منطقة الوصول', 'بيخرج', 'بيرجع', 'جه عن طريق', 'جاب كام', 'كود الدعوة', 'القناة'];
    const lines = [head.map(csvCell).join(',')].concat(rows.map((x) => [
      cairoStamp(x.created_at), x.name, '', x.birth_date, x.age ?? '', isW(x) ? 'أنثى' : 'ذكر', ROLE[x.role] ? ROLE[x.role][0] : x.role,
      x.from_place, x.to_place, x.language, x.source || '', x.contacted_at ? cairoStamp(x.contacted_at) : '', x.notes || '', x.fromA, x.toA, hourAr(x.depart_time), hourAr(x.return_time), x.refBy, x.brought, x.ref_code || '', CH[x.ch],
    ].map((v, i) => i === 2 ? `"=""${x.phone}"""` : csvCell(v)).join(',')));
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' }));
    a.download = `rounds-registrations-${cairoDay(new Date())}.csv`; document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  });

  // ---- wiring ----
  document.addEventListener('click', (ev) => {
    const b = ev.target.closest('button'); if (!b) return;
    const d = b.dataset;
    if (d.tab) return show(d.tab);
    if ('clear' in d) { clearAll(); st.rows = PAGE; return render(); }
    if ('retry' in d) return load();
    if (d.drop) { if (['g', 'r', 'route'].includes(d.drop)) st[d.drop] = ''; else $(d.drop).value = ''; st.rows = PAGE; return render(); }
    if (d.seg) { st[d.seg] = d.v; st.rows = PAGE; st.routes = ROUTES; render(); const again = document.querySelector(`#${b.parentElement?.id || 'x'} [data-v="${d.v}"]`); if (again) again.focus(); return; }
    if (d.route) { st.route = d.route; if (d.g) st.g = d.g; st.r = ''; return show('names'); }
    if (b.classList.contains('mx-b')) { const same = st.g === d.g && st.r === d.r; st.g = same ? '' : d.g; st.r = same ? '' : d.r; render(); const k = document.querySelector(`.mx-b[data-g="${d.g}"][data-r="${d.r}"]`); if (k) k.focus(); return; }
    if (d.src) { $('f-src').value = $('f-src').value === d.src ? '' : d.src; return render(); }
    if (d.go === 'ladies-routes') { st.g = 'female'; st.r = ''; st.kind = 'both'; return show('routes'); }
    if (d.go === 'no-times') { $('f-times').value = 'no'; return show('names'); }
    if (d.go === 'places') { show('routes'); return $('places').scrollIntoView({ block: 'start' }); }
  });
  document.querySelector('.tabs').addEventListener('keydown', (ev) => {
    const list = ['sum', 'routes', 'names'], step = { ArrowLeft: 1, ArrowRight: -1 }[ev.key]; if (!step) return; // right to left
    const t = list[(list.indexOf(st.tab) + step + 3) % 3]; show(t); $('t-' + t).focus();
  });
  let deb;
  $('q').addEventListener('input', () => { clearTimeout(deb); deb = setTimeout(() => { st.rows = PAGE; render(); }, 150); });
  FIELDS.slice(1).forEach((id) => $(id).addEventListener('change', () => { st.rows = PAGE; render(); }));
  $('rows-more').addEventListener('click', () => { st.rows += PAGE; render(); });
  $('route-more').addEventListener('click', () => { st.routes += 20; render(); });
  $('refresh').addEventListener('click', load);
  window.addEventListener('hashchange', () => { const t = location.hash.slice(1); if (['sum', 'routes', 'names'].includes(t) && t !== st.tab) show(t); });
  show(['routes', 'names'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'sum');
  load();
})();
