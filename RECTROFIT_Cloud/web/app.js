'use strict';
/* RECTROFIT Cloud — portal (super admin + service engineer). Inline script / onclick nahi (CSP), sab data-act se. */
(function () {
var $ = function (id) { return document.getElementById(id); };
function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
function pad(n) { return (n < 10 ? '0' : '') + n; }
function fdt(t) { if (!t) return '—'; var d = new Date(t * 1000); return pad(d.getDate()) + '-' + pad(d.getMonth() + 1) + '-' + d.getFullYear() + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes()); }
function fd(t) { if (!t) return '—'; var d = new Date(t * 1000); return pad(d.getDate()) + '-' + pad(d.getMonth() + 1) + '-' + d.getFullYear(); }
function nowS() { return Math.floor(Date.now() / 1000); }
function ago(t, n) { if (!t) return 'never'; var s = Math.max(0, (n || nowS()) - t); return s < 60 ? s + ' s ago' : s < 3600 ? Math.floor(s / 60) + ' min ago' : s < 86400 ? Math.floor(s / 3600) + ' h ago' : Math.floor(s / 86400) + ' days ago'; }
function fdata(f) { var o = {}; new FormData(f).forEach(function (v, k) { o[k] = String(v); }); return o; }
var ME = null, SETUP = false, TAB = 'mach', MS = null, ENG = null, MD = null, B = { boards: [], pending: 0, companies: [], t: 0 }, TT = null, CODE_T = null, TKSIG = '', SETS = '', SD = null, SETSIG = '', ENSIG = '';
var ACT = {}, FORM = {}, CHG = {};
var KN = { id: 'Machine ID', name: 'Machine name', site: 'Site / plant', type: 'Machine type', target: 'Daily target', batch: 'Batch size', ideal: 'Ideal cycle (0.1 s)', hrtgt: 'Hourly target', sh1: 'Shift A start', sh2: 'Shift B start', sh3: 'Shift C start',
  op: 'Operator', nstep: 'Sequence steps', gap: 'Step gap (ms)', cycmin: 'Min cycle (s)', runhold: 'RUN hold (s)', offstop: 'Off = STOP (s)', alstuck: 'Alarm: stuck (s)', aldead: 'Alarm: no count (min)', alcyc: 'Alarm: long cycle (s)',
  stsrc: 'Status source (0 URL · 1 sensors · 2 PLC)', sturl: 'Status URL', strun: 'RUNNING list', stidle: 'IDLE list', ststop: 'STOPPED list', sttag: 'Status PLC tag',
  mbmode: 'PLC link (0 off · 1 TCP · 2 RS485)', mbip: 'PLC IP', mbport: 'PLC port', mbuid: 'PLC slave ID', mbpoll: 'PLC poll (ms)', mbtmo: 'PLC timeout (ms)',
  api: 'Send API (0/1)', apiurl: 'API URL', apisec: 'API every (s)', phstop: 'Phone: stopped (min)', phtgt: 'Phone: behind target %', rsnsec: 'Ask reason (s)',
  bon: 'Line B (0/1)', aname: 'Line A name', bname: 'Line B name', bnstep: 'Line B steps', bauto: 'Batch auto (0/1)', alinc: 'Alarm: consecutive incomplete', albz: 'Alarm buzzer (0/1)', estopoff: 'DO off on E-STOP (0/1)',
  sen: 'Sensors enabled (bits)', seninv: 'Sensors inverted (bits)', estop: 'E-STOP DI (0 = none)', power: 'Power DI (0 = none)', outch: 'RUN lamp DO', restart: 'Cycle on restart', rstoff: 'Reset off (s)',
  tgon: 'Telegram (0/1)', tgchat: 'Telegram chat ID', mlon: 'Email (0/1)', mlhost: 'Email server', mlport: 'Email port', mluser: 'Email user', mlto: 'Email to', phalm: 'Phone: alarm (0/1)', phsh: 'Phone: shift report (0/1)',
  mbbaud: 'RS485 baud', mbfmt: 'RS485 format', mbapi: 'PLC data in API (0/1)', mbalm: 'PLC link lost alarm (0/1)', stpoll: 'Status poll (ms)', ststale: 'Status stale (s)', ststab: 'Status stable (s)', stfb: 'If URL unreachable',
  apilabel: 'API label', apifmt: 'API format', apiq: 'API queue (0/1)', rsnlist: 'Reason list', clddo: 'START permit DO', cldinv: 'Permit inverted (0/1)', cldser: 'Serial', cldon: 'Cloud (0/1)', cldurl: 'Portal URL' };
(function () {        // board ki list wali setting: sn0, r3, pt1, sx0 ... (portal par alag-alag naam)
  var P = { sn: 'Sensor name ', deb: 'Debounce ms ', fn: 'Sensor function ', r: 'Rule ', pt: 'Part ', mt: 'Service ', mbt: 'PLC tag ', sx: 'Step name ', sp: 'Step pattern ', smn: 'Step min s ', smx: 'Step max s ',
    bsx: 'B step name ', bsp: 'B step pattern ', bsmn: 'B step min s ', bsmx: 'B step max s ' };
  var N = { sn: 8, deb: 8, fn: 8, r: 24, pt: 10, mt: 4, mbt: 16, sx: 8, sp: 8, smn: 8, smx: 8, bsx: 8, bsp: 8, bsmn: 8, bsmx: 8 };
  Object.keys(P).forEach(function (p) { for (var i = 0; i < N[p]; i++) if (!KN[p + i]) KN[p + i] = P[p] + (p === 'sn' || p === 'deb' || p === 'fn' ? 'DI' : '') + (i + 1); });
})();
var NOCHG = {};      // portal se nahi badalti (server bhi mana karta hai): network, cloud / warranty, sirf-dekhne wali
'ethip ethgw ethmask wssid wifi board cldon cldurl cldser clddo cldinv fw emac mbrts bpwdef tgset mlset cldset'.split(' ').forEach(function (k) { NOCHG[k] = 1; });
var DL = { state: 'Status', count: 'Total count', today: 'Today count', shift: 'Shift', shiftCnt: 'Shift count', target: 'Target', good: 'Good', bad: 'Reject', oee: 'OEE %', cyc: 'Last cycle (s)', alm: 'Alarm',
  plc: 'PLC link', part: 'Part', op: 'Operator', lineB: 'Line B count', permit: 'START permit', power: 'Power', estop: 'E-STOP', time: 'Board clock', rssi: 'WiFi (dBm)', up: 'Uptime (min)', fw: 'Firmware' };

var APPV = '0.8';      // server.py APPV jaisa — portal update hua aur ye page purana (F5 nahi) = server setting / OTA nahi lega
function api(path, body) {
  var o = { method: body ? 'POST' : 'GET', headers: { 'X-RF': '1', 'X-RF-App': APPV }, credentials: 'same-origin', cache: 'no-store' };
  if (body) { o.headers['Content-Type'] = 'application/json'; o.body = JSON.stringify(body); }
  return fetch(path, o).then(function (r) {
    return r.json().catch(function () { return { ok: false, err: 'HTTP ' + r.status }; }).then(function (j) {
      if (r.status === 401 && j.auth && ME) { ME = null; toast('Session expired — please log in again', true); boot(); }
      if (r.status === 409 && j.reload) oldPage();
      return j;
    });
  }, function () { return { ok: false, err: 'No response from server (is the server running?)' }; });
}
function oldPage() {
  if ($('oldPg')) return; var d = document.createElement('div'); d.id = 'oldPg'; d.className = 'oldpg';
  d.innerHTML = '⚠ The portal has been updated and this page is out of date — press <b>F5 (refresh)</b>, then try again. An outdated page cannot send settings / OTA.'; document.body.appendChild(d);
}
function toast(m, bad) { var e = $('toast'); e.textContent = m; e.className = bad ? 'bad' : ''; e.style.display = 'block'; clearTimeout(toast.t); toast.t = setTimeout(function () { e.style.display = 'none'; }, 3800); }
function ok(r, msg) { if (r && r.ok) { if (msg) toast(msg); return true; } toast('✖ ' + ((r && r.err) || 'error'), true); return false; }

// ================= start =================
function boot() { api('/api/me').then(function (r) { $('ver').textContent = r.version ? 'v' + r.version : ''; ME = r.ok ? r.user : null; SETUP = !r.ok && !!r.setup; render(); }); }
function render() {
  clearInterval(TT); svClose(); closeModal(true);
  $('who').textContent = ME ? (ME.name + ' · ' + (ME.post || (ME.role === 'admin' ? 'Super admin' : 'Service engineer'))) : '';
  $('outBtn').style.display = ME ? '' : 'none';
  if (!ME) return SETUP ? vSetup() : vLogin();
  if (ME.role === 'admin') vAdmin(); else vEng();
  TT = setInterval(tick, 5000);
}
function tick() {
  if (document.hidden || !ME) return;
  if (ME.role === 'admin') { loadBoards(); if (MS) loadMachine(MS); else if (TAB === 'appr') { loadChanges(); loadOta(); loadFwReq(); } else if (TAB === 'fw') { loadOta(); loadFwReq(); } else if (TAB === 'fact') loadEnroll(); }      // loadBoards har baar: FAULT alert har tab par
  else if (ENG) loadMachine(ENG); else if (!engExtra() || TAB === 'home') loadEngList(); else if (TAB === 'mach' || TAB === 'tok') loadBoards(); else if (TAB === 'fact') loadEnroll();
}
// 0.9.9: access ticks (post par) — super admin = sab; engineer = jo post me tick
var DEFP = ['open', 'change', 'ota', 'code', 'warranty', 'qr'];      // purana server (0.9.8 tak) perms nahi bhejta = engineer ke purane (default) kaam
function canP(k) { return !!ME && (ME.role === 'admin' || (ME.perms || DEFP).indexOf(k) >= 0); }
function mPerm(d, k) { return d.tok !== false && (d.perms || DEFP).indexOf(k) >= 0; }      // machine page: token se khula + post me tick
function engExtra() { return !!ME && ME.role !== 'admin' && (canP('all') || canP('token') || canP('boards')); }
// 0.9.9.3: Users list — password jo super admin ne set kiya (👁 dabao = dikhe); user ne khud badla = kisi ko nahi dikhta
function upw(u) {
  if (u.me) return '<span class="small mu">yours — ⚙ My password</span>';
  if (u.pw_view) return '<details><summary class="small">👁 Show</summary><span class="mono">' + esc(u.pw_view) + '</span></details>';
  if (u.pw_by === 'user') return '<span class="small mu">Changed by the user — hidden.<br>Forgotten? 🔑 New password</span>';
  return '<span class="small mu">Shows after this user\'s next login<br>(or 🔑 New password now)</span>';
}
function pwForm() { return '<form data-form="mypw"><div class="row"><input name="old" type="password" placeholder="Current password" autocomplete="current-password" required><input name="new" type="password" placeholder="New password (8+)" minlength="8" maxlength="64" autocomplete="new-password" required><input name="new2" type="password" placeholder="Repeat new password" autocomplete="new-password" required><button class="pri">Change</button></div></form>'; }
FORM.mypw = function (f) { var d = fdata(f); if (d.new !== d.new2) return toast('The two new passwords do not match', true); api('/api/me/password', { old: d.old, new: d.new }).then(function (r) { if (ok(r, '✔ Password changed')) f.reset(); }); };

function vSetup() {
  $('app').innerHTML = '<div class="center panel"><h3>First start: create the super admin</h3><p class="mu small">This account manages all machines, serials, engineers, approvals and warranties. Choose a password (8+ characters) and remember it — it is not stored anywhere else.</p>' +
    '<form data-form="setup"><label>Name<input name="name" maxlength="40" required></label><label>Login ID<input name="login" maxlength="32" required autocomplete="username"></label>' +
    '<label>Password<input name="password" type="password" minlength="8" maxlength="64" required autocomplete="new-password"></label><label>Repeat password<input name="password2" type="password" required autocomplete="new-password"></label>' +
    '<button class="pri" style="width:100%">Create super admin</button></form></div>';
}
FORM.setup = function (f) { var d = fdata(f); if (d.password !== d.password2) return toast('The two passwords do not match', true); api('/api/setup', { name: d.name, login: d.login, password: d.password }).then(function (r) { if (ok(r, '✔ Super admin created')) boot(); }); };
function vLogin() {
  $('app').innerHTML = '<div class="center panel"><h3>Login</h3><p class="mu small">Super admin or service engineer — enter your Login ID and password.</p><form data-form="login"><label>Login ID<input name="login" maxlength="32" required autocomplete="username"></label>' +
    '<label>Password<input name="password" type="password" maxlength="64" required autocomplete="current-password"></label><button class="pri" style="width:100%">Login</button></form></div>';
}
FORM.login = function (f) { var d = fdata(f); api('/api/login', d).then(function (r) { if (ok(r)) { TAB = 'mach'; MS = null; ENG = null; B = { boards: [], pending: 0, companies: [], t: 0 }; boot(); } }); };
ACT.logout = function () { api('/api/logout', {}).then(function () { ME = null; MS = null; ENG = null; boot(); }); };

// ================= cards =================
function stTxt(b, t) {
  return b.color === 'green' ? '<span class="st-green">● Online</span>' : b.color === 'red' ? '<span class="st-red">● Offline · ' + ago(b.last_seen, t) + '</span>' :
    b.color === 'blue' ? '<span class="st-blue">● Token created — waiting for the board hello (internet)</span>' : '<span class="mu">● Stock' + (b.online ? ' (factory test, online)' : '') + '</span>';
}
function warrTxt(b) {
  if (!b.warranty_end) return b.machine_id ? '<span class="st-warn">🛡 Warranty: <b>not activated</b> (button on the machine page)</span>' : '<span class="mu">🛡 Warranty: after installation on a machine (via button)</span>';
  if (b.expired) return '<span class="st-red"><b>⛔ Warranty expired</b> ' + fd(b.warranty_end) + ' · START blocked</span>';
  return '<span class="' + (b.days_left <= 30 ? 'st-warn' : '') + '">🛡 until ' + fd(b.warranty_end) + ' · ' + b.days_left + ' days' + (b.days_left <= 30 ? ' ⚠' : '') + '</span>';
}
function cardH(b, t) {
  return '<div class="card c-' + b.color + (b.expired ? ' exp' : '') + '" data-act="open" data-s="' + esc(b.serial) + '"><div class="ct"><span class="dot"></span><b>' + esc(b.machine_name || 'Stock board') + '</b><span class="ser">' + esc(b.serial) + '</span></div>' +
    '<div class="cs">' + (b.company ? esc(b.company) + ' · ' + esc(b.machine_id) : 'Not assigned to a machine') + '</div>' +
    '<div class="cm">' + stTxt(b, t) + '<span>' + esc(b.state || '') + (b.count != null ? ' · ' + esc(b.count) : '') + '</span></div><div class="cw">' + warrTxt(b) + '</div>' +
    '<div class="cf"><span>' + (b.last_eng ? '👷 ' + esc(b.last_eng) + ' · ' + ago(b.last_eng_at, t) : '') + '</span>' + (b.pending ? '<span class="badge">' + b.pending + ' awaiting approval</span>' : '') + '</div></div>';
}
function chip(l, n, c) { return '<span class="chip ' + c + '">' + l + ': ' + n + '</span>'; }

// ================= super admin =================
function vAdmin() { $('app').innerHTML = '<div class="tabs" id="tabs"></div><div id="fbar"></div><div id="tabBody"></div>'; tabs(); showTab(); }
function engTabs() {      // 0.9.9: engineer jiski post me extra tick — apne tab
  var T = [['home', '🔑 Open machine']];
  if (canP('all')) T.push(['mach', '🏭 All machines']);
  if (canP('token')) T.push(['tok', '🎫 Machine token']);
  if (canP('boards')) T.push(['fact', '🏭 New boards' + (B.enroll ? ' (' + B.enroll + ')' : '') + (B.fault ? ' 🚨' + B.fault : '')]);
  T.push(['me', '⚙ My password']); return T;
}
function tabs() {
  var T = ME && ME.role !== 'admin' ? engTabs() : [['mach', '🏭 Machines'], ['tok', '🎫 Machine token'], ['set', '⚙ Change settings'], ['appr', '✅ Approvals' + (B.pending ? ' (' + B.pending + ')' : '')], ['fw', '⬆ Firmware (OTA)'], ['eng', '👥 Users'],
    ['fact', '🏭 New boards' + (B.enroll ? ' (' + B.enroll + ')' : '') + (B.fault ? ' 🚨' + B.fault : '')], ['lic', '🔐 Software licences' + (B.lic ? ' (' + B.lic + ')' : '')], ['log', '📜 Log'], ['me', '⚙ My password']];
  setHtml($('tabs'), T.map(function (x) { return '<button data-act="tab" data-t="' + x[0] + '" class="' + (TAB === x[0] ? 'on' : '') + '"' + (x[0] === 'fact' && B.fault ? ' style="color:#dc2626;border-color:#fecaca"' : '') + '>' + x[1] + '</button>'; }).join(''));
  faultBar();
}
// ---------- 0.5: factory self-test FAULT = laal patti + awaaz (board par buzzer bhi bajta hai) ----------
var FSEEN = {}, FACK = {}, FBEEP = 0, AC = null;
function beep() {
  if (localStorage.getItem('rfMute') === '1') return;
  try {
    AC = AC || new (window.AudioContext || window.webkitAudioContext)(); if (AC.state === 'suspended') AC.resume();
    [0, 0.35, 0.7].forEach(function (d) { var o = AC.createOscillator(), g = AC.createGain(); o.type = 'square'; o.frequency.value = 1800; g.gain.value = 0.08; o.connect(g); g.connect(AC.destination); o.start(AC.currentTime + d); o.stop(AC.currentTime + d + 0.18); });
  } catch (e) { /* browser ne awaaz roki — patti fir bhi dikhegi */ }
}
function faultBar() {
  var e = $('fbar'); if (!e) return; var ids = B.fault_ids || [], n = B.fault || 0, fresh = false, un = 0;
  ids.forEach(function (i) { if (!FSEEN[i]) { FSEEN[i] = 1; fresh = true; } if (!FACK[i]) un++; });
  Object.keys(FACK).forEach(function (i) { if (ids.indexOf(+i) < 0) { delete FACK[i]; delete FSEEN[i]; } });     // theek ho gaya = phir aaye to phir awaaz
  if (!n) { setHtml(e, ''); return; }
  if (un && (fresh || Date.now() - FBEEP > 60000)) { FBEEP = Date.now(); beep(); }
  var mute = localStorage.getItem('rfMute') === '1';
  setHtml(e, '<div class="fbar' + (un ? '' : ' ack') + '">🚨 FAULT on ' + n + ' new board(s) (self-test FAIL) — the board buzzer is sounding<span style="flex:1"></span>' +
    (TAB !== 'fact' ? '<button class="sm" data-act="tab" data-t="fact">🏭 View in New boards</button>' : '') + (un ? '<button class="sm" data-act="fack">✔ Acknowledge (silence)</button>' : '') +
    '<button class="sm" data-act="fmute">' + (mute ? '🔈 Sound on' : '🔇 Always mute') + '</button></div>');
}
function setHtml(e, h) { if (e && e._h !== h) { e._h = h; e.innerHTML = h; } }      // sirf badlav par likho (har 2 s button dobara na bane — click na chhoote)
ACT.fack = function () { (B.fault_ids || []).forEach(function (i) { FACK[i] = 1; }); faultBar(); };
ACT.fmute = function () { localStorage.setItem('rfMute', localStorage.getItem('rfMute') === '1' ? '0' : '1'); faultBar(); if (localStorage.getItem('rfMute') !== '1') beep(); };
ACT.tab = function (el) { TAB = el.dataset.t; TKSIG = ''; SETSIG = ''; tabs(); showTab(); };
ACT.gset = function (el) { SETS = el.dataset.s || ''; TAB = 'set'; SETSIG = ''; tabs(); showTab(); window.scrollTo(0, 0); };
function showTab() {
  var b = $('tabBody');
  if (TAB === 'home') { b.innerHTML = engHome(false); loadEngList(); return; }
  if (TAB === 'mach') {
    b.innerHTML = '<div class="chips" id="sum"></div><div class="row"><select id="fCo" data-chg="filter"><option value="">All companies</option></select>' +
      '<select id="fSt" data-chg="filter"><option value="">All statuses</option><option value="green">🟢 Online</option><option value="red">🔴 Offline</option><option value="blue">🔵 Token created, not online yet</option><option value="nowar">🛡 Warranty not activated</option><option value="soon">⚠ Expires within 30 days</option><option value="exp">⛔ Warranty expired</option></select>' +
      '<input id="fQ" data-inp="filter" placeholder="Search: machine / serial / company / engineer / MAC" style="flex:1;min-width:240px"></div><div class="grid" id="grid"><span class="mu">…</span></div>';
    loadBoards();
  } else if (TAB === 'tok') {
    b.innerHTML = '<div class="panel"><h3>🎫 Create machine token</h3><p class="mu small">As soon as a new board gets its first firmware, it appears below under <b>New boards</b>. Select the board serial here → enter company, machine ID and name → <b>a token is created and a card for that machine appears under Machines</b>. At the next board hello (≈15 s) the card turns 🟢. The warranty does <b>not</b> start automatically — once the board is installed on the machine, the engineer (with the token) or you press <b>🛡 Activate warranty</b> on the machine page (1 year from today).</p>' +
      '<form data-form="assign" id="tkForm"><div class="row"><select name="serial" id="tkSer" data-chg="tksel" required style="min-width:280px"><option value="">— Select board (serial) —</option></select>' +
      '<input name="company" list="coList" placeholder="Company" maxlength="60" required><input name="machine_id" placeholder="Machine ID (e.g. CNC07)" maxlength="20" required pattern="[A-Za-z0-9_\\-]{2,20}" title="2-20 characters: A-Z 0-9 _ - (no spaces)" style="text-transform:uppercase">' +
      '<input name="machine_name" placeholder="Machine name" maxlength="40"><button class="pri" id="tkBtn">🎫 Create token</button></div></form><datalist id="coList"></datalist>' +
      '<div class="small mu" id="tkHint">Machine ID: 2-20 characters, only A-Z 0-9 _ - (no spaces). Changing the machine ID or company = new token, the old one stops working immediately.</div><div id="tkOut"></div></div>' +
      '<div class="panel"><h3>⚪ New boards (stock) — not on any machine yet</h3><div id="tkStock"><span class="mu">…</span></div></div>' +
      '<div class="panel"><h3>All machine tokens</h3><input id="tkQ" data-inp="tokq" placeholder="Search: company / machine / serial / token" style="width:100%;max-width:420px"><div id="tkList" style="margin-top:8px"><span class="mu">…</span></div></div>';
    TKSIG = ''; loadBoards();
  } else if (TAB === 'set') {
    b.innerHTML = '<div class="panel"><h3>⚙ Change settings — on a machine</h3><p class="mu small">Select a machine → setting name + new value → <b>📤 Send changes</b>. A super admin change is approved directly and applied at the next board hello (≈15 s) — the record below then shows <b>✅ Applied on board</b> or <b>✖ Rejected by board</b>. Settings such as network / cloud / password cannot be changed here (use Studio at the machine).</p>' +
      '<div class="row"><select id="sSer" data-chg="ssel" style="min-width:340px"><option value="">— Select machine —</option></select><span style="flex:1"></span><button data-act="fetch" id="sFetch" style="display:none">⟳ Request full settings from board</button></div><div class="row small" id="sInfo"></div><div id="sBar"></div></div>' +
      '<div class="panel" id="sFormP" style="display:none"><h3>New setting</h3><form data-form="chg2"><div id="chgRows"></div><div class="row"><button type="button" data-act="addrow">+ Another setting</button></div>' +
      '<div class="row"><input name="note" placeholder="Why changed? (shown in the record)" maxlength="200" style="flex:1"><button class="pri">📤 Send changes</button></div></form>' +
      '<div class="small mu">Pick a setting from the list (Most used at the top — e.g. Daily target [target]), then enter the new value. Before sending, the portal asks you to confirm once.</div></div>' +
      '<div class="panel" id="sHistP" style="display:none"><h3>Changes on this machine</h3><div id="sHist"></div></div>';
    SD = null; SETSIG = ''; loadBoards();
  } else if (TAB === 'appr') {
    b.innerHTML = '<div class="panel"><h3>Engineer changes — approve</h3><p class="mu small">Approve = sent to the board at its next hello (≈15 s); once the board has applied it, the result (applied / FAIL) is shown here. Machines with an expired warranty do not receive changes.</p>' +
      '<label class="small"><input type="checkbox" id="apAll" data-chg="appr"> Also show old (decided) ones</label><div id="apList" style="margin-top:8px">…</div></div>' +
      '<div class="panel"><h3>⬆ Firmware update (OTA) — approve</h3><p class="mu small">Approve = the board downloads it when the machine is not RUNNING and no cycle is in progress (for 60 s). The board also verifies the signature itself.</p>' +
      '<label class="small"><input type="checkbox" id="otAll" data-chg="otall"> Also show old ones</label><div id="otList" style="margin-top:8px">…</div></div>' + FR_PANEL;
    loadChanges(); loadOta(); loadFwReq();
  } else if (TAB === 'fw') {
    b.innerHTML = '<div class="panel"><h3>⬆ Upload new firmware (cloud OTA)</h3><p class="small">Two kinds: <b>⚙ Universal</b> (U2.7+, <b>RECTROFIT_Universal.ino.bin</b> — in Studio: <b>firmware\\UNIVERSAL_RECTROFIT.ino.bin</b>, ~1.6 MB, not the bootloader / partitions / merged file) = OTA to machines. <b>🏭 Factory</b> (F1.1+, <b>RECTROFIT_Factory.ino.bin</b>) = only new boards in factory mode (before approval) update <b>themselves</b> from it — it never goes to a machine. The portal reads the version from inside the .bin.</p><p class="mu small"><b>1)</b> Compile with Studio / Arduino → <b>*.ino.bin</b> (not merged.bin). <b>2)</b> On your PC, drag that .bin onto <b>SIGN_FIRMWARE.bat</b> → a <b>.bin.rfsig</b> file is created next to it (the secret key stays only on your PC — never on the portal). <b>3)</b> Select both files here → Upload. The portal checks the signature and the board checks it again — code without a valid signature is never installed on a board.</p>' +
      '<form data-form="fwup"><div class="row"><label class="small">.bin <input type="file" name="bin" accept=".bin" required></label><label class="small">.rfsig <input type="file" name="sig" accept=".rfsig,.json" required></label></div>' +
      '<div class="row"><input name="note" placeholder="What is new? (engineers will see this too)" maxlength="200" style="flex:1"><button class="pri" id="fwBtn">⬆ Upload</button></div></form><div class="small" id="fwKey"></div>' +
      '<p class="small st-warn" style="margin-top:8px">🔒 Upload only <b>stores</b> the firmware on the portal — <b>no machine gets it</b> until you select the machines: Firmware list → <b>⬆ Send to machines…</b> (tick machines), or the machine page → ⬆ Firmware update. Only exception: a <b>new board you approve</b> in 🏭 New boards gets the newest Universal once (it is not on a machine yet).</p></div>' +
      FR_PANEL + '<div class="panel"><h3>Firmware list</h3><label class="small"><input type="checkbox" id="fwAll" data-chg="fwall"> Also show removed ones</label><div id="fwList" style="margin-top:8px">…</div></div>' +
      '<div class="panel" id="fwSend" style="display:none"></div>' +
      '<div class="panel"><h3>All OTA jobs (all machines)</h3><p class="mu small">To update machines by OTA: Firmware list → <b>⬆ Send to machines…</b> → tick the machines → Send. Or open one machine → <b>⬆ Firmware update</b> panel (or 🖥 Studio view → ⬆ OTA).</p><div id="otList">…</div></div>';
    FWSEL = null; loadFw(); loadOta(); loadFwReq();
  } else if (TAB === 'eng') {
    b.innerHTML = '<div class="panel"><h3>🏷 Step 1 — Posts</h3><p class="mu small">Create the posts (job titles) first, e.g. <b>IoT Manager</b>, <b>Field Engineer</b>, <b>Senior Service Engineer</b>. Each post has an access: <b>Service engineer</b> = opens a machine only with its machine token, changes / OTA wait for approval. <b>Super admin</b> = full access — only <b>one</b> super admin is allowed (you).</p>' +
      '<form data-form="padd" autocomplete="off" class="row"><input name="name" placeholder="Post name, e.g. Field Engineer" maxlength="40" required style="min-width:240px">' +
      '<label class="small"><b>Access</b> <select name="role" id="pRole" data-chg="prole" required><option value="eng">👷 Service engineer</option><option value="admin">🛡 Super admin</option></select></label><button class="pri">➕ Create post</button>' +
      '<div id="pTicks" style="flex-basis:100%"></div></form>' +
      '<div id="postList" style="margin-top:8px">…</div></div>' + ACCESS_PANEL +
      '<div class="panel"><h3>➕ Step 2 — Add a user</h3><p class="mu small">Choose the <b>post</b> — the access comes from the post. You set the Login ID and first password; the user can change it later under <b>My password</b>.</p>' +
      '<form data-form="uadd" autocomplete="off"><div class="row"><label class="small"><b>Post</b> <select name="post_id" id="uPost" data-chg="upost" required style="min-width:230px"><option value="">— choose post —</option></select></label>' +
      '<input name="name" id="uName" data-inp="uprev" placeholder="Name" maxlength="40" required><input name="login" placeholder="Login ID" maxlength="32" required autocomplete="off"><input name="phone" placeholder="Phone (WhatsApp)" maxlength="16">' +
      '<input name="password" type="password" placeholder="First password (8+)" minlength="8" maxlength="64" required autocomplete="new-password"></div>' +
      '<div class="row"><span class="small" id="uPrev"></span></div>' +
      '<div class="row"><button class="pri" id="uBtn">➕ Add user</button></div></form></div>' +
      '<div class="panel"><h3>👥 All users</h3><div id="engList">…</div></div>';
    loadEngs();
  } else if (TAB === 'fact') {
    b.innerHTML = '<div class="panel"><h3>🔍 Find a board (tracing) — MAC / serial / QR scan</h3><form data-form="trace" class="row"><input name="q" id="trQ" placeholder="MAC (2A:84:85:29:C2:C0) or serial (RF26-000005) — or scan the QR" maxlength="300" autocomplete="off" style="flex:1;min-width:300px;font-family:ui-monospace,Consolas,monospace"><button class="pri">Search</button></form>' +
      '<div class="small mu">Scan the label QR with a scanner (the scanner presses Enter by itself) — full board history: when it came from the factory, self-test, who approved it, which company / machine it is installed on, firmware, warranty, OTA, service notes. Service engineers can see the same in their login (view only).</div><div id="trOut"></div></div>' +
      '<div class="panel"><h3>🏭 New boards — approval via factory firmware</h3><p class="mu small"><b>1)</b> Flash the <b>FACTORY_RECTROFIT</b> firmware to the new board over USB (RECTROFIT Studio → <b>🏭 Factory Test Firmware</b> tab → <b>🏭 Flash Factory firmware</b>). <b>2)</b> Connect the board to LAN — it runs its self-test and appears here (every 10 s). <b>3)</b> Check the test → <b>✔ Approve</b> → a serial number is created and the board receives its key. <b>4)</b> The portal automatically sends the signed universal firmware by OTA. <b>5)</b> 🏷 Print the label (TSC) — the QR holds serial + MAC + IP.</p>' +
      '<label class="small"><input type="checkbox" id="enAll" data-chg="enall"> Also show old (decided) ones</label><div id="enFw" class="small" style="margin-top:6px"></div><div id="enList" style="margin-top:8px"><span class="mu">…</span></div></div>' +
      (ME.role !== 'admin' ? '' : '<div class="panel"><details><summary>🔑 Factory key (old method: register from Studio)</summary><p class="mu small">RECTROFIT Studio uses this key to register a board directly (without factory firmware). One board (MAC) = always the same serial.</p>' +
      '<div class="row"><span class="tok" id="fk">••••••••••••</span><button data-act="fkshow">Show</button><button class="bad" data-act="fknew">Create new key</button></div><div class="small mu" id="fkn"></div></details></div>');
    if (ME.role === 'admin') api('/api/admin/factory').then(function (r) { if (r.ok && $('fk')) { $('fk').dataset.k = r.key; $('fkn').textContent = 'Serials created so far: ' + r.serial_n + '.'; } });
    ENSIG = ''; loadEnroll(); setTimeout(function () { if ($('trQ')) $('trQ').focus(); }, 50);
  } else if (TAB === 'lic') {
    b.innerHTML = '<div id="licBody"><div class="panel">…</div></div>'; LICSIG = ''; loadLic();
    clearInterval(LICT); LICT = setInterval(function () { if (TAB !== 'lic' || !$('licBody')) return clearInterval(LICT); loadLic(); }, 8000);
  } else if (TAB === 'log') {
    b.innerHTML = '<div class="panel"><h3>Log (last 300)</h3><div id="logList">…</div></div>';
    api('/api/admin/log').then(function (r) { if (r.ok) $('logList').innerHTML = logTable(r.list, true); });
  } else if (TAB === 'me') { b.innerHTML = '<div class="panel" style="max-width:640px"><h3>My password</h3>' + pwForm() + '</div>'; }
}
// ---------- 0.9.9.5: Software licences — PC program (Itsybizz Hardness Tester) ka activation ----------
var LICT = 0, LICSIG = '';
function loadLic() {
  api('/api/admin/lic').then(function (r) {
    if (!r.ok || TAB !== 'lic' || !$('licBody')) return;
    var sig = JSON.stringify([r.key, r.list.map(function (x) { return [x.id, x.status, x.seen, x.pc, x.ping, JSON.stringify(x.stats || {}), x.mname, x.mid]; }), (r.keys || []).map(function (x) { return [x.id, x.used, x.st]; })]);
    if (sig === LICSIG) return;
    if (document.activeElement && /^lic(Req|Pc|Kpc)$/.test(document.activeElement.id || '')) return;      // likhte waqt form dobara na bane
    LICSIG = sig; paintLic(r);
  });
}
function licCode(x) { return '<span class="tok" style="font-size:11px;padding:2px 6px;letter-spacing:0;word-break:break-all;display:inline-block;max-width:420px">' + esc(x.code) + '</span> <button class="sm" data-act="liccopy" data-c="' + esc(x.code) + '">Copy</button>'; }
function paintLic(r) {
  var pend = r.list.filter(function (x) { return x.status === 'pending'; }), rest = r.list.filter(function (x) { return x.status !== 'pending'; });
  var h = '';
  if (!r.key) h += '<div class="panel" style="border-color:#fecaca"><b style="color:#dc2626">⚠ The licence key is not set on this portal.</b><div class="small mu">Codes cannot be made until the server has the secret <b>RF_LIC_KEY</b> ' +
    '(Render dashboard → Environment). It is the content of <b>private_key.txt</b> from the owner licence tool. Requests still arrive and wait here.</div></div>';
  h += '<div class="panel"><h3>⏳ Waiting for approval (' + pend.length + ')</h3><p class="mu small">A PC where someone typed a <b>licence number</b> (or pressed "Request activation online") appears here. ' +
    'Check with the customer that the code on their screen is the same, then approve — the program on that PC activates itself within a few seconds.</p>';
  h += pend.length ? '<table><tr><th>Request code</th><th>PC name</th><th>Program</th><th>From IP</th><th>Asked</th><th>Last seen</th><th></th></tr>' + pend.map(function (x) {
    return '<tr><td><span class="tok" style="font-size:13px;padding:2px 8px;letter-spacing:1px;white-space:nowrap">' + esc(x.req) + '</span></td><td>' + esc(x.pc || '-') + (x.note ? '<div class="small mu">' + esc(x.note) + '</div>' : '') + '</td><td>' + esc(x.app + (x.ver ? ' ' + x.ver : '')) + '</td><td>' + esc(x.ip || '-') + '</td><td>' + ago(x.at, r.t) + '</td><td>' + ago(x.seen, r.t) +
      '</td><td><button class="ok sm" data-act="licok" data-id="' + x.id + '"' + (r.key ? '' : ' disabled') + '>Approve</button> <button class="bad sm" data-act="licno" data-id="' + x.id + '">Reject</button></td></tr>';
  }).join('') + '</table>' : '<div class="mu">No request is waiting.</div>';
  var keys = r.keys || [];
  h += '</div><div class="panel"><h3>🎫 New licence number</h3><p class="mu small">Type only the <b>PC / customer name</b> — the licence number is made automatically. Give that number to the customer; ' +
    'they type it in the "Activation required" window (the PC needs internet). The request then appears above in <b>Waiting for approval</b> — the PC activates only after you press <b>Approve</b>. <b>One number works on one PC only.</b></p>' +
    '<div class="row"><input id="licKpc" placeholder="PC / customer name" style="width:300px" maxlength="40"><button class="pri" data-act="lickey"' + (r.key ? '' : ' disabled') + '>Generate licence number</button></div>' +
    '<div id="licKout" style="margin-top:8px"></div>' +
    (keys.length ? '<table style="margin-top:10px"><tr><th>Licence number</th><th>PC name</th><th>Status</th><th>Made</th><th></th></tr>' + keys.map(function (x) {
      return '<tr><td><span class="tok" style="font-size:13px;padding:2px 8px;white-space:nowrap">' + esc(x.key) + '</span> <button class="sm" data-act="liccopy" data-c="' + esc(x.key) + '">Copy</button></td><td>' + esc(x.pc) + '</td><td>' +
        (x.used ? (x.st === 'approved' ? '<b style="color:#16a34a">Activated</b>' : x.st === 'pending' ? '<b style="color:#2563eb">Waiting for your approval</b>' : x.st === 'rejected' ? '<b style="color:#dc2626">Rejected</b>' : '<b style="color:#64748b">Entry removed</b>') +
          ' <span class="small mu">' + ago(x.used_at, r.t) + ' · ' + esc(x.req) + (x.used_pc ? ' · ' + esc(x.used_pc) : '') + '</span>' : '<b style="color:#d97706">Not used yet</b>') +
        '</td><td>' + ago(x.at, r.t) + '</td><td><button class="bad sm" data-act="lickdel" data-id="' + x.id + '" data-u="' + (x.used ? 1 : 0) + '" data-q="' + esc(x.key) + '">Remove</button></td></tr>';
    }).join('') + '</table>' : '') +
    '<details style="margin-top:12px"><summary class="small mu" style="cursor:pointer">PC without internet — make a code from its request code</summary>' +
    '<p class="mu small">The customer reads the request code from the "Activation required" window; you type it here and send the activation code back (WhatsApp / mail).</p>' +
    '<div class="row"><input id="licReq" placeholder="ABCD-EFGH-IJKL-MNOP" style="width:230px;text-transform:uppercase" maxlength="24"><input id="licPc" placeholder="Customer / PC name (for your list)" style="width:260px" maxlength="40">' +
    '<button data-act="licmake"' + (r.key ? '' : ' disabled') + '>Make activation code</button></div><div id="licOut" style="margin-top:8px"></div></details></div>';
  h += '<div class="panel"><h3>📋 All PCs (' + rest.length + ')</h3>' + (rest.length ? '<table><tr><th>Request code</th><th>PC name</th><th>Status</th><th>Machine · today</th><th>By</th><th>When</th><th>Last seen</th><th>Activation code</th><th></th></tr>' + rest.map(function (x) {
    var st = x.stats || {}, live = x.ping && r.t - x.ping < 150, today = new Date(r.t * 1000).toISOString().slice(0, 10), now = st.day === today || (live && !st.day);
    var mac = (x.ping ? '<span style="color:' + (live ? '#16a34a' : '#94a3b8') + '">●</span> ' + (live ? '<b>Running</b>' : 'Off') + (x.mname || x.mid ? ' · ' + esc(x.mname || '-') + (x.mid ? ' (' + esc(x.mid) + ')' : '') : '') +
      '<div class="small mu">' + (now ? 'Today: <b>' + (st.n || 0) + '</b> tests · <span style="color:#16a34a">OK ' + (st.ok || 0) + '</span> · <span style="color:#dc2626">NG ' + (st.ng || 0) + '</span>' +
        (st.last ? ' · last ' + st.last + ' ' + esc(st.unit || '') + (st.lst && st.lst !== '---' ? ' ' + esc(st.lst) : '') : '') : 'No test today') + '</div>' : '<span class="mu small">no report yet</span>');
    return '<tr><td><span class="tok" style="font-size:13px;padding:2px 8px;letter-spacing:1px;white-space:nowrap">' + esc(x.req) + '</span></td><td>' + esc(x.pc || '-') + '</td><td>' + (x.status === 'approved' ? '<b style="color:#16a34a">Activated</b>' : x.status === 'blocked' ? '<b style="color:#dc2626">Blocked</b>' : '<b style="color:#dc2626">Rejected</b>') + '</td><td>' + mac + '</td><td class="small">' + esc(x.by) +
      '</td><td>' + ago(x.dec_at, r.t) + '</td><td>' + ago(x.seen, r.t) + '</td><td>' + (x.code ? licCode(x) : '-') + '</td><td>' + (x.status === 'rejected' ? '<button class="ok sm" data-act="licok" data-id="' + x.id + '"' + (r.key ? '' : ' disabled') + '>Approve</button> ' : '') +
      (x.status === 'blocked' ? '<button class="ok sm" data-act="licok" data-id="' + x.id + '"' + (r.key ? '' : ' disabled') + '>Unblock</button> ' : '') +
      (x.status === 'approved' ? '<button class="bad sm" data-act="licblock" data-id="' + x.id + '" data-q="' + esc(x.pc || x.req) + '">Block</button> ' : '') +
      '<button class="bad sm" data-act="licdel" data-id="' + x.id + '" data-q="' + esc(x.req) + '">Remove</button></td></tr>';
  }).join('') + '</table><p class="mu small">An activation code works only on the one PC it was made for. <b>Block</b> switches the program off on that PC within about a minute (the PC must have internet; a PC that is kept offline goes on working). <b>Unblock</b> lets it activate again. "Remove" only clears this list entry — a PC that is already activated keeps working.</p>' : '<div class="mu">No PC yet.</div>') + '</div>';
  $('licBody').innerHTML = h;
}
ACT.licok = function (el) { api('/api/admin/lic_decide', { id: +el.dataset.id, ok: true }).then(function (r) { if (ok(r, 'Approved — that PC activates itself within a few seconds')) { LICSIG = ''; loadLic(); loadBoards(); } }); };
ACT.licno = function (el) { if (!confirm('Reject this activation request?')) return; api('/api/admin/lic_decide', { id: +el.dataset.id, ok: false }).then(function (r) { if (ok(r, 'Rejected')) { LICSIG = ''; loadLic(); loadBoards(); } }); };
ACT.licblock = function (el) { if (!confirm('Block ' + el.dataset.q + '?\nThe program on that PC stops within about a minute and asks for activation again.')) return; api('/api/admin/lic_decide', { id: +el.dataset.id, block: true }).then(function (r) { if (ok(r, 'Blocked — the program on that PC stops within about a minute')) { LICSIG = ''; loadLic(); loadBoards(); } }); };
ACT.licdel = function (el) { if (!confirm('Remove ' + el.dataset.q + ' from the list?')) return; api('/api/admin/lic_del', { id: +el.dataset.id }).then(function (r) { if (ok(r, 'Removed')) { LICSIG = ''; loadLic(); loadBoards(); } }); };
ACT.licmake = function () {
  api('/api/admin/lic_make', { req: $('licReq').value, pc: $('licPc').value }).then(function (r) {
    if (!ok(r, 'Activation code made')) return;
    var out = '<div class="small mu">Activation code for <b>' + esc(r.lic.req) + '</b>:</div>' + licCode(r.lic);
    LICSIG = ''; if (document.activeElement) document.activeElement.blur(); api('/api/admin/lic').then(function (l) { if (l.ok && $('licBody')) { paintLic(l); if ($('licOut')) { $('licOut').innerHTML = out; $('licOut').parentNode.open = true; } } });
  });
};
ACT.lickey = function () {
  api('/api/admin/lic_key_new', { pc: $('licKpc').value }).then(function (r) {
    if (!ok(r, 'Licence number made')) return;
    var out = '<div class="small mu">Licence number for <b>' + esc(r.key.pc) + '</b> — give this to the customer:</div><span class="tok">' + esc(r.key.key) + '</span> <button data-act="liccopy" data-c="' + esc(r.key.key) + '">Copy</button>';
    LICSIG = ''; if (document.activeElement) document.activeElement.blur(); api('/api/admin/lic').then(function (l) { if (l.ok && $('licBody')) { paintLic(l); if ($('licKout')) $('licKout').innerHTML = out; } });
  });
};
ACT.lickdel = function (el) {
  if (!confirm(el.dataset.u === '1' ? 'Remove ' + el.dataset.q + ' from the list? The PC that used it keeps working.' : 'Remove ' + el.dataset.q + '? It was never used and will stop working.')) return;
  api('/api/admin/lic_key_del', { id: +el.dataset.id }).then(function (r) { if (ok(r, 'Removed')) { LICSIG = ''; loadLic(); } });
};
ACT.liccopy = function (el) {
  var c = el.dataset.c;
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(c).then(function () { toast('Copied'); }, function () { prompt('Copy the code:', c); });
  else prompt('Copy the code:', c);
};

function loadBoards() { api('/api/admin/boards').then(function (r) { if (!r.ok) return; B = r; tabs(); if (MS) return; if (TAB === 'mach' && $('grid')) paintBoards(); else if (TAB === 'tok' && $('tkList')) paintTok(); else if (TAB === 'set' && $('sSer')) paintSetSel(); }); }
CHG.filter = function () { paintBoards(); };
function paintBoards() {      // Machines = sirf wo board jinka token bana (machine card); stock board "🎫 Machine token" tab me
  var co = $('fCo'), cur = co.value, L = B.boards.filter(function (b) { return b.machine_id; }), nStock = B.boards.length - L.length, n = { green: 0, red: 0, blue: 0, grey: 0, exp: 0, soon: 0, nowar: 0 };
  co.innerHTML = '<option value="">All companies</option>' + B.companies.map(function (c) { return '<option>' + esc(c) + '</option>'; }).join(''); co.value = cur;
  L.forEach(function (b) { n[b.color]++; if (b.expired) n.exp++; else if (b.days_left != null && b.days_left <= 30) n.soon++; if (!b.warranty_end) n.nowar++; });
  $('sum').innerHTML = chip('Total machines', L.length, '') + chip('🟢 Online', n.green, 'st-green') + chip('🔴 Offline', n.red, 'st-red') + chip('🔵 Install pending', n.blue, 'st-blue') + chip('🛡 Warranty not activated', n.nowar, n.nowar ? 'st-warn' : '') + chip('⚠ Expires within 30 days', n.soon, 'st-warn') + chip('⛔ Expired', n.exp, 'st-red') +
    (canP('token') ? '<span class="chip mu" data-act="tab" data-t="tok" style="cursor:pointer" title="Give new boards a machine + token">⚪ New boards: ' + nStock + ' → 🎫 Token</span>' : '') +
    (ME.role !== 'admin' ? '<span class="chip mu">👁 View only — to make changes, open the machine with its token (🔑 Open machine)</span>' : '');
  var q = $('fQ').value.trim().toLowerCase(), st = $('fSt').value, c = co.value;
  var F = L.filter(function (b) {
    if (c && b.company !== c) return false;
    if (st === 'exp') { if (!b.expired) return false; } else if (st === 'nowar') { if (b.warranty_end) return false; } else if (st === 'soon') { if (b.expired || b.days_left == null || b.days_left > 30) return false; } else if (st && b.color !== st) return false;
    return !q || [b.machine_name, b.machine_id, b.serial, b.company, b.last_eng, b.mac].join(' ').toLowerCase().indexOf(q) >= 0;
  });
  $('grid').innerHTML = F.length ? F.map(function (b) { return cardH(b, B.t); }).join('') : '<div class="mu" style="grid-column:1/-1">' + (L.length ? 'No machine matches this filter' : 'No machines yet. In the <b>🎫 Machine token</b> tab above, select a board (serial) and enter company + machine ID → a token is created and the card appears here.') + '</div>';
}

// ================= 🎫 machine token (header tab) =================
function onTxt(b) { return b.online ? '<span class="st-green">● Online</span>' : b.last_seen ? '<span class="mu">● ' + ago(b.last_seen, B.t) + '</span>' : '<span class="mu">● never</span>'; }
function paintTok() {
  var stock = B.boards.filter(function (b) { return !b.machine_id; }), mach = B.boards.filter(function (b) { return b.machine_id; });
  var sel = $('tkSer'), sig = B.boards.map(function (b) { return b.serial + b.machine_id + b.company + b.online; }).join('|');
  if (sel && sig !== TKSIG && document.activeElement !== sel) {
    TKSIG = sig; var cur = sel.value;
    sel.innerHTML = '<option value="">— Select board (serial) —</option>' +
      (stock.length ? '<optgroup label="New boards (stock)">' + stock.map(function (b) { return '<option value="' + esc(b.serial) + '">' + esc(b.serial) + ' · ' + (b.online ? 'online' : 'offline') + ' · ' + esc(b.mac || '') + '</option>'; }).join('') + '</optgroup>' : '') +
      (mach.length ? '<optgroup label="Change machine (token exists)">' + mach.map(function (b) { return '<option value="' + esc(b.serial) + '">' + esc(b.serial) + ' · ' + esc(b.company) + ' · ' + esc(b.machine_id) + '</option>'; }).join('') + '</optgroup>' : '');
    sel.value = cur; if (sel.value !== cur) tkSel();
    $('coList').innerHTML = B.companies.map(function (x) { return '<option value="' + esc(x) + '">'; }).join('');
  }
  $('tkStock').innerHTML = stock.length ? '<table><tr><th>Serial</th><th>MAC</th><th>Firmware</th><th>Status</th><th>Register</th><th></th></tr>' + stock.map(function (b) {
    return '<tr><td class="mono"><b>' + esc(b.serial) + '</b></td><td class="mono small">' + esc(b.mac || '') + '</td><td>' + esc(b.fw || '') + '</td><td>' + onTxt(b) + (b.state ? ' <span class="small mu">' + esc(b.state) + (b.count != null ? ' · ' + esc(b.count) : '') + '</span>' : '') + '</td>' +
      '<td class="small">' + fdt(b.created) + '</td><td><button class="pri sm" data-act="tkpick" data-s="' + esc(b.serial) + '">🎫 Create token</button></td></tr>';
  }).join('') + '</table>' : '<p class="mu">No new boards. Flash the first firmware to a new board with RECTROFIT Studio and register it to the cloud from card 11 — it will appear here.</p>';
  var q = ($('tkQ').value || '').trim().toLowerCase(), F = mach.filter(function (b) { return !q || [b.company, b.machine_id, b.machine_name, b.serial, b.token].join(' ').toLowerCase().indexOf(q) >= 0; });
  $('tkList').innerHTML = mach.length ? (F.length ? '<table><tr><th>Company</th><th>Machine</th><th>Serial</th><th>Status</th><th>Warranty</th><th>Token</th><th></th></tr>' + F.map(function (b) {
    return '<tr><td>' + esc(b.company) + '</td><td><b>' + esc(b.machine_id) + '</b><div class="small mu">' + esc(b.machine_name) + '</div></td><td class="mono small">' + esc(b.serial) + '</td><td class="small">' + stTxt(b, B.t) + '</td><td class="small">' + warrTxt(b) + '</td>' +
      '<td class="mono"><b>' + esc(b.token) + '</b></td><td style="white-space:nowrap"><button class="sm" data-act="copy" data-tok="' + esc(b.token) + '">📋 Copy</button> <button class="sm" data-act="tkpick" data-s="' + esc(b.serial) + '">✎ Edit</button> <button class="sm" data-act="gset" data-s="' + esc(b.serial) + '">⚙ Settings</button> ' +
      '<button class="sm bad" data-act="toknew" data-s="' + esc(b.serial) + '">New token</button> <button class="sm" data-act="open" data-s="' + esc(b.serial) + '">Open</button> ' +
      '<button class="sm bad" data-act="tokdel" data-s="' + esc(b.serial) + '" title="Remove this machine — the board goes back to New boards (stock)">🗑 Remove token</button></td></tr>';
  }).join('') + '</table>' : '<p class="mu">No results for this search.</p>') : '<p class="mu">No tokens created yet.</p>';
}
CHG.tokq = function () { paintTok(); };
function tkSel() {      // board chuna: pehle se machine ho to uski value bhar do (badlo), naya ho to khali
  var s = $('tkSer').value, b = B.boards.filter(function (x) { return x.serial === s; })[0], f = $('tkForm');
  if (b && b.machine_id) { f.company.value = b.company; f.machine_id.value = b.machine_id; f.machine_name.value = b.machine_name; }
  else if (f.dataset.fill) { f.company.value = ''; f.machine_id.value = ''; f.machine_name.value = ''; }
  f.dataset.fill = b && b.machine_id ? '1' : '';
  $('tkBtn').textContent = b && b.machine_id ? '💾 Update machine' : '🎫 Create token';
}
CHG.tksel = tkSel;
ACT.tkpick = function (el) {
  var sel = $('tkSer'); sel.value = el.dataset.s; if (sel.value !== el.dataset.s) { TKSIG = ''; paintTok(); sel.value = el.dataset.s; }
  tkSel(); $('tkForm').scrollIntoView({ behavior: 'smooth', block: 'center' }); ($('tkForm').company.value ? $('tkForm').machine_id : $('tkForm').company).focus();
};
// ================= ⚙ setting badlo (header tab) =================
function paintSetSel() {
  var L = B.boards.filter(function (b) { return b.machine_id; }), sel = $('sSer');
  var sig = L.map(function (b) { return b.serial + b.company + b.machine_id + b.machine_name + b.online + b.expired; }).join('|');
  if (sig !== SETSIG && document.activeElement !== sel) {
    SETSIG = sig;
    sel.innerHTML = '<option value="">— Select machine —</option>' + L.map(function (b) {
      return '<option value="' + esc(b.serial) + '">' + esc(b.company + ' · ' + b.machine_id + ' (' + (b.machine_name || b.machine_id) + ') · ' + (b.expired ? 'warranty expired' : b.online ? 'online' : 'offline') + ' · ' + b.serial) + '</option>';
    }).join('');
    if (!SETS && L.length === 1) SETS = L[0].serial;      // ek hi machine ho to khud chun lo
    sel.value = SETS; if (sel.value !== SETS) { SETS = ''; SD = null; }
  }
  if (!L.length) { $('sInfo').innerHTML = '<span class="mu">No machines yet — first create a token in the 🎫 Machine token tab.</span>'; showSet(); return; }
  if (SETS) loadSet(); else showSet();
}
function showSet() { var on = !!SETS; $('sFormP').style.display = on ? '' : 'none'; $('sHistP').style.display = on ? '' : 'none'; if (!on) { $('sFetch').style.display = 'none'; $('sBar').innerHTML = ''; if (B.boards.some(function (b) { return b.machine_id; })) $('sInfo').innerHTML = '<span class="mu">Select a machine above.</span>'; } }
CHG.ssel = function (el) { SETS = el.value; SD = null; $('chgRows').innerHTML = ''; showSet(); if (SETS) loadSet(); };
function loadSet() {
  var s = SETS;
  api('/api/machine?serial=' + encodeURIComponent(s)).then(function (r) {
    if (SETS !== s || TAB !== 'set' || MS || !$('sSer')) return;
    if (!r.ok) return toast('✖ ' + r.err, true);
    var prev = SD; SD = r; paintSet(!prev, prev);
  });
}
function paintSet(first, prev) {
  var d = SD, c = d.card, cfg = d.cfg || {};
  showSet(); $('sFormP').style.display = d.locked ? 'none' : '';
  $('sInfo').innerHTML = '<b>' + esc(c.machine_name || c.machine_id) + '</b><span>' + esc(c.company) + ' · ' + esc(c.machine_id) + '</span><span>' + stTxt(c, d.t) + '</span><span>' + warrTxt(c) + '</span>' +
    (d.cfg_at ? '<span class="mu">Board settings received ' + ago(d.cfg_at, d.t) + '</span>' : '');
  var fb = $('sFetch'); fb.style.display = d.locked ? 'none' : ''; fb.dataset.s = c.serial; fb.textContent = d.want_cfg ? '⟳ Settings requested — they arrive at the next hello' : '⟳ Request full settings from board';
  $('sBar').innerHTML = d.locked ? '<div class="lockbar">⛔ Warranty expired — changes blocked. First open the card in 🏭 Machines and renew.</div>' :
    (!d.cfg_at ? '<div class="warnbar">Board settings have not reached the portal yet — press <b>⟳ Request full settings from board</b> above (≈15 s). Then the setting names and current values are shown.</div>' : '');
  if (first || !prev || cfgNew(prev, d)) refreshKeyOpts(cfg);
  if (!$('chgRows').children.length) addRow();
  $('sHist').innerHTML = histH(d.changes, true);
}
FORM.chg2 = function (f) { if (!SETS) return toast('Select a machine first', true); sendChg(f, SETS, loadSet); };

FORM.assign = function (f) {
  var d = fdata(f); if (!d.serial) return toast('Select a board (serial) first', true);
  d.machine_id = d.machine_id.trim().toUpperCase(); d.company = d.company.trim(); d.machine_name = d.machine_name.trim();
  api('/api/admin/assign', d).then(function (r) {
    if (!ok(r, '✔ Token created: ' + r.token)) return;
    $('tkOut').innerHTML = '<div class="panel c-blue" style="margin:10px 0 0;border-left:6px solid var(--brand)"><div><b>✔ ' + esc(d.company) + ' · ' + esc(d.machine_id) + '</b> (' + esc(d.machine_name || d.machine_id) + ') — board <span class="mono">' + esc(d.serial) + '</span></div>' +
      '<div class="row"><span class="tok">' + esc(r.token) + '</span><button data-act="copy" data-tok="' + esc(r.token) + '">📋 Copy</button></div>' +
      '<div class="small mu">Give this token to the engineer (only with login + token can they view / change this machine). The card is now in 🏭 Machines — 🟢 at the next board hello (≈15 s). Once the board is installed on the machine, press <b>🛡 Activate warranty</b> (machine page) — it does not start automatically.</div></div>';
    f.reset(); f.dataset.fill = ''; $('tkBtn').textContent = '🎫 Create token'; TKSIG = ''; loadBoards();
  });
};
ACT.fkshow = function () { var e = $('fk'); e.textContent = e.dataset.k || '—'; };
ACT.fknew = function () { if (!confirm('Create a new factory key? Studio installations with the old key cannot register new boards until the new key is entered.')) return; api('/api/admin/factory_new', {}).then(function (r) { if (ok(r, '✔ New factory key created')) { $('fk').dataset.k = r.key; $('fk').textContent = r.key; } }); };

// ================= 0.4: naye board (factory firmware) — approval + tracing + QR label =================
var TN = { flash: 'Flash (16 MB)', psram: 'PSRAM (8 MB)', ota: 'OTA partition', fs: 'File system', nvs: 'Settings memory (NVS)', tca: 'DO chip (TCA9554)', rtc: 'Clock (RTC)', ads: 'ADC (pressure)', temp: 'Chip temperature',
  cpu: 'Processor', heap: 'RAM', eth: 'LAN', rst: 'Last reset', di: 'DI (8 inputs)', usb: 'USB lock (eFuse)', aota: 'Arduino OTA / web upload', portal: 'Portal link', io: 'I/O test (jig)' };
// 0.8: FAIL ho to kya karein (seedhi baat)
var TFIX = { flash: 'Wrong / faulty flash chip — the board cannot run Universal. Replace the board.', psram: 'PSRAM missing or failed the memory test — replace the board.',
  ota: 'Wrong partition table — flash the FACTORY firmware again with Studio (🏭 tab).', fs: 'File system broken — flash the FACTORY firmware again with Erase ticked.',
  nvs: 'Settings memory broken — flash the FACTORY firmware again with Erase ticked; if it stays FAIL replace the board.',
  tca: 'DO chip does not answer — the 8 outputs will not work. Check the board / replace it.', rtc: 'Clock chip faulty or not running — date / shift reports will be wrong. Check the RTC.',
  temp: 'Chip is too hot — check the cabinet / supply.', heap: 'Very little free RAM — flash the FACTORY firmware again.', eth: 'LAN down — check the cable / switch.',
  usb: 'USB lock could not be burned — do not ship this board; contact ITSYBIZZ.', portal: 'Portal not reached — check the portal URL / PC.',
  io: 'A DO or DI does not switch — see the I/O test boxes below: check that channel\'s jig wire and run the I/O test again. Still FAIL = the board is faulty, do not ship.' };
var ENST = { pending: ['🟡 Awaiting approval', 'st-warn'], approved: ['🔵 Approved — sending key to board', 'st-blue'], done: ['🟢 Serial + key received', 'st-green'], rejected: ['🔴 Rejected', 'st-red'] };
var HWSKIP = { eth: 1, portal: 1, usb: 1, di: 1, rst: 1, ads: 1, cpu: 1, aota: 1 };      // server.py HW_SKIP jaisa
function hwFails(T) { return (T || []).filter(function (x) { return x.ok === 0 && !HWSKIP[x.n]; }); }
function testChips(T) {
  if (!T || !T.length) return '<span class="mu small">No self-test received yet</span>';
  var n = [0, 0, 0, 0]; T.forEach(function (x) { n[x.ok in { 0: 1, 1: 1, 2: 1, 3: 1 } ? x.ok : 0]++; });
  var hw = hwFails(T).length;
  return '<div class="hbox"><div class="hsum"><span>Board health:</span>' + (hw ? '<span class="st-red">✖ ' + hw + ' hardware FAULT — do not ship</span>' : '<span class="st-green">✔ Hardware all OK</span>') +
    '<span class="mu" style="font-weight:600">' + n[1] + ' OK' + (n[0] ? ' · <span class="st-red">' + n[0] + ' FAIL</span>' : '') + (n[2] ? ' · <span class="st-warn">' + n[2] + ' check</span>' : '') + (n[3] ? ' · ' + n[3] + ' info' : '') + '</span></div><div class="hgrid">' +
    T.map(function (x) {
      var c = x.ok === 1 ? 'o' : x.ok === 0 ? 'f' : x.ok === 2 ? 'w' : '', s = x.ok === 1 ? '✔' : x.ok === 0 ? '✖' : x.ok === 2 ? '⚠' : 'ℹ';
      return '<div class="hrow ' + c + '" title="' + esc((TN[x.n] || x.n) + ': ' + (x.v || '')) + '"><b>' + s + '</b><span class="hn">' + esc(TN[x.n] || x.n) + '</span><span class="hv">' + esc(x.v || '') + '</span></div>' +
        (x.ok === 0 && (x.fix || TFIX[x.n]) ? '<div class="hfix">➜ ' + esc(x.fix || TFIX[x.n]) + '</div>' : '');
    }).join('') + '</div></div>';
}
function ioRow(e) {      // 0.9.2: I/O test row = portal ka record (board restart ke baad bhi wahi)
  var io = ioStale(e) ? null : e.io;
  if (!io) return e.io_fw && e.status === 'pending' ? { n: 'io', ok: 3, v: 'not run yet - Run I/O test (jig)' } : null;
  return { n: 'io', ok: io.st === 'pass' ? 1 : io.st === 'nojig' || io.st === 'dion' ? 2 : 0, v: io.v || io.st, fix: ioOldTca(io) ? IO_TCA_FIX : '' };
}
// F1.5 ki kami: pehle wale firmware (Waveshare demo) ne DO chip OUTPUT par chhoda -> F1.5 test rok deta hai. Board kharab NAHI. F1.6 khud theek karta hai.
function ioOldTca(io) { return !!io && io.st === 'err' && /not all inputs/.test(io.v || ''); }
function ioStale(e) { return ioOldTca(e.io) && e.fw !== 'F1.5'; }      // board ab F1.6+ par: purana F1.5 wala ERROR bekaar (test dobara chalao)
var IO_TCA_FIX = 'Not a board fault: the earlier (Waveshare demo) firmware left the DO chip pins as outputs and FACTORY F1.5 stops there. Fix: upload FACTORY F1.6 (.bin + .rfsig) in ⬆ Firmware — the board updates itself (≈1 min) — or remove ALL power from the board for 5 s; then ▶ Run I/O test again.';
function enTests(e) {      // 0.8: self-test approve se pehle ka; USB lock baad me jala -> "usb" row taaza haal se
  var has = false, T = (e.tests || []).map(function (x) {
    if (x.n === 'io') { has = true; return ioRow(e) || x; }
    if (x.n !== 'usb') return x;
    if (e.usblock === 1) return { n: 'usb', ok: 1, v: 'LOCKED - USB flash / read / erase blocked' };
    if (e.usblock === 2) return { n: 'usb', ok: 2, v: 'PARTIAL' + (e.lockerr ? ' - ' + e.lockerr : '') };
    if (e.lockerr) return { n: 'usb', ok: 2, v: 'open - ' + e.lockerr };
    return x;
  });
  if (!has && e.io) T.push(ioRow(e));
  return T;
}
// 0.9.2: I/O jig test — 8 khaane (DO1->DI1 ... DO8->DI8) + chalane ka button
var IOW = { P: 'OK', N: 'no DI', S: 'short', W: 'wrong DI', K: 'DI stays ON', U: 'flicker', E: 'DO chip error', '-': 'not tested' };
function ioDis(m) { var a = []; for (var i = 0; i < 8; i++) if ((m >> i) & 1) a.push('DI' + (i + 1)); return a.join('+'); }
function ioBox(e) {
  var io = ioStale(e) ? null : e.io, pend = e.status === 'pending', fwok = e.io_fw || !!io;
  if (!pend && !io) return '';
  var run = pend && e.io_fw && e.online && !e.io_wait;
  var s = !fwok ? '<span class="mu">Factory firmware ' + esc(e.fw || '?') + ' has no I/O test — upload FACTORY F1.6 in the ⬆ Firmware tab, the board updates itself (≈1 min)</span>' :
    !io ? '<span class="st-warn">⚠ Not run yet</span>' :
    io.st === 'pass' ? '<span class="st-green">✔ PASS — all 8 DO and 8 DI switch correctly</span>' :
    io.st === 'nojig' ? '<span class="st-warn">⚠ No DI came ON for any DO — is the jig connected and the 24 V on?</span>' :
    io.st === 'dion' ? '<span class="st-warn">⚠ Not run: ' + esc(io.v) + ' — remove sensors / check the jig, then run again</span>' :
    '<span class="st-red">✖ ' + (io.st === 'err' ? 'ERROR' : 'FAIL') + ' — ' + esc(io.v) + '</span>';
  var cells = '';
  for (var i = 0; i < 8; i++) {
    var c = io && io.ch ? io.ch.charAt(i) : '-', x = io && io.x ? io.x[i] : 0, cl = c === 'P' ? 'o' : c === '-' ? '' : 'f';
    cells += '<div class="ioc ' + cl + '" title="DO' + (i + 1) + ' ON → only DI' + (i + 1) + ' must come ON"><b>DO' + (i + 1) + ' → DI' + (i + 1) + '</b><span>' + (c === 'P' ? '✔ ' : c === '-' ? '· ' : '✖ ') + (IOW[c] || c) + (x ? ' (' + ioDis(x) + ')' : '') + '</span></div>';
  }
  return '<div class="iobox"><div class="hsum"><span>I/O test (jig):</span>' + s + (io ? '<span class="mu" style="font-weight:600">' + fdt(io.at) + ' · ' + esc(io.by || '') + (io.ms ? ' · ' + (io.ms / 1000).toFixed(1) + ' s' : '') + '</span>' : '') +
    '<span style="flex:1"></span>' + (run ? '<button class="sm" data-act="iotest" data-id="' + e.id + '">▶ ' + (io ? 'Run I/O test again' : 'Run I/O test') + '</button>' : '') + '</div>' +
    (e.io_wait ? '<div class="small st-blue" style="margin:4px 0">⏳ Requested by ' + esc(e.ioreq_by) + ' — the board starts it at its next poll (≤10 s). Watch the DO1…DO8 and DI1…DI8 LEDs light one by one.</div>' : '') +
    (ioOldTca(io) && pend ? '<div class="warnbar" style="margin:4px 0">⚠ ' + esc(IO_TCA_FIX) + '</div>' : '') +
    (io && io.pol === 'H' ? '<div class="lockbar" style="margin:4px 0">🚨 This board switches its DO ON with HIGH — Universal drives the 8DO board with LOW = ON. Do not ship; tell ITSYBIZZ.</div>' : '') +
    (fwok ? '<div class="iogrid">' + cells + '</div>' : '') +
    (pend && e.io_fw && !io ? '<div class="small mu" style="margin-top:4px">Jig: Digital Outputs 1…8 → Digital Inputs 1…8 · Inputs COM → 24 V + · Outputs GND → 24 V − · Inputs GND and Outputs COM stay empty · remove sensors. The board switches each DO ON for 0.15 s, one at a time, 2 rounds (≈4 s).' +
      (ffGe(e.fw, 1, 7) ? ' <b>FACTORY ' + esc(e.fw) + ': also automatic at every power-on</b> — DO1→DO8 blink (0.25 s each); with the jig connected the result appears here by itself.' : '') + '</div>' : '') + '</div>';
}
function ffGe(v, a, b) { var m = /^F(\d+)\.(\d+)/.exec(v || ''); return !!m && (+m[1] > a || (+m[1] === a && +m[2] >= b)); }   // factory fw >= Fa.b
function usbLine(e) {      // 0.8: USB lock ka haal (factory F1.3 approve par jalata hai)
  var v = e.usblock, at = e.lock_at ? ' · ' + fdt(e.lock_at) : '';
  if (v === 1) return '<span class="usbl on" title="eFuse: ROM download mode + JTAG off. USB flash / read / erase (Arduino IDE, esptool, Studio USB flash) is blocked for ever. Updates only by signed OTA.">🔒 USB LOCKED (eFuse)' + at + '</span>';
  if (v === 2) return '<span class="usbl bad">⚠ USB lock PARTIAL' + (e.lockerr ? ' — ' + esc(e.lockerr) : '') + '</span>';
  if (e.lockerr) return '<span class="usbl bad">✖ USB lock not done: ' + esc(e.lockerr) + '</span>';
  if (e.lock && (e.status === 'approved' || e.status === 'done')) return '<span class="usbl wait">🔒 USB lock requested — the board burns it with the key (only if all hardware tests are OK)</span>';
  if (v === 0) return '<span class="usbl">🔓 USB open (not locked)</span>';
  return '';
}
function diBits(n) { var s = ''; for (var i = 0; i < 8; i++) s += '<span class="dib' + ((n >> i) & 1 ? ' on' : '') + '">' + (i + 1) + '</span>'; return s; }
function otaLine(o) { return o ? '⬆ OTA #' + o.id + ' ' + esc(o.ver) + ': <b class="o-' + esc(o.status) + '">' + esc(o.status) + '</b>' + (o.pct && o.status === 'running' ? ' ' + o.pct + '%' : '') + (o.err ? ' <span class="st-red">' + esc(o.err) + '</span>' : '') : ''; }
function enCard(e, t) {
  var st = ENST[e.status] || [e.status, ''], fails = (e.tests || []).filter(function (x) { return x.ok === 0; }).length, bd = e.board;
  var kd = e.status === 'done' && bd, on = kd ? bd.online : e.online, seen = kd ? bd.last_seen : e.last_at;      // key mil gayi = ab board ki hello se online / offline
  var flt = e.fault && e.status !== 'done' ? e.fault.split(',').map(function (n) { return TN[n] || n; }).join(', ') : '';
  var hwf = hwFails(e.tests).length, fm = /^F(\d+)\.(\d+)/.exec(e.fw || ''), oldf = !fm || +fm[1] * 1000 + +fm[2] < 1003, iop = e.io_pass, nl = hwf || oldf || !iop;      // F1.3 se pehle = lock nahi samajhta · 0.9.2: lock sirf I/O PASS par
  var adm = ME.role === 'admin'; if (!adm) nl = true;      // 0.9.9: USB lock (eFuse) sirf super admin — engineer ko lock button nahi
  var ul = usbLine(e), hold = e.status === 'pending' && !iop;      // 0.8.1: tick nahi (button jaisa dikhta tha, click = tick hat jata) -> 2 saaf button · 0.9.2: label bhi I/O PASS ke baad
  var lockT = !adm ? '<span class="small mu">🔒 USB lock: super admin only</span>' : nl ? '<span class="small mu" title="' + (hwf ? 'Lock is only possible when all hardware tests are OK' : oldf ? 'This board runs factory firmware ' + (e.fw || '?') + ' — USB lock needs F1.3+ (flash it with Studio 3.5.2 first)' : 'USB lock only for boards that PASSED the I/O test') + '">🔒 USB lock not possible' + (hwf ? ' <span class="st-red">(hardware FAIL)</span>' : oldf ? ' (needs F1.3)' : ' (no I/O test PASS)') + '</span>' : '';
  var okB = iop ? '<button class="' + (nl ? 'ok' : 'sm') + '" data-act="enok" data-lock="0" data-id="' + e.id + '" data-f="' + fails + '" data-hw="' + hwf + '" title="Approve without USB lock — USB flash stays open">' + (nl ? '✔ Approve' : '✔ Approve only (USB open)') + '</button>' :
    '<button class="sm" data-act="enok" data-lock="0" data-io="1" data-id="' + e.id + '" data-f="' + fails + '" data-hw="' + hwf + '" title="Approve WITHOUT an I/O test PASS — a reason is needed (saved in the history); no USB lock">⚠ Approve anyway (no I/O PASS)</button>';
  return '<div class="panel enc ' + (flt && e.online ? 'enf' : e.status === 'pending' ? 'enp' : '') + '" style="margin-bottom:10px"><div class="row" style="margin-top:0"><span class="dot" style="background:' + (on ? 'var(--run)' : '#94a3b8') + '"></span>' +
    '<b class="mono" style="font-size:17px">' + esc(e.mac) + '</b><span class="' + st[1] + '" style="font-weight:700">' + st[0] + '</span>' + (e.serial ? '<span class="tok" style="font-size:15px;padding:2px 10px">' + esc(e.serial) + '</span>' : '') +
    '<span style="flex:1"></span>' + (e.status === 'pending' ? lockT + (nl ? '' : '<button class="lockb" data-act="enok" data-lock="1" data-id="' + e.id + '" data-f="' + fails + '" data-hw="' + hwf + '" title="PERMANENT (eFuse): after approval the board blocks USB flash / read / erase (Arduino IDE, esptool, Studio USB flash) for ever. Arduino OTA is not in the firmware. Updates only by signed portal OTA.">🔒 Approve + Lock USB</button>') +
      okB + '<button class="bad" data-act="enno" data-id="' + e.id + '">✖ Reject</button>' :
      e.status === 'approved' ? '<button class="bad sm" data-act="enno" data-id="' + e.id + '">✖ Reject</button>' :
      e.status === 'rejected' ? '<button class="sm" data-act="enun" data-id="' + e.id + '" title="Bring this board back to Awaiting approval (no re-flash needed)">↩ Undo reject</button>' : '') +
    '<button data-act="label" data-q="' + esc(e.mac) + '"' + (hold ? ' disabled title="The label prints after the I/O test PASS (or after ⚠ Approve anyway)"' : '') + '>🏷 Label</button></div>' +
    (flt ? '<div class="lockbar" style="margin:6px 0">🚨 FAULT — self-test FAIL: <b>' + esc(flt) + '</b>' + (e.online ? ' · the board buzzer is sounding, LED red.' : ' · (board offline now)') + ' Check / replace the board — this banner disappears once it is fixed.</div>' : '') +
    (e.ferr && e.status !== 'done' ? '<div class="warnbar" style="margin:6px 0">⚠ Factory firmware self-update FAIL: ' + esc(e.ferr) + '</div>' : '') +
    (e.warn ? '<div class="warnbar" style="margin:6px 0">⚠ ' + esc(e.warn) + '</div>' : '') +
    '<div class="row small"><span>' + (on ? '<b class="st-green">● Online</b>' : '<span class="mu">● Offline · ' + ago(seen, t) + '</span>') + '</span><span>' + (kd ? 'Factory IP' : 'IP') + ' <b class="mono">' + esc(e.ip || '—') + '</b></span><span>' + (kd ? 'Factory fw' : 'fw') + ' <b>' + esc(e.fw) + '</b></span>' +
    '<span>Uptime ' + Math.floor((e.up || 0) / 60) + ' min</span><span>First seen ' + fdt(e.first_at) + '</span>' + (e.bmac ? '<span class="mu">Base MAC ' + esc(e.bmac) + '</span>' : '') + '<span>DI ' + diBits(e.di || 0) + '</span></div>' +
    testChips(enTests(e)) + ioBox(e) + (ul ? '<div class="row" style="margin-top:4px">' + ul + '</div>' : '') +
    (e.status === 'pending' ? '<div class="row small" style="margin-top:4px">' + (iop && !hwf ? '<b class="st-green">✅ All tests PASSED — approve, then 🏷 Label</b>' :
      '<span class="mu">🔒 Approve + 🏷 Label unlock after: ' + [hwf ? 'hardware self-test OK' : '', iop ? '' : 'I/O test PASS'].filter(Boolean).join(' + ') + (iop ? '' : ' (or ⚠ Approve anyway with a reason)') + '</span>') + '</div>' : '') +
    ((e.dec_by || bd) ? '<div class="row small mu">' + (e.dec_by ? '<span>' + (e.status === 'rejected' ? 'Rejected' : 'Approved') + ': ' + esc(e.dec_by) + ' · ' + fdt(e.dec_at) + (e.note ? ' — ' + esc(e.note) : '') + '</span>' : '') +
      (e.key_at ? '<span>Key received ' + fdt(e.key_at) + '</span>' : '') + (bd ? '<span>Board now: fw <b>' + esc(bd.fw) + '</b> · ' + (bd.online ? '<b class="st-green">online</b>' : 'offline') + (bd.machine_id ? ' · machine ' + esc(bd.machine_id) : ' · stock (🎫 token pending)') + '</span>' : '') +
      (e.ota ? '<span>' + otaLine(e.ota) + '</span>' : '') + (bd && bd.serial && !bd.machine_id && e.status === 'done' && canP('token') ? '<button class="sm" data-act="gotok" data-s="' + esc(bd.serial) + '">🎫 Create machine + token →</button>' : '') + '</div>' : '') + '</div>';
}
function loadEnroll() {
  api('/api/admin/enroll' + ($('enAll') && $('enAll').checked ? '?all=1' : '')).then(function (r) {
    if (!r.ok || TAB !== 'fact' || !$('enList')) return;
    if (B.enroll !== r.pending || B.fault !== r.fault || JSON.stringify(B.fault_ids) !== JSON.stringify(r.fault_ids)) { B.enroll = r.pending; B.fault = r.fault; B.fault_ids = r.fault_ids; tabs(); }
    var sig = JSON.stringify([r.list, r.fw, r.ffw, r.key, Math.floor(r.t / 30)]); if (sig === ENSIG) return; ENSIG = sig;
    $('enFw').innerHTML = (!r.key ? '<span class="st-red">⚠ No fw_pubkey.txt on the portal — no automatic OTA after approval.</span>' : r.fw ? '⬆ After approval this goes to the board automatically: <b>' + esc(r.fw) + '</b> (newest signed one in the ⬆ Firmware tab)' :
      '<span class="st-warn">⚠ No universal firmware in the ⬆ Firmware tab yet — no OTA after approval. Upload a signed U2.7+ first.</span>') +
      (r.key && r.ffw ? '<div>🏭 Boards in factory mode (before approval) update themselves to: <b>' + esc(r.ffw) + '</b></div>' : '');
    $('enList').innerHTML = r.list.length ? r.list.map(function (e) { return enCard(e, r.t); }).join('') : '<p class="mu">No new boards. Flash FACTORY_RECTROFIT firmware to a new board and connect it to LAN — it appears here within 10 s.</p>';
  });
}
CHG.enall = function () { ENSIG = ''; loadEnroll(); };
ACT.enok = function (el) {
  var f = +el.dataset.f || 0, force = false, id = +el.dataset.id, lock = el.dataset.lock === '1', fio = el.dataset.io === '1', note = '';      // 0.8.1: kaun sa button dabaya, wahi
  if (fio) {      // 0.9.2: I/O PASS nahi — "phir bhi" sirf wajah ke saath, USB lock nahi
    note = prompt('⚠ Approve WITHOUT an I/O test PASS?\n\nThe board gets its serial + key, but NO USB lock. Do this only if you checked the 8 DO and 8 DI another way.\n\nReason (required — saved in the board history):', '');
    if (note === null) return; note = note.trim(); if (!note) return toast('A reason is needed to approve without an I/O test PASS', true);
  }
  if (f) { if (!confirm(f + ' self-test(s) FAILED. Approve anyway? (only after checking the board)' + (+el.dataset.hw ? '\n\nUSB lock will NOT be burned (hardware FAIL).' : ''))) return; force = true; }
  if (lock && !confirm('🔒 Approve + Lock USB — this is PERMANENT (eFuse, can never be undone):\n\n• After approval the board blocks USB flash / read / erase for ever (Arduino IDE, esptool, Studio USB flash).\n• Arduino OTA / web upload is not in the firmware.\n• Updates only by signed OTA from this portal (or Studio signed LAN OTA).\n• The board burns it only if all its hardware tests are OK.\n\nApprove and lock this board?')) return;
  el.disabled = true;
  api('/api/admin/enroll_decide', { id: id, ok: 1, force: force, lock: lock ? 1 : 0, force_io: fio ? 1 : 0, note: note }).then(function (r) {
    el.disabled = false;
    if (ok(r, '✔ Approved — serial ' + r.serial + (r.lock ? ' · 🔒 USB lock will be burned' : r.lock_skip ? ' · USB NOT locked — ' + r.lock_skip : ' · USB stays open') + '. Key goes out at the next board poll (≈10 s), then automatic OTA')) { ENSIG = ''; loadEnroll(); }
  });
};
ACT.iotest = function (el) {      // 0.9.2: board ko I/O jig test chalane ko kaho (board agle poll par)
  if (!confirm('▶ I/O test — the board switches DO1 … DO8 ON one at a time (0.15 s each, 2 rounds, about 4 s) and checks that only the matching DI comes ON.\n\nOnly on the test bench with the jig connected:\n   Digital Outputs 1…8 → Digital Inputs 1…8\n   Inputs COM → 24 V +,  Outputs GND → 24 V −\n   (Inputs GND and Outputs COM empty, sensors removed)\nNever on a machine.\n\nStart the I/O test?')) return;
  el.disabled = true;
  api('/api/admin/io_test', { id: +el.dataset.id }).then(function (r) { el.disabled = false; if (ok(r, '▶ I/O test sent — the board starts it within 10 s')) { ENSIG = ''; loadEnroll(); } });
};
ACT.enun = function (el) {      // 0.9.2: reject wapas — board phir "Awaiting approval" (log me likha jata hai)
  if (!confirm('↩ Undo reject — this board goes back to "Awaiting approval".\n\nRun the self-test check and the ▶ I/O test again, then approve or reject.\n\nUndo the rejection?')) return;
  el.disabled = true;
  api('/api/admin/enroll_unreject', { id: +el.dataset.id }).then(function (r) { el.disabled = false; if (ok(r, '↩ Rejection undone — the board shows "Awaiting approval" at its next poll (≤30 s)')) { ENSIG = ''; loadEnroll(); } });
};
ACT.enno = function (el) {
  var n = prompt('Reason for rejection? (shown on the board / in the log — may be left empty)', ''); if (n === null) return;
  api('/api/admin/enroll_decide', { id: +el.dataset.id, ok: 0, note: n }).then(function (r) { if (ok(r, 'Rejected')) { ENSIG = ''; loadEnroll(); } });
};
ACT.gotok = function (el) {
  var s = el.dataset.s; TAB = 'tok'; TKSIG = ''; tabs(); showTab();
  api('/api/admin/boards').then(function (r) { if (!r.ok || TAB !== 'tok' || !$('tkSer')) return; B = r; TKSIG = ''; paintTok(); ACT.tkpick({ dataset: { s: s } }); });
};
// ---------- 0.5: QR / serial / MAC se board ka poora itihaas (super admin + har service engineer; engineer = sirf dekhna) ----------
function histView(r, adm) {
  var b = r.board, e = r.enroll, h = '';
  if (b) h += '<div class="panel c-' + b.color + '" style="border-left:6px solid;margin:10px 0"><div class="ct" style="gap:10px"><span class="dot"></span><b style="font-size:17px">' + esc(b.machine_name || 'Stock board') + '</b><span class="tok" style="font-size:15px;padding:2px 10px">' + esc(b.serial) + '</span>' +
    '<span style="flex:1"></span>' + (adm ? '<button data-act="label" data-q="' + esc(b.mac) + '">🏷 Label</button>' : '') +
    (r.opened ? '<button class="pri" data-act="open" data-s="' + esc(b.serial) + '">Open machine →</button>' : b.machine_id ? '<span class="small mu">To open / change this machine, get its machine token from the super admin</span>' : '') + '</div>' +
    '<div class="row small"><span>' + (b.company ? esc(b.company) + ' · ' + esc(b.machine_id) : 'Not on any machine (stock)') + '</span><span>' + stTxt(b, r.t) + '</span><span>' + warrTxt(b) + '</span></div>' +
    '<div class="kv" style="margin-top:8px"><div><small>MAC</small><b class="mono">' + esc(b.mac) + '</b></div><div><small>Firmware</small><b>' + esc(b.fw || '—') + '</b></div><div><small>IP (last)</small><b class="mono">' + esc(b.ip || '—') + '</b></div>' +
    '<div><small>Registered / serial created</small><b>' + fd(b.created) + '</b></div><div><small>Assigned to machine</small><b>' + fd(b.assigned_at) + '</b></div><div><small>First online on machine</small><b>' + fd(b.first_online) + '</b></div>' +
    '<div><small>🛡 Warranty start</small><b>' + fd(b.warranty_start) + '</b></div><div><small>🛡 Warranty end</small><b class="' + (b.expired ? 'st-red' : '') + '">' + fd(b.warranty_end) + '</b></div>' +
    '<div><small>Activated by</small><b style="font-size:13px">' + esc(b.warranty_by || '—') + '</b></div><div><small>Last engineer</small><b style="font-size:13px">' + (b.last_eng ? esc(b.last_eng) + ' · ' + ago(b.last_eng_at, r.t) : '—') + '</b></div></div></div>';
  if (e) h += '<h3 style="margin:12px 0 6px;font-size:14px">🏭 Factory record</h3>' + (adm ? enCard(e, r.t) : '<div class="panel" style="margin-bottom:10px"><div class="row small" style="margin-top:0"><span>First seen in factory <b>' + fdt(e.first_at) + '</b></span><span>fw <b>' + esc(e.fw) + '</b></span>' +
    (e.dec_by ? '<span>' + (e.status === 'rejected' ? 'Rejected' : 'Approved') + ': ' + esc(e.dec_by) + ' · ' + fdt(e.dec_at) + '</span>' : '<span class="st-warn">Awaiting approval</span>') + (e.key_at ? '<span>Serial + key received ' + fdt(e.key_at) + '</span>' : '') + '</div>' +
    (e.fault && e.status !== 'done' ? '<div class="lockbar" style="margin:6px 0">🚨 FAULT — self-test FAIL: ' + esc(e.fault) + '</div>' : '') + testChips(enTests(e)) + (e.io ? ioBox(e) : '') + (usbLine(e) ? '<div class="row">' + usbLine(e) + '</div>' : '') + '</div>');
  if (b) h += '<details' + (r.ota.length ? ' open' : '') + '><summary>⬆ Firmware update (OTA) — ' + r.ota.length + '</summary>' + (r.ota.length ? '<table><tr><th>#</th><th>Firmware</th><th>By / when</th><th>Status</th></tr>' + r.ota.map(function (j) {
    return '<tr><td>' + j.id + '</td><td class="mono">' + esc(j.from_ver || '?') + ' → <b>' + esc(j.ver) + '</b></td><td>' + esc(j.by_name) + '<div class="small mu">' + fdt(j.at) + '</div></td><td>' + otaSt(j, r.ota) + '</td></tr>'; }).join('') + '</table>' : '<p class="mu">Nothing yet.</p>') + '</details>' +
    '<details><summary>⚙ Setting changes — ' + r.changes.length + '</summary>' + histH(r.changes, false) + '</details>';
  h += '<details open><summary>📜 Full history (log)</summary>' + logTable(r.log, false) + '</details>';
  return h;
}
function histForm(id) {
  return '<form data-form="hist" data-out="' + id + '" class="row"><input name="q" placeholder="Scan with the QR scanner — or type serial (RF26-000005) / MAC" maxlength="300" autocomplete="off" style="flex:1;min-width:260px;font-family:ui-monospace,Consolas,monospace"><button class="pri">🔎 View</button></form>';
}
function runHist(f, out, adm) {
  var q = fdata(f).q.trim(); if (!q) return;
  out.innerHTML = '<p class="mu">Searching…</p>';
  api('/api/hist?q=' + encodeURIComponent(q)).then(function (r) {
    if (!r.ok) { out.innerHTML = '<p class="st-red"><b>✖ ' + esc(r.err) + '</b></p>'; return; }
    out.innerHTML = histView(r, adm); f.reset(); var i = f.querySelector('input[name=q]'); if (i) i.focus();
  });
}
FORM.trace = function (f) { runHist(f, $('trOut'), true); };
FORM.hist = function (f) { runHist(f, $(f.dataset.out), ME.role === 'admin'); };

// ---------- QR label (TSC / koi bhi label printer — browser print) ----------
var LBLS = { '50x25x2': [50, 25, '50 × 25 mm · 2 across (104 mm roll)'], '50x25': [50, 25], '38x25': [38, 25], '40x30': [40, 30], '50x30': [50, 30], '60x40': [60, 40], '100x50': [100, 50], '100x150': [100, 150] };      // server.py LBL_SIZES jaisa
function qrSvg(rows, q) {
  var n = rows.length, d = '';
  for (var y = 0; y < n; y++) for (var x = 0; x < n; x++) if (rows[y].charAt(x) === '1') d += 'M' + (x + q) + ' ' + (y + q) + 'h1v1h-1z';
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + (n + 2 * q) + ' ' + (n + 2 * q) + '" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="#fff"/><path d="' + d + '" fill="#000"/></svg>';
}
ACT.label = function (el) {
  api('/api/admin/label?mac=' + encodeURIComponent(el.dataset.q || '')).then(function (r) {
    if (!ok(r)) return;
    lblClose(); var w = document.createElement('div'); w.id = 'lblw'; w.className = 'lblw'; w._d = r; document.body.appendChild(w);
    var sz = localStorage.getItem('rfLbl2') || '50x25x2'; if (!LBLS[sz]) sz = '50x25x2';
    var dx = +localStorage.getItem('rfLblDx') || 0, hd = r.hold ? ' disabled title="' + esc(r.hold) + '"' : '';      // 0.9.2: I/O PASS se pehle print band
    w.innerHTML = '<div class="lblbar panel"><div class="row" style="margin-top:0"><b style="font-size:15px">🏷 Board label</b><span class="mu small">QR: <span class="mono">' + esc(r.text) + '</span></span><span style="flex:1"></span>' +
      '<label class="small">Label size <select id="lblSz" data-chg="lblsz">' + Object.keys(LBLS).map(function (k) { return '<option value="' + k + '"' + (k === sz ? ' selected' : '') + '>' + (LBLS[k][2] || LBLS[k][0] + ' × ' + LBLS[k][1] + ' mm') + '</option>'; }).join('') + '</select></label>' +
      (r.tsc ? '<label class="small">Print <select id="lblFill" data-chg="lblfill"></select></label>' +
        '<label class="small" title="If the print sits a little left / right on the label: move it (mm, minus = left)">Shift <input id="lblDx" data-chg="lbldx" type="number" min="-3" max="3" step="0.5" value="' + dx + '" style="width:58px"> mm</label>' : '') +
      (r.tsc ? '<button class="pri" data-act="lbltsc"' + hd + '>🖨 Print on ' + esc(r.tsc) + '</button><button data-act="lblprint"' + hd + '>Print (browser)</button>' : '<button class="pri" data-act="lblprint"' + hd + '>🖨 Print</button>') + '<button data-act="lblclose">Close</button></div>' +
      (r.hold ? '<div class="lockbar" style="margin:6px 0">🔒 ' + esc(r.hold) + '</div>' : '') +
      (r.sn || r.hold ? '' : '<div class="warnbar" style="margin:6px 0">⚠ This board has no serial yet (approval + key pending) — the label will show SN as —. Print after approval.</div>') +
      (r.pw ? '<div class="row" style="margin:6px 0"><span id="lblPwV" class="small">🔑 This board has its <b>own password</b> (LAN OTA + USB) — print it with <b>Print: board label + password label</b>. Keep the password label in the register / file, not on the board.</span><button class="sm" data-act="lblpw">Show password</button></div>' :
        r.sn ? '<div class="small mu" style="margin:6px 0">🔑 No own password — this board was approved with factory firmware older than F1.4, it uses the factory default password. No password label.</div>' : '') +
      (r.tsc ? '<div class="small mu"><b>🖨 Print on ' + esc(r.tsc) + '</b> sends the label straight to the TSC printer in its own language (TSPL) — exact size, no browser page / header / footer, no Windows paper setting needed. Choose the <b>Label size</b> of the roll that is in the printer. Test with 1 label first. If the label sits off-centre or skips one, press the printer FEED button once (gap calibration).</div></div>' :
      '<div class="small mu">TSC printer: set the same label size in Windows <b>Printing Preferences → Page Setup</b> (e.g. 50 × 25 mm). In the print dialog: <b>Margins: None</b>, <b>Scale: 100 %</b> (Fit to page off), <b>Headers and footers</b> off. Test with 1 label first.</div></div>') +
      '<div class="lblstage"><div class="lbl" id="lbl"></div></div>';
    lblPaint(sz);
  });
};
function lblPaint(sz) {
  var w = $('lblw'), r = w && w._d; if (!r) return;
  var s = LBLS[sz], W = s[0], H = s[1], q = Math.min(H - 3, W * 0.4), avail = W - 3 - q - 1.2,
    fs = Math.min(H >= 40 ? 3.6 : H >= 30 ? 2.7 : 2.4, avail / 10.8);       // MAC (17 akshar) poori line me aaye — kabhi kate nahi
  localStorage.setItem('rfLbl2', sz); lblFillPaint(sz, r);
  var L = $('lbl'), k = Math.max(1, Math.min(2.6, Math.min(window.innerWidth - 80, 620) / (W * 3.78)));      // screen par bada dikhao (print par asli mm)
  L.style.width = W + 'mm'; L.style.height = H + 'mm'; L.style.fontSize = fs + 'mm'; L.style.transform = 'scale(' + k.toFixed(2) + ')';
  L.parentNode.style.minHeight = Math.ceil(H * 3.78 * k + 40) + 'px';
  L.innerHTML = '<div class="lqr" style="width:' + q + 'mm;height:' + q + 'mm">' + qrSvg(r.qr, 2) + '</div><div class="ltx"><div class="lbr">RECTROFIT</div>' +
    '<div class="lsn">' + esc(r.sn || '—') + '</div><div class="lk">MAC</div><div>' + esc(r.mac) + '</div><div><span class="lk">IP</span> ' + esc(r.ip || '—') + '</div>' +
    '<div class="lk">' + fd(r.at) + (r.test ? ' · Test ' + esc(r.test) : '') + '</div></div>';
  var st = $('lblPg'); if (!st) { st = document.createElement('style'); st.id = 'lblPg'; document.head.appendChild(st); }
  st.textContent = '@page{size:' + W + 'mm ' + H + 'mm;margin:0}';
}
CHG.lblsz = function (el) { lblPaint(el.value); };
CHG.lblfill = function (el) { localStorage.setItem('rfLblFill', el.value); };
function lblFillPaint(sz, r) {      // 0.9: kya chhapna hai — 2-across: board + password (apna password ho to) / board x2 / sirf board / sirf password
  var s = $('lblFill'); if (!s) return;
  var two = /x2$/.test(sz), o = [];
  if (two && r.pw) o.push(['pw', 'board label + password label']);
  o.push(['left', 'board label only']);
  if (two) o.push(['both', 'board label × 2 (same)']);
  if (r.pw) o.push(['pwonly', 'password label only']);
  var want = localStorage.getItem('rfLblFill') || (r.pw ? 'pw' : 'left');
  if (!o.some(function (x) { return x[0] === want; })) want = o[0][0];
  s.innerHTML = o.map(function (x) { return '<option value="' + x[0] + '"' + (x[0] === want ? ' selected' : '') + '>' + x[1] + '</option>'; }).join('');
}
ACT.lblpw = function () {      // 0.9: super admin — is board ka apna password dikhao (portal log me likha jata hai)
  var w = $('lblw'), r = w && w._d; if (!r || !r.sn) return;
  api('/api/admin/board_pw', { serial: r.sn }).then(function (x) { if (ok(x)) { var p = $('lblPwV'); if (p) p.innerHTML = '🔑 <b class="mono" style="font-size:16px;letter-spacing:1px">' + esc(x.pw) + '</b> <span class="small mu">(LAN OTA + USB password of ' + esc(r.sn) + ' — shown in the log)</span>'; } });
};
CHG.lbldx = function (el) { var v = Math.max(-3, Math.min(3, +el.value || 0)); el.value = v; localStorage.setItem('rfLblDx', String(v)); };
ACT.lblprint = function () { var w = $('lblw'); if (w && w._d && w._d.hold) return toast(w._d.hold, true); document.body.classList.add('printlbl'); window.print(); };
ACT.lbltsc = function (el) {      // 0.8.1: seedha TSC (TSPL) — size wahi jo dropdown me
  var w = $('lblw'), r = w && w._d, sz = ($('lblSz') || {}).value || '50x25'; if (!r) return;
  el.disabled = true;
  var fill = ($('lblFill') || {}).value || 'left', dx = Math.max(-3, Math.min(3, +(($('lblDx') || {}).value) || 0));
  api('/api/admin/label_print', { mac: r.mac, size: sz, copies: 1, fill: fill, dx: dx }).then(function (x) { el.disabled = false; ok(x, '✔ ' + x.n + ' label' + (x.n > 1 ? 's' : '') + ' sent to ' + x.printer + ' (' + x.w + ' × ' + x.h + ' mm)'); });
};
window.addEventListener('afterprint', function () { document.body.classList.remove('printlbl'); });
function lblClose() { var w = $('lblw'); if (w) w.remove(); var st = $('lblPg'); if (st) st.remove(); document.body.classList.remove('printlbl'); }
ACT.lblclose = function () { lblClose(); };

// 0.9.7 + 0.9.8: 👥 Users — pehle POST banao (naam + access), phir user = post chuno; naam ke saath post har jagah; super admin sirf ek
var UL = [], PL = [], UR = {};
// 0.9.8.1 (user): har access kya kar sakta hai — Users tab me saaf table (server ke asli niyam ke hisaab se)
var ACC_ROWS = [      // 0.9.9: engineer kaam ab post ke TICK se — ✔ = default tick, ☐ = extra (tick karo to)
  ['🏭 See machines', 'All machines, live status, online / offline', 'Only machines opened with their <b>machine token</b> · ☐ tick "See ALL machines" = all machines, view only'],
  ['🖥 Open a machine', 'Live, setup, Studio view, history, notes', '✔ After entering the machine token'],
  ['🎫 Machine token', 'Create, make a new token, 🗑 remove token', '☐ Only if ticked'],
  ['⚙ Change settings', 'Applies directly', '✔ Sends a request → after approval · ☐ tick "apply directly" = no approval'],
  ['⬆ Firmware OTA', 'Send to ticked machines directly (installs when the machine is not RUNNING)', '✔ Request for the opened machine → after approval · ☐ "apply directly" = no approval'],
  ['📄 Upload code (.ino / .bin)', 'Approve — the portal compiles + signs with the firmware key', '✔ Upload for the opened machine → always needs super admin approval'],
  ['🔏 Firmware list / signing', 'Upload firmware, sign, remove', '✖ Never'],
  ['🛡 Warranty', 'Activate, edit the date, make a renewal code', '✔ Activate (1 year) on the opened machine, enter a renewal code · ✖ date edit'],
  ['🔍 QR scan — board history', 'Yes', '✔ Yes (view only)'],
  ['🆕 New boards (factory)', 'Approve test, I/O test, 🔒 USB lock, print label, board passwords', '☐ Only if ticked: approve, I/O test, print board label · ✖ USB lock, password label'],
  ['👥 Users & posts', 'Create posts + ticks, add / disable users, new passwords', '✖ Never'],
  ['📜 Log', 'Full log of all machines and users', 'Only the log on the opened machine page'],
  ['🔑 Own password', 'Yes — ⚙ My password', 'Yes — ⚙ My password']
];
var ACCESS_PANEL = '<div class="panel"><h3>🔐 What each access can do</h3><p class="mu small">Every post has one of these two accesses. <b>IoT Engineer</b>, <b>Field Engineer</b>, <b>Service Engineer</b>… = Service engineer access — what it can do comes from the <b>ticks</b> of its post (Step 1 → ☑ Ticks): ✔ = ticked by default (can be unticked), ☐ = extra, only if you tick it, ✖ = never. Only the super admin (<b>IoT Manager</b>) has Super admin access — everything, locked.</p>' +
  '<table><tr><th style="width:190px"></th><th>🛡 Super admin</th><th>👷 Service engineer (post ticks)</th></tr>' + ACC_ROWS.map(function (r) {
    return '<tr><td><b>' + r[0] + '</b></td><td>' + r[1] + '</td><td' + (r[2].indexOf('✖') === 0 ? ' class="mu"' : '') + '>' + r[2] + '</td></tr>';
  }).join('') + '</table></div>';
function postTag(name, role) { return '<span class="chip" style="' + (role === 'admin' ? 'background:#ede9fe;color:#5b21b6' : 'background:#e0f2fe;color:#075985') + '">' + (role === 'admin' ? '🛡 ' : '👷 ') + esc(name) + '</span>'; }
function accName(role) { return role === 'admin' ? 'Super admin access' : 'Service engineer access'; }
function loadEngs() {
  api('/api/admin/users').then(function (r) {
    if (!r.ok || !$('engList')) return; UL = r.list; PL = r.posts || []; UR = r;
    var adminFull = r.admin_active >= r.max_admin;
    PD = r.perm_defs || PD;
    if ($('pTicks') && !$('pTicks').innerHTML) CHG.prole($('pRole'));
    if ($('postList')) $('postList').innerHTML = '<table><tr><th>Post</th><th>Access</th><th>Ticks (what it can do)</th><th>Users</th><th></th></tr>' + PL.map(function (p) {
      var adm = p.role === 'admin' || !PD.length || !p.perms;      // !PD = purana server (ticks nahi) — tick wala hissa mat dikhao
      return '<tr><td>' + postTag(p.name, p.role) + '</td><td class="small">' + esc(p.role_name) + '</td><td class="small">' + (p.role === 'admin' ? '✔ Everything (locked)' : adm ? '—' : tickSum(p.perms)) + '</td><td>' + p.n + '</td><td style="white-space:nowrap">' +
        (adm ? '' : '<button class="sm" data-act="ptick" data-id="' + p.id + '">☑ Ticks</button> ') +
        '<button class="sm" data-act="pren" data-id="' + p.id + '">✏ Rename</button> ' + (p.n ? '' : '<button class="sm bad" data-act="pdel" data-id="' + p.id + '">🗑 Delete</button>') + '</td></tr>' +
        (adm ? '' : '<tr id="pt_' + p.id + '" style="display:none"><td colspan="5"><form data-form="pset" data-id="' + p.id + '">' + tickBoxes(p.perms, false) +
          '<div class="row"><button class="pri sm">💾 Save ticks</button><button type="button" class="sm" data-act="pdef" data-id="' + p.id + '">↺ Default ticks</button><span class="small mu">Applies at once to every user with this post (' + p.n + ').</span></div></form></td></tr>');
    }).join('') + '</table>';
    var sel = $('uPost');
    if (sel) {
      var keep = sel.value;
      sel.innerHTML = '<option value="">— choose post —</option>' + PL.map(function (p) {
        var off = p.role === 'admin' && adminFull;
        return '<option value="' + p.id + '"' + (off ? ' disabled' : '') + '>' + (p.role === 'admin' ? '🛡 ' : '👷 ') + esc(p.name) + ' — ' + esc(p.role_name) + (off ? ' (only one super admin)' : '') + '</option>';
      }).join('');
      if (keep && PL.some(function (p) { return String(p.id) === keep; })) sel.value = keep;
      CHG.upost();
    }
    $('engList').innerHTML = '<p class="small mu">Active: ' + r.admin_active + ' / ' + r.max_admin + ' super admin · ' + r.eng_active + ' / ' + r.max_eng + ' service engineers</p>' +
      '<table><tr><th>Name · Post</th><th>Login ID</th><th>Password</th><th>Post</th><th>Phone</th><th>Status</th><th>Last login</th><th></th></tr>' + r.list.map(function (u) {
        var adm = u.role === 'admin', same = PL.filter(function (p) { return p.role === u.role; });
        var acts = (u.me ? '<span class="small mu">(you) — own password under ⚙ My password</span> ' :
          '<button class="sm" data-act="utog" data-id="' + u.id + '">' + (u.active ? 'Disable' : 'Enable') + '</button> <button class="sm" data-act="uopen" data-id="' + u.id + '" data-w="pw">🔑 New password</button> ') +
          '<button class="sm" data-act="uopen" data-id="' + u.id + '" data-w="post">🏷 Change post</button>';
        return '<tr' + (u.active ? '' : ' style="opacity:.6"') + '><td><b>' + esc(u.name) + '</b>' + (u.me ? ' <span class="small mu">(you)</span>' : '') + '<br><span class="small mu">' + esc(u.post) + '</span></td><td class="mono">' + esc(u.login) + '</td><td>' + upw(u) + '</td><td>' + postTag(u.post, u.role) + '<br><span class="small mu">' + accName(u.role) + '</span></td><td>' + esc(u.phone || '') + '</td>' +
          '<td>' + (u.active ? '<span class="st-green">Active</span>' : '<span class="st-red">Disabled</span>') + '</td><td>' + fdt(u.last_login) + '</td><td style="white-space:nowrap">' + acts + '</td></tr>' +
          '<tr id="uf_post' + u.id + '" style="display:none"><td colspan="8"><form data-form="uset" data-id="' + u.id + '" data-w="post" class="row"><label class="small"><b>New post</b> <select name="post_id">' +
            same.map(function (p) { return '<option value="' + p.id + '"' + (p.id === u.post_id ? ' selected' : '') + '>' + esc(p.name) + '</option>'; }).join('') + '</select></label>' +
            '<button class="pri sm">Save post</button><span class="small mu">' + (adm ? 'The super admin can move only to another Super admin post.' : 'Only Service engineer posts (one super admin is allowed).') + ' Shows at once, no new login.</span></form></td></tr>' +
          (u.me ? '' : '<tr id="uf_pw' + u.id + '" style="display:none"><td colspan="8"><form data-form="uset" data-id="' + u.id + '" data-w="pw" class="row"><input name="password" type="password" placeholder="New password for ' + esc(u.login) + ' (8+)" minlength="8" maxlength="64" autocomplete="new-password" required>' +
            '<button class="pri sm">Save</button><span class="small mu">The user is logged out at once and must log in with the new password.</span></form></td></tr>');
      }).join('') + '</table>';
  });
}
function pFind(id) { return PL.filter(function (p) { return p.id === +id; })[0] || null; }
// 0.9.9: ACCESS TICKS — engineer post banate hi default ticks apne aap; super admin = sab (lock)
var PD = [];
function tickBoxes(sel, lockAll) {
  var box = function (d) {
    var on = lockAll || sel.indexOf(d.k) >= 0;
    return '<label class="small" style="display:flex;gap:6px;align-items:flex-start;margin:3px 0;' + (d.def ? '' : 'color:#92400e') + '"><input type="checkbox" name="perm" value="' + d.k + '"' + (on ? ' checked' : '') + (lockAll ? ' disabled' : '') + '> ' + esc(d.name) + '</label>';
  };
  return '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:4px 18px;margin:6px 0">' +
    '<div><b class="small">✔ Default (auto-ticked)</b>' + PD.filter(function (d) { return d.def; }).map(box).join('') + '</div>' +
    '<div><b class="small">➕ Extra (off unless you tick it)</b>' + PD.filter(function (d) { return !d.def; }).map(box).join('') + '</div></div>' +
    '<div class="small mu">Always super admin only: firmware signing / Firmware list, approving code uploads, users &amp; posts, factory key, board passwords, 🔒 USB lock, warranty date edit.</div>';
}
function tickSum(P) {
  var ex = PD.filter(function (d) { return !d.def && P.indexOf(d.k) >= 0; }).map(function (d) { return PNAME[d.k] || d.k; }),
    off = PD.filter(function (d) { return d.def && P.indexOf(d.k) < 0; }).map(function (d) { return PNAME[d.k] || d.k; });
  return P.length + ' of ' + PD.length + (ex.length ? '<div class="st-warn">+ ' + esc(ex.join(' · ')) + '</div>' : '') + (off.length ? '<div class="mu">− ' + esc(off.join(' · ')) + '</div>' : '');
}
function tickVals(f) { return Array.prototype.map.call(f.querySelectorAll('input[name=perm]:checked'), function (x) { return x.value; }); }
CHG.prole = function (el) {
  var t = $('pTicks'); if (!t || !el) return; var a = el.value === 'admin';
  t.innerHTML = a ? '<div class="small mu" style="margin-top:6px">🛡 A Super admin post can do everything (all ticks, locked) — only one super admin is allowed.</div>' + tickBoxes([], true) :
    '<div class="small" style="margin-top:6px"><b>☑ What can this post do?</b> Default ticks are set — untick / tick to change (you can change them later with ☑ Ticks).</div>' + tickBoxes(PD.filter(function (d) { return d.def; }).map(function (d) { return d.k; }), false);
};
ACT.ptick = function (el) { var r = $('pt_' + el.dataset.id); if (r) r.style.display = r.style.display ? '' : 'none'; };
ACT.pdef = function (el) { var f = el.closest('form'); f.querySelectorAll('input[name=perm]').forEach(function (x) { x.checked = PD.some(function (d) { return d.k === x.value && d.def; }); }); };
FORM.pset = function (f) {
  var p = pFind(f.dataset.id), v = tickVals(f); if (!p) return;
  var ex = v.filter(function (k) { return PD.some(function (d) { return d.k === k && !d.def; }); });
  if (ex.length && !confirm('Post "' + p.name + '" — extra powers ticked:\n\n' + ex.map(function (k) { return '• ' + (PD.filter(function (d) { return d.k === k; })[0] || {}).name; }).join('\n') + '\n\nEvery user with this post (' + p.n + ') gets them at once. Save?')) return;
  api('/api/admin/post_set', { id: p.id, perms: v }).then(function (r) { if (ok(r, '✔ Ticks saved — ' + p.name)) loadEngs(); });
};
CHG.upost = function () {
  var p = pFind(($('uPost') || {}).value), nm = (($('uName') || {}).value || '').trim(), pv = $('uPrev'); if (!pv) return;
  pv.innerHTML = p ? 'Will show as: <b>' + esc(nm || 'Name') + ' · ' + esc(p.name) + '</b> — ' + accName(p.role) +
    '<br><span class="mu">' + (p.role === 'admin' ? 'Full access (see the table above).' : 'Opens a machine only with its machine token; settings / OTA / code wait for your approval (see the table above).') + '</span>' :
    '<span class="mu">Choose a post — the name will then show with its post.</span>';
};
CHG.uprev = function () { CHG.upost(); };
FORM.padd = function (f) {
  var d = fdata(f), body = { name: d.name, role: d.role };
  if (d.role === 'admin' && !confirm('Create post "' + d.name + '" with SUPER ADMIN (full) access?\n\nOnly one super admin is allowed — this post is useful only to rename / move your own super admin post.')) return;
  if (d.role === 'eng') body.perms = tickVals(f);
  api('/api/admin/post_add', body).then(function (r) { if (ok(r, '✔ Post created: ' + d.name)) { f.reset(); CHG.prole($('pRole')); loadEngs(); } });
};
ACT.pren = function (el) {
  var p = pFind(el.dataset.id); if (!p) return; var nm = prompt('New name for the post "' + p.name + '":', p.name); if (nm === null || !nm.trim() || nm.trim() === p.name) return;
  api('/api/admin/post_set', { id: p.id, name: nm.trim() }).then(function (r) { if (ok(r, '✔ Post renamed — ' + nm.trim())) loadEngs(); });
};
ACT.pdel = function (el) {
  var p = pFind(el.dataset.id); if (!p || !confirm('Delete the post "' + p.name + '"? (No user has it.)')) return;
  api('/api/admin/post_del', { id: p.id }).then(function (r) { if (ok(r, '✔ Post deleted — ' + p.name)) loadEngs(); });
};
FORM.uadd = function (f) {
  var d = fdata(f), p = pFind(d.post_id); if (!p) return toast('Choose a post first (Step 1 creates posts)', true);
  api('/api/admin/user_add', d).then(function (r) { if (ok(r, '✔ User added: ' + d.name + ' · ' + p.name)) { f.reset(); loadEngs(); } });
};
function uFind(id) { return UL.filter(function (u) { return u.id === +id; })[0] || {}; }
ACT.uopen = function (el) { ['pw', 'post'].forEach(function (w) { var r = $('uf_' + w + el.dataset.id); if (r) r.style.display = w === el.dataset.w && r.style.display ? '' : 'none'; }); };
ACT.utog = function (el) {
  var u = uFind(el.dataset.id); if (!u.id) return;
  if (u.active && !confirm('Disable ' + u.name + ' · ' + u.post + ' (' + u.login + ')? They are logged out at once.')) return;
  api('/api/admin/user_set', { id: u.id, active: u.active ? 0 : 1 }).then(function (r) { if (ok(r, '✔ ' + u.login + (u.active ? ' disabled' : ' enabled'))) loadEngs(); });
};
FORM.uset = function (f) {
  var u = uFind(f.dataset.id), d = fdata(f), w = f.dataset.w, body = { id: u.id }; if (!u.id) return;
  if (w === 'pw') body.password = d.password;
  else if (w === 'post') { if (+d.post_id === u.post_id) return toast('That is already the post of ' + u.login, true); body.post_id = +d.post_id; }
  api('/api/admin/user_set', body).then(function (r) { if (ok(r, '✔ Saved — ' + u.login)) { loadEngs(); if (u.me) boot(); } });
};

function kvTxt(kv) { return kv.map(function (x) { return '<div><b class="mono">' + esc(x[0]) + '</b>' + (KN[x[0]] ? ' <span class="small mu">' + esc(KN[x[0]]) + '</span>' : '') + ': <span class="mu">' + esc(x[1] == null ? '?' : x[1]) + '</span> → <b>' + esc(x[2]) + '</b></div>'; }).join(''); }
function resTxt(c) {
  var r = c.result || {}, s = '';
  if (c.status === 'failed' || c.status === 'partial') s = ' <span class="small st-red">' + esc([(r.unknown || []).length ? 'unknown: ' + r.unknown.join(', ') : '', (r.bad || []).length ? 'invalid value: ' + r.bad.join(', ') : '',
    (r.deny || []).length ? 'refused by board: ' + r.deny.join(', ') : '', r.err || ''].filter(Boolean).join(' · ')) + '</span>';
  if (r.reboot && (c.status === 'applied' || c.status === 'partial')) s += ' <span class="small st-warn">· fully applied after board restart</span>';
  return s;
}
var STN = { pending: '⏳ Awaiting approval', approved: '✔ Approved — waiting for board', sent: '📤 Sent to board', applied: '✅ Applied on board', partial: '◐ Partly applied', failed: '✖ Rejected by board', rejected: '✖ Rejected' };
function loadChanges() {
  var all = $('apAll') && $('apAll').checked;
  api('/api/admin/changes' + (all ? '?status=all' : '')).then(function (r) {
    if (!r.ok || !$('apList')) return;
    $('apList').innerHTML = r.list.length ? '<table><tr><th>#</th><th>Machine</th><th>By / when</th><th>Change (current → new)</th><th>Status</th></tr>' + r.list.map(function (c) {
      return '<tr><td>' + c.id + '</td><td><a href="#" data-act="open" data-s="' + esc(c.serial) + '">' + esc(c.machine || c.serial) + '</a><div class="small mu">' + esc(c.serial) + '</div></td><td>' + esc(c.by) + '<div class="small mu">' + fdt(c.at) + '</div>' + (c.note ? '<div class="small">“' + esc(c.note) + '”</div>' : '') + '</td><td>' + kvTxt(c.kv) + '</td>' +
        '<td>' + (c.status === 'pending' ? '<button class="ok sm" data-act="dec" data-id="' + c.id + '" data-ok="1">✔ Approve</button> <button class="bad sm" data-act="dec" data-id="' + c.id + '" data-ok="0">✖ Reject</button>' : '<span class="s-' + c.status + '">' + STN[c.status] + '</span>' + resTxt(c) + (c.dec_by ? '<div class="small mu">' + esc(c.dec_by) + '</div>' : '')) + '</td></tr>';
    }).join('') + '</table>' : '<p class="mu">' + (all ? 'No changes.' : 'Nothing awaiting approval. 👍') + '</p>';
  });
}
CHG.appr = function () { loadChanges(); };
ACT.dec = function (el) { api('/api/admin/change_decide', { id: +el.dataset.id, ok: el.dataset.ok === '1' }).then(function (r) { if (ok(r, el.dataset.ok === '1' ? '✔ Approved — will be sent to the board' : 'Rejected')) { loadChanges(); loadBoards(); if (MS) loadMachine(MS); } }); };
// ================= firmware + cloud OTA =================
var FWL = [], FWKEY = true, OTASIG = {}, FWSEL = null;      // FWSEL: Firmware tab me chuni hui machines (0.7)
var OTN = { pending: '⏳ Awaiting approval', approved: '⏸ Waiting for board', running: '⬇ Downloading', restarting: '🔁 Verified — board restarting', done: '✅ New firmware running', failed: '✖ Failed', cancelled: '— Cancelled', rejected: '✖ Rejected' };
function kb(n) { return n ? Math.round(n / 1024) + ' KB' : ''; }
// 0.9.2: purana Failed job, jiske baad usi board par naya OTA ✅ ho gaya - laal nahi, "baad me ho gaya" dikhao (warna lagta hai board abhi bhi fail hai)
function otaLater(j, L) {
  if (j.status !== 'failed' || !L) return null;
  for (var i = 0; i < L.length; i++) { var k = L[i]; if (k.id > j.id && (k.serial || '') === (j.serial || '') && k.status === 'done' && k.ver === j.ver) return k; }
  return null;
}
var OTA_ON = '<div class="small st-warn">⚡ Keep the board ON (power + LAN) until ✅ — about 3 min. Switched off / restarted now = it goes back to the old firmware.</div>';
function otaSt(j, L, cur) {      // cur = board ka abhi ka firmware (sirf us board ki aakhri OTA line ke liye)
  var lt = otaLater(j, L);
  if (lt) return '<span class="mu">✖ Failed earlier</span><div class="small mu">' + esc(j.err || '') + '</div><div class="small st-green">✅ Fixed later — OTA #' + lt.id + ' installed ' + esc(lt.ver) + '</div>' + (j.done_at ? '<div class="small mu">' + fdt(j.done_at) + '</div>' : '');
  var lbl = j.status === 'restarting' && j.st === 'boot' ? '🔁 New firmware started — confirming (2 min)' : (OTN[j.status] || j.status);
  var s = '<span class="o-' + j.status + '">' + lbl + '</span>';
  if (j.status === 'approved') s += '<div class="small mu">' + (j.err ? esc(j.err) : 'the board downloads as soon as the machine is not RUNNING and no cycle is in progress (60 s)') + '</div>';
  if (j.status === 'running') s += ' <b>' + (j.pct || 0) + '%</b>';
  if (j.status === 'failed' || j.status === 'restarting') s += j.err ? '<div class="small st-red">' + esc(j.err) + '</div>' : '';
  if (j.status === 'running' || j.status === 'restarting') s += OTA_ON;
  // 0.9.3: OTA ✅ tha, par board baad me purane firmware par (rollback / USB flash) - "sab theek" na lage
  if (j.status === 'done' && cur && cur !== j.ver) s += '<div class="small st-warn">⚠ The board is on <b>' + esc(cur) + '</b> now (went back later) — send ' + esc(j.ver) + ' again: Firmware list → ⬆ Send to machines…</div>';
  if (j.done_at) s += '<div class="small mu">' + fdt(j.done_at) + '</div>';
  return s;
}
// 0.9.3: har board ki sirf AAKHRI OTA line (user: "ek board ka ek hi"); puri history ek click par
var OTAHIST = false;
function otaNewest(L) { var m = {}; L.forEach(function (j) { var k = j.serial || ''; if (!m[k] || j.id > m[k].id) m[k] = j; }); return m; }
function otaRows(L, adm, withM, bfw) {
  var top = otaNewest(L), show = OTAHIST ? L : L.filter(function (j) { return top[j.serial || ''] === j; }), hid = L.length - show.length;
  var more = hid || OTAHIST ? '<div class="small mu" style="margin-top:6px">' + (OTAHIST ? 'Full OTA history. ' : hid + ' older OTA job' + (hid > 1 ? 's' : '') + ' hidden — only the latest per board. ') +
    '<a href="#" data-act="otahist">' + (OTAHIST ? 'Show only the latest per board' : 'Show history') + '</a></div>' : '';
  return L.length ? '<table><tr><th>#</th>' + (withM ? '<th>Machine</th>' : '') + '<th>Firmware</th><th>By / when</th><th>Status</th><th></th></tr>' + show.map(function (j) {
    var act = (adm && j.status === 'pending' ? '<button class="ok sm" data-act="odec" data-id="' + j.id + '" data-ok="1">✔ Approve</button> <button class="bad sm" data-act="odec" data-id="' + j.id + '" data-ok="0">✖ Reject</button> ' : '') +
      (j.status === 'pending' || j.status === 'approved' ? '<button class="sm" data-act="ocan" data-id="' + j.id + '">Cancel</button>' : '');
    return '<tr><td>' + j.id + '</td>' + (withM ? '<td><a href="#" data-act="open" data-s="' + esc(j.serial) + '">' + esc(j.machine || j.serial) + '</a><div class="small mu">' + esc(j.serial) + ' · now ' + esc(j.board_fw || '?') + '</div></td>' : '') +
      '<td class="mono">' + esc(j.from_ver || '?') + ' → <b>' + esc(j.ver) + '</b></td><td>' + esc(j.by_name) + '<div class="small mu">' + fdt(j.at) + '</div>' + (j.note ? '<div class="small">“' + esc(j.note) + '”</div>' : '') + (j.dec_by && j.by_role !== 'admin' ? '<div class="small mu">✔ ' + esc(j.dec_by) + '</div>' : '') + '</td>' +
      '<td>' + otaSt(j, L, top[j.serial || ''] === j ? (j.board_fw || bfw || '') : '') + '</td><td>' + act + '</td></tr>';
  }).join('') + '</table>' + more : '<p class="mu">No OTA jobs yet.</p>';
}
ACT.otahist = function () { OTAHIST = !OTAHIST; loadOta(); var s = ME.role === 'admin' ? MS : ENG; if (s) loadMachine(s); };
function loadOta() {
  if (!$('otList')) return; var all = TAB === 'fw' || ($('otAll') && $('otAll').checked);
  api('/api/admin/ota' + (all ? '?status=all' : '')).then(function (r) { if (r.ok && $('otList')) $('otList').innerHTML = r.list.length || all ? otaRows(r.list, true, true) : '<p class="mu">No OTA awaiting approval. 👍</p>'; });
}
CHG.otall = function () { loadOta(); };
function uniOnly(L) { return L.filter(function (f) { return f.kind !== 'factory'; }); }      // FACTORY firmware machine OTA list me kabhi nahi
function loadFwList(cb) { api('/api/fw').then(function (r) { if (r.ok) { FWL = uniOnly(r.list); FWKEY = r.key; } if (cb) cb(); }); }
function loadFw() {
  var all = $('fwAll') && $('fwAll').checked;
  api('/api/fw' + (all ? '?all=1' : '')).then(function (r) {
    if (!r.ok || !$('fwList')) return; if (!all) FWL = uniOnly(r.list); FWKEY = r.key;
    $('fwKey').innerHTML = r.key ? '<span class="st-green">🔑 Public key present on the portal — only firmware signed with your secret key can be uploaded.</span>' : '<span class="st-red">⚠ No fw_pubkey.txt on the portal — run <b>python tools\\fwsign.py keygen</b> on the PC (only once), then put fw_pubkey.txt in the portal folder.</span>';
    $('fwList').innerHTML = r.list.length ? '<table><tr><th>#</th><th>Type</th><th>Version</th><th>Size</th><th>When / by</th><th>Note</th><th>Installed</th><th></th></tr>' + r.list.map(function (f) {
      return '<tr' + (f.active ? '' : ' class="mu"') + '><td>' + f.id + '</td><td>' + (f.kind === 'factory' ? '<b class="st-warn">🏭 Factory</b><div class="small mu">new boards fetch it themselves</div>' : '<b>⚙ Universal</b><div class="small mu">machine OTA</div>') + '</td>' +
        '<td class="mono"><b>' + esc(f.ver) + '</b><div class="small mu" title="SHA-256">' + esc((f.sha || '').slice(0, 16)) + '…</div></td><td>' + kb(f.size) + '</td><td>' + fdt(f.at) + '<div class="small mu">' + esc(f.by || '') + '</div></td><td>' + esc(f.note) + '</td><td>' + (f.kind === 'factory' ? '—' : (f.used || 0) + ' board') + '</td>' +
        '<td>' + (f.active && f.kind !== 'factory' ? '<button class="sm pri" data-act="fwsend" data-id="' + f.id + '" data-v="' + esc(f.ver) + '">⬆ Send to machines…</button> ' : '') +
        (f.active ? '<button class="sm bad" data-act="fwset" data-id="' + f.id + '" data-a="0">Remove from list</button>' : '<button class="sm" data-act="fwset" data-id="' + f.id + '" data-a="1">Restore</button>') + '</td></tr>';
    }).join('') + '</table>' : '<p class="mu">No firmware uploaded yet.</p>';
  });
}
CHG.fwall = function () { loadFw(); };
ACT.fwset = function (el) { if (el.dataset.a === '0' && !confirm('Remove firmware #' + el.dataset.id + ' from the list? (it will not be offered for new OTA)')) return; api('/api/admin/fw_set', { id: +el.dataset.id, active: el.dataset.a === '1' }).then(function (r) { if (ok(r, '✔ Done')) loadFw(); }); };
function readFile(f, asText) { return new Promise(function (res, rej) { var r = new FileReader(); r.onload = function () { res(r.result); }; r.onerror = function () { rej(new Error('could not read the file')); }; if (asText) r.readAsText(f); else r.readAsDataURL(f); }); }
FORM.fwup = function (f) {
  var b = f.querySelector('input[name=bin]').files[0], s = f.querySelector('input[name=sig]').files[0];
  if (!b || !s) return toast('Select both .bin and .rfsig', true);
  if (/merged/i.test(b.name)) return toast('Not merged.bin — select only *.ino.bin (app)', true);
  if (/bootloader|partitions|boot_app0/i.test(b.name)) return toast('This is the ' + (/partitions/i.test(b.name) ? 'partitions' : 'bootloader') + ' file, not the firmware — choose UNIVERSAL_RECTROFIT.ino.bin (the big app file, about 1.6 MB)', true);
  if (b.size > 3 * 1024 * 1024 || b.size < 65536) return toast('Invalid .bin size (' + kb(b.size) + ') — choose the *.ino.bin app file (about 1.6 MB), not bootloader / partitions / merged', true);
  if (s.name.indexOf(b.name) !== 0) { if (!confirm('The .rfsig name does not match the .bin:\n' + b.name + '\n' + s.name + '\n\nTry anyway? (the portal will verify)')) return; }
  $('fwBtn').disabled = true; toast('⬆ Uploading…');
  Promise.all([readFile(b, false), readFile(s, true)]).then(function (x) {
    return api('/api/admin/fw_upload', { bin: String(x[0]).split(',')[1] || '', sig: x[1], note: fdata(f).note });
  }).then(function (r) { $('fwBtn').disabled = false; if (ok(r, '✔ Firmware #' + r.id + ' ' + r.ver + (r.kind === 'factory' ? ' (🏭 Factory — new boards in factory mode update themselves)' : ' (⚙ Universal) uploaded — now tick the machines that should get it')) ) { f.reset(); loadFw(); if (r.kind !== 'factory') fwSendOpen(r.id, r.ver); } }, function (e) { $('fwBtn').disabled = false; toast('✖ ' + e.message, true); });
};
// ---- 0.7: Firmware tab — pehle machine(s) TICK karo, sirf unhi par OTA (baaki kisi board ko nahi chhoota) ----
function fwT(v) { var m = /^U(\d{1,2})\.(\d{1,2})/.exec(v || ''); return m ? +m[1] * 100 + +m[2] : 0; }
function fwWhy(b, ver) {          // server (ota_make) bhi yahi jaanchta hai
  if (b.fw === ver) return 'already on ' + ver;
  if (!(fwT(b.fw) >= 207 || /^F\d{1,2}\.\d/.test(b.fw || ''))) return (b.fw || 'old firmware') + ' — needs U2.7+ once (Studio LAN OTA)';
  if (b.expired) return 'warranty expired';
  return '';
}
function fwSendOpen(id, ver) {
  FWSEL = { id: id, ver: ver, pick: {}, res: {}, q: '' };
  api('/api/admin/boards').then(function (r) { if (!r.ok || !FWSEL || FWSEL.id !== id) return; FWSEL.boards = r.boards; fwSendPaint(); var p = $('fwSend'); if (p) p.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
}
function fwSendPaint() {
  var p = $('fwSend'); if (!p) return; if (!FWSEL) { p.style.display = 'none'; p.innerHTML = ''; return; }
  p.style.display = '';
  p.innerHTML = '<h3>⬆ Send <span class="mono">' + esc(FWSEL.ver) + '</span> (#' + FWSEL.id + ') — tick the machines</h3><p class="small">Only the machines you tick get this firmware — every other board is not touched. Each ticked board installs it by itself when its machine is <b>not RUNNING</b>, and checks the signature again.</p>' +
    '<div class="row"><input id="fwSendQ" data-inp="fwsq" placeholder="Search: machine / serial / company" style="flex:1"><button class="sm" data-act="fwsall">Tick all shown</button><button class="sm" data-act="fwsnone">Clear ticks</button><button class="sm" data-act="fwsclose">✖ Close</button></div>' +
    '<div id="fwSendNo"></div><div id="fwSendT" style="margin-top:6px"></div><div class="row" style="margin-top:8px"><input id="fwSendNote" placeholder="Note (optional — shown in the OTA list)" maxlength="200" style="flex:1"><button class="pri" id="fwSendGo" data-act="fwsgo">⬆ Send OTA</button></div>';
  fwSendTable();
}
function fwShown() { var q = (FWSEL.q || '').toLowerCase(); return (FWSEL.boards || []).filter(function (b) { return !q || [b.machine_name, b.machine_id, b.serial, b.company].join(' ').toLowerCase().indexOf(q) >= 0; }); }
function fwSendTable() {
  var t = $('fwSendT'); if (!t || !FWSEL) return; var L = fwShown(), n = Object.keys(FWSEL.pick).length;
  var can = (FWSEL.boards || []).filter(function (b) { var r = FWSEL.res[b.serial]; return !fwWhy(b, FWSEL.ver) && !(r && r.ok); }).length, no = $('fwSendNo');
  var sent = Object.keys(FWSEL.res).some(function (s) { return FWSEL.res[s].ok; });
  if (no) no.innerHTML = FWSEL.boards && !can && !sent ?'<p class="small st-warn">ℹ No machine can take <b>' + esc(FWSEL.ver) + '</b> right now — the reason is on each row (greyed). A machine that is already on ' + esc(FWSEL.ver) + ' needs a <b>newer</b> firmware: upload it above (the *.ino.bin + its .rfsig, e.g. U3.0), then tick the machines in the list that opens.</p>' : '';
  t.innerHTML = L.length ? '<table><tr><th></th><th>Machine</th><th>Now</th><th>Status</th><th></th></tr>' + L.map(function (b) {
    var res = FWSEL.res[b.serial], why = res && res.ok ? 'OTA created' : fwWhy(b, FWSEL.ver);
    return '<tr' + (why ? ' class="mu"' : '') + '><td><input type="checkbox" data-chg="fwspick" data-s="' + esc(b.serial) + '"' + (FWSEL.pick[b.serial] ? ' checked' : '') + (why ? ' disabled' : '') + '></td>' +
      '<td><b>' + esc(b.machine_name || b.machine_id || '(stock — not on a machine)') + '</b><div class="small mu">' + esc(b.serial) + (b.company ? ' · ' + esc(b.company) : '') + (b.machine_id ? ' · ' + esc(b.machine_id) : '') + '</div></td>' +
      '<td class="mono">' + esc(b.fw || '?') + '</td><td>' + (b.online ? '<span class="st-green">● Online</span>' : '<span class="st-red">● Offline</span>') + (b.state ? ' · ' + esc(b.state) : '') + '</td>' +
      '<td class="small">' + (res ? (res.ok ? '<span class="st-green">✔ OTA #' + res.id + ' created</span>' : '<span class="st-red">✖ ' + esc(res.err) + '</span>') : esc(why)) + '</td></tr>';
  }).join('') + '</table>' : '<p class="mu">No machine matches.</p>';
  var g = $('fwSendGo'); if (g) { g.disabled = !n; g.textContent = n ? '⬆ Send OTA to ' + n + ' ticked machine' + (n === 1 ? '' : 's') : '⬆ Tick at least 1 machine'; }
}
ACT.fwsend = function (el) { fwSendOpen(+el.dataset.id, el.dataset.v); };
CHG.fwsq = function (el) { if (FWSEL) { FWSEL.q = el.value; fwSendTable(); } };
CHG.fwspick = function (el) { if (!FWSEL) return; if (el.checked) FWSEL.pick[el.dataset.s] = 1; else delete FWSEL.pick[el.dataset.s]; fwSendTable(); };
ACT.fwsall = function () { if (!FWSEL) return; fwShown().forEach(function (b) { var r = FWSEL.res[b.serial]; if (!fwWhy(b, FWSEL.ver) && !(r && r.ok)) FWSEL.pick[b.serial] = 1; }); fwSendTable(); };
ACT.fwsnone = function () { if (FWSEL) { FWSEL.pick = {}; fwSendTable(); } };
ACT.fwsclose = function () { FWSEL = null; fwSendPaint(); };
ACT.fwsgo = function () {
  if (!FWSEL) return; var ss = Object.keys(FWSEL.pick); if (!ss.length) return toast('Tick at least 1 machine', true);
  var by = {}; (FWSEL.boards || []).forEach(function (b) { by[b.serial] = b; });
  var names = ss.map(function (s) { var b = by[s] || {}; return '• ' + (b.machine_name || b.machine_id || '(stock)') + '  ' + s + '  (' + (b.fw || '?') + ' → ' + FWSEL.ver + ')'; });
  if (!confirm('Send firmware ' + FWSEL.ver + ' to ONLY these ' + ss.length + ' machine(s)?\n\n' + names.slice(0, 25).join('\n') + (names.length > 25 ? '\n… +' + (names.length - 25) + ' more' : '') + '\n\nEach board installs it when its machine is not RUNNING (restart ~20 s). Other boards are not touched.')) return;
  var sel = FWSEL, g = $('fwSendGo'); if (g) g.disabled = true;
  api('/api/admin/ota_many', { fw_id: sel.id, serials: ss, note: ($('fwSendNote') || {}).value || '' }).then(function (r) {
    if (!ok(r)) { fwSendTable(); return; }
    r.results.forEach(function (x) { sel.res[x.serial] = x; if (x.ok) delete sel.pick[x.serial]; });
    toast('✔ OTA created for ' + r.n_ok + ' of ' + r.results.length + ' machine(s)' + (r.n_ok < r.results.length ? ' — see ✖ reasons in the list' : ''), r.n_ok < r.results.length);
    fwSendTable(); loadOta(); loadFw();
  });
};
ACT.odec = function (el) {
  var y = el.dataset.ok === '1'; if (y && !confirm('Approve OTA #' + el.dataset.id + '? The board installs the new firmware by itself when the machine stops (restart ~20 s).')) return;
  api('/api/admin/ota_decide', { id: +el.dataset.id, ok: y }).then(function (r) { if (ok(r, y ? '✔ Approved — the board installs it when the machine stops' : 'Rejected')) { loadOta(); loadBoards(); if (MS) loadMachine(MS); } });
};
ACT.ocan = function (el) { if (!confirm('Cancel OTA #' + el.dataset.id + '?')) return; api('/api/machine/ota_cancel', { id: +el.dataset.id }).then(function (r) { if (ok(r, 'OTA cancelled')) { loadOta(); var s = ME.role === 'admin' ? MS : ENG; if (s) loadMachine(s); } }); };
function otaForm(d, adm) {      // machine ka OTA panel (form) — sirf haal badle tab dobara banta hai (select na chhoote)
  var c = d.card, L = d.ota || [], act = L.filter(function (j) { return ['pending', 'approved', 'running', 'restarting'].indexOf(j.status) >= 0; })[0], h = '';
  if (d.locked || c.expired) return h + '<div class="lockbar">⛔ Warranty expired — OTA blocked. Renew first.</div>';
  if (!d.ota_ok) return h + '<div class="warnbar">The board runs <b>' + esc(c.fw || 'old firmware') + '</b> — portal OTA needs <b>U2.7</b> or later. The first time, install U2.7 at the machine with Studio (LAN → OTA tab); after that every update can be done here.</div>';
  if (act) return h + '<div class="small">OTA #' + act.id + ' (' + esc(act.ver) + ') running / waiting — status below. A new OTA can follow after it.</div>';
  var opts = FWL.filter(function (f) { return f.ver !== c.fw; });
  if (!opts.length) return h + '<p class="mu small">No newer firmware on the portal.' + (adm ? ' Upload .bin + .rfsig in the <b>⬆ Firmware (OTA)</b> tab above, or an Arduino .bin below.' : ' Upload your own compiled .bin below (the super admin approves it), or the super admin uploads one.') + '</p>';
  return h + '<div class="row"><select class="otaFw" style="min-width:240px"><option value="">— Select firmware —</option>' + opts.map(function (f) { return '<option value="' + f.id + '">' + esc(f.ver + ' · ' + kb(f.size) + ' · ' + fd(f.at) + (f.note ? ' · ' + f.note.slice(0, 40) : '')) + '</option>'; }).join('') + '</select>' +
    '<input class="otaNote" placeholder="Why? (record)" maxlength="200" style="flex:1;min-width:160px"><button class="pri" data-act="otago">⬆ ' + (adm ? 'Send OTA' : 'Request OTA (approval)') + '</button></div>' +
    '<div class="small mu">The board installs it by itself when the machine is <b>not RUNNING</b> and no cycle is in progress (for 60 s) — if the machine starts during the download, it pauses and continues later. Wrong SHA-256 or signature = the board refuses. If the new code does not run properly for 2 min, the board rolls back to the old code. Counts / settings are not erased.</div>';
}
function otaHead(d) {            // har baar taaza (machine chali / ruki) — form alag, taaki chuna firmware na chhoote
  return '<div class="row small"><span>Board now runs: <b class="mono">' + esc(d.card.fw || '?') + '</b></span>' + (d.safe == null || !d.ota_ok || d.locked ? '' : d.safe ? '<span class="st-green">● Machine stopped (60 s+) — OTA can run now</span>' : '<span class="st-warn">● Machine running / cycle in progress — OTA 60 s after it stops</span>') + '</div>';
}
function paintOta(d, adm) {
  var sig = JSON.stringify([d.card.fw, d.ota_ok, d.locked, d.card.expired, FWL.map(function (f) { return f.id; }), (d.ota || []).filter(function (j) { return ['pending', 'approved', 'running', 'restarting'].indexOf(j.status) >= 0; }).map(function (j) { return j.id + j.status; })]);
  var usig = JSON.stringify([d.card.serial, d.card.fw, d.ota_ok, d.locked, d.card.expired]);       // upload form sirf tab dobara (chuni file na chhoote)
  document.querySelectorAll('.otaBox').forEach(function (box) {
    box.querySelector('.otaHead').innerHTML = otaHead(d);
    if (box.dataset.sig !== sig) { box.dataset.sig = sig; box.querySelector('.otaForm').innerHTML = otaForm(d, adm); }
    var up = box.querySelector('.otaUp'), rq = box.querySelector('.otaReq');
    if (up && up.dataset.sig !== usig) { up.dataset.sig = usig; up.innerHTML = frUpForm(d, adm); }
    if (rq) rq.innerHTML = frRows(d.fwreq, adm, false);
    box.querySelector('.otaJobs').innerHTML = otaRows(d.ota || [], adm, false, d.card.fw);
  });
}
ACT.otago = function (el) {
  var box = el.closest('.otaBox'), sel = box.querySelector('.otaFw'), s = ME.role === 'admin' ? MS : ENG; if (!sel || !sel.value) return toast('Select firmware first', true);
  var f = FWL.filter(function (x) { return String(x.id) === sel.value; })[0], c = MD && MD.card;
  if (!confirm('Firmware update (OTA):\n\n' + (c ? c.machine_name + ' (' + c.serial + ')' : s) + '\n' + (c ? c.fw : '?') + '  →  ' + (f ? f.ver : '?') + '\n\nThe board installs it when the machine is not RUNNING (stopped for 60 s). Restart ~20 s.\n' + (ME.role === 'admin' ? 'Super admin: approved directly.' : canP('direct') ? 'Your post allows it: approved directly.' : 'The super admin will approve.') + '\n\nAre you sure?')) return;
  api('/api/machine/ota', { serial: s, fw_id: +sel.value, note: box.querySelector('.otaNote').value }).then(function (r) { if (ok(r, r.status === 'approved' ? '✔ OTA approved — the board installs it when the machine stops' : '✔ OTA requested — the super admin will approve')) loadMachine(s); });
};
// ---- 0.9.5: engineer apni compile ki .bin (Arduino IDE -> Export Compiled Binary) upload kare; super admin Approve = portal sign + is machine ka OTA ----
var FRN = { compiling: '⚙ Compiling on the portal… (1–4 min)', pending: '⏳ Waiting for the super admin', approved: '✅ Approved — signed by the portal', rejected: '✖ Rejected', cancelled: '— Cancelled', failed: '✖ Compile failed' }, FRL = [];
var FRC = { compiling: 'running', approved: 'done' };
var FR_PANEL = '<div class="panel"><h3>🧑‍🔧 Code / firmware uploads from engineers — approve</h3><p class="mu small">An engineer uploaded the edited <b>RECTROFIT_Universal.ino</b> (the portal compiles it itself) or a compiled <b>.bin</b> from a machine page — it is <b>not signed</b> yet. ' +
  'For an .ino press <b>🔍 View code changes</b> first — it shows exactly what differs from the official RECTROFIT_Universal.ino on this PC. ' +
  '<b>✔ Approve + sign</b> = the portal signs it with your firmware key (kept on this PC) and creates an OTA for <b>that machine only</b> (installs when it is not RUNNING). <b>✖ Reject</b> = the engineer sees your reason.</p>' +
  '<p class="small st-warn">⚠ Every RECTROFIT board accepts signed code — approve only code you trust.</p><div class="small" id="frKey"></div>' +
  '<label class="small"><input type="checkbox" id="frAll" data-chg="frall"> Also show old ones</label><div id="frList" style="margin-top:8px">…</div></div>';
function frUpForm(d, adm) {
  var c = d.card;
  if (d.locked || c.expired || !d.ota_ok) return '';
  // 0.9.5.1: hamesha khula box (pehle band <details> tha — user ko dikha hi nahi); sirf "kaise banaye" wale steps band
  var ino = d.compiler !== false;          // 0.9.6: portal PC par arduino-cli hai = .ino seedha
  return '<div class="frUp" style="margin-top:12px;padding:10px 12px;border:2px dashed var(--brand);border-radius:10px">' +
    '<div><b style="font-size:15px">⬆ Upload your code ' + (ino ? '(.ino) or compiled firmware (.bin)' : '— compiled firmware (.bin from Arduino IDE)') + '</b>' + (adm ? ' <span class="small mu">— super admin: ' + (ino ? '.bin = signed + OTA at once, .ino = compiled, then approve' : 'signed + OTA at once') + '</span>' : ' <span class="small mu">— the super admin approves it, then the portal signs it and sends it to this machine</span>') + '</div>' +
    (ino ? '<div class="small" style="margin-top:4px">Easiest: edit <b>RECTROFIT_Universal.ino</b> in Arduino IDE, set a <b>new</b> <code>FW_VERSION</code> (board now runs <b class="mono">' + esc(c.fw || '?') + '</b> — use a higher one, e.g. U3.3), <b>Save</b>, then choose that <b>.ino</b> here. The portal compiles it itself with the correct board settings (1–4 min) — no .bin needed.</div>' : '') +
    '<form data-form="fwreq" class="row" style="margin-top:8px"><label class="small"><b>' + (ino ? '.ino or .bin file' : '.bin file') + '</b> <input type="file" name="bin" accept="' + (ino ? '.ino,.bin' : '.bin') + '" required></label><input name="note" placeholder="What did you change in the code? (required)" maxlength="200"' + (adm ? '' : ' required minlength="3"') + ' style="flex:1;min-width:200px">' +
    '<button class="pri frBtn">⬆ Upload' + (adm ? '' : ' for approval') + '</button></form>' +
    '<details class="small" style="margin-top:4px"><summary>Or: how to make a .bin in Arduino IDE yourself (4 steps)</summary>' +
    '<ol class="small" style="margin:6px 0 6px 18px;padding:0"><li>Arduino IDE: open <b>RECTROFIT_Universal.ino</b> and set a <b>new</b> <code>FW_VERSION</code> (board now runs <b class="mono">' + esc(c.fw || '?') + '</b> — use a higher one, e.g. U3.3).</li>' +
    '<li>Tools → Board <b>ESP32S3 Dev Module</b> · Flash Size <b>16MB</b> · Partition Scheme <b>16M Flash (3MB APP/9.9MB FATFS)</b> · PSRAM <b>OPI PSRAM</b> · USB Mode <b>Hardware CDC and JTAG</b> · USB CDC On Boot <b>Enabled</b>.</li>' +
    '<li>Sketch → <b>Export Compiled Binary</b> → take <b>RECTROFIT_Universal.ino.bin</b> from the sketch\'s <b>build</b> folder (about 1.6 MB — not merged / bootloader / partitions).</li>' +
    '<li>Choose it here → Upload. ' + (adm ? 'Super admin: the portal signs it at once and creates the OTA for this machine.' : 'The super admin checks it and approves → the portal signs it and the OTA goes to <b>this machine only</b>.') +
    ' It installs when the machine is not RUNNING; if the new code does not run properly for 2 min, the board goes back to the old code by itself.</li></ol></details></div>';
}
function frSt(r) {
  var s = '<span class="o-' + (FRC[r.status] || r.status) + '">' + (FRN[r.status] || esc(r.status)) + '</span>';
  if (r.status === 'compiling') s += '<div class="small mu">the page updates by itself</div>';
  if (r.status === 'failed' && r.err) s += '<details class="small" open><summary>Error lines — fix them in the .ino, then upload again</summary><pre class="mono" style="white-space:pre-wrap;max-height:220px;overflow:auto;margin:4px 0;font-size:12px">' + esc(r.err) + '</pre></details>';
  if (r.status === 'approved') s += '<div class="small mu">firmware #' + r.fw_id + (r.ota_id ? ' · OTA #' + r.ota_id + ' created — status in the OTA list' : '') + '</div>' + (r.ota_err ? '<div class="small st-warn">OTA not created: ' + esc(r.ota_err) + '</div>' : '');
  if (r.dec_note) s += '<div class="small' + (r.status === 'rejected' ? ' st-red' : '') + '">“' + esc(r.dec_note) + '”</div>';
  if (r.dec_by && r.status !== 'pending') s += '<div class="small mu">' + esc(r.dec_by) + (r.dec_at ? ' · ' + fdt(r.dec_at) : '') + '</div>';
  return s;
}
function frAct(r, adm) {
  var src = adm && r.kind === 'ino' && r.status !== 'cancelled' ? '<button class="sm" data-act="frsrc" data-id="' + r.id + '">🔍 View code changes</button> ' : '';
  if (r.status !== 'pending' && r.status !== 'compiling') return src;
  return src + (adm && r.status === 'pending' ? '<button class="ok sm" data-act="frdec" data-id="' + r.id + '" data-ok="1">✔ Approve + sign</button> <button class="bad sm" data-act="frdec" data-id="' + r.id + '" data-ok="0">✖ Reject</button> ' : '') +
    (adm || r.mine ? '<button class="sm" data-act="frcan" data-id="' + r.id + '">Cancel</button>' : '');
}
function frRows(L, adm, withM) {
  if (!L || !L.length) return '';
  return (withM ? '' : '<div class="small" style="margin-top:10px"><b>Code / firmware uploads for this machine</b></div>') + '<table><tr><th>#</th>' + (withM ? '<th>Machine</th>' : '') + '<th>Firmware</th><th>Uploaded by / when</th><th>Status</th><th></th></tr>' + L.map(function (r) {
    return '<tr><td>' + r.id + '</td>' + (withM ? '<td><a href="#" data-act="open" data-s="' + esc(r.serial) + '">' + esc(r.machine || r.serial) + '</a><div class="small mu">' + esc(r.serial) + ' · now ' + esc(r.board_fw || '?') + '</div></td>' : '') +
      '<td class="mono"><b>' + esc(r.ver) + '</b><div class="small mu">' + (r.kind === 'ino' ? '📄 .ino → compiled by portal' : '📦 .bin') + (r.size ? ' · ' + kb(r.size) : '') + (r.sha ? ' · <span title="SHA-256">' + esc(r.sha.slice(0, 12)) + '…</span>' : '') + '</div></td>' +
      '<td>' + esc(r.by_name) + '<div class="small mu">' + fdt(r.at) + '</div>' + (r.note ? '<div class="small">“' + esc(r.note) + '”</div>' : '') + '</td><td>' + frSt(r) + '</td><td>' + frAct(r, adm) + '</td></tr>';
  }).join('') + '</table>';
}
function loadFwReq() {
  if (!$('frList')) return; var all = $('frAll') && $('frAll').checked;
  api('/api/admin/fw_reqs' + (all ? '?status=all' : '')).then(function (r) {
    if (!r.ok || !$('frList')) return; FRL = r.list;
    if ($('frKey')) $('frKey').innerHTML = (r.key ? '<span class="st-green">🔑 Signing key found on this portal PC — Approve signs the .bin here.</span>' : '<span class="st-red">⚠ ' + esc(r.key_err) + ' — Approve cannot sign here. Sign on your PC instead (SIGN_FIRMWARE.bat) and upload the .bin + .rfsig in the ⬆ Firmware (OTA) tab.</span>') +
      (r.compiler ? ' <span class="st-green">⚙ Compiler (arduino-cli) found — engineers can upload the .ino directly.</span>' : ' <span class="st-warn">⚙ No arduino-cli on this portal PC — engineers can upload only a .bin.</span>');
    $('frList').innerHTML = r.list.length ? frRows(r.list, true, true) : '<p class="mu">' + (all ? 'No uploads yet.' : 'No upload waiting. 👍') + '</p>';
  });
}
CHG.frall = function () { loadFwReq(); };
function frFind(id) { return FRL.concat((MD && MD.fwreq) || []).filter(function (x) { return x.id === id; })[0] || {}; }
// 0.9.6: .ino me official code se kya badla — approve se pehle (overlay)
function frDiffClose() { var w = $('frDiffW'); if (w) w.remove(); }
ACT.frdiffx = function () { frDiffClose(); };
ACT.frsrc = function (el) {
  api('/api/admin/fw_req_src?id=' + (+el.dataset.id)).then(function (r) {
    if (!ok(r)) return; frDiffClose();
    var lines = (r.diff || '').split('\n').map(function (l) {
      var col = /^\+\+\+|^---/.test(l) ? 'font-weight:700' : l.charAt(0) === '+' ? 'background:#dcfce7;color:#14532d' : l.charAt(0) === '-' ? 'background:#fee2e2;color:#7f1d1d' : l.indexOf('@@') === 0 ? 'color:#2563eb' : 'color:#475569';
      return '<div style="' + col + '">' + (esc(l) || '&nbsp;') + '</div>';
    }).join('');
    var w = document.createElement('div'); w.id = 'frDiffW';
    w.setAttribute('style', 'position:fixed;inset:0;background:rgba(15,23,42,.55);z-index:9999;display:flex;align-items:center;justify-content:center;padding:16px');
    w.innerHTML = '<div style="background:#fff;border-radius:12px;max-width:1100px;width:100%;max-height:92vh;display:flex;flex-direction:column;padding:14px 16px;box-shadow:0 10px 40px rgba(0,0,0,.3)">' +
      '<div class="row" style="margin:0 0 6px"><b style="font-size:16px">🔍 Upload #' + r.id + ' (' + esc(r.ver) + ') — code changes</b><span style="flex:1"></span><button data-act="frdiffx">✖ Close</button></div>' +
      '<div class="small">' + esc(r.by) + (r.note ? ' · “' + esc(r.note) + '”' : '') + '</div>' +
      '<div class="small" style="margin:4px 0 8px">' + (r.official ? 'Compared with the official <b>RECTROFIT_Universal.ino (' + esc(r.official_ver) + ')</b> on this PC: <b class="st-green">+' + r.added + '</b> lines added, <b class="st-red">−' + r.removed + '</b> lines removed.' : '<span class="st-warn">The official RECTROFIT_Universal.ino was not found on this PC — the whole upload is shown as new.</span>') +
      (r.cut ? ' <span class="st-warn">(very long — only the first 6000 diff lines are shown)</span>' : '') + ' Check every <span style="background:#dcfce7">green</span> / <span style="background:#fee2e2">red</span> line before you approve.</div>' +
      '<div class="mono" style="overflow:auto;border:1px solid #e2e8f0;border-radius:8px;font-size:12px;line-height:1.45;padding:6px 8px;white-space:pre;flex:1">' + (lines || '<span class="mu">No differences.</span>') + '</div></div>';
    document.body.appendChild(w);
  });
};
FORM.fwreq = function (f) {
  var b = f.querySelector('input[name=bin]').files[0], s = ME.role === 'admin' ? MS : ENG, btn = f.querySelector('.frBtn'), c = MD && MD.card, adm = ME.role === 'admin';
  if (!b) return toast('Choose the .ino or .bin file', true);
  if (/\.ino$/i.test(b.name)) return frSendIno(f, b, s, btn, c, adm);
  if (!/\.bin$/i.test(b.name)) return toast('Choose RECTROFIT_Universal.ino (your edited code) or a compiled .bin', true);
  if (/merged/i.test(b.name)) return toast('Not merged.bin — choose the *.ino.bin (without "merged")', true);
  if (/bootloader|partitions|boot_app0/i.test(b.name)) return toast('This is the ' + (/partitions/i.test(b.name) ? 'partitions' : 'bootloader') + ' file, not the firmware — choose RECTROFIT_Universal.ino.bin (about 1.6 MB)', true);
  if (b.size > 3 * 1024 * 1024 || b.size < 65536) return toast('Invalid .bin size (' + kb(b.size) + ') — choose the *.ino.bin app file (about 1.6 MB)', true);
  var note = fdata(f).note;
  if (!confirm('Upload ' + b.name + ' (' + kb(b.size) + ') for\n' + (c ? (c.machine_name || 'stock board') + ' (' + c.serial + ')' : s) + ' — now ' + (c ? c.fw : '?') + '?\n\n' +
    (adm ? 'Super admin: the portal signs it now and creates the OTA for this machine.' : 'The super admin checks it. After approval the portal signs it and the OTA goes to this machine only (when it is not RUNNING).'))) return;
  btn.disabled = true; toast('⬆ Uploading…');
  readFile(b, false).then(function (x) { return api('/api/machine/fw_req', { serial: s, bin: String(x).split(',')[1] || '', note: note }); }).then(function (r) {
    btn.disabled = false;
    if (ok(r, r.status === 'approved' ? '✔ ' + r.ver + ' signed — firmware #' + r.fw_id + (r.ota_id ? ', OTA #' + r.ota_id + ' created (installs when the machine stops)' : '') : '✔ Uploaded #' + r.id + ' (' + r.ver + ') — waiting for the super admin')) {
      f.reset(); if (r.ota_err) toast('Signed, but OTA not created: ' + r.ota_err, true); loadFwList(function () { loadMachine(s); });
    }
  }, function (e) { btn.disabled = false; toast('✖ ' + e.message, true); });
};
function frSendIno(f, b, s, btn, c, adm) {      // 0.9.6: .ino text -> portal compile (background) -> pending
  if (b.size > 1500000 || b.size < 1000) return toast('Invalid .ino size (' + kb(b.size) + ') — choose your edited RECTROFIT_Universal.ino', true);
  var note = fdata(f).note;
  readFile(b, true).then(function (src) {
    var m = /^[ \t]*#[ \t]*define[ \t]+FW_VERSION[ \t]+"([^"\n]+)"/m.exec(src);
    if (!m) { toast('#define FW_VERSION "U3.x" not found — choose the RECTROFIT Universal .ino', true); return null; }
    if (c && m[1] === c.fw) { toast('FW_VERSION is still ' + m[1] + ' (same as the board) — set a new version in the .ino, save, then upload again', true); return null; }
    if (!confirm('Upload ' + b.name + ' (FW_VERSION ' + m[1] + ', ' + kb(b.size) + ') for\n' + (c ? (c.machine_name || 'stock board') + ' (' + c.serial + ')' : s) + ' — now ' + (c ? c.fw : '?') + '?\n\n' +
      'The portal compiles it now (1–4 min). Then the super admin checks the code changes and approves → the portal signs it and the OTA goes to this machine only (when it is not RUNNING).')) return null;
    btn.disabled = true; toast('⬆ Uploading…');
    return api('/api/machine/fw_req', { serial: s, ino: src, note: note });
  }).then(function (r) {
    btn.disabled = false; if (!r) return;
    if (ok(r, '✔ Uploaded #' + r.id + ' (' + r.ver + ') — the portal is compiling it now (1–4 min)')) { f.reset(); loadMachine(s); }
  }, function (e) { btn.disabled = false; toast('✖ ' + e.message, true); });
}
ACT.frcan = function (el) {
  if (!confirm('Cancel firmware upload #' + el.dataset.id + '?')) return;
  api('/api/machine/fw_req_cancel', { id: +el.dataset.id }).then(function (r) { if (ok(r, 'Upload cancelled')) { loadFwReq(); var s = ME.role === 'admin' ? MS : ENG; if (s) loadMachine(s); } });
};
ACT.frdec = function (el) {
  var id = +el.dataset.id, y = el.dataset.ok === '1', r = frFind(id), body = { id: id, ok: y, ota: true };
  if (y) {
    if (!confirm('Approve firmware upload #' + id + ' — ' + (r.ver || '') + ' from ' + (r.by_name || 'the engineer') + '?\nEngineer note: “' + (r.note || '') + '”\n\n⚠ The portal signs it with YOUR firmware key. Every RECTROFIT board accepts signed code — approve only code you trust.\n\nThen an OTA is created for ' + (r.machine || r.serial || 'that machine') + ' only — it installs when the machine is not RUNNING.')) return;
  } else {
    var why = prompt('Reject upload #' + id + ' — reason (the engineer sees it):', ''); if (why === null) return; why = why.trim(); if (!why) return toast('Write a reason', true); body.note = why;
  }
  el.disabled = true;
  api('/api/admin/fw_req_decide', body).then(function (x) {
    el.disabled = false;
    if (ok(x, y ? '✔ Signed — firmware #' + x.fw_id + (x.ota_id ? ', OTA #' + x.ota_id + ' created (installs when the machine stops)' : '') : 'Rejected — the engineer sees the reason')) {
      if (x.ota_err) toast('Signed, but OTA not created: ' + x.ota_err, true);
      loadFwReq(); loadOta(); loadBoards(); if (TAB === 'fw') loadFw(); if (MS) loadMachine(MS);
    }
  });
};

// ================= Studio view (Studio ka apna Setup + Live, portal ke andar) =================
var SV = null, CLOUD_NO = '☁ This cannot be done from the portal (cloud) — use RECTROFIT Studio on a PC at the machine (LAN / USB)';
var SV_DEF = { list_ports: [], plants_list: ['Cloud'], plant_cur: '', usb_dash: { port: 0 }, serial_state: { open: false, port: '', hold: false, busy: false }, discover: { ok: false },
  boards_list: [], mc_list: [], fw_list: [], sk_list: [], set_cfg: true, cld_saved: { url: '', fkey: false }, board_fw: {} };
function svOpen(s, tab) {
  svClose(); var c = MD && MD.card; if (!c || c.serial !== s) return;
  SV = { s: s, tab: tab || 'setup', name: c.machine_name || c.serial, live: null, liveAt: 0, t: 0, online: false, fw: c.fw, deny: [], ready: false, err: '' };
  var o = document.createElement('div'); o.className = 'sv'; o.id = 'sv';
  o.innerHTML = '<div class="svbar"><button data-act="svclose">✖ Close</button><b>🖥 ' + esc(SV.name) + '</b><span class="ser">' + esc(s) + '</span><span id="svSt" class="small"></span><span style="flex:1"></span>' +
    '<button data-act="svtab" data-t="setup">🛠 Machine Setup</button><button data-act="svtab" data-t="live">📈 Live Monitor</button><button data-act="svtab" data-t="ota">⬆ Firmware (OTA)</button></div>' +
    '<div id="svNote" class="svnote"></div><iframe id="svF" title="RECTROFIT Studio" sandbox="allow-scripts allow-modals" referrerpolicy="no-referrer" src="/studio/ui.html"></iframe>' +
    '<div id="svOta" class="svota" style="display:none"><div class="panel otaBox"><h3>⬆ Firmware update (OTA) — ' + esc(SV.name) + '</h3><div class="otaHead"></div><div class="otaForm"></div><div class="otaUp"></div><div class="otaReq"></div><div class="otaJobs"></div></div></div>';
  document.body.appendChild(o); document.body.style.overflow = 'hidden';
  svTab(SV.tab); svNote('⟳ Studio is opening…'); svPing(); SV.timer = setInterval(svPing, 2000); if (MD) paintOta(MD, ME.role === 'admin');
}
function svWin() { var f = $('svF'); return f && f.closest('#sv') && f.contentWindow; }
function svClose() { if (!SV) return; clearInterval(SV.timer); var o = $('sv'); if (o) o.remove(); document.body.style.overflow = ''; if (MD) paintOta(MD, ME && ME.role === 'admin'); SV = null; }
function svTab(t) {
  if (!SV) return; SV.tab = t;
  document.querySelectorAll('.svbar [data-act=svtab]').forEach(function (b) { b.classList.toggle('on', b.dataset.t === t); });
  $('svF').style.display = t === 'ota' ? 'none' : ''; $('svOta').style.display = t === 'ota' ? '' : 'none';
  var w = svWin(); if (t !== 'ota' && SV.ready && w) w.postMessage({ rf: 'tab', t: t }, '*');
}
ACT.svopen = function (el) { var s = ME.role === 'admin' ? MS : ENG; if (s) svOpen(s, el.dataset.t); };
ACT.svclose = function () { svClose(); };
ACT.svtab = function (el) { svTab(el.dataset.t); };
function svPing() {
  if (!SV || document.hidden) return; var s = SV.s;
  api('/api/machine/live', { serial: s }).then(function (r) {
    if (!SV || SV.s !== s) return;
    if (!r.ok) { SV.err = r.err; SV.live = null; } else { SV.err = ''; SV.live = r.live; SV.liveAt = r.live_at; SV.t = r.t; SV.online = r.online; SV.fw = r.fw; SV.live2 = r.live2; }
    var age = SV.live && SV.t ? SV.t - SV.liveAt : null;
    $('svSt').innerHTML = SV.err ? '<span class="st-red">✖ ' + esc(SV.err) + '</span>' : (SV.online ? '<span class="st-green">● Online</span>' : '<span class="st-red">● Offline</span>') + ' · fw ' + esc(SV.fw || '?') +
      (!SV.live2 ? ' · <span class="st-warn">Live needs U2.7 (⬆ OTA tab)</span>' : age == null ? ' · waiting for live data…' : ' · live ' + (age <= 4 ? '<span class="st-green">2 s</span>' : '<span class="st-warn">' + age + ' s old</span>'));
  });
}
function svLive() {
  if (!SV) return { ok: false, err: 'closed' };
  if (SV.err) return { ok: false, err: SV.err };
  if (!SV.live2) return { ok: false, err: 'The board runs ' + (SV.fw || 'old firmware') + ' — cloud Live needs U2.7 (⬆ Firmware (OTA) tab)' };
  if (!SV.live) return { ok: false, err: 'Waiting for live data from the board (2-15 s)…' };
  var age = SV.t - SV.liveAt; if (age > 25) return { ok: false, err: 'No data from the board for ' + age + ' s — board offline / network?' };
  return { ok: true, d: SV.live };
}
function svNote(t) { var n = $('svNote'); if (n) { n.textContent = t || ''; n.style.display = t ? '' : 'none'; } }
function svRead() {
  var s = SV.s, t0 = Date.now();
  return api('/api/machine/fetch', { serial: s }).then(function (r) {
    if (!r.ok) return { ok: false, err: r.err };
    svPing();
    return new Promise(function (res) {
      (function poll() {
        api('/api/machine/studio?serial=' + encodeURIComponent(s)).then(function (q) {
          if (!SV || SV.s !== s) return res({ ok: false, err: 'closed' });
          if (!q.ok) { svNote(''); return res({ ok: false, err: q.err }); }
          SV.deny = q.deny || [];
          if (q.cfg && !q.want_cfg) { svNote(''); return res({ ok: true, cfg: q.cfg, file: '' }); }
          var w = Math.round((Date.now() - t0) / 1000);
          if (w > 45) { svNote(''); if (q.cfg) { toast('The board did not send new settings (offline?) — showing the settings from ' + fdt(q.cfg_at) + ' instead', true); return res({ ok: true, cfg: q.cfg, file: '' }); } return res({ ok: false, err: 'The board did not send settings within 45 s — is the board online? (🟢)' }); }
          svNote('⟳ Receiving full settings from the board… ' + w + ' s (at the next board hello)'); setTimeout(poll, 1500);
        });
      })();
    });
  });
}
function svWrite(kv) {
  var deny = SV.deny || [], skip = [], good = {}, cur = (MD && MD.cfg) || {}, adm = ME.role === 'admin';
  Object.keys(kv || {}).forEach(function (k) {
    var v = kv[k] == null ? '' : String(kv[k]);
    if (deny.indexOf(k) >= 0 || !/^[a-z][a-z0-9]{0,15}$/.test(k)) { if (!((k === 'apikey' || k === 'stkey') && v === '')) skip.push(k); } else good[k] = v;
  });
  var ks = Object.keys(good);
  if (!ks.length) return Promise.resolve({ ok: false, err: 'Nothing to change' + (skip.length ? ' — ' + skip.join(', ') + ' can only be changed with Studio at the machine (LAN / USB)' : '') });
  var lines = ks.slice(0, 50).map(function (k) { return '• ' + (KN[k] || k) + ' [' + k + ']:  ' + (k in cur ? vShort(cur[k]) : '?') + '  →  ' + (good[k] === '' ? '(empty)' : vShort(good[k])); });
  if (!confirm('☁ Via the portal, these ' + ks.length + ' setting(s) will change on ' + SV.name + ' (' + SV.s + '):\n\n' + lines.join('\n') + (ks.length > 50 ? '\n… and ' + (ks.length - 50) + ' more' : '') +
    (skip.length ? '\n\nThese will NOT be sent (only with Studio at the machine): ' + skip.join(', ') : '') + '\n\n' + (adm ? 'Super admin: approved directly — the board applies them at the next hello (2-15 s).' : 'The super admin will approve, then they go to the board.') + '\n\nSend now?'))
    return Promise.resolve({ ok: false, err: 'Cancelled — nothing sent' });
  var parts = [], ids = [], st = '';
  for (var i = 0; i < ks.length; i += 40) { var o = {}; ks.slice(i, i + 40).forEach(function (k) { o[k] = good[k]; }); parts.push(o); }
  return parts.reduce(function (p, o) {
    return p.then(function (r) { if (r && !r.ok) return r; return api('/api/machine/change', { serial: SV.s, kv: o, note: 'via Studio view' }).then(function (x) { if (x.ok) { ids.push(x.id); st = x.status; } return x; }); });
  }, Promise.resolve(null)).then(function (r) {
    loadMachine(SV.s);
    if (r && !r.ok) return { ok: false, err: r.err + (ids.length ? ' (' + ids.length + ' part(s) already sent: #' + ids.join(', #') + ')' : '') };
    return { ok: true, n: ks.length, unknown: [], bad: [], reboot: 0, cloud_msg: '☁ ' + ks.length + ' setting(s) sent to the portal (change #' + ids.join(', #') + ') — ' + (st === 'approved' ? 'the board applies them at the next hello (2-15 s). To check: machine page → Change record, or here ⬇ Read from board.' : 'the super admin will approve, then they go to the board.') };
  });
}
function svApi(m, a) {
  if (!SV) return { ok: false, err: 'closed' };
  if (m === 'cloud_init') return { serial: SV.s, tab: SV.tab === 'ota' ? 'setup' : SV.tab, adm: ME.role === 'admin', deny: SV.deny.length ? SV.deny : ['pw', 'bpw', 'wpass', 'apikey', 'stkey', 'tgtok', 'mlpass', 'cldkey', 'ethip', 'ethgw', 'ethmask', 'wssid', 'wifi', 'board', 'cldon', 'cldurl', 'cldser', 'clddo', 'cldinv', 'fw', 'emac', 'mbrts', 'bpwdef', 'tgset', 'mlset', 'cldset'] };
  if (m === 'get_cfg') return { version: 'Cloud ' + APPV, cli: '', boards: ['Board 1 · 8DI-8DO', 'Board 2 · 8DI-8RO'], board_info: [], board: 0, ip: SV.s, fw: '', ota_fw: '', ota_pw: '-', fqbn: '', sbaud: '115200', fbaud: '921600', fleet_url: '', src: 'net' };
  if (Object.prototype.hasOwnProperty.call(SV_DEF, m)) return SV_DEF[m];
  if (m === 'mc_read') return svRead();
  if (m === 'mc_write') return svWrite(a[3]);
  if (m === 'mc_live' || m === 'live_full') return svLive();
  if (m === 'live_poll') { var r = svLive(); return r.ok ? { ok: true, mode: 'data', d: r.d } : r; }
  return { ok: false, err: CLOUD_NO };
}
window.addEventListener('message', function (e) {
  var w = svWin(); if (!SV || !w || e.source !== w) return;      // sirf apna Studio iframe (overlay ka #svF)
  var d = e.data; if (!d || typeof d !== 'object') return;
  if (d.rf === 'ready') { SV.ready = true; if (/is opening/.test(($('svNote') || {}).textContent || '')) svNote(''); if (SV.tab !== 'ota') w.postMessage({ rf: 'tab', t: SV.tab }, '*'); return; }
  if (d.rf !== 'api' || typeof d.m !== 'string' || typeof d.id !== 'number') return;
  Promise.resolve(svApi(d.m, Array.isArray(d.a) ? d.a : [])).then(function (r) { if (SV && svWin() === w) w.postMessage({ rf: 'res', id: d.id, r: r }, '*'); });
});

function logTable(L, admin) {
  return L.length ? '<table><tr><th>When</th><th>By</th>' + (admin ? '<th>Serial</th>' : '') + '<th>What</th></tr>' + L.map(function (x) { return '<tr><td class="small">' + fdt(x.at) + '</td><td class="small">' + esc(x.who) + '</td>' + (admin ? '<td class="mono small">' + esc(x.serial || '') + '</td>' : '') + '<td>' + (x.kind === 'note' ? '📝 ' : '') + esc(x.what) + '</td></tr>'; }).join('') + '</table>' : '<p class="mu">Nothing yet.</p>';
}

// ================= machine (admin = side panel, engineer = page) =================
ACT.open = function (el) {
  var s = el.dataset.s; MD = null;
  if (ME.role === 'admin') { MS = s; closeModal(true); var m = document.createElement('div'); m.className = 'modal'; m.id = 'modal'; m.innerHTML = '<div class="box" id="mbox"></div>'; document.body.appendChild(m); m.addEventListener('click', function (e) { if (e.target === m) closeModal(); }); vMachine($('mbox'), true); }
  else { ENG = s; vMachine($('app'), false); }
};
function closeModal(quiet) { svClose(); var m = $('modal'); if (m) m.remove(); if (!quiet) { MS = null; MD = null; if (TAB === 'mach' || TAB === 'tok') loadBoards(); } }
ACT.close = function () { closeModal(); };
ACT.back = function () { svClose(); ENG = null; MD = null; vEng(); };
function vMachine(root, adm) {
  root.innerHTML = '<div class="row" style="margin-bottom:10px"><button data-act="' + (adm ? 'close' : 'back') + '">← Back</button><span style="flex:1"></span><button data-act="fetch" id="mFetch">⟳ Request full settings from board</button><button data-act="dl">⬇ Data download (JSON)</button></div>' +
    '<div id="mHead"></div><div id="mBar"></div>' +
    '<div class="panel svcall" id="mSv"><div class="row" style="margin:0"><b style="font-size:15px">🖥 Studio view</b><span class="small mu" style="flex:1">Full Machine Setup as in Studio (sensors, logic, rules, alarm, PLC…) and Live Monitor (DI / DO / step live, 2 s) — right here in the portal.</span>' +
    '<button class="pri" data-act="svopen" data-t="setup">🛠 Machine Setup</button><button class="pri" data-act="svopen" data-t="live">📈 Live Monitor</button></div></div>' +
    '<div class="panel otaBox" id="mOta"><h3>⬆ Firmware update (OTA) ' + (adm ? '<span class="small mu">(super admin = approved directly)</span>' : (canP('direct') ? '<span class="small mu">(applies directly — your post allows it)</span>' : '<span class="small mu">(super admin will approve)</span>')) + '</h3><div class="otaHead"></div><div class="otaForm"></div><div class="otaUp"></div><div class="otaReq"></div><div class="otaJobs"></div></div>' +
    '<div class="panel"><h3>Live data</h3><div id="mLive" class="kv"></div><div class="small mu" id="mSeen" style="margin-top:8px"></div></div>' +
    '<div class="panel"><h3>Warranty / subscription</h3><div id="mWar"></div><div id="mWarAct" style="margin-top:8px"></div></div>' +
    '<div class="panel" id="mChgP"><h3>Change settings ' + (adm ? '<span class="small mu">(super admin = approved directly)</span>' : canP('direct') ? '<span class="small mu">(applies directly — your post allows it)</span>' : '<span class="small mu">(super admin will approve, then it goes to the board)</span>') + '</h3>' +
    '<form data-form="chg"><div id="chgRows"></div><div class="row"><button type="button" data-act="addrow">+ Another setting</button></div>' +
    '<div class="row"><input name="note" placeholder="Why changed? (shown to the approver)" maxlength="200" style="flex:1"><button class="pri">Send changes</button></div></form>' +
    '<div class="small mu">Pick a setting from the list (e.g. Daily target [target]), then enter the new value — you are asked to confirm before sending. Secret settings such as password / token cannot be changed here.</div></div>' +
    '<div class="panel"><h3>Change record</h3><div id="mHist"></div></div>' +
    '<div class="panel"><h3>Service note / record</h3><form data-form="note" class="row"><input name="note" maxlength="300" placeholder="E.g.: replaced DI3 sensor, fixed LAN cable" style="flex:1"><button class="pri">Add note</button></form><div id="mLog"></div></div>' +
    '<div class="panel"><details><summary>Full board settings (last received)</summary><div id="mCfg" style="margin-top:8px"></div></details></div>';
  addRow(); loadFwList(function () { loadMachine(adm ? MS : ENG, true); });
}
function loadMachine(s, first) {
  api('/api/machine?serial=' + encodeURIComponent(s)).then(function (r) {
    if ((ME.role === 'admin' ? MS : ENG) !== s) return;
    if (!r.ok) { toast('✖ ' + r.err, true); if (ME.role !== 'admin') { ENG = null; vEng(); } return; }
    var prev = MD; MD = r; paintMachine(first || !prev, prev);
  });
}
function paintMachine(first, prev) {
  var d = MD, c = d.card, adm = ME.role === 'admin', t = d.t;
  $('mHead').innerHTML = '<div class="panel c-' + c.color + '" style="border-left:6px solid"><div class="ct" style="gap:10px"><span class="dot"></span><b style="font-size:19px">' + esc(c.machine_name || 'Stock board') + '</b><span class="ser" style="font-size:14px">' + esc(c.serial) + '</span></div>' +
    '<div class="row small"><span>' + (c.company ? esc(c.company) + ' · ' + esc(c.machine_id) : 'No machine yet') + '</span><span>' + stTxt(c, t) + '</span><span>' + warrTxt(c) + '</span>' + (c.pending ? '<span class="badge">' + c.pending + ' awaiting approval</span>' : '') + '</div>' +
    (adm ? '<div class="row small">' + (c.token ? '<span>🎫 Token: <b class="mono">' + esc(c.token) + '</b></span><span class="mu">(create / change in the 🎫 Machine token tab above)</span>' : '<span class="mu">🎫 No token — create a machine + token for this board (' + esc(c.serial) + ') in the <b>🎫 Machine token</b> tab above</span>') +
      (c.mac ? '<span style="flex:1"></span><button class="sm" data-act="label" data-q="' + esc(c.mac) + '">🏷 Label (QR)</button>' : '') + '</div>' : '') + '</div>';
  $('mBar').innerHTML = c.expired ? '<div class="lockbar">⛔ Warranty / subscription expired on ' + fd(c.warranty_end) + '. The board blocks the next machine START (a running machine is not stopped mid-cycle).' +
    (adm ? ' Renew below.' : mPerm(d, 'warranty') ? ' Data and changes are blocked — get a 6-digit renew code from the super admin (valid for 1 min) and enter it below.' : ' Data and changes are blocked — ask the super admin to renew it.') + '</div>' :
    (c.days_left != null && c.days_left <= 30 ? '<div class="warnbar">⚠ Warranty expires in ' + c.days_left + ' days (' + fd(c.warranty_end) + '). After expiry the board blocks the next machine START — renew before then.</div>' :
     !c.warranty_end && c.machine_id ? '<div class="warnbar">🛡 Warranty is <b>not activated</b> yet. ' + (adm || mPerm(d, 'warranty') ? 'As soon as the board is installed on the machine, press <b>🛡 Activate warranty</b> below (1 year from today). It does not start automatically.' :
       'Your post cannot activate it — ask the super admin or an engineer whose post allows warranty (1 year from the day it is activated).') + '</div>' : '');
  var data = d.data || {}, keys = Object.keys(data).filter(function (k) { var v = data[k]; return v == null || typeof v !== 'object'; });
  $('mLive').innerHTML = d.locked ? '<div>Blocked (warranty expired)</div>' : keys.length ? keys.slice(0, 24).map(function (k) { return '<div><small>' + esc(DL[k] || k) + '</small><b>' + esc(data[k] == null ? '—' : data[k]) + '</b></div>'; }).join('') : '<div><small>Data</small><b>not received yet</b></div>';
  $('mSeen').innerHTML = 'Last data: <b>' + ago(c.last_seen, t) + '</b>' + (c.ip ? ' · IP ' + esc(c.ip) : '') + (c.fw ? ' · fw ' + esc(c.fw) : '') + (adm && c.mac ? ' · MAC ' + esc(c.mac) : '') +
    (c.first_online ? ' · Installed (first online): ' + fdt(c.first_online) : '') + (adm ? ' · Register: ' + fdt(c.created) + (c.flashes > 1 ? ' · flashed ' + c.flashes + ' times' : '') : '') + (d.want_cfg ? ' · ⟳ settings requested, they arrive at the next board hello' : '');
  $('mWar').innerHTML = c.warranty_end ? '<div class="kv"><div><small>Start</small><b>' + fd(c.warranty_start) + '</b></div><div><small>End</small><b class="' + (c.expired ? 'st-red' : c.days_left <= 30 ? 'st-warn' : '') + '">' + fd(c.warranty_end) + '</b></div><div><small>Remaining</small><b>' + (c.expired ? 'Expired' : c.days_left + ' days') + '</b></div>' +
      '<div><small>Activated by</small><b style="font-size:13px">' + esc(c.warranty_by || '—') + '</b></div></div>' :
    '<span class="' + (c.machine_id ? 'st-warn' : 'mu') + '">' + (c.machine_id ? '🛡 Warranty is not activated yet. Once the board is installed on the machine, press the button below — 1 year from today.' : 'First create a machine + token in the 🎫 Machine token tab above.') + '</span>';
  var wsig = [c.warranty_start, c.warranty_end, !!c.machine_id].join('|');
  if (first || !prev || $('mWarAct').dataset.sig !== wsig) {
    $('mWarAct').dataset.sig = wsig;
    var act = !c.warranty_end ? (c.machine_id ? '<div class="row"><button class="ok" data-act="waract">🛡 Activate warranty (1 year from today)</button><span class="small mu">' + (c.first_online ? 'The board is already online on the machine.' : '⚠ The board has not come online on the machine yet — connect LAN first (activation is still possible).') + '</span></div>' : '') :
      adm ? '<div class="row"><button class="pri" data-act="renew">Renew +1 year</button><button data-act="rcode">Create 6-digit renew code (1 min)</button><span id="mCode"></span></div><div class="small mu">Give the code to the engineer by phone — when the engineer enters it on the machine page, the warranty gets +1 year. The code expires after 1 min and works only once.</div>' :
      '<form data-form="renew" class="row"><input name="code" placeholder="6-digit code" maxlength="6" inputmode="numeric" autocomplete="off" style="width:210px;font:700 18px ui-monospace,Consolas,monospace;letter-spacing:3px"><button class="pri">Renew (+1 year)</button><span class="small mu">The super admin gives the code; it is valid for 1 min.</span></form>';
    if (adm && c.machine_id) act += '<details style="margin-top:10px"><summary>✎ Edit warranty dates manually (super admin only)</summary><form data-form="warset" class="row wform"><label class="small">Start <input type="date" name="start" value="' + ymd(c.warranty_start) + '"></label>' +
      '<label class="small">End <input type="date" name="end" value="' + ymd(c.warranty_end) + '"></label><input name="note" placeholder="Reason (required) — e.g. per invoice date" maxlength="200" required style="flex:1;min-width:220px"><button class="pri">💾 Save</button>' +
      (c.warranty_end ? '<button type="button" class="bad sm" data-act="warclr">Remove warranty</button>' : '') + '</form><div class="small mu">Old → new dates and the reason are kept in the log. If the end date has already passed, the board blocks the next START (a running machine is not stopped mid-cycle).</div></details>';
    if (adm) act += '<details style="margin-top:10px"><summary>🔓 USB unlock code — board password forgotten (super admin only)</summary><form data-form="usbcode" class="row wform"><input name="note" placeholder="Reason (required) — e.g. board password forgotten" maxlength="200" required style="flex:1;min-width:260px"><button class="pri">Create code</button><span id="mUsb"></span></form>' +
      '<div class="small mu">Needs board firmware U2.9+ and a correct board clock. In Studio, when the board asks for its password over USB, enter this 6-digit code instead — USB then opens for 10 min (set a new board password in Machine Setup card 5). Works this hour and the next, only once. Also possible without the portal: hold the board BOOT button for 10 s.</div></details>';
    $('mWarAct').innerHTML = act;
  }
  $('mChgP').style.display = d.locked ? 'none' : ''; $('mFetch').style.display = d.locked ? 'none' : '';
  var cfg = d.cfg || {}, ck = Object.keys(cfg).sort();
  if (first || !prev || cfgNew(prev, d) || prev.locked !== d.locked) refreshKeyOpts(cfg);
  if (first || !prev || cfgNew(prev, d)) $('mCfg').innerHTML = ck.length ? '<p class="small mu">Sent by the board on ' + fdt(d.cfg_at) + '.</p><table><tr><th>Setting</th><th>Value</th></tr>' + ck.map(function (k) { var v = cfg[k]; return '<tr><td class="mono">' + esc(k) + (KN[k] ? ' <span class="small mu">' + esc(KN[k]) + '</span>' : '') + '</td><td class="mono small">' + esc(typeof v === 'object' ? JSON.stringify(v) : v) + '</td></tr>'; }).join('') + '</table>' : '<p class="mu">' + (d.locked ? 'Blocked (warranty expired)' : 'The board has not sent its settings yet — press ⟳ Request full settings from board.') + '</p>';
  $('mHist').innerHTML = histH(d.changes, adm);
  $('mLog').innerHTML = logTable(d.log, false);
  $('mSv').style.display = d.locked ? 'none' : '';
  paintOta(d, adm);
  if (!adm) engGate(d);
}
function engGate(d) {      // 0.9.9: engineer — post ke tick + token se khola ya sirf dekh raha ("all" tick)
  var P = d.perms || DEFP, has = function (k) { return P.indexOf(k) >= 0; }, vo = d.tok === false;
  if (vo) $('mBar').innerHTML = '<div class="warnbar">👁 <b>View only</b> — you see this machine because your post allows "see all machines". To make changes / OTA / warranty / notes, open it with its machine token on <b>🔑 Open machine</b>.</div>' + $('mBar').innerHTML;
  if (vo || !has('change')) $('mChgP').style.display = 'none';
  var box = $('mOta'); if (box) {
    box.style.display = vo || (!has('ota') && !has('code')) ? 'none' : '';
    box.querySelector('.otaForm').style.display = has('ota') ? '' : 'none'; box.querySelector('.otaUp').style.display = has('code') ? '' : 'none';
  }
  $('mWarAct').style.display = vo || !has('warranty') ? 'none' : '';
  var nf = document.querySelector('#app form[data-form="note"]'); if (nf) nf.style.display = vo ? 'none' : '';
}
function histH(L, adm) {      // ek machine ke badlav (card panel + ⚙ Setting badlo tab)
  return L.length ? '<table><tr><th>#</th><th>By / when</th><th>Change</th><th>Status</th></tr>' + L.map(function (x) {
    var kv = Object.keys(x.kv).map(function (k) { return [k, null, x.kv[k]]; });
    return '<tr><td>' + x.id + '</td><td>' + esc(x.by) + '<div class="small mu">' + fdt(x.at) + '</div>' + (x.note ? '<div class="small">“' + esc(x.note) + '”</div>' : '') + '</td><td>' + kv.map(function (y) { return '<div>' + (KN[y[0]] ? esc(KN[y[0]]) + ' ' : '') + '<b class="mono">[' + esc(y[0]) + ']</b> = <b>' + esc(y[2]) + '</b></div>'; }).join('') + '</td>' +
      '<td>' + (adm && x.status === 'pending' ? '<button class="ok sm" data-act="dec" data-id="' + x.id + '" data-ok="1">✔ Approve</button> <button class="bad sm" data-act="dec" data-id="' + x.id + '" data-ok="0">✖ Reject</button>' : '<span class="s-' + x.status + '">' + STN[x.status] + '</span>' + resTxt(x)) + (x.dec_by ? '<div class="small mu">' + esc(x.dec_by) + '</div>' : '') + '</td></tr>';
  }).join('') + '</table>' : '<p class="mu">No changes yet.</p>';
}
// setting chunna: naam khud likhne ki jagah dropdown (hindi naam + [key] + abhi ki value) — galat setting chunne se bachao
var TOPK = ['target', 'hrtgt', 'ideal', 'batch', 'name', 'op', 'sh1', 'sh2', 'sh3', 'cycmin', 'runhold', 'offstop', 'phstop', 'rsnsec'];
function cfgNew(p, d) { return p.cfg_at !== d.cfg_at || JSON.stringify(p.cfg || {}) !== JSON.stringify(d.cfg || {}); }      // badlav lagne par portal "abhi" value badalta hai, cfg_at nahi
function curD() { return MS || ENG || TAB !== 'set' ? MD : SD; }      // MD = card panel / engineer page; SD = ⚙ Setting badlo tab
function vShort(v) { return String(v != null && typeof v === 'object' ? JSON.stringify(v) : v == null ? '' : v).slice(0, 30); }
function keyOpts(cfg) {
  var ks = Object.keys(cfg).filter(function (k) { return !NOCHG[k]; }), known = ks.length > 0;
  if (!known) ks = Object.keys(KN).filter(function (k) { return !NOCHG[k]; });      // board ki setting abhi nahi aayi: jaane-pehchane naam
  var lb = function (k) { return KN[k] || k; };
  var top = TOPK.filter(function (k) { return ks.indexOf(k) >= 0; }), rest = ks.filter(function (k) { return TOPK.indexOf(k) < 0; }).sort(function (a, b) { return lb(a).localeCompare(lb(b)); });
  var o = function (k) { return '<option value="' + esc(k) + '">' + esc(lb(k) + '  [' + k + ']' + (k in cfg ? '  —  now: ' + vShort(cfg[k]) : '')) + '</option>'; };
  return '<option value="">— Which setting to change? —</option>' + (top.length ? '<optgroup label="Most used">' + top.map(o).join('') + '</optgroup>' : '') + '<optgroup label="All others (A-Z)">' + rest.map(o).join('') + '</optgroup>';
}
function refreshKeyOpts(cfg) { document.querySelectorAll('#chgRows select.ck').forEach(function (s) { var v = s.value; s.innerHTML = keyOpts(cfg); s.value = v; keyHint(s); }); }
function addRow() {
  var D = curD(), w = document.createElement('div'); w.className = 'row chgrow';
  w.innerHTML = '<select class="ck" style="min-width:280px;max-width:440px">' + keyOpts((D && D.cfg) || {}) + '</select><span class="small mu cur" style="min-width:110px"></span><input class="cv" placeholder="new value" maxlength="200" style="flex:1;min-width:160px"><button type="button" class="sm bad" data-act="delrow">✖</button>';
  $('chgRows').appendChild(w);
}
ACT.addrow = function () { if ($('chgRows').children.length < 40) addRow(); };
ACT.delrow = function (el) { var r = el.closest('.chgrow'); if ($('chgRows').children.length > 1) r.remove(); else { r.querySelector('.ck').value = ''; r.querySelector('.cv').value = ''; keyHint(r.querySelector('.ck')); } };
function keyHint(el) {
  var D = curD(), k = el.value.trim().toLowerCase(), cfg = (D && D.cfg) || {}, row = el.closest('.chgrow'), s = row.querySelector('.cur'), cv = row.querySelector('.cv');
  s.textContent = k in cfg ? 'now: ' + vShort(cfg[k]) : k ? (D && Object.keys(cfg).length ? '⚠ this setting was not found on the board' : '') : '';
  cv.placeholder = k ? 'new value — ' + (KN[k] || k) + (k in cfg ? ' (now: ' + vShort(cfg[k]) + ')' : '') : 'new value';
  if (k && el.tagName === 'SELECT' && document.activeElement === el) cv.focus();
}
function sendChg(f, s, after) {
  var kv = {}, n = 0, bad = '', D = curD(), cfg = (D && D.cfg) || {}, lines = [];
  f.querySelectorAll('.chgrow').forEach(function (r) {
    var k = r.querySelector('.ck').value.trim().toLowerCase(), v = r.querySelector('.cv').value; if (!k && !v) return;
    if (!k) bad = bad || 'In every line, first pick the setting'; else if (!/^[a-z][a-z0-9]{0,15}$/.test(k)) bad = bad || ('Invalid setting name: "' + k + '"');
    kv[k] = v; n++; lines.push('• ' + (KN[k] || k) + ' [' + k + ']:  ' + (k in cfg ? vShort(cfg[k]) : '?') + '  →  ' + (v === '' ? '(empty)' : v));
  });
  if (bad) return toast(bad, true); if (!n) return toast('Pick at least one setting and enter a new value', true);
  if (!confirm('These settings will change on the board:\n\n' + lines.join('\n') + '\n\nSend now?')) return;
  api('/api/machine/change', { serial: s, kv: kv, note: fdata(f).note }).then(function (r) {
    if (ok(r, r.status === 'approved' ? '✔ Approved — sent at the next board hello (≈15 s)' : '✔ Sent — the super admin will approve')) { $('chgRows').innerHTML = ''; addRow(); f.reset(); after(); }
  });
}
FORM.chg = function (f) { var s = ME.role === 'admin' ? MS : ENG; sendChg(f, s, function () { loadMachine(s); }); };
FORM.note = function (f) { var s = ME.role === 'admin' ? MS : ENG; api('/api/machine/note', { serial: s, note: fdata(f).note }).then(function (r) { if (ok(r, '✔ Note added')) { f.reset(); loadMachine(s); } }); };
FORM.renew = function (f) { api('/api/machine/renew', { serial: ENG, code: fdata(f).code }).then(function (r) { if (ok(r, '✔ Renewed — valid until ' + fd(r.warranty_end))) { f.reset(); loadMachine(ENG); } }); };
function ymd(t) { if (!t) return ''; var d = new Date(t * 1000); return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
function curS() { return ME.role === 'admin' ? MS : ENG; }
ACT.waract = function () {
  var s = curS(), c = MD && MD.card; if (!s || !c) return; var a = new Date(), e = new Date(Date.now() + 365 * 86400000);
  if (!confirm('🛡 Activate the warranty?\n\n' + (c.machine_name || '') + ' (' + c.serial + ')\nFrom ' + pad(a.getDate()) + '-' + pad(a.getMonth() + 1) + '-' + a.getFullYear() + '  to  ' + pad(e.getDate()) + '-' + pad(e.getMonth() + 1) + '-' + e.getFullYear() + '  (1 year)\n\nOnce activated, only the super admin can change the dates. Are you sure?')) return;
  api('/api/machine/warranty_activate', { serial: s }).then(function (r) { if (ok(r, '✔ Warranty activated — valid until ' + fd(r.warranty_end))) { loadMachine(s); if (ME.role === 'admin') loadBoards(); } });
};
FORM.warset = function (f) {
  var d = fdata(f); if (!d.start || !d.end) return toast('Select both dates (to remove the warranty, use Remove warranty)', true);
  if (!confirm('Change the warranty dates?\n\n' + d.start + '  →  ' + d.end + '\nReason: ' + d.note + '\n\nBoth old and new dates are kept in the log. Are you sure?')) return;
  api('/api/admin/warranty_set', { serial: MS, start: d.start, end: d.end, note: d.note }).then(function (r) { if (ok(r, '✔ Warranty now from ' + fd(r.warranty_start) + ' to ' + fd(r.warranty_end))) { loadMachine(MS); loadBoards(); } });
};
ACT.warclr = function () {
  var n = prompt('Remove the warranty? (it will no longer be activated, and the board START lock is removed too). Enter the reason:', ''); if (!n) return;
  api('/api/admin/warranty_set', { serial: MS, start: '', end: '', note: n }).then(function (r) { if (ok(r, 'Warranty removed — now not activated')) { loadMachine(MS); loadBoards(); } });
};
function copyOld(t) {      // LAN par http:// = navigator.clipboard nahi milta, purana tareeka
  var a = document.createElement('textarea'); a.value = t; a.setAttribute('readonly', ''); a.style.position = 'fixed'; a.style.opacity = '0'; document.body.appendChild(a); a.select();
  var done = false; try { done = document.execCommand('copy'); } catch (e) { done = false; } a.remove();
  toast(done ? '📋 Token copied: ' + t : 'Copy failed — select the token manually: ' + t, !done);
}
ACT.copy = function (el) {
  var t = el.dataset.tok || ''; if (!t) return;
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t).then(function () { toast('📋 Token copied: ' + t); }, function () { copyOld(t); }); else copyOld(t);
};
ACT.toknew = function (el) {
  var s = el.dataset.s; if (!s || !confirm('Create a new token (' + s + ')? The old token stops working immediately — engineers will need the new token.')) return;
  api('/api/admin/token_new', { serial: s }).then(function (r) { if (ok(r, '✔ New token: ' + r.token)) { TKSIG = ''; loadBoards(); } });
};
ACT.tokdel = function (el) {      // 0.9.7: token hatao = machine hatao, board wapas stock
  var s = el.dataset.s, b = B.boards.filter(function (x) { return x.serial === s; })[0]; if (!b) return;
  var n = prompt('🗑 Remove the machine token?\n\n' + b.company + ' · ' + b.machine_id + ' (' + (b.machine_name || b.machine_id) + ')  —  board ' + s + '\nToken: ' + b.token + '\n\n' +
    '• The token stops working at once — engineers can no longer open this machine.\n• The machine card disappears from 🏭 Machines; the board goes back to "New boards (stock)" — you can give it a new token later.\n' +
    '• Pending setting changes / OTA requests / code uploads for it are cancelled.\n• The board itself keeps running (count etc.); its history and warranty stay with the board.\n\nReason (optional) — then OK:', '');
  if (n === null) return;
  api('/api/admin/unassign', { serial: s, note: n }).then(function (r) { if (ok(r, '✔ Token removed — ' + s + ' is a new (stock) board again')) { TKSIG = ''; loadBoards(); } });
};
ACT.renew = function () { if (!confirm('Extend the warranty by +1 year (365 days)?')) return; api('/api/admin/renew', { serial: MS, days: 365 }).then(function (r) { if (ok(r, '✔ Now valid until ' + fd(r.warranty_end))) { loadMachine(MS); loadBoards(); } }); };
ACT.rcode = function () {
  api('/api/admin/renew_code', { serial: MS }).then(function (r) {
    if (!ok(r)) return; clearInterval(CODE_T); var end = Date.now() + 60000;
    function paint() { var e = $('mCode'); if (!e) return clearInterval(CODE_T); var s = Math.ceil((end - Date.now()) / 1000); e.innerHTML = s > 0 ? '<span class="code">' + esc(r.code) + '</span> <span class="small mu">' + s + ' s</span>' : '<span class="mu">Code expired — create a new one</span>'; if (s <= 0) clearInterval(CODE_T); }
    paint(); CODE_T = setInterval(paint, 500);
  });
};
FORM.usbcode = function (f) {          // 0.7: board password bhool gaye -> U2.9 board ka USB 10 min khulta hai
  var d = fdata(f); if (!MS) return;
  if (!confirm('Create a USB unlock code for ' + MS + '?\n\nAnyone with this code and a USB cable can change this board for 10 min. Give it only to the person at the machine. It is kept in the log.')) return;
  api('/api/admin/usb_code', { serial: MS, note: d.note }).then(function (r) {
    if (!ok(r)) return; var e = $('mUsb'); if (e) e.innerHTML = '<span class="code">' + esc(r.code) + '</span> <span class="small mu">works until ' + fdt(r.exp) + '</span>';
  });
};
ACT.fetch = function (el) {
  var tabSet = !MS && !ENG && TAB === 'set', s = tabSet ? el.dataset.s : ME.role === 'admin' ? MS : ENG; if (!s) return;
  api('/api/machine/fetch', { serial: s }).then(function (r) { if (ok(r, '⟳ Full settings arrive at the next board hello (≈15 s)')) { if (tabSet) loadSet(); else loadMachine(s); } });
};
ACT.dl = function () { if (!MD) return; var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(MD, null, 2)], { type: 'application/json' })); a.download = MD.card.serial + '_' + (MD.card.machine_id || 'stock') + '_' + fd(nowS()) + '.json'; document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000); };

// ================= service engineer =================
function engHome(withPw) {      // 0.9.9: jo post me tick ho wahi panel
  return (canP('open') ? '<div class="panel" style="max-width:560px"><h3>Open machine</h3><p class="mu small">Enter the machine token you got from the super admin (e.g. CNC07-K7Q2XM).</p><form data-form="tok" class="row"><input name="token" placeholder="Machine token" maxlength="40" autocomplete="off" required style="flex:1;font:600 16px ui-monospace,Consolas,monospace;text-transform:uppercase"><button class="pri">Open</button></form></div>' :
      '<div class="panel" style="max-width:560px"><h3>Open machine</h3><p class="mu small">Your post (' + esc(ME.post || '') + ') is not allowed to open machines with a token — ask the super admin.</p></div>') +
    (canP('qr') ? '<div class="panel"><h3>🔎 Board history — QR scan</h3>' + histForm('hiOut') + '<div class="small mu">Scan the board label QR with the scanner (gun) — it presses Enter by itself. Or type the serial (RF26-000005) / MAC. Shows immediately: when it came from the factory, self-test, who approved it, which company / machine it is installed on, warranty from / to (who activated it), OTA, service notes. View only — changes need the machine token.</div><div id="hiOut"></div></div>' : '') +
    '<div class="panel"><h3>Machines opened in this login</h3><div class="grid" id="egrid"><span class="mu">…</span></div></div>' +
    '<div class="panel small mu">🔐 Your post <b>' + esc(ME.post || '') + '</b> allows: ' + ((ME.perms || DEFP).map(function (k) { return PNAME[k] || k; }).join(' · ') || 'nothing yet') + '</div>' +
    (withPw ? '<div class="panel" style="max-width:640px"><h3>My password</h3>' + pwForm() + '</div>' : '');
}
var PNAME = { open: '🔑 open machines with token', change: '⚙ send setting changes', ota: '⬆ request OTA', code: '📄 upload code', warranty: '🛡 warranty', qr: '🔎 QR history', all: '🏭 see all machines', direct: '⚡ changes / OTA without approval', token: '🎫 machine tokens', boards: '🆕 new boards' };
function vEng() {
  if (ENG) return vMachine($('app'), false);
  if (engExtra()) {      // extra tick = tab wala page (admin jaisa, sirf apne tab)
    if (!engTabs().some(function (x) { return x[0] === TAB; })) TAB = 'home';
    $('app').innerHTML = '<div class="tabs" id="tabs"></div><div id="fbar"></div><div id="tabBody"></div>'; tabs(); showTab(); return;
  }
  $('app').innerHTML = engHome(true);
  loadEngList();
}
function loadEngList() { api('/api/eng/list').then(function (r) { if (!r.ok || !$('egrid')) return; $('egrid').innerHTML = r.boards.length ? r.boards.map(function (b) { return cardH(b, nowS()); }).join('') : '<span class="mu">None yet — enter a token above.</span>'; }); }
FORM.tok = function (f) { api('/api/eng/open', { token: fdata(f).token }).then(function (r) { if (ok(r, '✔ Machine opened')) { ENG = r.serial; MD = null; vMachine($('app'), false); } }); };

// ================= events =================
document.addEventListener('click', function (e) { var el = e.target.closest('[data-act]'); if (!el) return; var f = ACT[el.dataset.act]; if (f) { e.preventDefault(); f(el); } });
document.addEventListener('submit', function (e) { var f = e.target.closest('form[data-form]'); if (!f) return; e.preventDefault(); var h = FORM[f.dataset.form]; if (h) h(f); });
document.addEventListener('change', function (e) { var el = e.target; if (el.dataset && el.dataset.chg && CHG[el.dataset.chg]) CHG[el.dataset.chg](el); });
document.addEventListener('input', function (e) { var el = e.target; if (el.dataset && el.dataset.inp && CHG[el.dataset.inp]) CHG[el.dataset.inp](el); if (el.classList && el.classList.contains('ck')) keyHint(el); });
document.addEventListener('keydown', function (e) { if (e.key !== 'Escape') return; if ($('frDiffW')) frDiffClose(); else if ($('lblw')) lblClose(); else if (SV) svClose(); else if (MS) closeModal(); });
boot();
})();
