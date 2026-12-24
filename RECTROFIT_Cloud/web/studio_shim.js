/* RECTROFIT Cloud: Studio ka apna ui.html portal ke andar (sandbox iframe, alag origin, network band).
   window.pywebview.api = har kaam parent (portal) ko postMessage; parent khud jaanchta hai (login, token, approval, secret / network mana).
   PC wale kaam (USB, COM, flash, code, file, reboot, force, count 0) yahan chhupe hain — parent bhi mana karta hai. */
(function () {
  'use strict';
  var P = window.parent, pend = {}, seq = 0, INIT = {};
  if (P === window) return;                       // seedha khola (iframe nahi) = kuch nahi
  function call(m, a) {
    return new Promise(function (res) {
      var id = ++seq; pend[id] = res;
      try { P.postMessage({ rf: 'api', id: id, m: m, a: a }, '*'); } catch (e) { delete pend[id]; res({ ok: false, err: 'could not reach the portal' }); return; }
      setTimeout(function () { if (pend[id]) { delete pend[id]; res({ ok: false, err: 'The portal did not answer within 60 s' }); } }, 60000);
    });
  }
  window.addEventListener('message', function (e) {
    if (e.source !== P) return;
    var d = e.data; if (!d || typeof d !== 'object') return;
    if (d.rf === 'res' && pend[d.id]) { var f = pend[d.id]; delete pend[d.id]; if (d.r && d.r.cloud_msg) window.__rfMsg = d.r.cloud_msg; f(d.r); }
    else if (d.rf === 'tab') goTab(String(d.t || ''));
    else if (d.rf === 'read' && typeof window.mcRead === 'function') window.mcRead();
  });
  var api = new Proxy({}, { get: function (t, m) { if (typeof m !== 'string' || m === 'then') return undefined; return function () { return call(m, Array.prototype.slice.call(arguments)); }; } });
  window.pywebview = { api: api };
  var oc = window.confirm.bind(window);
  window.confirm = function (t) {
    t = String(t == null ? '' : t);
    if (/ setting .* par save karein\?|^Save \d+ setting/i.test(t)) return true;      // portal (parent) khud poori list ke saath "pakka?" poochhta hai
    if (/Abhi reboot karein\?|reboot now\?/i.test(t)) return false;               // door se reboot nahi
    return oc(t);
  };
  function goTab(t) {
    var b = document.querySelector('nav button[data-t="' + t + '"]'); if (!b) return;
    b.click();
    if (t === 'setup' && !window.__rfRead) { window.__rfRead = 1; setTimeout(function () { if (typeof window.mcRead === 'function') window.mcRead(); }, 60); }
  }
  function wrap() {
    if (typeof window.mcMsg === 'function') {
      var mm = window.mcMsg;
      window.mcMsg = function (t, c) {
        if (window.__rfMsg && /setting board par save|setting(s|\(s\))? saved/i.test(String(t))) {
          t = window.__rfMsg; window.__rfMsg = '';
          try { if (window.mc) window.mcOrig = JSON.parse(JSON.stringify(window.mc)); } catch (e) { /* agli baar sirf naye badlav */ }
        }
        return mm(t, c);
      };
    }
    if (typeof window.lvStat === 'function') {          // cloud me "U1.1 daalo" galat — board har 2 s bhejta hai
      var ls = window.lvStat;
      window.lvStat = function (t, c) {
        if (/firmware\W+\/api\/data/i.test(String(t))) { t = '● LIVE (cloud: the board sends full data every 2 s — pulses shorter than 2 s may be missing from the graph; to see every pulse use LAN Studio at the machine)'; c = ''; }
        return ls(t, c);
      };
    }
  }
  function tweak() {
    var deny = INIT.deny || [];
    document.querySelectorAll('#t-setup [data-k]').forEach(function (el) {
      if (deny.indexOf(el.dataset.k) < 0) return;
      el.disabled = true; el.classList.add('rf-cloud-off');
      el.title = 'Cannot be changed from the portal (network / password / cloud) — use Studio at the machine (LAN / USB)';
    });
    document.querySelectorAll('#t-setup .cfg h4').forEach(function (h) {
      if (/^\s*(5|11)\s/.test(h.textContent)) { var s = document.createElement('span'); s.className = 'rf-cloud-note'; s.textContent = '☁ network / password / cloud: only with Studio at the machine'; h.appendChild(s); }
    });
    var sb = document.getElementById('mcSaveBtn'); if (sb) { sb.textContent = '☁ Send to board via portal'; sb.title = 'Changed settings go to the portal → ' + (INIT.adm ? 'approved directly' : 'the super admin approves') + ' → the board applies them at the next hello'; }
    var lr = document.getElementById('lvRate'); if (lr) lr.value = '1000';
  }
  document.addEventListener('DOMContentLoaded', function () {
    call('cloud_init', []).then(function (r) {
      INIT = r || {};
      document.querySelectorAll('input[name=msrc][value=net],input[name=lsrc][value=net],input[name=src][value=net]').forEach(function (x) { x.checked = true; });
      var ip = document.getElementById('ip'); if (ip) ip.value = INIT.serial || '';
      wrap(); tweak();
      window.dispatchEvent(new Event('pywebviewready'));
      setTimeout(function () { goTab(INIT.tab || 'setup'); P.postMessage({ rf: 'ready' }, '*'); }, 40);
    });
  });
})();
