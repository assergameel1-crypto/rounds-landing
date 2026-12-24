// Rounds registrations page. Reads /leads/api/leads (nginx adds the reader token behind the
// page's password) and can only mark a person as contacted or save a note.
(() => {
  'use strict';
  const API = '/leads/api/leads';
  const COLS = 'id,created_at,name,phone,birth_date,gender,role,from_place,to_place,depart_time,return_time,times_said,ref_code,language,source,contacted_at,notes';
  const ROLE = { car_owner: 'صاحب عربية', partner: 'شريك مشوار' };
  const GENDER = { male: 'ذكر', female: 'أنثى' };
  const AGE_BANDS = [[18, 24], [25, 34], [35, 44], [45, 54], [55, 200]];
  const $ = (id) => document.getElementById(id);
  const nf = new Intl.NumberFormat('en-US');
  const P = window.RoundsPlaces;
  let all = [];

  // ---- dates, all in Cairo ----
  const cairoDay = (d) => new Intl.DateTimeFormat('en-CA', { timeZone: 'Africa/Cairo' }).format(d); // YYYY-MM-DD
  const cairoStamp = (iso) => {
    const d = new Date(iso);
    const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: 'Africa/Cairo', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(d).map((x) => [x.type, x.value]));
    return `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}`;
  };
  const ageOf = (birth, onDay) => {
    if (!birth) return null;
    const [by, bm, bd] = birth.split('-').map(Number);
    const [y, m, d] = onDay.split('-').map(Number);
    return y - by - ((m < bm || (m === bm && d < bd)) ? 1 : 0);
  };
  // "07:00" -> "7 الصبح", "07:50" -> "7:50 الصبح"
  const hourAr = (t) => {
    if (!t) return '';
    const h = Number(t.slice(0, 2));
    return (h % 12 || 12) + (t.slice(3, 5) === '00' ? '' : ':' + t.slice(3, 5)) + ' ' + (h < 12 ? 'الصبح' : h < 15 ? 'الضهر' : h < 18 ? 'العصر' : 'بالليل');
  };
  const timesAr = (x) => (x.depart_time || x.return_time) ? `${hourAr(x.depart_time) || '—'} ← ${hourAr(x.return_time) || '—'}` : '—';
  const addDays = (day, n) => { const t = new Date(day + 'T12:00:00Z'); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); };

  // ---- small helpers ----
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const norm = (s) => String(s ?? '').trim().replace(/\s+/g, ' ').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').toLowerCase();
  const pct = (n, t) => t ? Math.round((n / t) * 100) : 0;
  function toast(msg, isErr) {
    const t = $('toast'); t.textContent = msg; t.className = 'toast' + (isErr ? ' err' : ''); t.hidden = false;
    clearTimeout(toast.h); toast.h = setTimeout(() => { t.hidden = true; }, isErr ? 6000 : 2500);
  }

  // ---- areas: the rules in places.js first; Claude's answer (api.place_ai) only for what they miss ----
  let aiPlaces = new Map();
  const aiKey = (s) => String(s ?? '').replace(/[٠-٩]/g, (d) => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/\s+/g, ' ').trim().slice(0, 120);
  async function loadAiPlaces() {
    try {
      const r = await fetch('/leads/api/place_ai?select=place,area,confidence', { headers: { Accept: 'application/json' }, cache: 'no-store' });
      if (r.ok) aiPlaces = new Map((await r.json()).filter((x) => x.area && x.area !== 'غير واضح' && x.confidence >= 0.5).map((x) => [x.place, x.area]));
    } catch (e) { /* the page works without it */ }
  }
  function areaOf(raw) {
    const a = P.area(raw);
    return a !== P.UNKNOWN ? a : (aiPlaces.get(aiKey(raw)) || P.UNKNOWN);
  }

  // ---- load ----
  window.RoundsLeadsReload = () => load();
  async function load() {
    $('refresh').disabled = true;
    try {
      const r = await fetch(`${API}?select=${COLS}&order=created_at.desc`, { headers: { Accept: 'application/json' }, cache: 'no-store' });
      if (r.status === 401) { location.href = '/leads/login'; return; }
      if (!r.ok) throw new Error(String(r.status));
      const today = cairoDay(new Date());
      await loadAiPlaces();
      all = (await r.json()).map((x) => ({ ...x, source: (x.source || '').replace(/^(hadi_[a-z]{2})_[a-z0-9]{8}$/, '$1'), day: cairoDay(new Date(x.created_at)), age: ageOf(x.birth_date, today), fromA: areaOf(x.from_place), toA: areaOf(x.to_place) }));
      // Who brought whom: ?src=ref_<code> points to the person whose WhatsApp link was used.
      const byCode = new Map(all.filter((x) => x.ref_code).map((x) => [x.ref_code, x.name]));
      all.forEach((x) => { const m = /^ref_([a-z0-9]{6})$/.exec(x.source || ''); x.refBy = m ? (byCode.get(m[1]) || 'حد سجّل قبل كده') : ''; x.refCodeUsed = m ? m[1] : ''; });
      // How many people each person brought (one free month is earned from the first one).
      const brought = new Map();
      all.forEach((x) => { if (x.refCodeUsed) brought.set(x.refCodeUsed, (brought.get(x.refCodeUsed) || 0) + 1); });
      all.forEach((x) => { x.brought = (x.ref_code && brought.get(x.ref_code)) || 0; });
      fillAreas();
      $('updated').textContent = 'آخر تحديث ' + cairoStamp(new Date().toISOString()).slice(11);
      render();
    } catch (e) {
      toast('مقدرتش أجيب التسجيلات (' + e.message + '). جرّب تحديث.', true);
    } finally { $('refresh').disabled = false; }
  }

  // ---- filter ----
  function filtered() {
    const q = norm($('q').value), role = $('f-role').value, g = $('f-gender').value, c = $('f-contacted').value;
    const from = $('f-from').value, to = $('f-to').value, area = $('f-area').value;
    return all.filter((x) =>
      (!role || x.role === role) && (!g || x.gender === g) &&
      (!c || (c === 'yes') === !!x.contacted_at) &&
      (!from || x.day >= from) && (!to || x.day <= to) &&
      (!area || x.fromA === area || x.toA === area) &&
      (!q || norm(`${x.name} ${x.phone} ${x.from_place} ${x.to_place} ${x.notes || ''}`).includes(q)));
  }
  const FILTERS = ['q', 'f-role', 'f-gender', 'f-contacted', 'f-from', 'f-to', 'f-area'];
  const isFiltered = () => FILTERS.some((id) => $(id).value);
  function fillAreas() {
    const sel = $('f-area'), keep = sel.value;
    const names = [...new Set(all.flatMap((x) => [x.fromA, x.toA]))].sort((a, b) => a.localeCompare(b, 'ar'));
    sel.innerHTML = '<option value="">كل المناطق</option>' + names.map((n) => `<option>${esc(n)}</option>`).join('');
    sel.value = names.includes(keep) ? keep : '';
  }

  // ---- render ----
  function render() {
    const rows = filtered();
    $('scope').textContent = isFiltered() ? `الأرقام والرسومات تحت للتسجيلات اللي ظاهرة بالفلتر: ${nf.format(rows.length)} من ${nf.format(all.length)}.` : '';
    tiles(rows); days(rows);
    const owners = rows.filter((x) => x.role === 'car_owner');
    bars('c-from', count(rows, (x) => x.fromA), rows.length);
    bars('c-owners', count(owners, (x) => x.fromA), owners.length);
    bars('c-to', count(rows, (x) => x.toA), rows.length);
    bars('c-route', count(rows, (x) => `${x.fromA} ← ${x.toA}`), rows.length);
    match(rows); unknown(rows);
    bars('c-age', ages(rows), rows.length, true);
    table(rows);
  }

  function tiles(rows) {
    const t = rows.length, today = cairoDay(new Date()), wk = addDays(today, -6);
    const owners = rows.filter((x) => x.role === 'car_owner').length;
    const women = rows.filter((x) => x.gender === 'female').length;
    const week = rows.filter((x) => x.day >= wk).length;
    const done = rows.filter((x) => x.contacted_at).length;
    const items = [
      ['الإجمالي', t, ''],
      ['أصحاب عربيات', owners, `${pct(owners, t)}% من الإجمالي`],
      ['شركاء مشوار', t - owners, `${pct(t - owners, t)}% من الإجمالي`],
      ['سيدات', women, `${pct(women, t)}% من الإجمالي`],
      ['آخر 7 أيام', week, ''],
      ['اتكلمنا معاهم', done, `فاضل ${nf.format(t - done)}`],
      ['جُم من دعوة', rows.filter((x) => x.refBy).length, `${nf.format(rows.filter((x) => x.brought).length)} شخص جابوا حد`],
      ['مشاوير فيها الطرفين', corridors(rows).filter((c) => c.o && c.p).length, 'صاحب عربية وشريك على نفس المشوار'],
    ];
    $('tiles').innerHTML = items.map(([l, n, s]) => `<div class="card tile"><span>${l}</span><b class="num">${nf.format(n)}</b>${s ? `<small>${s}</small>` : ''}</div>`).join('');
  }

  function count(rows, keyOf) {
    const m = new Map();
    for (const x of rows) { const raw = String(keyOf(x) ?? '').trim(); if (!raw) continue; const k = norm(raw); const e = m.get(k) || { label: raw, n: 0 }; e.n++; m.set(k, e); }
    return [...m.values()].sort((a, b) => b.n - a.n);
  }
  function ages(rows) {
    return AGE_BANDS.map(([a, b]) => ({ label: b >= 200 ? `${a}+` : `${a}–${b}`, ltr: true, n: rows.filter((x) => x.age != null && x.age >= a && x.age <= b).length }));
  }

  function bars(id, items, total, keepOrder) {
    const el = $(id);
    const list = keepOrder ? items : items.slice(0, 8);
    const rest = keepOrder ? 0 : items.slice(8).reduce((s, x) => s + x.n, 0);
    if (rest) list.push({ label: `باقي الأماكن (${nf.format(items.length - 8)})`, n: rest });
    const max = Math.max(1, ...list.map((x) => x.n));
    if (!total) { el.innerHTML = '<p class="nodata">مفيش بيانات لسه.</p>'; return; }
    el.innerHTML = list.map((x) => `<div class="bar-row" data-tip="${esc(x.label)}: ${nf.format(x.n)} (${pct(x.n, total)}%)">
      <span class="bar-label" title="${esc(x.label)}">${x.ltr ? `<bdi dir="ltr">${esc(x.label)}</bdi>` : esc(x.label)}</span>
      <span class="bar-track"><span class="bar" style="width:${(x.n / max) * 100}%${x.n ? "" : ";min-width:0"}"></span></span>
      <span class="bar-val num">${nf.format(x.n)}</span></div>`).join('');
  }

  function days(rows) {
    const el = $('c-days'), today = cairoDay(new Date()), list = [];
    const by = new Map(); for (const x of rows) by.set(x.day, (by.get(x.day) || 0) + 1);
    for (let i = 29; i >= 0; i--) { const d = addDays(today, -i); list.push({ d, n: by.get(d) || 0 }); }
    const max = Math.max(1, ...list.map((x) => x.n));
    el.innerHTML = `<span class="cols-max num">${nf.format(max)}</span>` + list.map((x) =>
      `<span class="col" data-tip="${x.d}: ${nf.format(x.n)} تسجيل"><i style="height:${(x.n / max) * 100}%"></i></span>`).join('');
    let axis = el.nextElementSibling;
    if (!axis || !axis.classList.contains('col-axis')) { axis = document.createElement('div'); axis.className = 'col-axis'; el.after(axis); }
    axis.innerHTML = `<span>${list[0].d.slice(5)}</span><span>${list[14].d.slice(5)}</span><span>${list[29].d.slice(5)}</span>`;
  }

  // ---- corridors: same from-area and to-area, owners vs partners ----
  function corridors(rows) {
    const m = new Map();
    for (const x of rows) {
      if (x.fromA === P.UNKNOWN || x.toA === P.UNKNOWN) continue;
      const k = `${x.fromA} ← ${x.toA}`;
      const e = m.get(k) || { k, o: 0, p: 0 };
      if (x.role === 'car_owner') e.o++; else e.p++;
      m.set(k, e);
    }
    return [...m.values()].sort((a, b) => (Math.min(b.o, b.p) - Math.min(a.o, a.p)) || ((b.o + b.p) - (a.o + a.p)));
  }
  function match(rows) {
    const list = corridors(rows).slice(0, 15);
    $('c-match').innerHTML = list.length ? `<table class="mini"><thead><tr><th>المشوار</th><th>أصحاب عربيات</th><th>شركاء مشوار</th></tr></thead><tbody>` +
      list.map((c) => `<tr class="${c.o && c.p ? 'both' : ''}"><td>${esc(c.k)}</td><td class="num">${nf.format(c.o)}</td><td class="num">${nf.format(c.p)}</td></tr>`).join('') +
      '</tbody></table>' : '<p class="nodata">مفيش بيانات لسه.</p>';
  }
  function unknown(rows) {
    const raw = count(rows.flatMap((x) => [x.fromA === P.UNKNOWN ? x.from_place : null, x.toA === P.UNKNOWN ? x.to_place : null].filter(Boolean).map((v) => ({ v }))), (y) => y.v);
    $('c-unknown').innerHTML = raw.length ? '<p class="muted">الأماكن دي ما اتعرفش تتبع أنهي منطقة. قولّي وأنا أضيفها:</p><ul class="chips">' +
      raw.map((x) => `<li>${esc(x.label)} <b class="num">${nf.format(x.n)}</b></li>`).join('') + '</ul>' : '<p class="nodata">كل الأماكن اتصنّفت.</p>';
  }

  function table(rows) {
    $('count').textContent = `${nf.format(rows.length)} تسجيل`;
    $('empty').hidden = rows.length > 0;
    $('rows').innerHTML = rows.map((x) => {
      const intl = '2' + x.phone; // 01xxxxxxxxx -> 201xxxxxxxxx
      return `<tr data-id="${esc(x.id)}">
        <td class="num td-time" data-l="التسجيل">${cairoStamp(x.created_at)}</td>
        <td class="td-name" data-l="الاسم">${esc(x.name)}${x.brought ? ` <span class="pill pill-owner num">جاب ${nf.format(x.brought)}</span>` : ''}</td>
        <td class="td-phone" data-l="الموبايل"><a class="num" href="tel:+${esc(intl)}">${esc(x.phone)}</a><a class="wa" href="https://wa.me/${esc(intl)}" target="_blank" rel="noopener noreferrer">واتساب</a></td>
        <td class="num" data-l="السن">${x.age ?? '—'}</td>
        <td data-l="النوع">${GENDER[x.gender] || '—'}</td>
        <td class="td-role" data-l="الدور"><span class="pill ${x.role === 'car_owner' ? 'pill-owner' : ''}">${ROLE[x.role] || esc(x.role)}</span></td>
        <td data-l="من">${esc(x.from_place)}${x.fromA !== x.from_place ? `<small class="area">${esc(x.fromA)}</small>` : ''}</td>
        <td data-l="إلى">${esc(x.to_place)}${x.toA !== x.to_place ? `<small class="area">${esc(x.toA)}</small>` : ''}</td>
        <td class="num" data-l="المواعيد">${timesAr(x)}${x.times_said ? `<small class="area">قال: ${esc(x.times_said)}</small>` : ''}</td>
        <td data-l="المصدر">${x.refBy ? `واتساب من ${esc(x.refBy)}` : esc(x.source || '—')}</td>
        <td class="td-check" data-l="اتكلمنا"><input type="checkbox" aria-label="اتكلمنا مع ${esc(x.name)}" ${x.contacted_at ? 'checked' : ''} data-act="contacted"></td>
        <td class="td-note" data-l="ملاحظات"><input type="text" maxlength="500" value="${esc(x.notes || '')}" placeholder="اكتب ملاحظة" aria-label="ملاحظة عن ${esc(x.name)}" data-act="note"></td>
      </tr>`;
    }).join('');
  }

  // ---- changes: contacted and notes only ----
  async function patch(id, body) {
    const r = await fetch(`${API}?id=eq.${encodeURIComponent(id)}`, {
      method: 'PATCH', headers: { 'Content-Type': 'application/json', Prefer: 'return=minimal' }, body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(String(r.status));
  }
  $('rows').addEventListener('change', async (ev) => {
    const el = ev.target, tr = el.closest('tr'); if (!tr) return;
    const row = all.find((x) => x.id === tr.dataset.id); if (!row) return;
    if (el.dataset.act === 'contacted') {
      const value = el.checked ? new Date().toISOString() : null;
      try { await patch(row.id, { contacted_at: value }); row.contacted_at = value; tiles(filtered()); toast(el.checked ? 'اتسجّل إننا اتكلمنا معاه' : 'اتشال'); }
      catch (e) { el.checked = !el.checked; toast('مااتحفظش (' + e.message + ')', true); }
    } else if (el.dataset.act === 'note') {
      const value = el.value.trim() || null;
      try { await patch(row.id, { notes: value }); row.notes = value; toast('الملاحظة اتحفظت'); }
      catch (e) { el.value = row.notes || ''; toast('مااتحفظتش (' + e.message + ')', true); }
    }
  });

  // ---- Excel (CSV, UTF-8 with BOM) ----
  function csvCell(v) {
    let s = String(v ?? '');
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s; // never let a cell run as a formula
    return '"' + s.replace(/"/g, '""') + '"';
  }
  $('csv').addEventListener('click', () => {
    const rows = filtered();
    const head = ['التسجيل (القاهرة)', 'الاسم', 'الموبايل', 'تاريخ الميلاد', 'السن', 'النوع', 'الدور', 'من', 'إلى', 'اللغة', 'المصدر', 'اتكلمنا', 'ملاحظات', 'منطقة البداية', 'منطقة الوصول', 'بيخرج', 'بيرجع', 'جه عن طريق', 'جاب كام', 'كود الدعوة'];
    const lines = [head.map(csvCell).join(',')].concat(rows.map((x) => [
      cairoStamp(x.created_at), x.name, '', x.birth_date, x.age ?? '', GENDER[x.gender] || '', ROLE[x.role] || x.role,
      x.from_place, x.to_place, x.language, x.source || '', x.contacted_at ? cairoStamp(x.contacted_at) : '', x.notes || '', x.fromA, x.toA, hourAr(x.depart_time), hourAr(x.return_time), x.refBy, x.brought, x.ref_code || '',
    ].map((v, i) => i === 2 ? `"=""${x.phone}"""` : csvCell(v)).join(',')));
    const blob = new Blob(['﻿' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = `rounds-registrations-${cairoDay(new Date())}.csv`; document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  });

  // ---- hover tips on charts ----
  const tip = $('tip');
  document.addEventListener('pointermove', (ev) => {
    const t = ev.target.closest && ev.target.closest('[data-tip]');
    if (!t) { tip.hidden = true; return; }
    tip.textContent = t.dataset.tip; tip.hidden = false;
    const w = tip.offsetWidth; tip.style.left = Math.min(window.innerWidth - w - 8, Math.max(8, ev.clientX - w / 2)) + 'px'; tip.style.top = (ev.clientY - 40) + 'px';
  });

  // ---- wiring ----
  let deb;
  $('q').addEventListener('input', () => { clearTimeout(deb); deb = setTimeout(render, 150); });
  FILTERS.slice(1).forEach((id) => $(id).addEventListener('change', render));
  $('clear').addEventListener('click', () => { FILTERS.forEach((id) => { $(id).value = ''; }); render(); });
  $('refresh').addEventListener('click', load);
  load();
})();

// Phones: keep the filters folded so the numbers and the list come first.
(function () {
  var box = document.getElementById('filters-box');
  if (box && window.matchMedia && matchMedia('(max-width: 700px)').matches) box.open = false;
})();
