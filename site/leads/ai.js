// Claude analysis card on the registrations page. Talks to the worker through /leads/ai/ (same
// team cookie as the page) and reads the latest report from /leads/api/ai_reports.
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const H = { 'X-Rounds': '1', 'Content-Type': 'application/json' };
  const stamp = (iso) => new Intl.DateTimeFormat('en-GB', { timeZone: 'Africa/Cairo', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(iso));
  let polling = null;

  // "## title" -> h3, "- item" -> li, anything else -> p. Text is escaped first.
  function renderReport(text) {
    const out = []; let list = false;
    for (const raw of String(text || '').split(/\r?\n/)) {
      const line = raw.trim();
      if (!line) { if (list) { out.push('</ul>'); list = false; } continue; }
      if (line.startsWith('## ')) { if (list) { out.push('</ul>'); list = false; } out.push(`<h3>${esc(line.slice(3))}</h3>`); }
      else if (/^[-•]\s+/.test(line)) { if (!list) { out.push('<ul>'); list = true; } out.push(`<li>${esc(line.replace(/^[-•]\s+/, ''))}</li>`); }
      else { if (list) { out.push('</ul>'); list = false; } out.push(`<p>${esc(line.replace(/^#+\s*/, ''))}</p>`); }
    }
    if (list) out.push('</ul>');
    return out.join('');
  }

  async function loadReport() {
    try {
      const r = await fetch('/leads/api/ai_reports?select=created_at,model,body,cost_usd,trigger&order=created_at.desc&limit=1', { headers: { Accept: 'application/json' }, cache: 'no-store' });
      if (!r.ok) return;
      const [rep] = await r.json();
      if (!rep) return;
      $('ai-report').innerHTML = renderReport(rep.body);
      $('ai-meta').textContent = `آخر تقرير ${stamp(rep.created_at)} · ${rep.trigger === 'daily' ? 'تلقائي' : 'يدوي'} · ${rep.model} · التكلفة ${Number(rep.cost_usd).toFixed(4)} دولار`;
    } catch (e) { /* keep the old content */ }
  }

  function show(s) {
    let msg;
    if (!s) msg = 'الخدمة مش شغالة دلوقتي.';
    else if (!s.enabled) msg = 'التحليل متوقف.';
    else if (!s.has_key) msg = 'محتاج مفتاح Claude API (تحت).';
    else if (s.running) msg = 'بيحلّل دلوقتي…';
    else if (s.last_error) msg = 'آخر محاولة فشلت: ' + s.last_error;
    else msg = `المفتاح متسجّل ${s.key_hint || ''}`;
    $('ai-status').textContent = msg;
    $('ai-run').disabled = !s || !s.enabled || !s.has_key || s.running;
    $('ai-key-del').hidden = !(s && s.has_key);
    if (s && s.running && !polling) polling = setInterval(refresh, 4000);
    if (s && !s.running && polling) { clearInterval(polling); polling = null; loadReport(); }
  }

  async function status() {
    try { const r = await fetch('/leads/ai/status', { cache: 'no-store' }); return r.ok ? r.json() : null; }
    catch (e) { return null; }
  }
  async function refresh() { show(await status()); }

  async function call(method, path, body) {
    const r = await fetch('/leads/ai/' + path, { method, headers: H, body: body ? JSON.stringify(body) : undefined });
    let j = null; try { j = await r.json(); } catch (e) { /* empty */ }
    if (!r.ok) throw new Error((j && j.error) || String(r.status));
    return j;
  }
  const note = (m, bad) => { $('ai-status').textContent = m; $('ai-status').classList.toggle('ai-bad', !!bad); };

  $('ai-run').addEventListener('click', async () => {
    $('ai-run').disabled = true;
    try { show(await call('POST', 'run')); } catch (e) { note('مقدرتش أبدأ: ' + e.message, true); $('ai-run').disabled = false; }
  });
  $('ai-key-save').addEventListener('click', async () => {
    const k = $('ai-key').value.trim();
    if (!k) return;
    $('ai-key-save').disabled = true;
    try { const s = await call('POST', 'key', { key: k }); $('ai-key').value = ''; show(s); note('المفتاح اتحفظ ' + (s.key_hint || '')); }
    catch (e) { note('المفتاح ماتحفظش: ' + e.message, true); }
    finally { $('ai-key-save').disabled = false; }
  });
  $('ai-key-del').addEventListener('click', async () => {
    if (!confirm('تمسح مفتاح Claude من السيرفر؟')) return;
    try { show(await call('DELETE', 'key')); } catch (e) { note('ماتمسحش: ' + e.message, true); }
  });

  refresh(); loadReport();
})();
