// Claude place-classification card. Talks to the worker through /leads/ai/ (same team cookie as
// the page). When a run ends, the page reloads its data so every chart uses the new areas.
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const H = { 'X-Rounds': '1', 'Content-Type': 'application/json' };
  const nf = new Intl.NumberFormat('en-US');
  let polling = null, wasRunning = false;

  function show(s) {
    let msg;
    if (!s) msg = 'الخدمة مش شغالة دلوقتي.';
    else if (!s.enabled) msg = 'التصنيف متوقف.';
    else if (!s.has_key) msg = 'محتاج مفتاح Claude API.';
    else if (s.running) msg = 'بيصنّف دلوقتي…';
    else if (s.last_error) msg = 'آخر محاولة فشلت: ' + s.last_error;
    else if (s.classified != null) msg = `صنّف ${nf.format(s.classified)} مكان · فاضل ${nf.format(s.unclear || 0)} مش واضح`;
    else msg = 'جاهز';
    $('ai-status').textContent = msg;
    $('ai-status').classList.toggle('ai-bad', !!(s && s.last_error));
    $('ai-run').disabled = !s || !s.enabled || !s.has_key || s.running;
    $('ai-key-del').hidden = !(s && s.has_key);
    $('ai-keystate').textContent = !s ? 'الخدمة مش شغالة دلوقتي.' : s.has_key ? `المفتاح محفوظ وشغال${s.key_hint ? '، آخره ' + s.key_hint.replace('…', '') : ''}.` : 'مفيش مفتاح محفوظ.';
    if (s && s.running && !polling) polling = setInterval(refresh, 4000);
    if (s && !s.running && polling) { clearInterval(polling); polling = null; }
    if (s && wasRunning && !s.running && window.RoundsLeadsReload) window.RoundsLeadsReload();
    wasRunning = !!(s && s.running);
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

  refresh();
})();
