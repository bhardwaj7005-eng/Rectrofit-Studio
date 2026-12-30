#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RECTROFIT Cloud — DEMO server  (sirf Python, koi extra package nahi)

  Factory (pehla code)   : board  -> /api/dev/register (factory key)  -> SERIAL number (RF26-000001) + board ki apni key
  Super admin            : serial ko company + machine se jodo -> machine TOKEN (MACHINEID-XXXXXX), engineer (max 10),
                           badlav approve, warranty renew / 6 ank ka renew code (1 min)
  Service engineer       : apna login + password, phir machine token -> us machine ka dashboard, data, setting badlav (approve ke baad board par)
  Board                  : /api/dev/hello (har 15 s) -> card green, approved badlav board ko, warranty khatam = lock (board agla START rokta hai)
  Warranty (0.5)         : apne aap shuru NAHI hoti — machine par lagate waqt engineer (token se) ya super admin "Warranty activate" dabaye
                           (aaj se 1 saal). Taareekh haath se sirf super admin badalta hai (wajah ke saath, log me).

Chalao:   python server.py                      -> http://127.0.0.1:8800
          set RF_HOST=0.0.0.0 & python server.py  (LAN se bhi)
Internet par sirf HTTPS (reverse proxy, jaise Caddy / nginx) ke peeche chalao, aur RF_SECURE=1 rakho.
"""
import os, sys, json, time, sqlite3, hashlib, hmac, secrets, threading, re, math, socket, base64, subprocess, shutil, difflib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

VERSION = "0.9.9.8-demo"   # 0.9.9.8: PC ka licence portal se band (Block) / chalu, aur har PC ka live haal (aaj ke test, OK / NG). 0.9.9.7: licence number daalne par bhi super admin ka Approve zaroori. 0.9.9.6: licence number (sirf PC ka naam -> number apne aap; ek number = ek PC). 0.9.9.5: Software licences tab — Itsybizz Hardness Tester (PC program) ka activation code yahin se (rflic.py, RF_LIC_KEY). # 0.9.9.4: purane users (0.9.9.3 se pehle bane) ka password agle login par list me aa jaata hai — sirf agar user ne kabhi khud nahi badla (log me "changed own password" nahi)
# 0.9.9.3: Users list me password (👁) — jo super admin ne set kiya, jab tak user khud na badle (user ka apna = kisi ko nahi)
# 0.9.9.2: U3.3 — board par (Studio LAN / USB) kiya badlav = yahan Approvals me; U3.3+ firmware me portal-link nishaan zaroori; U3.3 board ko purana firmware nahi
# 0.9.9.1: DEPLOY — HTTPS proxy (Caddy) ke peeche RF_TRUST_PROXY=1 = asli client IP X-Forwarded-For se (rate-limit / log sahi), deploy\ package · 0.9.9: ACCESS TICKS post par (engineer default auto-tick, super admin badle; extra: sab machines, bina approval, token, naye board) · 0.9.8.2: serial wapas RF26-000016 (sirf number; date/time history me) · 0.9.8.1: default post "IoT Engineer" (Service engineer access) · 0.9.8: POST (pad) — super admin pehle post banaye (naam + access), user banate waqt post chuno, naam ke saath post har jagah; super admin sirf EK · 0.9.7: 🗑 token hatao (board wapas stock) + 👥 Users tab (role dropdown: Super admin / Service engineer) + naya serial me date (RF261224-013) · 0.9.6: engineer seedha .ino upload -> portal isi PC par arduino-cli se compile (safe #include check) -> super admin code-diff dekh kar approve · 0.9.5: engineer machine page se apni .bin (Arduino Export Compiled Binary) upload -> super admin Approve = portal khud sign + OTA · 0.9.4: U3.2 LAN watchdog "nrst" = log "LAN froze — Ethernet restarted by itself" · 0.9.3: OTA ✅ sirf jab board 3 min chal kar naya firmware pakka kare (pehle band = rollback, saaf likha); list me har board ki aakhri OTA · 0.9.2: I/O jig test (F1.5) — approve + label sirf PASS ke baad; ↩ Undo reject ·0.9.1: Studio password khud portal se (factory key) · 0.9: har board ka apna password (F1.4) + password label · 0.8.1: label seedha TSC (TSPL) · 0.2: asli U2.6 board — aadha laga / board ka mana, setting list chapti, cloud keys sirf Studio se
                         # 0.3: Studio jaisa view (Setup + Live 2 s) + signed cloud OTA (U2.7) + purana page = "F5 karo"
                         # 0.4: FACTORY firmware (F1.0): naya board self-test -> portal approval -> serial + key -> apne aap universal OTA; QR label (TSC); MAC se tracing
                         # 0.5: warranty sirf button se (engineer / super admin), taareekh sirf super admin; QR se board ka itihaas (har engineer, sirf dekhna);
                         #      factory self-test FAULT = portal par alert; FACTORY firmware (F1.x) bhi upload -> factory mode wale board khud update
                         # 0.6: all user-visible messages (errors, log, board msg) in English
APPV = "0.8"          # web/app.js isi version ka header bhejta hai — purana khula page (F5 nahi) setting / OTA nahi bhej sakta
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rfsig            # firmware signature check (ECDSA P-256) — gupt key yahan kabhi nahi, sirf public key (fw_pubkey.txt)
import rflic            # 0.9.9.5: PC program (Hardness Tester) ka activation code — Ed25519, sirf stdlib
import qr               # 0.4: board label ka QR (sirf stdlib)
DB_PATH = os.environ.get("RF_DB") or os.path.join(HERE, "data", "cloud.db")
WEB = os.path.join(HERE, "web")
HOST = os.environ.get("RF_HOST", "127.0.0.1"); PORT = int(os.environ.get("RF_PORT", "8800"))
SECURE = os.environ.get("RF_SECURE") == "1"
# 0.9.9.1: internet par portal Caddy (HTTPS) ke peeche 127.0.0.1 par chalta hai — tab har request "127.0.0.1" se dikhti.
# RF_TRUST_PROXY=1 = sirf jab request khud 127.0.0.1 / ::1 (proxy) se aaye, client IP X-Forwarded-For ki AAKHRI entry se (Caddy wahi likhta hai).
TRUST_PROXY = os.environ.get("RF_TRUST_PROXY") == "1"
IP_RE = re.compile(r"^[0-9A-Fa-f:.]{2,45}$")
MAX_ENG = 10            # active service engineer zyada se zyada
ONLINE_S = 90           # itni der hello nahi = offline (board har 15 s bhejta hai)
WARRANTY_D = 365
SESSION_S = 12 * 3600
CODE_S = 60             # renew code 1 min
HELLO_S = 15
DAY = 86400
SECRET_KEYS = {"pw", "bpw", "wpass", "apikey", "stkey", "tgtok", "mlpass", "cldkey"}    # portal par na dikhe, na badle (board bhi na bheje)
NET_KEYS = {"ethip", "ethgw", "ethmask", "wssid", "wifi", "board"}   # door se badla to board offline ho sakta hai -> sirf Studio se
CLOUD_KEYS = {"cldon", "cldurl", "cldser", "clddo", "cldinv"}         # cloud link / START permit DO: sirf machine par Studio se (board bhi mana karta hai)
RO_KEYS = {"fw", "emac", "mbrts", "bpwdef", "tgset", "mlset", "cldset"}   # board sirf batata hai, badalta nahi
# board ki setting me list -> alag-alag setting (wahi naam jo board ka cfgSet samajhta hai: sn0, r3, pt1, sx0 ...)
ARR_KEYS = {"deb": "deb", "sn": "sn", "fn": "fn", "rules": "r", "parts": "pt", "mnt": "mt", "mbt": "mbt"}
STEP_KEYS = {"steps": ("sx", "sp", "smn", "smx"), "bsteps": ("bsx", "bsp", "bsmn", "bsmx")}
ALPH = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
LOGIN_RE = re.compile(r"^[A-Za-z0-9._-]{3,32}$")
KEY_RE = re.compile(r"^[a-z][a-z0-9]{0,15}$")

os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
CON = sqlite3.connect(DB_PATH, check_same_thread=False, isolation_level=None)
CON.row_factory = sqlite3.Row
LOCK = threading.RLock()
CON.executescript("""
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, login TEXT UNIQUE NOT NULL COLLATE NOCASE, name TEXT, phone TEXT, role TEXT NOT NULL,
  pw TEXT NOT NULL, active INTEGER DEFAULT 1, created INTEGER, last_login INTEGER, bad INTEGER DEFAULT 0, lock_until INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(sh TEXT PRIMARY KEY, uid INTEGER, exp INTEGER, mach TEXT DEFAULT '[]', bad_tok INTEGER DEFAULT 0, tok_lock INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS companies(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL COLLATE NOCASE, created INTEGER);
CREATE TABLE IF NOT EXISTS boards(serial TEXT PRIMARY KEY, mac TEXT UNIQUE, kind TEXT, fw TEXT, key_hash TEXT, created INTEGER, flashes INTEGER DEFAULT 1,
  company_id INTEGER, machine_id TEXT, machine_name TEXT, token TEXT UNIQUE, token_at INTEGER, assigned_at INTEGER, assigned_by TEXT,
  first_online INTEGER, warranty_end INTEGER, last_seen INTEGER, ip TEXT, data TEXT, cfg TEXT, cfg_at INTEGER, want_cfg INTEGER DEFAULT 0,
  last_eng TEXT, last_eng_at INTEGER);
CREATE TABLE IF NOT EXISTS changes(id INTEGER PRIMARY KEY, serial TEXT, kv TEXT, note TEXT, by_name TEXT, by_role TEXT, at INTEGER, status TEXT,
  dec_by TEXT, dec_at INTEGER, sent_at INTEGER, result TEXT, done_at INTEGER);
CREATE TABLE IF NOT EXISTS codes(id INTEGER PRIMARY KEY, serial TEXT, h TEXT, exp INTEGER, by_name TEXT, used INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS log(id INTEGER PRIMARY KEY, at INTEGER, who TEXT, serial TEXT, kind TEXT, what TEXT);
CREATE INDEX IF NOT EXISTS log_serial ON log(serial, id);
CREATE INDEX IF NOT EXISTS ch_serial ON changes(serial, id);
CREATE TABLE IF NOT EXISTS firmware(id INTEGER PRIMARY KEY, ver TEXT, size INTEGER, sha TEXT, sig TEXT, keyid TEXT, file TEXT, note TEXT,
  by_name TEXT, at INTEGER, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS ota(id INTEGER PRIMARY KEY, serial TEXT, fw_id INTEGER, ver TEXT, from_ver TEXT, note TEXT, by_name TEXT, by_role TEXT,
  at INTEGER, status TEXT, dec_by TEXT, dec_at INTEGER, st TEXT, pct INTEGER DEFAULT 0, err TEXT, st_at INTEGER, ok_at INTEGER, done_at INTEGER);
CREATE INDEX IF NOT EXISTS ota_serial ON ota(serial, id);
CREATE TABLE IF NOT EXISTS enroll(id INTEGER PRIMARY KEY, mac TEXT UNIQUE NOT NULL, bmac TEXT, nonce_h TEXT, ip TEXT, src_ip TEXT, fw TEXT, kind TEXT,
  tests TEXT, di INTEGER DEFAULT 0, up INTEGER DEFAULT 0, first_at INTEGER, last_at INTEGER, status TEXT, serial TEXT, dec_by TEXT, dec_at INTEGER,
  key_at INTEGER, note TEXT, warn TEXT);
CREATE INDEX IF NOT EXISTS enroll_st ON enroll(status, last_at);
CREATE TABLE IF NOT EXISTS fw_req(id INTEGER PRIMARY KEY, serial TEXT, ver TEXT, size INTEGER, sha TEXT, file TEXT, note TEXT, by_name TEXT, by_uid INTEGER,
  at INTEGER, status TEXT, dec_by TEXT, dec_at INTEGER, dec_note TEXT, fw_id INTEGER, ota_id INTEGER, ota_err TEXT);
CREATE INDEX IF NOT EXISTS fwreq_st ON fw_req(status, id);
CREATE TABLE IF NOT EXISTS posts(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL COLLATE NOCASE, role TEXT NOT NULL, created INTEGER, by_name TEXT);
CREATE TABLE IF NOT EXISTS lic(id INTEGER PRIMARY KEY, req TEXT UNIQUE NOT NULL, pc TEXT, app TEXT, ver TEXT, ip TEXT, at INTEGER, seen INTEGER, status TEXT,
  code TEXT, dec_by TEXT, dec_at INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS lic_keys(id INTEGER PRIMARY KEY, k TEXT UNIQUE NOT NULL, pc TEXT, at INTEGER, by_name TEXT, used_req TEXT, used_at INTEGER, used_pc TEXT, used_ip TEXT);
""")
for _t, _c in (("boards", "cfg_raw TEXT"), ("boards", "live TEXT"), ("boards", "live_at INTEGER"), ("boards", "live_until INTEGER DEFAULT 0"), ("boards", "safe INTEGER"),
               ("boards", "warranty_start INTEGER"), ("boards", "warranty_by TEXT"), ("enroll", "fault TEXT"), ("enroll", "ferr TEXT"),
               ("enroll", "lock INTEGER DEFAULT 0"), ("enroll", "usblock INTEGER"), ("enroll", "lockerr TEXT"), ("enroll", "lock_at INTEGER"),
               ("boards", "bpw TEXT"), ("boards", "bpw_at INTEGER"),
               ("enroll", "io TEXT"), ("enroll", "ioreq INTEGER"), ("enroll", "ioreq_by TEXT"), ("enroll", "ioreq_at INTEGER"),
               ("fw_req", "kind TEXT DEFAULT 'bin'"), ("fw_req", "src TEXT"), ("fw_req", "err TEXT"), ("users", "post_id INTEGER"), ("posts", "perms TEXT"), ("users", "pw_view TEXT"), ("users", "pw_by TEXT"),
               ("lic", "mname TEXT"), ("lic", "mid TEXT"), ("lic", "stats TEXT"), ("lic", "ping INTEGER")):     # purane DB me naye column (0.8: USB lock; 0.9: har board ka apna password; 0.9.2: I/O jig test)
    try: CON.execute(f"ALTER TABLE {_t} ADD COLUMN {_c}")
    except sqlite3.OperationalError: pass
CON.execute("UPDATE boards SET warranty_start=first_online, warranty_by='automatic (up to 0.4: first online)' "
            "WHERE warranty_end > 0 AND warranty_start IS NULL")        # 0.4 tak warranty pehli online par shuru hoti thi
CON.execute("UPDATE boards SET warranty_by='automatic (up to 0.4: first online)' WHERE warranty_by='apne aap (0.4 tak: pehli online)'")   # 0.6: purane label English
CON.execute("UPDATE boards SET warranty_by=REPLACE(warranty_by, ' (haath se)', ' (manual)') WHERE warranty_by LIKE '% (haath se)'")
FW_DIR = os.path.join(os.path.dirname(DB_PATH), "fw"); os.makedirs(FW_DIR, exist_ok=True)
PUBKEY_FILE = os.environ.get("RF_FW_PUBKEY") or os.path.join(HERE, "fw_pubkey.txt")
FW_REQ_DIR = os.path.join(FW_DIR, "req"); os.makedirs(FW_REQ_DIR, exist_ok=True)       # 0.9.5: engineer ki .bin (abhi sign nahi) — super admin approve tak yahan
# 0.9.5: super admin "Approve" = portal khud sign kare. Gupt key sirf is PC par (RECTROFIT\_FW_SIGN_KEY) — kabhi print / log / API me nahi. Test: RF_SIGN_KEY_DIR
SIGN_KEY_FILE = os.path.join(os.environ.get("RF_SIGN_KEY_DIR") or os.path.join(os.path.dirname(HERE), "_FW_SIGN_KEY"), "fw_sign_private.key")
# 0.9.6: engineer seedha .ino de -> portal isi PC par Studio wale arduino-cli se compile kare (sahi board setting apne aap)
UNI_SRC = os.environ.get("RF_UNI_SRC") or os.path.join(os.path.dirname(HERE), "RECTROFIT_Universal")      # official sketch (diff + saath ki .h/.cpp)
ARDUINO_CLI = os.environ.get("RF_ARDUINO_CLI") or os.path.join(os.path.dirname(HERE), "RECTROFIT_Studio2", "arduino-cli.exe")
ARDUINO_CFG = os.environ.get("RF_ARDUINO_CFG") or os.path.join(os.path.dirname(HERE), "RECTROFIT_Studio2", "arduino-cli.yaml")
FAKE_COMPILER = os.environ.get("RF_FAKE_COMPILER", "")          # sirf test: asli compile ki jagah ek python script
UNI_FQBN = "esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi"     # Studio DEFAULT_FQBN jaisa
BUILD_DIR = os.path.join(FW_DIR, "build")
COMPILE_LOCK = threading.Lock()
CON.execute("UPDATE fw_req SET status='failed', err='The portal restarted during the compile — upload the .ino again' WHERE status='compiling'")
OTA_ACTIVE = ("pending", "approved", "running", "restarting")
LIVE_S = 60             # Live / Studio khula: board itni der har 2 s (page har 2 s badhata hai; band kiya = 1 min me wapas 15 s)

# ---------------- chhote helper ----------------
def now(): return int(time.time())
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def q(sql, *a):
    with LOCK: return CON.execute(sql, a).fetchall()
def q1(sql, *a):
    r = q(sql, *a); return r[0] if r else None
def ex(sql, *a):
    with LOCK: return CON.execute(sql, a).lastrowid
def jl(s, d=None):
    try: return json.loads(s) if s else (d if d is not None else {})
    except ValueError: return d if d is not None else {}
def txt(v, n):
    return re.sub(r"[\x00-\x1f\x7f]", "", str(v if v is not None else "")).strip()[:n]
def meta(k, v=None):
    if v is None:
        r = q1("SELECT v FROM meta WHERE k=?", k); return r["v"] if r else None
    ex("INSERT INTO meta(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", k, str(v))
def log(who, serial, kind, what):
    ex("INSERT INTO log(at,who,serial,kind,what) VALUES(?,?,?,?,?)", now(), who or "", serial or "", kind, str(what)[:400])
class ApiErr(Exception):
    def __init__(s, msg, code=400): super().__init__(msg); s.msg = msg; s.code = code
def need(c, msg, code=400):
    if not c: raise ApiErr(msg, code)
def pw_hash(p, it=200_000):
    s = secrets.token_bytes(16)
    return f"pbkdf2${it}${s.hex()}${hashlib.pbkdf2_hmac('sha256', p.encode(), s, it).hex()}"
def pw_ok(p, st):
    try:
        _, it, s, h = st.split("$")
        return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", str(p).encode(), bytes.fromhex(s), int(it)).hex(), h)
    except Exception: return False
DUMMY_PW = pw_hash(secrets.token_hex(8))
def pw_rule(p): need(isinstance(p, str) and 8 <= len(p) <= 64, "Password must be 8 to 64 characters")
def sval(v):
    if isinstance(v, bool): return "1" if v else "0"
    if isinstance(v, float) and v.is_integer(): v = int(v)
    return "" if v is None else str(v)[:200]
def flat_cfg(cfg):
    """board ki poori setting -> {naam: text}; secret kabhi nahi; list -> sn0..sn7, r0..r23 ..."""
    out = {}
    for k, v in cfg.items():
        k = txt(k, 16)
        if not k or k in SECRET_KEYS: continue
        if k in ARR_KEYS and isinstance(v, list):
            for i, x in enumerate(v[:32]): out[f"{ARR_KEYS[k]}{i}"] = sval(x)
        elif k in STEP_KEYS and isinstance(v, list):
            for i, s in enumerate(v[:16]):
                if isinstance(s, dict):
                    for f, nk in zip(("n", "p", "min", "max"), STEP_KEYS[k]): out[f"{nk}{i}"] = sval(s.get(f))
        elif not isinstance(v, (dict, list)): out[k] = sval(v)
    return out
def norm_mac(m):
    h = re.sub(r"[^0-9A-Fa-f]", "", str(m or "")).upper()
    return ":".join(h[i:i + 2] for i in range(0, 12, 2)) if len(h) == 12 else ""
def new_serial():
    with LOCK:
        n = int(meta("serial_n") or 0) + 1; meta("serial_n", n)
        # 0.9.8.2 (user): serial sirf number — RF + saal (26) + "-" + 6 ank (RF26-000016). Asli date/time history me (Register, OTA, warranty, log)
        # (0.9.7 ka date wala RF261224-013 wapas liya — asli portal par kabhi nahi bana; dhoondh dono roop pehchanti hai)
        return "RF%s-%06d" % (time.strftime("%y"), n)
SERIAL_RE = r"RF(?:\d{2}-\d{6}|\d{6}-\d{3,6})"          # RF26-000012 (+ 0.9.7 test wala date roop)
def new_token(mid):
    base = re.sub(r"[^A-Z0-9]", "", (mid or "M").upper())[:12] or "M"
    while True:
        t = base + "-" + "".join(secrets.choice(ALPH) for _ in range(6))
        if not q1("SELECT 1 FROM boards WHERE token=?", t): return t
def norm_tok(t): return re.sub(r"\s", "", str(t or "")).upper()[:40]
def upd(serial, d):
    if d: ex("UPDATE boards SET " + ", ".join(f"{k}=?" for k in d) + " WHERE serial=?", *d.values(), serial)   # keys sirf code se
with LOCK:
    if not meta("factory_key"): meta("factory_key", "FK-" + secrets.token_hex(16))
    if not q1("SELECT 1 FROM posts"):          # 0.9.8: pehli baar — 2 default post; purane user unme (super admin = IoT Manager)
        _pa = ex("INSERT INTO posts(name,role,created,by_name) VALUES(?,?,?,?)", "IoT Manager", "admin", now(), "portal (default)")
        _pe = ex("INSERT INTO posts(name,role,created,by_name) VALUES(?,?,?,?)", "Service Engineer", "eng", now(), "portal (default)")
        ex("UPDATE users SET post_id=? WHERE role='admin' AND post_id IS NULL", _pa); ex("UPDATE users SET post_id=? WHERE role='eng' AND post_id IS NULL", _pe)
    if not meta("post_iot_eng"):               # 0.9.8.1 (user): "IoT Engineer" post bhi pehle se — Service engineer access; ek hi baar (delete kiya to wapas nahi)
        if not q1("SELECT 1 FROM posts WHERE name='IoT Engineer'"): ex("INSERT INTO posts(name,role,created,by_name) VALUES(?,?,?,?)", "IoT Engineer", "eng", now(), "portal (default)")   # perms NULL = default ticks
        meta("post_iot_eng", 1)

# ---------------- board ka haal (card) ----------------
def board(serial):
    b = q1("SELECT * FROM boards WHERE serial=?", str(serial or "")); need(b, "Board not found", 404); return b
def bview(b, t, admin):
    d = jl(b["data"]); co = q1("SELECT name FROM companies WHERE id=?", b["company_id"]) if b["company_id"] else None
    online = bool(b["last_seen"]) and t - b["last_seen"] <= ONLINE_S
    stage = "stock" if not b["machine_id"] else ("assigned" if not b["first_online"] else "active")
    expired = bool(b["warranty_end"]) and t > b["warranty_end"]
    days = math.ceil((b["warranty_end"] - t) / DAY) if b["warranty_end"] else None
    o = {"serial": b["serial"], "kind": b["kind"], "fw": b["fw"], "company": co["name"] if co else "", "machine_id": b["machine_id"] or "",
         "machine_name": b["machine_name"] or "", "stage": stage, "online": online,
         "color": "grey" if stage == "stock" else "blue" if stage == "assigned" else ("green" if online else "red"),
         "last_seen": b["last_seen"] or 0, "ip": b["ip"] or "", "created": b["created"], "first_online": b["first_online"] or 0,
         "warranty_start": b["warranty_start"] or 0, "warranty_by": b["warranty_by"] or "", "war": "expired" if expired else ("on" if b["warranty_end"] else "none"),
         "warranty_end": b["warranty_end"] or 0, "days_left": days, "expired": expired, "last_eng": b["last_eng"] or "",
         "last_eng_at": b["last_eng_at"] or 0, "state": txt(d.get("state"), 16), "count": d.get("count"), "today": d.get("today"),
         "pending": q1("SELECT COUNT(*) n FROM changes WHERE serial=? AND status='pending'", b["serial"])["n"]}
    if admin: o.update(token=b["token"] or "", mac=b["mac"], flashes=b["flashes"], assigned_at=b["assigned_at"] or 0)
    return o
def warranty_txt(b):
    return time.strftime("%d-%m-%Y", time.localtime(b["warranty_end"])) if b["warranty_end"] else "-"
def fw_tuple(v):
    m = re.match(r"^U(\d{1,2})\.(\d{1,2})", str(v or "")); return (int(m.group(1)), int(m.group(2))) if m else (0, 0)
def ff_tuple(v):                 # FACTORY firmware version (F1.1 -> (1, 1))
    m = re.match(r"^F(\d{1,2})\.(\d{1,2})", str(v or "")); return (int(m.group(1)), int(m.group(2))) if m else (0, 0)
def is_ffw(v): return ff_tuple(v) > (0, 0)
def uni_fws(): return [r for r in q("SELECT * FROM firmware WHERE active=1") if fw_tuple(r["ver"]) >= (2, 7)]       # machine wala (universal) firmware
def ffw_top():
    fs = [r for r in q("SELECT * FROM firmware WHERE active=1") if is_ffw(r["ver"])]
    return max(fs, key=lambda r: (ff_tuple(r["ver"]), r["id"])) if fs else None
def day_txt(ts): return time.strftime("%d-%m-%Y", time.localtime(ts)) if ts else "-"
def ota_capable(v): return fw_tuple(v) >= (2, 7) or bool(re.match(r"^F\d{1,2}\.\d", str(v or "")))      # U2.7+ ya FACTORY (F1.0) firmware
def pubkey():
    try: return rfsig.pub_from_hex(open(PUBKEY_FILE, encoding="utf-8").read())
    except (OSError, ValueError): return None
def ota_view(j):
    return {k: j[k] for k in ("id", "ver", "from_ver", "note", "by_name", "by_role", "at", "status", "dec_by", "dec_at", "st", "pct", "err", "st_at", "done_at")}
def ota_end(j, status, what, t):
    ex("UPDATE ota SET status=?, done_at=?, err=COALESCE(?, err) WHERE id=?", status, t, None if status == "done" else what, j["id"])
    log("board", j["serial"], "ota", f"OTA #{j['id']} ({j['ver']}): " + what)

# ---------------- routes ----------------
ROUTES = {}
def route(method, path, role=None):        # role: None = khula, any = login, admin, eng, dev = board, factory = factory key
    def deco(f): ROUTES[(method, path)] = (f, role); return f
    return deco
class Ctx:
    def __init__(s, **k): s.__dict__.update(k)
ROLES = {"admin": "Super admin", "eng": "Service engineer"}
def post_name(u):                          # 0.9.8: user ki post (pad) — nahi to role ka naam
    p = q1("SELECT name FROM posts WHERE id=?", u["post_id"]) if u["post_id"] else None
    return p["name"] if p else ROLES.get(u["role"], u["role"])
def uname(c): return f"{c.user['name'] or c.user['login']} ({c.user['login']}) · {post_name(c.user)}"
# 0.9.9 (user): ACCESS TICKS post par — Service engineer post banate hi default kaam apne aap tick; super admin tick / untick kar sake.
# Super admin = sab, lock. Firmware sign, users / posts, factory key, board password, USB lock, warranty date = hamesha sirf super admin.
PERMS = [("open", "Open a machine with its machine token (live, setup, Studio view, history, notes)", 1),
         ("change", "Send setting changes", 1),
         ("ota", "Request a firmware update (OTA)", 1),
         ("code", "Upload code (.ino / .bin) for a machine", 1),
         ("warranty", "Activate warranty / enter a renewal code", 1),
         ("qr", "QR scan — board history", 1),
         ("all", "See ALL machines without a token (view only)", 0),
         ("direct", "Settings and OTA apply directly — no approval", 0),
         ("token", "Machine token: create, new token, remove", 0),
         ("boards", "New boards: approve factory test, I/O test, print label (no USB lock, no password label)", 0)]
PERM_KEYS = [p[0] for p in PERMS]; DEF_PERMS = [p[0] for p in PERMS if p[2]]; PERM_NAME = {p[0]: p[1] for p in PERMS}
def perms_of(u):
    if u["role"] == "admin": return list(PERM_KEYS)
    p = q1("SELECT perms FROM posts WHERE id=?", u["post_id"]) if u["post_id"] else None
    v = jl(p["perms"], None) if p and p["perms"] else None
    return [k for k in PERM_KEYS if k in v] if isinstance(v, list) else list(DEF_PERMS)
def can(c, k): return bool(c.user) and (c.user["role"] == "admin" or k in perms_of(c.user))
def need_perm(c, k): need(can(c, k), f"Your post ({post_name(c.user)}) does not allow this: {PERM_NAME[k]} — ask the super admin to tick it", 403)
def clean_perms(v):
    need(isinstance(v, list) and all(isinstance(x, str) for x in v), "Access ticks: a list"); return [k for k in PERM_KEYS if k in v]
def first_post(role):
    p = q1("SELECT id FROM posts WHERE role=? ORDER BY id", role); return p["id"] if p else None

@route("GET", "/api/me")
def r_me(c):
    if not c.user: return {"ok": False, "setup": not q1("SELECT 1 FROM users"), "version": VERSION}
    return {"ok": True, "user": {"login": c.user["login"], "name": c.user["name"], "role": c.user["role"], "post": post_name(c.user), "perms": perms_of(c.user)},
            "version": VERSION, "max_eng": MAX_ENG}

@route("POST", "/api/setup")
def r_setup(c):
    with LOCK:
        need(not q1("SELECT 1 FROM users"), "Super admin already exists — please log in", 403)
        lg = txt(c.body.get("login"), 32); need(LOGIN_RE.match(lg), "Login ID: 3-32 characters (A-Z a-z 0-9 . _ -)"); pw_rule(c.body.get("password"))
        uid = ex("INSERT INTO users(login,name,phone,role,pw,created,post_id,pw_by) VALUES(?,?,?,?,?,?,?,'user')", lg, txt(c.body.get("name"), 40) or lg, "", "admin", pw_hash(c.body["password"]), c.t, first_post("admin"))
    log(lg, "", "user", "Super admin created")
    return {"ok": True, "_cookie": sess_new(uid)}

def sess_new(uid):
    sid = secrets.token_urlsafe(32)
    ex("DELETE FROM sessions WHERE exp<?", now())
    ex("INSERT INTO sessions(sh,uid,exp) VALUES(?,?,?)", sha(sid), uid, now() + SESSION_S); return sid

@route("POST", "/api/login")
def r_login(c):
    lg = txt(c.body.get("login"), 32); pw = c.body.get("password") or ""
    u = q1("SELECT * FROM users WHERE login=?", lg)
    if not u: pw_ok(pw, DUMMY_PW); raise ApiErr("Wrong login ID or password", 401)
    need(u["lock_until"] <= c.t, "5 wrong passwords — try again in %d min" % math.ceil((u["lock_until"] - c.t) / 60), 429)
    if not pw_ok(pw, u["pw"]):
        bad = u["bad"] + 1
        if bad >= 5: ex("UPDATE users SET bad=0, lock_until=? WHERE id=?", c.t + 300, u["id"]); log(u["login"], "", "user", "5 wrong passwords — locked for 5 min")
        else: ex("UPDATE users SET bad=? WHERE id=?", bad, u["id"])
        raise ApiErr("Wrong login ID or password", 401)
    need(u["active"], "This account is disabled — contact the super admin", 403)
    ex("UPDATE users SET bad=0, last_login=? WHERE id=?", c.t, u["id"]); log(u["login"], "", "user", "login")
    if u["role"] != "admin" and not u["pw_view"] and not u["pw_by"] and isinstance(pw, str) and \
       not q1("SELECT 1 FROM log WHERE who=? COLLATE NOCASE AND kind='user' AND what='changed own password'", u["login"]):
        ex("UPDATE users SET pw_view=?, pw_by='admin' WHERE id=?", pw, u["id"])      # 0.9.9.4: super admin ka diya (purana) password — ab list me dikhe
    return {"ok": True, "_cookie": sess_new(u["id"])}

@route("POST", "/api/logout", "any")
def r_logout(c):
    ex("DELETE FROM sessions WHERE sh=?", c.sess["sh"]); return {"ok": True, "_cookie": ""}

@route("POST", "/api/me/password", "any")
def r_mypw(c):
    need(pw_ok(c.body.get("old") or "", c.user["pw"]), "Old password is wrong"); pw_rule(c.body.get("new"))
    ex("UPDATE users SET pw=?, pw_view=NULL, pw_by='user' WHERE id=?", pw_hash(c.body["new"]), c.user["id"]); ex("DELETE FROM sessions WHERE uid=? AND sh<>?", c.user["id"], c.sess["sh"])
    log(c.user["login"], "", "user", "changed own password"); return {"ok": True}

# ---------- board (device) ----------
@route("POST", "/api/dev/register", "factory")
def r_register(c):
    mac = norm_mac(c.body.get("mac")); need(mac, "Invalid MAC")
    kind = txt(c.body.get("kind"), 16) or "uni"; fw = txt(c.body.get("fw"), 16); key = secrets.token_hex(16)
    with LOCK:
        b = q1("SELECT * FROM boards WHERE mac=?", mac)
        if b:
            serial = b["serial"]; upd(serial, {"key_hash": sha(key), "fw": fw, "kind": kind, "flashes": b["flashes"] + 1}); new = False
        else:
            serial = new_serial(); new = True
            ex("INSERT INTO boards(serial,mac,kind,fw,key_hash,created) VALUES(?,?,?,?,?,?)", serial, mac, kind, fw, sha(key), c.t)
    log("factory", serial, "reg", ("New board registered — serial created" if new else "Registered again (same serial, new key)") + f" · MAC {mac} · {kind} {fw}")
    return {"ok": True, "serial": serial, "key": key, "new": new, "hello": HELLO_S}

# ---------- 0.4: FACTORY firmware (F1.0) — naya board khud approval maangta hai (factory key nahi; super admin approve = pehchaan) ----------
# Board: har 10 s /api/dev/enroll {mac, bmac, nonce, fw, ip, di, tests}  ->  {st: pending | approved (+ serial + key, sirf ek baar) | rejected}
# nonce = board ka apna random (NVS); key sirf usi nonce wale ko — koi aur isi MAC se maange to nahi milti (approve ke baad nonce badla = phir jaancho)
NONCE_RE = re.compile(r"^[0-9a-f]{32,64}$")
TEST_RE = re.compile(r"^[a-z]{2,8}$")
ENR_ONLINE_S = 40                # itni der poll nahi = board offline (board har 10 s)
ENR_REDELIVER_S = 600            # key wala jawab board tak nahi pahuncha (net) -> 10 min tak wahi nonce = nayi key phir se
RL = {}                          # ip -> [10 s window, ginti, 1 ghanta window, naye board]
def enroll_rl(ip, t, new=False):
    with LOCK:
        if len(RL) > 5000: RL.clear()
        r = RL.setdefault(ip, [t, 0, t, 0])
        if t - r[0] >= 10: r[0], r[1] = t, 0
        r[1] += 1; need(r[1] <= 40, "Too many requests — please wait a moment", 429)
        if new:
            if t - r[2] >= 3600: r[2], r[3] = t, 0
            r[3] += 1; need(r[3] <= 60, "More than 60 new boards from one IP in 1 hour — please wait", 429)
def enr_tests(v):
    out = []
    for x in (v if isinstance(v, list) else [])[:24]:               # 0.8: F1.3 bhejta hai 17 (poori board health)
        if not isinstance(x, dict): continue
        n = txt(x.get("n"), 8).lower()
        if not TEST_RE.match(n): continue
        try: ok = int(x.get("ok"))
        except (TypeError, ValueError): ok = 0
        out.append({"n": n, "ok": ok if ok in (0, 1, 2, 3) else 0, "v": txt(x.get("v"), 44)})
    return out
def int_in(v, lo, hi):
    try: return max(lo, min(hi, int(v)))
    except (TypeError, ValueError): return lo
def auto_ota(serial, from_fw, t):
    """factory approve + key board tak -> sabse naya signed universal firmware apne aap (machine abhi nahi lagi = safe)"""
    if not pubkey(): log("portal", serial, "ota", "OTA not sent: fw_pubkey.txt is missing on the portal"); return None
    fws = uni_fws()             # 0.5: FACTORY (F1.x) firmware yahan kabhi nahi
    if not fws: log("portal", serial, "ota", "No Universal firmware on the portal — upload a signed U2.7+ in the ⬆ Firmware (OTA) tab, then send an OTA to this board"); return None
    f = max(fws, key=lambda r: (fw_tuple(r["ver"]), r["id"]))
    with LOCK:
        if q1("SELECT 1 FROM ota WHERE serial=? AND status IN ('pending','approved','running','restarting')", serial): return None
        jid = ex("INSERT INTO ota(serial,fw_id,ver,from_ver,note,by_name,by_role,at,status,dec_by,dec_at,st) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", serial, f["id"], f["ver"],
                 from_fw or "", "Automatic after factory approval", "portal (factory)", "admin", t, "approved", "portal (factory)", t, "")
    log("portal", serial, "ota", f"OTA #{jid}: {from_fw} → {f['ver']} automatic (factory approval)"); return jid
def enr_view(e, t):
    b = q1("SELECT * FROM boards WHERE serial=?", e["serial"]) if e["serial"] else q1("SELECT * FROM boards WHERE mac=?", e["mac"])
    o = q1("SELECT * FROM ota WHERE serial=? ORDER BY id DESC LIMIT 1", b["serial"]) if b else None
    return {"id": e["id"], "mac": e["mac"], "bmac": e["bmac"] or "", "ip": e["ip"] or "", "src_ip": e["src_ip"] or "", "fw": e["fw"] or "", "kind": e["kind"] or "",
            "tests": jl(e["tests"], []), "di": e["di"] or 0, "up": e["up"] or 0, "first_at": e["first_at"], "last_at": e["last_at"], "status": e["status"],
            "online": bool(e["last_at"]) and t - e["last_at"] <= ENR_ONLINE_S, "serial": (b["serial"] if b else "") or e["serial"] or "",
            "dec_by": e["dec_by"] or "", "dec_at": e["dec_at"] or 0, "key_at": e["key_at"] or 0, "note": e["note"] or "", "warn": e["warn"] or "",
            "fault": e["fault"] or "", "ferr": e["ferr"] or "",
            "lock": 1 if e["lock"] else 0, "usblock": e["usblock"], "lockerr": e["lockerr"] or "", "lock_at": e["lock_at"] or 0,
            "io": io_of(e), "io_pass": io_ok(e), "io_wait": io_wait(e, t), "io_fw": ff_tuple(e["fw"]) >= IO_FW, "ioreq_by": e["ioreq_by"] or "", "ioreq_at": e["ioreq_at"] or 0,
            "board": {"serial": b["serial"], "fw": b["fw"] or "", "ip": b["ip"] or "", "last_seen": b["last_seen"] or 0, "machine_id": b["machine_id"] or "",
                      "online": bool(b["last_seen"]) and t - b["last_seen"] <= ONLINE_S, "keyed": bool(b["key_hash"])} if b else None,
            "ota": ota_view(o) if o else None}

@route("POST", "/api/dev/enroll", "enroll")
def r_enroll(c):
    enroll_rl(c.ip, c.t)
    bd = c.body; t = c.t
    mac = norm_mac(bd.get("mac")); need(mac, "Invalid MAC")
    nonce = str(bd.get("nonce") or "").lower(); need(NONCE_RE.match(nonce), "Invalid nonce")
    nh = sha("enroll:" + nonce); fw = txt(bd.get("fw"), 16); kind = txt(bd.get("kind"), 16) or "uni"
    tests = enr_tests(bd.get("tests")); io_in = enr_io(bd.get("io"))          # 0.9.2: F1.5 I/O jig test ka aakhri nateeja
    fault = ",".join(sorted({x["n"] for x in tests if x["ok"] == 0 and x["n"] not in ("eth", "portal")})) or None     # 0.5: board yahan tak pahuncha = LAN / portal theek
    ferr = txt(bd.get("ferr"), 80) or None                       # 0.5: factory firmware khud-update fail (board ki wajah)
    sets = {"bmac": norm_mac(bd.get("bmac")), "ip": txt(bd.get("ip"), 40) or c.ip, "src_ip": c.ip, "fw": fw, "kind": kind,
            "tests": json.dumps(tests), "di": int_in(bd.get("di"), 0, 255), "up": int_in(bd.get("up"), 0, 10 ** 9), "last_at": t, "fault": fault, "ferr": ferr}
    if bd.get("usblock") in (0, 1, 2) and not isinstance(bd.get("usblock"), bool): sets["usblock"] = bd["usblock"]      # 0.8: F1.3 — pehle se jala board (FRESH / dobara flash)
    res = {"ok": True, "t": t, "next": 10}
    fo = fota_for(mac, fw)
    if fo: res["fota"] = fo                                      # jawab me "msg" se pehle (board ise pehle wale hisse me dhoondhta hai)
    with LOCK:
        e = q1("SELECT * FROM enroll WHERE mac=?", mac)
        old = q1("SELECT serial FROM boards WHERE mac=?", mac)
        if not e:
            enroll_rl(c.ip, t, new=True)
            need(q1("SELECT COUNT(*) n FROM enroll WHERE status='pending'")["n"] < 300, "Too many boards awaiting approval — decide the older ones first", 429)
            io_store(None, io_in, sets, t, mac, old["serial"] if old else "")
            ex("INSERT INTO enroll(mac,nonce_h,first_at,status,serial," + ",".join(sets) + ") VALUES(?,?,?,?,?" + ",?" * len(sets) + ")",
               mac, nh, t, "pending", old["serial"] if old else None, *sets.values())
            log("factory", old["serial"] if old else "", "enroll", f"New board requesting approval — MAC {mac}, IP {sets['ip']}, {fw}" + (f" (existing board {old['serial']})" if old else ""))
            if fault: log("factory", old["serial"] if old else "", "fault", f"⚠ FAULT — MAC {mac}: self-test FAIL: {fault.replace(',', ', ')}")
            return dict(res, st="pending", msg="Waiting for super admin approval on the portal")
        enr_changes(e, mac, fw, fault, ferr)
        st = e["status"]
        if e["nonce_h"] != nh:                      # board dobara flash hua (naya nonce) — ya koi aur isi MAC se
            warn = {"approved": "Board nonce changed after approval (re-flashed?) — check the board in person, then decide again",
                    "done": "Board came back with Factory firmware — the previous key will be replaced, approve again",
                    "rejected": "Was rejected before — board has been re-flashed"}.get(st, "Board has been re-flashed (new nonce)")
            sets.update(nonce_h=nh, status="pending", warn=warn, dec_by=None, dec_at=None, io=None, ioreq=None, ioreq_by=None, ioreq_at=None)   # 0.9.2: naya flash = I/O test dobara
            upd_enroll(e["id"], sets)
            log("factory", e["serial"] or "", "enroll", f"MAC {mac}: {warn}")
            return dict(res, st="pending", msg="Waiting for super admin approval on the portal")
        if st == "pending" and fw and e["fw"] and fw != e["fw"] and (e["io"] or e["ioreq"]):
            sets.update(io=None, ioreq=None, ioreq_by=None, ioreq_at=None)   # 0.9.2: naya firmware (USB / khud update) = purana I/O nateeja nahi, test dobara
        io_store(e, io_in, sets, t, mac, e["serial"] or "")
        if st == "approved" or (st == "done" and t - (e["key_at"] or 0) <= ENR_REDELIVER_S and not board_used_key(e)):
            key = secrets.token_hex(16); serial = e["serial"]
            b = q1("SELECT * FROM boards WHERE serial=?", serial)
            if not b:                               # board row (approve par bani) gayab — phir se approval
                sets.update(status="pending", warn="Serial not found — approve again"); upd_enroll(e["id"], sets)
                return dict(res, st="pending", msg="Waiting for super admin approval on the portal")
            upd(serial, {"key_hash": sha(key), "fw": fw or b["fw"], "kind": kind, "flashes": (b["flashes"] or 0) + (0 if st == "done" else 1)})
            sets.update(status="done", key_at=t, warn=None); upd_enroll(e["id"], sets)
        else:
            if st == "done":                        # wahi board, key bhool gaya (NVS) — dobara approval
                sets.update(status="pending", warn="Board no longer has its key (asking again) — approve again")
                log("factory", e["serial"] or "", "enroll", f"MAC {mac}: board asked for approval again (key lost)")
            upd_enroll(e["id"], sets)
            st = sets.get("status", st)
            out = dict(res, st="rejected" if st == "rejected" else "pending",
                       msg=("Rejected: " + (e["note"] or "refused by the super admin")) if st == "rejected" else "Waiting for super admin approval on the portal")
            cur = io_of({"io": sets["io"]}) if sets.get("io") else io_of(e)
            if st == "pending" and e["ioreq"] and t - (e["ioreq_at"] or 0) <= IO_REQ_S and not (cur and cur.get("req") == e["ioreq"]):
                out["iot"] = e["ioreq"]                   # 0.9.2: super admin ne "▶ Run I/O test" dabaya -> board abhi chalaye (5 min tak)
            return out
    lk = 1 if e["lock"] else 0                      # 0.8: approve par "🔒 Lock USB" tick — board (F1.3) sirf tab jalata hai jab uske saare hardware test OK
    pw = ""
    if ff_tuple(fw) >= PW_FW:                       # 0.9: F1.4+ = is board ka APNA password (LAN OTA + USB) key ke saath; pehle se ho to wahi (label purana bhi chale)
        with LOCK:
            pw = (q1("SELECT bpw FROM boards WHERE serial=?", serial) or {"bpw": None})["bpw"] or ""
            if not PW_RE.match(pw): pw = new_pw(); upd(serial, {"bpw": pw, "bpw_at": t})
    log("factory", serial, "enroll", f"Serial {serial} + key delivered to the board (MAC {mac}) — board is now linked to the portal" +
        (" · USB lock (eFuse) requested — the board burns it now if its hardware self-test is all OK" if lk else "") +
        (" · own board password delivered (print it with 🏷 Label → password label)" if pw else f" · factory firmware {fw or '?'} keeps the default board password (own password needs F1.4+)"))
    auto_ota(serial, fw, t)
    res.pop("fota", None)                           # key mili = ab seedha universal OTA (factory update nahi)
    out = dict(res, st="approved", serial=serial, key=key, lock=lk, msg=f"Approved — serial {serial}")
    if pw: out["bpw"] = pw
    return out
PW_FW = (1, 4)                   # 0.9: har board ka apna password pehli baar FACTORY F1.4 me
PW_ABC = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"          # 0/O, 1/l/I nahi — label se padh kar type karna aasaan
PW_RE = re.compile(r"^[A-Za-z0-9]{10,32}$")
def new_pw(): return "".join(secrets.choice(PW_ABC) for _ in range(10))
# ---------- 0.9.2: I/O jig test (FACTORY F1.5) — jig DO1->DI1 ... DO8->DI8; board ek ek DO 0.15 s ON karke dekhta hai ki sirf usi ka DI aaya ----------
IO_FW = (1, 5)                   # pehli baar FACTORY F1.5 me
IO_REQ_S = 300                   # "▶ Run I/O test" itni der (5 min) tak board ko jaata hai — purana hukm board nahi chalata
IO_ST = ("pass", "fail", "nojig", "dion", "err")
IO_CH_RE = re.compile(r"^[PNSWKUE-]{8}$")      # har DO: P sahi · N koi DI nahi · S short (aur DI bhi) · W galat DI · K DI band nahi hua · U jhilmil · E chip galti · - nahi chala
IO_WORD = {"P": "OK", "N": "no DI", "S": "short", "W": "wrong DI", "K": "DI stays ON", "U": "flicker", "E": "DO chip error", "-": "not tested"}
def enr_io(v):
    """board ka bheja I/O test nateeja — saaf karke, galat = None (purana nateeja wahi rehta)"""
    if not isinstance(v, dict): return None
    try: rid, req, ms = int(v.get("rid")), int(v.get("req") or 0), int(v.get("ms") or 0)
    except (TypeError, ValueError): return None
    st, ch, x = v.get("st"), v.get("ch"), v.get("x")
    if not (0 < rid < 2 ** 32 and 0 <= req < 2 ** 32 and st in IO_ST and isinstance(ch, str) and IO_CH_RE.match(ch)): return None
    if not (isinstance(x, list) and len(x) == 8 and all(isinstance(a, int) and not isinstance(a, bool) and 0 <= a <= 255 for a in x)): x = [0] * 8
    return {"rid": rid, "req": req, "st": st, "ch": ch, "x": x, "pol": v.get("pol") if v.get("pol") in ("L", "H") else "-", "v": txt(v.get("v"), 44), "ms": max(0, min(ms, 120000)),
            "boot": 1 if v.get("boot") == 1 and not req else 0}          # F1.7: boot blink wala test (apne aap, har boot par)
def io_of(e):
    try: return json.loads(e["io"]) if e and e["io"] else None
    except (ValueError, TypeError): return None
def io_ok(e): io = io_of(e); return bool(io) and io.get("st") == "pass"
def io_wait(e, t):
    io = io_of(e); return bool(e["ioreq"]) and t - (e["ioreq_at"] or 0) <= IO_REQ_S and not (io and io.get("req") == e["ioreq"])
def io_text(io):
    bad = [f"CH{i + 1} {IO_WORD.get(c, c)}" for i, c in enumerate(io["ch"]) if c != "P"]
    return {"pass": "PASS 8/8 (DO1–8 → DI1–8)", "nojig": "no jig / no 24 V — no DI came ON for any DO", "dion": f"not run — {io['v']}",
            "err": f"ERROR — {io['v']}"}.get(io["st"], "FAIL — " + (", ".join(bad) or io["v"]) + (" · DO ON = HIGH (Universal expects LOW = ON)" if io["pol"] == "H" else ""))
def io_store(e, io, sets, t, mac, serial):
    """naya nateeja (rid alag) = enroll me + board ke itihaas me ek baar"""
    if not io: return
    old = io_of(e)
    if old and old.get("rid") == io["rid"]: return
    by = ((e["ioreq_by"] or "portal") if e and io["req"] and io["req"] == e["ioreq"] else "portal (earlier request)" if io["req"]
          else "automatic at boot (DO blink)" if io.get("boot") else "board USB (IOTEST)")
    sets["io"] = json.dumps(dict(io, at=t, by=by))
    log("board", serial, "io", {"pass": "✔", "nojig": "⚠", "dion": "⚠"}.get(io["st"], "✖") + f" I/O test (jig) — MAC {mac}: {io_text(io)} · started by {by}")
def io_need_msg(fw):
    return ("I/O test (jig) not PASSED yet — run ▶ I/O test on the board's card first" if ff_tuple(fw) >= IO_FW else
            f"Factory firmware {fw or '?'} has no I/O test (needs F1.5 — upload it in the ⬆ Firmware tab, the board updates itself)")
HW_SKIP = ("eth", "portal", "usb", "di", "rst", "ads", "cpu", "aota")       # LAN / portal = bahar ki baat; baaki sirf jaankari
LOCK_FW = (1, 3)                 # 0.8: USB lock pehli baar FACTORY F1.3 me
def hw_fails(tests): return [x["n"] for x in tests if x.get("ok") == 0 and x.get("n") not in HW_SKIP]
def usb_seen(serial, mac, src, data, t):
    """0.8: board ne apna USB lock haal bheja (factory F1.3 hello / universal U2.9+ live) -> enroll me yaad + itihaas (QR scan)"""
    v = data.get("usblock") if isinstance(data, dict) else None
    if v not in (0, 1, 2) or isinstance(v, bool): return
    err = txt(data.get("lockerr"), 80) or None
    e = q1("SELECT id, usblock, lockerr, lock_at FROM enroll WHERE mac=?", mac)
    if not e or (e["usblock"] == v and (e["lockerr"] or None) == err): return
    at = (e["lock_at"] if e["usblock"] == 1 and e["lock_at"] else t) if v == 1 else None       # kab jala (pehli baar dekha)
    ex("UPDATE enroll SET usblock=?, lockerr=?, lock_at=? WHERE id=?", v, err, at, e["id"])
    if v == 1 and e["usblock"] != 1: log("board", serial, "usb", f"🔒 USB LOCKED (eFuse) — USB flash / read / erase (Arduino IDE, esptool) blocked for ever; updates only by signed OTA ({src})")
    elif v == 2 and e["usblock"] != 2: log("board", serial, "usb", f"⚠ USB lock PARTIAL — some eFuses burned ({src})" + (f": {err}" if err else ""))
    elif err and err != (e["lockerr"] or None): log("board", serial, "usb", f"✖ USB lock NOT done: {err} ({src})")
def upd_enroll(eid, d):
    if d: ex("UPDATE enroll SET " + ", ".join(f"{k}=?" for k in d) + " WHERE id=?", *d.values(), eid)    # keys sirf code se
def enr_changes(e, mac, fw, fault, ferr):
    """0.5: self-test FAULT aaya / theek hua, factory firmware khud badla / update fail — log (portal par alert isi se)"""
    who, s = "factory", e["serial"] or ""
    if fault != (e["fault"] or None):
        if fault: log(who, s, "fault", f"⚠ FAULT — MAC {mac}: self-test FAIL: {fault.replace(',', ', ')}")
        else: log(who, s, "fault", f"✔ Fault cleared — MAC {mac}: self-test now OK (previously FAIL: {(e['fault'] or '').replace(',', ', ')})")
    if fw and e["fw"] and fw != e["fw"]:
        f = ffw_top() if is_ffw(fw) and is_ffw(e["fw"]) else None       # 0.9.2: portal wala naya factory firmware = khud update; warna USB se daala
        log(who, s, "enroll", f"MAC {mac}: factory firmware {e['fw']} → {fw}" + ((" (board updated itself from the portal)" if f and f["ver"] == fw else " (flashed over USB)") if is_ffw(fw) and is_ffw(e["fw"]) else ""))
    if ferr and ferr != (e["ferr"] or None): log(who, s, "enroll", f"MAC {mac}: factory firmware update FAIL — {ferr}")
def fota_for(mac, fw):
    """0.5: factory mode wala board (F1.x, abhi approval ka intezaar) — portal par naya signed FACTORY firmware ho to khud update"""
    if not is_ffw(fw) or not pubkey(): return None
    f = ffw_top()
    if not f or ff_tuple(f["ver"]) <= ff_tuple(fw): return None
    return {"id": f["id"], "url": f"/api/dev/ffw?id={f['id']}&mac={mac.replace(':', '')}", "size": f["size"], "sha": f["sha"], "sig": f["sig"], "ver": f["ver"]}
FFW_RL = {}
@route("GET", "/api/dev/ffw", "enroll")
def r_dev_ffw(c):
    """0.5: FACTORY firmware download — sirf us MAC ko jo abhi factory mode me poll kar raha hai (login / key nahi; board SHA-256 + signature khud jaanchta hai)"""
    enroll_rl(c.ip, c.t)
    mac = norm_mac((c.q.get("mac") or [""])[0]); need(mac, "Invalid MAC")
    try: fid = int((c.q.get("id") or ["0"])[0])
    except ValueError: fid = 0
    e = q1("SELECT * FROM enroll WHERE mac=?", mac)
    need(e and is_ffw(e["fw"]) and c.t - (e["last_at"] or 0) <= ENR_ONLINE_S, "This board is not polling in factory mode", 403)
    f = q1("SELECT * FROM firmware WHERE id=? AND active=1", fid); need(f and is_ffw(f["ver"]), "Factory firmware not found (removed from the list?)", 410)
    with LOCK:
        if len(FFW_RL) > 5000: FFW_RL.clear()
        need(c.t - FFW_RL.get(mac, 0) >= 20, "Too many requests — please wait a moment", 429); FFW_RL[mac] = c.t
    try: data = open(os.path.join(FW_DIR, os.path.basename(f["file"])), "rb").read()
    except OSError: raise ApiErr("Firmware file not found", 404)
    log("factory", e["serial"] or "", "enroll", f"MAC {mac}: factory firmware {e['fw']} → {f['ver']} downloaded (board self-update)")
    return {"_raw": data, "_ct": "application/octet-stream"}
def board_used_key(e):
    b = q1("SELECT last_seen FROM boards WHERE serial=?", e["serial"])
    return bool(b and b["last_seen"] and b["last_seen"] >= (e["key_at"] or 0))     # nayi key se hello aa chuki = board ke paas key hai

LINK_RE = re.compile(rb"RFLINK:([UF]\d{1,2}\.\d{1,2}[A-Za-z0-9._-]{0,8}):(https?://[A-Za-z0-9.\-]{3,80}(?::\d{1,5})?):RFLINK")
def link_ok(binb, ver):
    """0.9.9.2: U3.3+ firmware me portal-link code ka nishaan (wahi version) — link code hataya = portal / Studio nahi lete"""
    return any(m.group(1).decode() == ver for m in LINK_RE.finditer(binb))
def board_req(s, rq, t):
    """0.9.9.2: U3.3 board machine par (Studio LAN / USB / board page) kiya badlav khud nahi lagata — yahan 'pending' change banta hai.
    Approve (Approvals tab) = portal wahi badlav board ko bhejta hai. Wapas: board ki request id (board ise phir nahi bhejta)."""
    if not isinstance(rq, dict): return 0
    try: rid = int(rq.get("id"))
    except (TypeError, ValueError): return 0
    kv = rq.get("kv")
    if not (0 < rid < 2 ** 32) or not isinstance(kv, dict): return 0
    tag = f"[machine request {rid}]"
    if q1("SELECT id FROM changes WHERE serial=? AND substr(note,1,?)=?", s, len(tag), tag): return rid       # pehle hi aa chuka (jawab kho gaya tha)
    clean, skip = {}, []
    for k, v in list(kv.items())[:80]:
        k = str(k).strip().lower(); v = "" if v is None else str(v)
        if KEY_RE.match(k) and k not in SECRET_KEYS and k not in NET_KEYS and k not in CLOUD_KEYS and k not in RO_KEYS and len(v) <= 200 and not re.search(r"[\r\n]", v) and len(clean) < 40:
            clean[k] = v
        else: skip.append(k[:16])
    if not clean:
        log("board", s, "change", f"Settings change made at the machine ignored — not allowed from there: {', '.join(skip)[:200]}"); return rid
    cid = ex("INSERT INTO changes(serial,kv,note,by_name,by_role,at,status) VALUES(?,?,?,?,?,?,?)", s, json.dumps(clean),
             tag + " changed at the machine (Studio LAN / USB / board page) — not applied until approved", "At the machine (Studio / USB)", "board", t, "pending")
    log("board", s, "change", f"Change #{cid} made AT THE MACHINE (not applied yet — waiting for approval): " + ", ".join(f"{k}={v}" for k, v in clean.items())[:300] +
        (f" — ignored: {', '.join(skip)[:120]}" if skip else ""))
    return rid
@route("POST", "/api/dev/hello", "dev")
def r_hello(c):
    b = c.board; t = c.t; s = b["serial"]; body = c.body
    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    sets = {"last_seen": t, "ip": txt(body.get("ip"), 40) or c.ip, "fw": txt(body.get("fw"), 16) or b["fw"], "data": json.dumps(data)[:8000]}
    if isinstance(body.get("cfg"), dict):
        cj = json.dumps(flat_cfg(body["cfg"]))
        rj = json.dumps({k: v for k, v in body["cfg"].items() if k not in SECRET_KEYS})    # Studio view ke liye board jaisa hi (secret kabhi nahi)
        if len(cj) <= 120000 and len(rj) <= 120000: sets.update(cfg=cj, cfg_raw=rj, cfg_at=t, want_cfg=0)      # kaata hua JSON kabhi save nahi
    if isinstance(body.get("live"), dict):                       # U2.7: portal par Live / Studio khula -> poora /api/data
        lj = json.dumps({k: v for k, v in body["live"].items() if k not in SECRET_KEYS})
        if len(lj) <= 60000: sets.update(live=lj, live_at=t)
    if "safe" in body: sets["safe"] = 1 if body.get("safe") else 0
    with LOCK:
        mac = norm_mac(body.get("mac")) or b["mac"]
        if mac == b["mac"]:                                   # 0.8: USB lock haal (factory F1.3 = data, universal U2.9+ = live)
            usb_seen(s, mac, "factory " + sets["fw"] if is_ffw(sets["fw"]) else sets["fw"], data if "usblock" in data else body.get("live"), t)
        if b["machine_id"] and not b["first_online"]:      # assign ke baad pehli baar internet = machine par laga (0.5: warranty yahan shuru NAHI — button se)
            sets["first_online"] = t
            log("board", s, "online", f"First time online on the machine (IP {sets['ip']})" +
                ("" if b["warranty_end"] else " — warranty NOT activated yet: the service engineer / super admin must press '🛡 Activate warranty'"))
        elif not b["last_seen"]:
            log("board", s, "online", f"First hello (IP {sets['ip']}, fw {sets['fw']})" + ("" if b["machine_id"] else " — stock / factory test (warranty is activated with the button after installation on a machine)"))
        elif t - b["last_seen"] > ONLINE_S:
            log("board", s, "online", f"Back online (after {(t - b['last_seen']) // 60} min)")
        upd(s, sets)
        req_ok = board_req(s, body.get("req"), t)                # 0.9.9.2: U3.3 — machine par kiya badlav -> approval
        for a in body.get("applied") or []:
            if not isinstance(a, dict): continue
            try: cid = int(a.get("id"))
            except (TypeError, ValueError): continue
            r = q1("SELECT * FROM changes WHERE id=? AND serial=? AND status='sent'", cid, s)
            if not r: continue
            lst = lambda n: [txt(x, 16) for x in (a.get(n) or []) if txt(x, 16)][:40] if isinstance(a.get(n), list) else []
            try: n_ok = max(0, int(a.get("n") or 0))
            except (TypeError, ValueError): n_ok = 0
            res = {"ok": False, "n": n_ok, "reboot": 1 if a.get("reboot") else 0, "bad": lst("bad"), "unknown": lst("unknown"), "deny": lst("deny"), "err": txt(a.get("err"), 120)}
            good = bool(a.get("ok")) and not res["bad"] and not res["unknown"] and not res["deny"]; res["ok"] = good
            st = "applied" if good else ("partial" if n_ok else "failed")         # asli board: jo sahi thi woh lag gayi (Studio jaisa)
            ex("UPDATE changes SET status=?, result=?, done_at=? WHERE id=?", st, json.dumps(res), t, cid)
            if n_ok:      # jo setting board par lag gayi, portal ki "abhi" value bhi wahi (warna dobara "setting mangao" tak purani dikhti)
                cur = jl(q1("SELECT cfg FROM boards WHERE serial=?", s)["cfg"]); skip = set(res["bad"] + res["unknown"] + res["deny"])
                if cur:
                    for k, v in jl(r["kv"]).items():
                        if k in cur and k not in skip:
                            if isinstance(cur[k], int) and not isinstance(cur[k], bool) and re.fullmatch(r"-?\d{1,12}", str(v).strip()): v = int(str(v).strip())
                            cur[k] = v
                    ex("UPDATE boards SET cfg=? WHERE serial=?", json.dumps(cur), s)
                ex("UPDATE boards SET want_cfg=1 WHERE serial=?", s)          # Studio view: board se taaza poori setting
            log("board", s, "change", f"Change #{cid} on the board: " + {"applied": "applied", "partial": "partially applied", "failed": "FAILED"}[st]
                + (" (complete after board restart)" if res["reboot"] else "") + ("" if good else ": " + json.dumps({k: res[k] for k in ("unknown", "bad", "deny", "err") if res[k]})))
        # ---- U2.7 cloud OTA: board ka haal ----
        fwnow = sets["fw"]; o = body.get("ota") if isinstance(body.get("ota"), dict) else None
        # 0.9.3: naya firmware board par 2 min chalne ke baad hi PAKKA hota hai (us se pehle band / restart = purana firmware wapas).
        # Isliye ✅ "done" tabhi jab board ka "up" (minute, U3.x data) >= 3. "up" na ho (purana firmware) = pehle jaisa turant.
        upm = data.get("up"); upm = upm if isinstance(upm, int) and not isinstance(upm, bool) else None
        ota_conf = upm is None or upm >= 3
        if b["fw"] and is_ffw(fwnow) and not is_ffw(b["fw"]):
            log("board", s, "online", f"⚠ Board is on FACTORY firmware {fwnow} again (was {b['fw']}) — rollback or USB flash; send Universal again")
        # 0.9.4: U3.2 LAN watchdog — LAN (W5500) atka tha, board ne khud Ethernet chip dobara chalu kiya. "nrst" = is boot me kitni baar.
        nr = data.get("nrst"); nr = nr if isinstance(nr, int) and not isinstance(nr, bool) and 0 < nr < 100000 else 0
        if nr:
            od = jl(b["data"]) or {}; onr = od.get("nrst"); onr = onr if isinstance(onr, int) and not isinstance(onr, bool) else 0
            oup = od.get("up"); oup = oup if isinstance(oup, int) and not isinstance(oup, bool) else None
            if nr > onr or (upm is not None and oup is not None and upm < oup):      # badha, ya naye boot me phir
                log("board", s, "online", f"⚠ LAN froze — the board restarted its Ethernet chip by itself ({nr}× since its last start). "
                    "If this repeats: check the LAN cable / switch port")
        if o:
            try: oid = int(o.get("id") or 0)
            except (TypeError, ValueError): oid = 0
            j = q1("SELECT * FROM ota WHERE id=? AND serial=?", oid, s) if oid else None
            if j and j["status"] in ("approved", "running", "restarting"):
                st = txt(o.get("st"), 8); err = txt(o.get("err"), 80)
                try: pct = max(0, min(100, int(o.get("pct") or 0)))
                except (TypeError, ValueError): pct = 0
                if st != j["st"] or err != (j["err"] or "") or pct != j["pct"]: ex("UPDATE ota SET st=?, pct=?, err=?, st_at=? WHERE id=?", st, pct, err, t, j["id"])
                if st == "boot":
                    if fwnow == j["ver"] and ota_conf: ota_end(j, "done", f"new firmware {fwnow} is running ✔", t)
                    elif fwnow == j["ver"]:
                        if j["status"] != "restarting" or j["st"] != "boot":
                            ex("UPDATE ota SET status='restarting', ok_at=COALESCE(ok_at, ?) WHERE id=?", t, j["id"])
                            log("board", s, "ota", f"OTA #{j['id']}: new firmware {fwnow} started — confirming (the board must stay ON for 2 min, then ✅)")
                    else: ota_end(j, "failed", f"new firmware did not start — board went back to the old {fwnow} (rollback)", t)
                elif st == "fail": ota_end(j, "failed", "board refused: " + (err or "?"), t)
                elif st == "ok" and j["status"] != "restarting":
                    ex("UPDATE ota SET status='restarting', ok_at=? WHERE id=?", t, j["id"]); log("board", s, "ota", f"OTA #{j['id']}: download + SHA-256 + signature OK — board restarting")
                elif st == "dl" and j["status"] == "approved":
                    ex("UPDATE ota SET status='running' WHERE id=?", j["id"]); log("board", s, "ota", f"OTA #{j['id']}: machine is stopped — download started ({j['ver']})")
                elif st == "wait" and j["status"] == "running": ex("UPDATE ota SET status='approved' WHERE id=?", j["id"])
        for j in q("SELECT * FROM ota WHERE serial=? AND status IN ('approved','running','restarting')", s):
            if fwnow == j["ver"] and ota_conf: ota_end(j, "done", f"board is running {fwnow} ✔" + (f" (confirmed — {upm} min without restart)" if upm is not None else ""), t)
            elif fwnow == j["ver"]:                                   # naya firmware chal raha hai, abhi pakka nahi
                if j["status"] != "restarting" or j["st"] != "boot":
                    ex("UPDATE ota SET status='restarting', st='boot', st_at=?, ok_at=COALESCE(ok_at, ?) WHERE id=?", t, t, j["id"])
            elif j["status"] == "restarting" and j["st"] == "boot":   # naya firmware chala tha, pakka hone se pehle band / restart = rollback
                ota_end(j, "failed", f"board went back to {fwnow} — it was switched off or restarted within 2 min of the update, so the new firmware was not confirmed (rollback). Send again and keep the board ON for 3 min", t)
            elif j["status"] == "restarting" and t - (j["ok_at"] or t) > 300:
                ota_end(j, "failed", f"still {fwnow} 5 min after restart — new firmware did not start (rollback)", t)
        b = board(s)
        expired = bool(b["warranty_end"]) and t > b["warranty_end"]
        out = []; ota_out = None
        if not expired:
            for r in q("SELECT id, kv, status, sent_at FROM changes WHERE serial=? AND status IN ('approved','sent') ORDER BY id", s):
                if r["status"] == "sent" and r["sent_at"] and t - r["sent_at"] < 60: continue    # ack aane do
                ex("UPDATE changes SET status='sent', sent_at=? WHERE id=?", t, r["id"]); out.append({"id": r["id"], "kv": jl(r["kv"])})
            j = q1("SELECT o.id, o.ver, f.size, f.sha, f.sig FROM ota o JOIN firmware f ON f.id=o.fw_id WHERE o.serial=? AND o.status IN ('approved','running') ORDER BY o.id LIMIT 1", s)
            if j: ota_out = {"id": j["id"], "url": f"/api/dev/fw?id={j['id']}", "size": j["size"], "sha": j["sha"], "sig": j["sig"], "ver": j["ver"]}
    days = math.ceil((b["warranty_end"] - t) / DAY) if b["warranty_end"] else None
    # "live" + "ota" sabse pehle: board inhe "changes" se pehle wale hisse me dhoondhta hai (machine naam me "ota" likha ho to bhi galat na padhe)
    return {"ok": True, "live": max(0, (b["live_until"] or 0) - t), "ota": ota_out, "req_ok": req_ok, "t": t, "serial": s, "assigned": bool(b["machine_id"]),
            "machine_id": b["machine_id"] or "", "machine_name": b["machine_name"] or "",
            "warranty_end": b["warranty_end"] or 0, "days_left": days, "lock": 1 if expired else 0, "want_cfg": b["want_cfg"] or 0, "changes": out, "next": HELLO_S}

@route("GET", "/api/dev/fw", "dev")
def r_dev_fw(c):
    b = c.board
    try: jid = int((c.q.get("id") or ["0"])[0])
    except ValueError: jid = 0
    j = q1("SELECT o.*, f.file FROM ota o JOIN firmware f ON f.id=o.fw_id WHERE o.id=? AND o.serial=?", jid, b["serial"])
    need(j and j["status"] in ("approved", "running"), "This OTA is not for this board (cancelled / finished)", 410)
    need(not (b["warranty_end"] and c.t > b["warranty_end"]), "Warranty expired", 410)
    try: data = open(os.path.join(FW_DIR, os.path.basename(j["file"])), "rb").read()
    except OSError: raise ApiErr("Firmware file not found", 404)
    return {"_raw": data, "_ct": "application/octet-stream"}

# ---------- super admin ----------
@route("GET", "/api/admin/boards", "p:all|token")
def r_boards(c):
    full = c.user["role"] == "admin" or can(c, "token")          # 0.9.9: engineer + "all" tick = sirf machines, bina token / MAC
    rows = q("SELECT * FROM boards " + ("" if full else "WHERE machine_id IS NOT NULL AND machine_id<>'' ") + "ORDER BY created DESC")
    return {"ok": True, "boards": [bview(b, c.t, full) for b in rows], "pending": q1("SELECT COUNT(*) n FROM changes WHERE status='pending'")["n"]
            + q1("SELECT COUNT(*) n FROM ota WHERE status='pending'")["n"] + q1("SELECT COUNT(*) n FROM fw_req WHERE status='pending'")["n"], "enroll": q1("SELECT COUNT(*) n FROM enroll WHERE status='pending'")["n"],
            "lic": q1("SELECT COUNT(*) n FROM lic WHERE status='pending'")["n"] if c.user["role"] == "admin" else 0,
            "companies": [r["name"] for r in q("SELECT name FROM companies ORDER BY name")], "t": c.t, **fault_info(c.t)}
def fault_info(t):
    """0.5: factory mode ke board jinke self-test me FAULT hai (abhi poll kar rahe) — portal par laal alert + awaaz"""
    rows = q("SELECT id, mac, fault FROM enroll WHERE fault IS NOT NULL AND status IN ('pending','approved','rejected') AND last_at > ?", t - ENR_ONLINE_S * 3)
    return {"fault": len(rows), "fault_ids": [r["id"] for r in rows][:50]}

@route("POST", "/api/admin/assign", "p:token")
def r_assign(c):
    s = c.body.get("serial"); b = board(s)
    mid = txt(c.body.get("machine_id"), 20).upper(); need(re.match(r"^[A-Z0-9_-]{2,20}$", mid), "Machine ID: 2-20 characters (A-Z 0-9 _ -)")
    name = txt(c.body.get("machine_name"), 40) or mid; comp = txt(c.body.get("company"), 60); need(comp, "Enter the company name")
    with LOCK:
        co = q1("SELECT id FROM companies WHERE name=?", comp)
        cid = co["id"] if co else ex("INSERT INTO companies(name,created) VALUES(?,?)", comp, c.t)
        dup = q1("SELECT serial FROM boards WHERE company_id=? AND machine_id=? AND serial<>?", cid, mid, b["serial"])
        need(not dup, f"{mid} in {comp} is already on board {dup['serial'] if dup else ''}")
        same = bool(b["token"]) and b["machine_id"] == mid and b["company_id"] == cid      # company / machine badli = naya token
        tok = b["token"] if same else new_token(mid)
        upd(b["serial"], {"company_id": cid, "machine_id": mid, "machine_name": name, "token": tok, "token_at": b["token_at"] if same else c.t,
                          "assigned_at": b["assigned_at"] or c.t, "assigned_by": uname(c)})
    log(uname(c), b["serial"], "assign", f"{comp} · {mid} ({name})" + ("" if same else " · new machine token created"))
    return {"ok": True, "token": tok}

@route("POST", "/api/admin/token_new", "p:token")
def r_token_new(c):
    b = board(c.body.get("serial")); need(b["machine_id"], "Assign a machine first")
    tok = new_token(b["machine_id"]); upd(b["serial"], {"token": tok, "token_at": c.t})
    log(uname(c), b["serial"], "token", "New machine token — the old token no longer works"); return {"ok": True, "token": tok}

@route("POST", "/api/admin/unassign", "p:token")
def r_unassign(c):
    """0.9.7: token hatao = board machine se hata -> wapas stock (🎫 Machine token -> New boards). Board ki history + warranty board ke saath
    rehti hai (user ki pasand). Purana token turant band; engineer ke khule page bhi band (access() token milata hai)."""
    s = str(c.body.get("serial") or ""); note = txt(c.body.get("note"), 200)
    with LOCK:
        b = board(s); need(b["machine_id"] or b["token"], "This board has no machine token — it is already a new (stock) board")
        co = q1("SELECT name FROM companies WHERE id=?", b["company_id"]) if b["company_id"] else None
        what = f"{co['name'] if co else '?'} · {b['machine_id'] or '?'} ({b['machine_name'] or b['machine_id'] or '?'}), token {b['token'] or '-'}"
        by = uname(c) + " (machine token removed)"
        nch = q1("SELECT COUNT(*) n FROM changes WHERE serial=? AND status='pending'", b["serial"])["n"]
        ex("UPDATE changes SET status='rejected', dec_by=?, dec_at=? WHERE serial=? AND status='pending'", by, c.t, b["serial"])
        nota = q1("SELECT COUNT(*) n FROM ota WHERE serial=? AND status='pending'", b["serial"])["n"]
        ex("UPDATE ota SET status='cancelled', dec_by=?, dec_at=?, done_at=?, err='machine token removed' WHERE serial=? AND status='pending'", by, c.t, c.t, b["serial"])
        frs = q("SELECT * FROM fw_req WHERE serial=? AND status IN ('pending','compiling')", b["serial"])
        ex("UPDATE fw_req SET status='cancelled', dec_by=?, dec_at=?, dec_note='machine token removed' WHERE serial=? AND status IN ('pending','compiling')", by, c.t, b["serial"])
        upd(b["serial"], {"company_id": None, "machine_id": None, "machine_name": None, "token": None, "token_at": None, "assigned_at": None,
                          "assigned_by": None, "first_online": None, "live_until": 0, "last_eng": None, "last_eng_at": None})
    for r in frs:
        if r["status"] == "pending": freq_rm(r)
    extra = [f"{n} {w} cancelled" for n, w in ((nch, "pending setting change(s)"), (nota, "pending OTA request(s)"), (len(frs), "code upload(s)")) if n]
    log(uname(c), b["serial"], "token", f"Machine token REMOVED — board is a new (stock) board again. Was: {what}" + (" · " + ", ".join(extra) if extra else "") +
        " · warranty and history stay with the board" + (f" · reason: {note}" if note else ""))
    return {"ok": True, "serial": b["serial"], "cancelled": {"changes": nch, "ota": nota, "fwreq": len(frs)}}

# ---------- 0.9.7 + 0.9.8: users + POST (pad). Super admin pehle post banata hai (naam + access); user banate waqt sirf post chuno ----------
# 0.9.8 (user ki pasand): access post se aata hai; super admin SIRF EK (aap) — baaki sab service engineer, apni post ke saath
MAX_ADMIN = 1
def admin_active_n(): return q1("SELECT COUNT(*) n FROM users WHERE role='admin' AND active=1")["n"]
def my_pw_ok(c):          # super admin wala badlav = apna password dobara (chhoda hua browser na kar sake)
    need(pw_ok(c.body.get("my_password") or "", c.user["pw"]), "Enter YOUR OWN password to confirm (a super admin change needs it)", 403)
def post_get(pid):
    try: pid = int(pid)
    except (TypeError, ValueError): pid = 0
    p = q1("SELECT * FROM posts WHERE id=?", pid); need(p, "Choose a post", 400); return p
def post_list():
    return [dict(id=p["id"], name=p["name"], role=p["role"], role_name=ROLES.get(p["role"], p["role"]),
                 perms=perms_of({"role": p["role"], "post_id": p["id"]}),
                 n=q1("SELECT COUNT(*) n FROM users WHERE post_id=?", p["id"])["n"]) for p in q("SELECT * FROM posts ORDER BY CASE role WHEN 'admin' THEN 0 ELSE 1 END, name")]
def perm_diff(old, new):
    return ", ".join(["+" + k for k in new if k not in old] + ["−" + k for k in old if k not in new]) or "no change"
POST_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .&()/_-]{1,39}$")

@route("GET", "/api/admin/users", "admin")
def r_users(c):
    rows = q("SELECT id,login,name,phone,role,active,created,last_login,post_id,pw_view,pw_by FROM users ORDER BY active DESC, CASE role WHEN 'admin' THEN 0 ELSE 1 END, name")
    return {"ok": True, "list": [dict(r, me=r["id"] == c.user["id"], role_name=ROLES.get(r["role"], r["role"]), post=post_name(r),
                                      pw_view=None if r["id"] == c.user["id"] else r["pw_view"]) for r in rows],     # 0.9.9.3: sirf super admin (route), apna kabhi nahi
            "posts": post_list(), "roles": [{"id": k, "name": v} for k, v in ROLES.items()], "max_eng": MAX_ENG, "max_admin": MAX_ADMIN,
            "perm_defs": [{"k": k, "name": n, "def": d} for k, n, d in PERMS],
            "eng_active": eng_active_n(), "admin_active": admin_active_n()}

@route("POST", "/api/admin/post_add", "admin")
def r_post_add(c):
    nm = re.sub(r"\s+", " ", txt(c.body.get("name"), 40)); need(POST_RE.match(nm), "Post name: 2-40 characters (letters, numbers, space . & ( ) / _ -)")
    role = str(c.body.get("role") or ""); need(role in ROLES, "Choose the access for this post: Super admin or Service engineer")
    pm = (clean_perms(c.body["perms"]) if c.body.get("perms") is not None else list(DEF_PERMS)) if role == "eng" else None     # engineer = default ticks (badal sakte)
    with LOCK:
        need(not q1("SELECT 1 FROM posts WHERE name=?", nm), "This post already exists")
        pid = ex("INSERT INTO posts(name,role,created,by_name,perms) VALUES(?,?,?,?,?)", nm, role, c.t, uname(c), json.dumps(pm) if pm is not None else None)
    log(uname(c), "", "user", f"Post created: {nm} ({ROLES[role]} access" + (f"; ticks: {', '.join(pm) or 'none'}" if pm is not None else "") + ")")
    return {"ok": True, "id": pid}

@route("POST", "/api/admin/post_set", "admin")
def r_post_set(c):
    p = post_get(c.body.get("id")); what = []
    with LOCK:
        if c.body.get("name"):
            nm = re.sub(r"\s+", " ", txt(c.body.get("name"), 40)); need(POST_RE.match(nm), "Post name: 2-40 characters (letters, numbers, space . & ( ) / _ -)")
            need(not q1("SELECT 1 FROM posts WHERE name=? AND id<>?", nm, p["id"]), "This post already exists")
            if nm != p["name"]: ex("UPDATE posts SET name=? WHERE id=?", nm, p["id"]); what.append(f"renamed {p['name']} → {nm}")
        if c.body.get("role") and c.body["role"] != p["role"]:
            need(c.body["role"] in ROLES, "Choose Super admin or Service engineer")
            need(not q1("SELECT 1 FROM users WHERE post_id=?", p["id"]), "Users have this post — move them to another post first, then change its access")
            ex("UPDATE posts SET role=?, perms=? WHERE id=?", c.body["role"], json.dumps(DEF_PERMS) if c.body["role"] == "eng" else None, p["id"]); what.append(f"access → {ROLES[c.body['role']]}")
        if c.body.get("perms") is not None:
            p2 = q1("SELECT * FROM posts WHERE id=?", p["id"]); need(p2["role"] == "eng", "A super admin post always has every tick (locked)")
            old = perms_of({"role": "eng", "post_id": p["id"]}); new = clean_perms(c.body["perms"])
            if new != old: ex("UPDATE posts SET perms=? WHERE id=?", json.dumps(new), p["id"]); what.append("ticks " + perm_diff(old, new))
    need(what, "Nothing to change")
    log(uname(c), "", "user", f"Post {p['name']}: " + ", ".join(what)); return {"ok": True}

@route("POST", "/api/admin/post_del", "admin")
def r_post_del(c):
    p = post_get(c.body.get("id"))
    with LOCK:
        n = q1("SELECT COUNT(*) n FROM users WHERE post_id=?", p["id"])["n"]
        need(not n, f"{n} user(s) have this post — give them another post first")
        ex("DELETE FROM posts WHERE id=?", p["id"])
    log(uname(c), "", "user", f"Post deleted: {p['name']}"); return {"ok": True}

@route("POST", "/api/admin/user_add", "admin")
def r_user_add(c):
    if c.body.get("post_id") not in (None, ""): p = post_get(c.body.get("post_id")); role = p["role"]; pid = p["id"]
    else:                                         # purana tareeka (role) — us role ki pehli post
        role = str(c.body.get("role") or "eng"); need(role in ROLES, "Choose a post"); pid = first_post(role)
    lg = txt(c.body.get("login"), 32); need(LOGIN_RE.match(lg), "Login ID: 3-32 characters (A-Z a-z 0-9 . _ -)")
    name = txt(c.body.get("name"), 40); need(name, "Enter the name"); phone = re.sub(r"[^\d+]", "", str(c.body.get("phone") or ""))[:16]
    pw_rule(c.body.get("password"))
    with LOCK:
        if role == "admin": need(admin_active_n() < MAX_ADMIN, "Only one super admin is allowed — choose a post with Service engineer access")
        else: need(eng_active_n() < MAX_ENG, f"Maximum {MAX_ENG} active service engineers — disable one first")
        need(not q1("SELECT 1 FROM users WHERE login=?", lg), "This login ID already exists")
        uid = ex("INSERT INTO users(login,name,phone,role,pw,created,post_id,pw_view,pw_by) VALUES(?,?,?,?,?,?,?,?,'admin')", lg, name, phone, role, pw_hash(c.body["password"]), c.t, pid, str(c.body["password"]))
    pn = (q1("SELECT name FROM posts WHERE id=?", pid) or {"name": ROLES[role]})["name"]
    log(uname(c), "", "user", f"User added: {name} ({lg}) as {pn} ({ROLES[role]} access)"); return {"ok": True, "id": uid, "post": pn}

@route("POST", "/api/admin/user_set", "admin")
def r_user_set(c):
    try: uid = int(c.body.get("id"))
    except (TypeError, ValueError): uid = 0
    u = q1("SELECT * FROM users WHERE id=?", uid); need(u, "User not found", 404)
    me = u["id"] == c.user["id"]; what = []
    need(c.body.get("role") in (None, "", u["role"]), "Access comes from the post — change the post instead")
    np = post_get(c.body.get("post_id")) if c.body.get("post_id") not in (None, "") else None
    if np: need(np["role"] == u["role"], f"{np['name']} has {ROLES[np['role']]} access — " + ("the super admin keeps a Super admin post" if u["role"] == "admin" else "only one super admin is allowed, choose a Service engineer post"))
    act = (1 if c.body["active"] else 0) if "active" in c.body else None
    need(not (me and act == 0), "You cannot disable yourself")
    if c.body.get("password"): need(not me, "Change your own password under ⚙ My password"); pw_rule(c.body["password"])
    if u["role"] == "admin" and not me: my_pw_ok(c)          # doosre super admin ko chhedna = apna password (0.9.8 me sirf ek hi)
    with LOCK:
        u = q1("SELECT * FROM users WHERE id=?", uid)
        if act and not u["active"]:
            if u["role"] == "eng": need(eng_active_n() < MAX_ENG, f"Maximum {MAX_ENG} active service engineers — disable one first")
            else: need(admin_active_n() < MAX_ADMIN, "Only one super admin is allowed")
        if u["role"] == "admin" and u["active"] and act == 0: need(admin_active_n() > 1, "At least one active super admin must remain")
        if np and np["id"] != u["post_id"]: ex("UPDATE users SET post_id=? WHERE id=?", np["id"], uid); what.append(f"post {post_name(u)} → {np['name']}")
        if act is not None and act != u["active"]: ex("UPDATE users SET active=? WHERE id=?", act, uid); what.append("enabled" if act else "disabled")
        if c.body.get("password"): ex("UPDATE users SET pw=?, bad=0, lock_until=0, pw_view=?, pw_by='admin' WHERE id=?", pw_hash(c.body["password"]), str(c.body["password"]), uid); what.append("new password")
        if c.body.get("name"): ex("UPDATE users SET name=? WHERE id=?", txt(c.body["name"], 40), uid); what.append("name")
        if "phone" in c.body: ex("UPDATE users SET phone=? WHERE id=?", re.sub(r"[^\d+]", "", str(c.body["phone"] or ""))[:16], uid); what.append("phone")
        if act == 0 or c.body.get("password"): ex("DELETE FROM sessions WHERE uid=?", uid)     # dobara login kare (band / naya password); post badli = turant dikhe, login nahi
    need(what, "Nothing to change")
    log(uname(c), "", "user", f"User {u['login']}: " + ", ".join(what)); return {"ok": True}

@route("GET", "/api/admin/engineers", "admin")
def r_engs(c):
    rows = q("SELECT id,login,name,phone,active,created,last_login FROM users WHERE role='eng' ORDER BY active DESC, name")
    return {"ok": True, "list": [dict(r) for r in rows], "max": MAX_ENG}

def eng_active_n(): return q1("SELECT COUNT(*) n FROM users WHERE role='eng' AND active=1")["n"]
@route("POST", "/api/admin/engineer_add", "admin")
def r_eng_add(c):
    lg = txt(c.body.get("login"), 32); need(LOGIN_RE.match(lg), "Login ID: 3-32 characters (A-Z a-z 0-9 . _ -)")
    name = txt(c.body.get("name"), 40); need(name, "Enter the engineer name"); phone = re.sub(r"[^\d+]", "", str(c.body.get("phone") or ""))[:16]
    pw_rule(c.body.get("password"))
    with LOCK:
        need(eng_active_n() < MAX_ENG, f"Maximum {MAX_ENG} service engineers — disable one first")
        need(not q1("SELECT 1 FROM users WHERE login=?", lg), "This login ID already exists")
        ex("INSERT INTO users(login,name,phone,role,pw,created,post_id,pw_view,pw_by) VALUES(?,?,?,?,?,?,?,?,'admin')", lg, name, phone, "eng", pw_hash(c.body["password"]), c.t, first_post("eng"), str(c.body["password"]))
    log(uname(c), "", "user", f"Engineer added: {name} ({lg})"); return {"ok": True}

@route("POST", "/api/admin/engineer_set", "admin")
def r_eng_set(c):
    u = q1("SELECT * FROM users WHERE id=? AND role='eng'", c.body.get("id")); need(u, "Engineer not found", 404); what = []
    with LOCK:
        if "active" in c.body:
            a = 1 if c.body["active"] else 0
            if a and not u["active"]: need(eng_active_n() < MAX_ENG, f"Maximum {MAX_ENG} active engineers")
            ex("UPDATE users SET active=? WHERE id=?", a, u["id"]); what.append("enabled" if a else "disabled")
            if not a: ex("DELETE FROM sessions WHERE uid=?", u["id"])
        if c.body.get("password"):
            pw_rule(c.body["password"]); ex("UPDATE users SET pw=?, bad=0, lock_until=0, pw_view=?, pw_by='admin' WHERE id=?", pw_hash(c.body["password"]), str(c.body["password"]), u["id"])
            ex("DELETE FROM sessions WHERE uid=?", u["id"]); what.append("new password")
        if c.body.get("name"): ex("UPDATE users SET name=? WHERE id=?", txt(c.body["name"], 40), u["id"]); what.append("name")
        if "phone" in c.body: ex("UPDATE users SET phone=? WHERE id=?", re.sub(r"[^\d+]", "", str(c.body["phone"] or ""))[:16], u["id"]); what.append("phone")
    log(uname(c), "", "user", f"Engineer {u['login']}: " + ", ".join(what)); return {"ok": True}

@route("GET", "/api/admin/changes", "admin")
def r_changes(c):
    st = (c.q.get("status") or ["pending"])[0]
    rows = q("SELECT c.*, b.machine_name, b.machine_id, b.cfg FROM changes c LEFT JOIN boards b ON b.serial=c.serial " +
             ("WHERE c.status='pending' " if st == "pending" else "") + "ORDER BY c.id DESC LIMIT 200")
    out = []
    for r in rows:
        cfg = jl(r["cfg"]); kv = jl(r["kv"])
        out.append({"id": r["id"], "serial": r["serial"], "machine": r["machine_name"] or r["machine_id"] or "", "by": r["by_name"], "at": r["at"], "status": r["status"],
                    "note": r["note"] or "", "kv": [[k, cfg.get(k), v] for k, v in kv.items()], "dec_by": r["dec_by"] or "", "result": jl(r["result"])})
    return {"ok": True, "list": out}

@route("POST", "/api/admin/change_decide", "admin")
def r_decide(c):
    r = q1("SELECT * FROM changes WHERE id=?", c.body.get("id")); need(r, "Change not found", 404); need(r["status"] == "pending", "This change has already been decided")
    ok = bool(c.body.get("ok"))
    ex("UPDATE changes SET status=?, dec_by=?, dec_at=? WHERE id=?", "approved" if ok else "rejected", uname(c), c.t, r["id"])
    log(uname(c), r["serial"], "change", f"Change #{r['id']} " + ("APPROVED — goes to the board with its next hello" if ok else "REJECTED"))
    return {"ok": True}

NOWAR = "Warranty is not activated yet — first press '🛡 Activate warranty' on the machine page"
def extend(serial, days, who, how):
    b = board(serial); need(b["warranty_end"], NOWAR)
    base = max(now(), b["warranty_end"] or 0); end = base + days * DAY; upd(serial, {"warranty_end": end})
    log(who, serial, "warranty", f"Renew {how}: +{days} days, now valid until {time.strftime('%d-%m-%Y', time.localtime(end))}"); return end

# ---------- 0.5: warranty sirf button se (service engineer token se / super admin); taareekh haath se sirf super admin ----------
@route("POST", "/api/machine/warranty_activate", "any")
def r_war_act(c):
    b = access(c, c.body.get("serial")); need_perm(c, "warranty")
    need(b["machine_id"], "The super admin must first link this board to a machine (🎫 Machine token)")
    need(not b["warranty_end"], f"Warranty is already active ({day_txt(b['warranty_start'])} → {day_txt(b['warranty_end'])}) — now only renew, or the super admin can edit the dates")
    t = c.t; end = t + WARRANTY_D * DAY; note = txt(c.body.get("note"), 200)
    with LOCK:
        need(not q1("SELECT warranty_end FROM boards WHERE serial=?", b["serial"])["warranty_end"], "Someone has just activated the warranty")
        upd(b["serial"], {"warranty_start": t, "warranty_end": end, "warranty_by": uname(c)})
    log(uname(c), b["serial"], "warranty", f"Warranty ACTIVATED — from {day_txt(t)} to {day_txt(end)} ({WARRANTY_D} days)" +
        ("" if b["first_online"] else " · board has not come online on the machine yet") + (f" · {note}" if note else ""))
    return {"ok": True, "warranty_start": t, "warranty_end": end}

DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
def parse_day(s, end=False):
    m = DATE_RE.match(str(s or "").strip()); need(m, "Date must be in YYYY-MM-DD format (e.g. 2026-12-22)")
    try: ts = int(time.mktime((int(m.group(1)), int(m.group(2)), int(m.group(3)), 23 if end else 0, 59 if end else 0, 59 if end else 0, 0, 0, -1)))
    except (OverflowError, ValueError): raise ApiErr("Invalid date")
    need(time.strftime("%Y-%m-%d", time.localtime(ts)) == m.group(0), "Invalid date (e.g. 31-02 does not exist)"); return ts
@route("POST", "/api/admin/warranty_set", "admin")
def r_war_set(c):
    b = board(c.body.get("serial")); note = txt(c.body.get("note"), 200); need(note, "Enter a reason (kept in the record) — e.g. as per invoice date, or activated by mistake")
    st, en = str(c.body.get("start") or "").strip(), str(c.body.get("end") or "").strip()
    old = f"{day_txt(b['warranty_start'])} to {day_txt(b['warranty_end'])}" if b["warranty_end"] else "not activated"
    if not st and not en:
        need(b["warranty_end"], "Warranty is not activated")
        upd(b["serial"], {"warranty_start": None, "warranty_end": None, "warranty_by": None})
        log(uname(c), b["serial"], "warranty", f"Warranty REMOVED (super admin, manual): before {old}  ⇒  now not activated · {note}")
        return {"ok": True, "warranty_start": 0, "warranty_end": 0}
    need(b["machine_id"], "Link the board to a machine first")
    ts, te = parse_day(st), parse_day(en, end=True)
    need(te > ts, "End date must be after the start date"); need(te - ts <= 20 * 366 * DAY, "Warranty cannot be longer than 20 years")
    need(ts >= c.t - 15 * 366 * DAY and te <= c.t + 21 * 366 * DAY, "Date is too far in the past / future")
    upd(b["serial"], {"warranty_start": ts, "warranty_end": te, "warranty_by": uname(c) + " (manual)"})
    log(uname(c), b["serial"], "warranty", f"Warranty dates CHANGED (super admin, manual): before {old}  ⇒  now {day_txt(ts)} to {day_txt(te)} · {note}" +
        (" · now EXPIRED (board will block the next START)" if te < c.t else ""))
    return {"ok": True, "warranty_start": ts, "warranty_end": te}
@route("POST", "/api/admin/renew", "admin")
def r_renew(c):
    try: days = int(c.body["days"]) if "days" in c.body else WARRANTY_D
    except (TypeError, ValueError): days = 0
    need(1 <= days <= 3650, "Days must be 1 to 3650"); return {"ok": True, "warranty_end": extend(c.body.get("serial"), days, uname(c), "super admin")}

@route("POST", "/api/admin/renew_code", "admin")
def r_renew_code(c):
    b = board(c.body.get("serial")); need(b["warranty_end"], NOWAR)
    code = "%06d" % secrets.randbelow(10 ** 6)
    ex("UPDATE codes SET used=1 WHERE serial=? AND used=0", b["serial"])
    ex("INSERT INTO codes(serial,h,exp,by_name) VALUES(?,?,?,?)", b["serial"], sha(b["serial"] + ":" + code), c.t + CODE_S, uname(c))
    log(uname(c), b["serial"], "warranty", "Renew code created (valid 1 min)"); return {"ok": True, "code": code, "exp": c.t + CODE_S}

# ---------- 0.7: USB unlock code (board password bhool gaye) — sirf super admin. Board (U2.9) wahi code khud banata hai:
#            HMAC-SHA256(key = sha256hex(board key) = key_hash, "RFUSB|<serial>|<UTC ghanta>") -> 6 ank; is ghante + pichhle ghante ka chalta hai
def usb_code(key_hash, serial, hr):
    m = hmac.new(str(key_hash).encode(), f"RFUSB|{serial}|{int(hr)}".encode(), hashlib.sha256).digest()
    return "%06d" % (int.from_bytes(m[:4], "big") % 1000000)
@route("POST", "/api/admin/usb_code", "admin")
def r_usb_code(c):
    b = board(c.body.get("serial")); need(b["key_hash"], "This board has no key yet (not registered / approved)")
    note = txt(c.body.get("note"), 200); need(note, "Enter a reason (kept in the record) — e.g. board password forgotten")
    hr = int(c.t // 3600); exp = (hr + 2) * 3600
    log(uname(c), b["serial"], "usb", f"USB unlock code created (works until {time.strftime('%d-%m-%Y %H:%M', time.localtime(exp))}, one use) · {note}")
    return {"ok": True, "code": usb_code(b["key_hash"], b["serial"], hr), "exp": exp}

@route("GET", "/api/admin/factory", "admin")
def r_factory(c): return {"ok": True, "key": meta("factory_key"), "serial_n": int(meta("serial_n") or 0)}
@route("POST", "/api/admin/factory_new", "admin")
def r_factory_new(c):
    meta("factory_key", "FK-" + secrets.token_hex(16)); log(uname(c), "", "factory", "New factory key — the old one no longer works"); return {"ok": True, "key": meta("factory_key")}

# ---------- 0.4: factory approval + QR label + tracing ----------
@route("GET", "/api/admin/enroll", "p:boards")
def r_enroll_list(c):
    allf = (c.q.get("all") or [""])[0] == "1"
    rows = q("SELECT * FROM enroll " + ("" if allf else "WHERE status IN ('pending','approved') OR last_at > ? ") +
             "ORDER BY CASE status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END, last_at DESC LIMIT 300", *(() if allf else (c.t - 2 * DAY,)))
    fws = uni_fws(); ff = ffw_top()
    top = max(fws, key=lambda r: (fw_tuple(r["ver"]), r["id"]))["ver"] if fws else ""
    return {"ok": True, "t": c.t, "list": [enr_view(e, c.t) for e in rows], "fw": top, "ffw": ff["ver"] if ff else "", "key": bool(pubkey()),
            "pending": q1("SELECT COUNT(*) n FROM enroll WHERE status='pending'")["n"], **fault_info(c.t)}

@route("POST", "/api/admin/enroll_decide", "p:boards")
def r_enroll_decide(c):
    e = q1("SELECT * FROM enroll WHERE id=?", c.body.get("id")); need(e, "Board not found", 404)
    ok = bool(c.body.get("ok")); note = txt(c.body.get("note"), 200)
    if not ok:
        need(e["status"] in ("pending", "approved"), "This board has already been decided (serial + key already delivered)")
        upd_enroll(e["id"], {"status": "rejected", "dec_by": uname(c), "dec_at": c.t, "note": note or None})
        log(uname(c), e["serial"] or "", "enroll", f"Factory REJECTED — MAC {e['mac']}" + (f": {note}" if note else "")); return {"ok": True}
    need(e["status"] == "pending", "This board has already been decided")
    need(c.t - (e["last_at"] or 0) <= ENR_ONLINE_S * 3, "Board is not online (no poll for 2 min) — check LAN / power, then approve")
    tests = jl(e["tests"], []); need(tests, "Board has not sent its self-test yet")
    fails = [x["n"] for x in tests if x.get("ok") == 0]
    need(not fails or c.body.get("force"), "Self-test FAIL: " + ", ".join(fails) + " — to approve anyway, confirm the approve-anyway prompt")
    iop = io_ok(e)                                               # 0.9.2: I/O jig test PASS = approve; warna sirf "Approve anyway" + wajah (aur USB lock nahi)
    need(iop or (c.body.get("force_io") and note), io_need_msg(e["fw"]) + ". To approve anyway use ⚠ Approve anyway and give a reason.")
    want = bool(c.body.get("lock")); hwf = hw_fails(tests)       # 0.8: 🔒 Lock USB tick — hardware FAIL = lock kabhi nahi (board bhi mana karta)
    need(not want or c.user["role"] == "admin", "🔒 USB lock (eFuse, permanent): only the super admin can approve with USB lock — use ✔ Approve only", 403)   # 0.9.9
    oldf = ff_tuple(e["fw"]) < LOCK_FW                           # F1.0–F1.2 "lock" samajhte hi nahi
    lock = want and not hwf and not oldf and iop
    skip = ("hardware FAIL: " + ", ".join(hwf)) if hwf else (f"factory firmware {e['fw'] or '?'} cannot lock — flash F1.3+ first") if oldf else "no I/O test PASS" if not iop else ""
    with LOCK:
        b = q1("SELECT * FROM boards WHERE mac=?", e["mac"])
        if b: serial = b["serial"]
        else:
            serial = new_serial()
            ex("INSERT INTO boards(serial,mac,kind,fw,key_hash,created,flashes) VALUES(?,?,?,?,?,?,0)", serial, e["mac"], e["kind"] or "uni", e["fw"] or "", None, c.t)
        upd_enroll(e["id"], {"status": "approved", "serial": serial, "dec_by": uname(c), "dec_at": c.t, "note": note or None, "warn": None, "lock": 1 if lock else 0})
    log(uname(c), serial, "enroll", f"Factory APPROVED — serial {serial}, MAC {e['mac']}, IP {e['ip']}" + (f" (approved despite test FAIL: {', '.join(fails)})" if fails else " (self-test OK)") +
        (" · I/O test PASS" if iop else f" · ⚠ WITHOUT I/O test PASS — reason: {note}") +
        (" · 🔒 USB lock: YES (eFuse, permanent)" if lock else f" · USB lock: NOT done — {skip}" if want else " · USB lock: not ticked (USB stays open)") +
        " — serial + key on the board's next poll (≈10 s), then automatic Universal OTA")
    return {"ok": True, "serial": serial, "new": not b, "lock": 1 if lock else 0, "lock_skip": skip if want and not lock else ""}

@route("POST", "/api/admin/enroll_unreject", "p:boards")
def r_enroll_unreject(c):
    """0.9.2: super admin — reject wapas (galti se / board theek hua): board phir "Awaiting approval", dobara flash nahi chahiye"""
    e = q1("SELECT * FROM enroll WHERE id=?", c.body.get("id")); need(e, "Board not found", 404)
    need(e["status"] == "rejected", "Only a rejected board can be brought back")
    upd_enroll(e["id"], {"status": "pending", "dec_by": None, "dec_at": None, "note": None, "io": None, "ioreq": None, "ioreq_by": None, "ioreq_at": None,
                         "warn": f"Rejection undone by {uname(c)} — check the board again (self-test + I/O test), then decide"})
    log(uname(c), e["serial"] or "", "enroll", f"↩ Rejection undone — MAC {e['mac']} is awaiting approval again" + (f" (was rejected: {e['note']})" if e["note"] else ""))
    return {"ok": True}

@route("POST", "/api/admin/io_test", "p:boards")
def r_io_test(c):
    """0.9.2: super admin — board (FACTORY F1.5+, approval se pehle) ko I/O jig test chalane ko kaho; board agle poll par (≤10 s) chalata hai"""
    e = q1("SELECT * FROM enroll WHERE id=?", c.body.get("id")); need(e, "Board not found", 404)
    need(e["status"] == "pending", "The I/O test runs only before approval (factory mode) — this board is already decided")
    need(ff_tuple(e["fw"]) >= IO_FW, f"Factory firmware {e['fw'] or '?'} has no I/O test — upload FACTORY F1.5+ in the ⬆ Firmware tab (the board updates itself in about a minute), then try again")
    need(c.t - (e["last_at"] or 0) <= ENR_ONLINE_S, "Board is not online — check LAN / power, then try again")
    need(not io_wait(e, c.t) or c.t - (e["ioreq_at"] or 0) >= 20, "I/O test already requested — the board starts it at its next poll (≤10 s)")
    with LOCK:
        rq = max(c.t, (e["ioreq"] or 0) + 1)
        upd_enroll(e["id"], {"ioreq": rq, "ioreq_by": uname(c), "ioreq_at": c.t})
    log(uname(c), e["serial"] or "", "io", f"▶ I/O test requested — MAC {e['mac']} (jig DO1→DI1 … DO8→DI8: the board switches each DO ON for 0.15 s, one at a time)")
    return {"ok": True, "req": rq}

def find_board(raw):
    """MAC (koi bhi roop: 2A:84.., 2a-84.., 2A8485..), serial (RF26-000005) ya QR ka poora text -> (board, enroll)"""
    raw = str(raw or "")[:300]
    m = re.search(r"(?<![0-9A-Fa-f])(?:[0-9A-Fa-f]{2}[:\-]){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f])", raw) or re.search(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{12}(?![0-9A-Fa-f])", raw)
    s = re.search(SERIAL_RE, raw.upper())
    b = e = None
    if m:
        mac = norm_mac(m.group(0))
        b = q1("SELECT * FROM boards WHERE mac=?", mac)
        e = q1("SELECT * FROM enroll WHERE mac=? OR bmac=?", mac, mac)
        if not b and e: b = q1("SELECT * FROM boards WHERE mac=?", e["mac"])
    if not b and not e and s:
        b = q1("SELECT * FROM boards WHERE serial=?", s.group(0))
        if b: e = q1("SELECT * FROM enroll WHERE mac=?", b["mac"])
    return b, e

@route("GET", "/api/admin/trace", "admin")
def r_trace(c):
    b, e = find_board((c.q.get("q") or [""])[0]); need(b or e, "No board found for this MAC / serial", 404)
    mac = b["mac"] if b else e["mac"]
    lg = q("SELECT at,who,serial,kind,what FROM log WHERE " + ("serial=? OR " if b else "") + "(kind='enroll' AND what LIKE ?) ORDER BY id DESC LIMIT 60",
           *((b["serial"],) if b else ()), f"%{mac}%")
    co = q1("SELECT name FROM companies WHERE id=?", b["company_id"]) if b and b["company_id"] else None
    return {"ok": True, "t": c.t, "board": dict(bview(b, c.t, True), company=co["name"] if co else "", assigned_by=b["assigned_by"] or "") if b else None,
            "enroll": enr_view(e, c.t) if e else None, "log": [dict(r) for r in lg]}

HIST_RL = {}
HIST_ENG_KINDS = ("reg", "enroll", "fault", "usb", "assign", "online", "warranty", "change", "ota", "note")     # token / user / login kabhi nahi
@route("GET", "/api/hist", "any")
def r_hist(c):
    """0.5: field me QR scan (ya serial / MAC) -> board ka poora itihaas: factory test, approve, machine, warranty, OTA, service note.
    Har engineer dekh sakta hai (token nahi chahiye) — par sirf dekhna; token / key / badlav kabhi nahi."""
    adm = c.user["role"] == "admin"
    need(can(c, "qr") or can(c, "boards"), f"Your post ({post_name(c.user)}) does not allow this: {PERM_NAME['qr']} — ask the super admin to tick it", 403)   # 0.9.9
    if not adm:
        with LOCK:
            if len(HIST_RL) > 5000: HIST_RL.clear()
            r = HIST_RL.setdefault(c.user["id"], [c.t, 0])
            if c.t - r[0] >= 600: r[0], r[1] = c.t, 0
            r[1] += 1; need(r[1] <= 60, "More than 60 boards viewed in 10 min — please wait a moment", 429)
    b, e = find_board((c.q.get("q") or [""])[0]); need(b or e, "No board found for this QR / MAC / serial", 404)
    mac = b["mac"] if b else e["mac"]
    kinds = "" if adm else " AND kind IN (" + ",".join("?" * len(HIST_ENG_KINDS)) + ")"
    lg = q("SELECT at,who,kind,what FROM log WHERE (" + ("serial=? OR " if b else "") + "(kind IN ('enroll','fault') AND what LIKE ?))" + kinds + " ORDER BY id DESC LIMIT 200",
           *((b["serial"],) if b else ()), f"%{mac}%", *(() if adm else HIST_ENG_KINDS))
    card = None
    if b:
        co = q1("SELECT name FROM companies WHERE id=?", b["company_id"]) if b["company_id"] else None
        card = dict(bview(b, c.t, adm), mac=b["mac"], company=co["name"] if co else "", assigned_at=b["assigned_at"] or 0, flashes=b["flashes"] or 0)
        card.pop("token", None)
    ota = [ota_view(j) for j in q("SELECT * FROM ota WHERE serial=? ORDER BY id DESC LIMIT 30", b["serial"])] if b else []
    ch = [{"id": r["id"], "kv": jl(r["kv"]), "by": r["by_name"], "at": r["at"], "status": r["status"], "note": r["note"] or ""}
          for r in q("SELECT * FROM changes WHERE serial=? ORDER BY id DESC LIMIT 30", b["serial"])] if b else []
    enr = None
    if e:
        v = enr_view(e, c.t)
        enr = {k: v[k] for k in ("mac", "bmac", "fw", "tests", "first_at", "last_at", "status", "online", "dec_by", "dec_at", "key_at", "note", "fault", "ferr", "ip", "lock", "usblock", "lockerr", "lock_at", "io")}
    opened = bool(b) and (adm or any(x[0] == b["serial"] and x[1] == b["token"] for x in jl(c.sess["mach"], [])))
    if not adm: log(uname(c), b["serial"] if b else "", "hist", f"Viewed board history via QR / serial / MAC (MAC {mac})")
    return {"ok": True, "t": c.t, "board": card, "enroll": enr, "ota": ota, "changes": ch, "log": [dict(r) for r in lg], "opened": opened}

def label_data(raw):
    b, e = find_board(raw); need(b or e, "Board not found", 404)
    sn = b["serial"] if b and b["key_hash"] else ""          # serial sirf jab board ko mil chuka (approve + key)
    mac = b["mac"] if b else e["mac"]; ip = (b["ip"] if b and b["ip"] else "") or (e["ip"] if e and e["ip"] else "")     # board ki aakhri hello ka IP, warna factory wala
    text = f"SN:{sn or '-'} MAC:{mac} IP:{ip or '-'}"
    tests = jl(e["tests"], []) if e else []
    bpw = (b["bpw"] or "") if b and sn else ""                 # 0.9: is board ka apna password (sirf TSPL / super admin "Show" me — GET me kabhi nahi)
    return {"ok": True, "sn": sn, "mac": mac, "bmac": e["bmac"] if e and e["bmac"] else "", "ip": ip, "text": text, "qr": qr.encode(text),
            "kind": (b["kind"] if b else e["kind"]) or "uni", "at": (e["dec_at"] or e["first_at"]) if e else (b["created"] if b else 0),
            "test": ("FAIL " + ",".join(x["n"] for x in tests if x.get("ok") == 0)) if any(x.get("ok") == 0 for x in tests) else ("OK" if tests else ""),
            "bpw": bpw, "pw": bool(bpw),
            "hold": ("Label locked until the I/O test (jig) PASSES — " + io_need_msg(e["fw"]) + " (or ⚠ Approve anyway)") if e and e["status"] == "pending" and not io_ok(e) else ""}   # 0.9.2

@route("GET", "/api/admin/label", "p:boards")
def r_label(c):
    d = label_data((c.q.get("serial") or c.q.get("mac") or [""])[0]); d.pop("bpw", None)
    if c.user["role"] != "admin": d["pw"] = False                # 0.9.9: password label sirf super admin
    return dict(d, tsc=tsc_printer())

@route("POST", "/api/admin/board_pw", "admin")
def r_board_pw(c):
    """0.9: super admin — is board ka apna password dikhao (har baar log me)"""
    b = board(c.body.get("serial")); need(b["bpw"], "This board has no own password — it was approved with factory firmware older than F1.4 (it uses the factory default password)")
    log(uname(c), b["serial"], "pw", "🔑 Board password shown on the portal")
    return {"ok": True, "pw": b["bpw"], "at": b["bpw_at"] or 0}

STUDIO_PW_RL = {}
@route("POST", "/api/studio/board_pw", "factory")
def r_studio_pw(c):
    """0.9.1: Studio (factory key — Studio me pehle se saved) board ka apna password le — har board ke liye type nahi karna.
    Serial + MAC dono us board se padhe hue hone chahiye (sirf serial se nahi). Har baar log; 30 / 10 min ek PC se."""
    with LOCK:
        if len(STUDIO_PW_RL) > 2000: STUDIO_PW_RL.clear()
        r = STUDIO_PW_RL.setdefault(c.ip, [c.t, 0])
        if c.t - r[0] >= 600: r[0], r[1] = c.t, 0
        r[1] += 1
        need(r[1] <= 30, "Too many password requests from this PC — wait 10 minutes", 429)
    s = txt(c.body.get("serial"), 24); mac = norm_mac(c.body.get("mac"))
    b = q1("SELECT * FROM boards WHERE serial=?", s) if s else None
    need(b and mac and norm_mac(b["mac"] or "") == mac, "Serial + MAC do not match a board on the portal", 404)
    need(b["bpw"], "This board has no own password on the portal (approved with factory firmware older than F1.4) — it uses the default password", 404)
    log("studio", s, "pw", f"🔑 Board password given to Studio (PC {c.ip})")
    return {"ok": True, "serial": s, "pw": b["bpw"]}

# ---------- 0.8.1: label SEEDHA TSC printer par (TSPL, RAW) — Chrome ka page size / header-footer / driver ka 4x6 paper beech me nahi ----------
LBL_SIZES = {"50x25": (50, 25), "40x30": (40, 30), "50x30": (50, 30), "60x40": (60, 40), "100x50": (100, 50), "38x25": (38, 25), "100x150": (100, 150),
             "50x25x2": (50, 25)}
LBL_ROLL = {"50x25x2": (104, 2, 52, 0)}          # 2-across roll: roll chaudai mm, kitne label ek line me, ek label se agle tak mm, baayein kinara mm
#   0.8.1b: asli print (TL240, 23-12-2026) ~2 mm daayein aaya -> kinara 1 -> 0 mm; baaki "Shift" se
TSPL_FONTS = (("1", 10, 12), ("2", 14, 20), ("3", 18, 24), ("4", 26, 32), ("5", 34, 48))     # TSC andar ke font: naam, akshar + beech ki jagah (asli print se), unchai (dots, 203 dpi)
PRINT_LOCK = threading.Lock()

def tsc_printer():
    """Is PC par TSC label printer ka Windows naam ('' = nahi). RF_LABEL_PRINTER se badal sakte hain."""
    n = os.environ.get("RF_LABEL_PRINTER", "").strip()
    if n or os.name != "nt": return n
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows NT\CurrentVersion\Devices") as k:
            i = 0
            while True:
                try: name = winreg.EnumValue(k, i)[0]
                except OSError: break
                if "tsc" in name.lower(): return name
                i += 1
    except OSError: pass
    return ""

def tspl_label(d, W, H, copies=1, roll=None, fill="both", dx=0.0):
    """Label ka TSPL (TSC printer ki bhasha). QR = server ka hi matrix (screen jaisa), BAR se; text TSC ke andar ke font se.
    Sab kuch W x H mm ke andar — har line ki chaudai gin kar font chuna jata hai (kabhi kate nahi).
    roll = (roll mm, label ek line me, pitch mm, baayein mm): 2-across roll — fill "both" = dono me wahi label, "left" = sirf baayein.
    dx = poora label baayein (-) / daayein (+) khiskao, mm (printer me roll thoda hata ho to)."""
    RW, cols, pitch, left = roll or (W, 1, W, 0)
    # 0.9: "pw" = baayan board label + daayan PASSWORD label; "pwonly" = sirf password label; "both" = board label x2; "left" = sirf board label
    if fill == "pw" and cols >= 2: bodies = [_tspl_one(d, W, H), _tspl_pw(d, W, H)]
    elif fill == "pwonly": bodies = [_tspl_pw(d, W, H)]
    elif fill == "both": bodies = [_tspl_one(d, W, H)] * cols
    else: bodies = [_tspl_one(d, W, H)]
    out = [f"SIZE {RW} mm,{H} mm", "GAP 2 mm,0 mm", "DIRECTION 1,0", "REFERENCE 0,0", "CLS"]
    for col, body in enumerate(bodies):
        ox = int(round((left + col * pitch + dx) * 8))
        for k, a, b, rest in body:
            x = max(0, a + ox)                                                   # TSC minus x nahi leta
            out.append(f"{k} {x},{b},{rest}")
    out.append(f"PRINT {copies},1")
    return ("\r\n".join(out) + "\r\n").encode("ascii")

def _tspl_pw(d, W, H):
    """0.9: PASSWORD label — QR me sirf password (scanner seedha password box me type kare) + bada password text + serial / MAC."""
    pw = re.sub(r"[^A-Za-z0-9]", "", d.get("bpw") or "")
    return _tspl_one(dict(d, qr=qr.encode(pw)), W, H, lines=[("RECTROFIT", -1), (d["sn"] or "-", 0), ("PASSWORD OTA+USB", -1), (pw, 1), ("KEEP SAFE", -1)])

def _tspl_one(d, W, H, lines=None):
    """Ek label ke BAR / TEXT (x, y label ke kone se, dots) — [(cmd, x, y, baaki)].
    lines = [(text, rank)]: rank 1 = sabse bada (password), 0 = bada, -1 = chhota; na do to board label."""
    clean = lambda s: re.sub(r"[^ -~]", "", str(s or "")).replace('"', "'")
    Wd, Hd, m = W * 8, H * 8, 16                                                 # 203 dpi = 8 dots / mm, 2 mm kinara
    rows = d["qr"]; n = len(rows)
    sn, mac, ip = clean(d["sn"] or "-"), clean(d["mac"]), clean(d["ip"] or "-")
    if lines is None:                                                            # board label
        day = time.strftime("%d-%m-%Y", time.localtime(d["at"])) if d.get("at") else ""
        foot = clean(day + (" Test " + d["test"] if d.get("test") else ""))
        spec = [("RECTROFIT", -1), (sn, 0), ("MAC", -1), (mac, 1), ("IP " + ip, 1)] + ([(foot, -1)] if foot else [])
        must, dropable = 17 * TSPL_FONTS[1][1], "MAC"                            # MAC (17 akshar) font "2" me aaye
    else:
        spec = [(clean(t), r) for t, r in lines]
        must, dropable = max(len(t) * TSPL_FONTS[1 if r == 1 else 0][1] for t, r in spec), None      # bada wala font "2", baaki font "1"
    cmax = max(2, min((Hd - 2 * m) // n, int(Wd * 0.42) // n))
    for cell in range(cmax, 2, -1):                                              # QR utna chhota karo ki zaroori line poori aaye
        if must <= Wd - (m + cell * n + 10) - m: break
    else: cell = max(2, min(cmax, 3))
    qs = cell * n
    qx, qy = m, (Hd - qs) // 2
    x0 = qx + qs + 10; avail = Wd - x0 - m                                       # daayein bhi 2 mm khali
    def fit(txt, top):                                                           # sabse bada font jo is line me poora aaye
        best = 0
        for i, f in enumerate(TSPL_FONTS[:top + 1]):
            if len(txt) * f[1] <= avail: best = i
        return best
    lines = None
    for top in range(len(TSPL_FONTS) - 1, -1, -1):                               # unchai me na aaye to font chhote karo
        big = min(fit(t, top) for t, r in spec if r == 1)
        L = [(t, big if r == 1 else min(fit(t, top), big + 1) if r == 0 else min(fit(t, top), max(0, big - 1))) for t, r in spec]
        for drop in (False, True):
            LL = [x for x in L if not (drop and x[0] == dropable)]
            hgt = sum(TSPL_FONTS[f][2] + 4 for _, f in LL) - 4
            if hgt <= Hd - 2 * m: lines = LL; break
        if lines: break
    if not lines: lines = [(t, 0) for t, r in spec if r >= 0]
    out = []
    for y, r in enumerate(rows):                                                 # QR: har kaali patti ek BAR
        x = 0
        while x < n:
            if r[x] == "1":
                s = x
                while x < n and r[x] == "1": x += 1
                out.append(("BAR", qx + s * cell, qy + y * cell, f"{(x - s) * cell},{cell}"))
            else: x += 1
    hgt = sum(TSPL_FONTS[f][2] + 4 for _, f in lines) - 4; y = max(m, (Hd - hgt) // 2)
    for txt, f in lines:
        out.append(("TEXT", x0, y, f'"{TSPL_FONTS[f][0]}",0,1,1,"{txt}"')); y += TSPL_FONTS[f][2] + 4
    return out

def raw_print(printer, data, doc):
    """Windows spooler ko RAW data (driver ka page size beech me nahi)."""
    dry = os.environ.get("RF_LABEL_DRY", "")                                     # test: printer ki jagah file me
    if dry:
        with open(dry, "ab") as f: f.write(data)
        return
    import ctypes
    from ctypes import wintypes
    ws = ctypes.WinDLL("winspool.drv", use_last_error=True)
    class DOC_INFO_1(ctypes.Structure):
        _fields_ = [("pDocName", wintypes.LPWSTR), ("pOutputFile", wintypes.LPWSTR), ("pDatatype", wintypes.LPWSTR)]
    ws.OpenPrinterW.argtypes = [wintypes.LPWSTR, ctypes.POINTER(wintypes.HANDLE), ctypes.c_void_p]
    ws.StartDocPrinterW.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(DOC_INFO_1)]; ws.StartDocPrinterW.restype = wintypes.DWORD
    ws.WritePrinter.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    for fn in (ws.StartPagePrinter, ws.EndPagePrinter, ws.EndDocPrinter, ws.ClosePrinter): fn.argtypes = [wintypes.HANDLE]
    h = wintypes.HANDLE()
    if not ws.OpenPrinterW(printer, ctypes.byref(h), None): raise ApiErr(f"Printer '{printer}' could not be opened (Windows error {ctypes.get_last_error()})")
    try:
        if not ws.StartDocPrinterW(h, 1, ctypes.byref(DOC_INFO_1(doc, None, "RAW"))): raise ApiErr(f"Printer '{printer}' did not start the job (Windows error {ctypes.get_last_error()})")
        try:
            ws.StartPagePrinter(h); buf = ctypes.create_string_buffer(data, len(data)); n = wintypes.DWORD(0)
            okw = ws.WritePrinter(h, buf, len(data), ctypes.byref(n)); ws.EndPagePrinter(h)
        finally: ws.EndDocPrinter(h)
        if not okw or n.value != len(data): raise ApiErr(f"Printer '{printer}' did not take the whole label")
    finally: ws.ClosePrinter(h)

@route("POST", "/api/admin/label_print", "p:boards")
def r_label_print(c):
    pr = tsc_printer(); need(pr, "No TSC printer on the portal PC — use 🖨 Print (browser)")
    sz = str(c.body.get("size") or ""); need(sz in LBL_SIZES, "Choose a label size")
    cp = c.body.get("copies", 1); need(isinstance(cp, int) and not isinstance(cp, bool) and 1 <= cp <= 5, "Copies: 1 to 5")
    fill = c.body.get("fill", "both"); need(fill in ("both", "left", "pw", "pwonly"), "Labels: board + password / both / left / password only")
    need(fill in ("both", "left") or c.user["role"] == "admin", "Password labels: only the super admin can print them", 403)   # 0.9.9
    dx = c.body.get("dx", 0); need(isinstance(dx, (int, float)) and not isinstance(dx, bool) and -3 <= dx <= 3, "Shift: -3 to +3 mm")
    d = label_data(str(c.body.get("mac") or c.body.get("serial") or "")); W, H = LBL_SIZES[sz]; roll = LBL_ROLL.get(sz)
    need(not d["hold"], d["hold"])                                # 0.9.2: label sirf I/O test PASS (ya approve) ke baad
    need(fill != "pw" or roll, "Board + password needs the 2-across roll — for a single-label roll print 'password only' as a second label")
    need(fill not in ("pw", "pwonly") or d["bpw"], "This board has no own password — it was approved with factory firmware older than F1.4 (it still uses the factory default password). Print the board label only.")
    with PRINT_LOCK: raw_print(pr, tspl_label(d, W, H, cp, roll, fill, float(dx)), f"RECTROFIT label {d['sn'] or d['mac']}")
    n = (2 if fill == "pw" else roll[1] if roll and fill == "both" else 1) * cp
    what = {"pw": " (board + password label)", "pwonly": " (password label)"}.get(fill, "")
    log(uname(c), d["sn"], "label", f"🏷 Label printed on {pr} ({W} × {H} mm" + (f", {roll[1]}-across roll" if roll else "") + f", {n} label{'s' if n > 1 else ''}{what}" + (f", shift {dx:+g} mm" if dx else "") + f") — MAC {d['mac']}")
    return {"ok": True, "printer": pr, "w": W, "h": H, "n": n}

@route("GET", "/api/admin/log", "admin")
def r_log(c):
    s = (c.q.get("serial") or [""])[0]
    rows = q("SELECT * FROM log WHERE serial=? ORDER BY id DESC LIMIT 300", s) if s else q("SELECT * FROM log ORDER BY id DESC LIMIT 300")
    return {"ok": True, "list": [dict(r) for r in rows]}

# ---------- 0.9.9.5: SOFTWARE LICENCE — PC program (Itsybizz Hardness Tester) ka activation code yahin se ----------
# PC program apna request code bhejta hai (khula, rate-limit) -> yahan "pending" -> super admin Approve -> portal gupt key se code banata hai
# -> PC agli baar poochhta hai to code milta hai (code sirf usi PC par chalta hai, isliye use lautana surakshit hai).
# Gupt key: env RF_LIC_KEY (Render dashboard ka secret) ya RECTROFIT\_LIC_KEY\lic_private.key — kabhi log / API me nahi.
LIC_KEY_FILE = os.path.join(os.environ.get("RF_LIC_KEY_DIR") or os.path.join(os.path.dirname(HERE), "_LIC_KEY"), "lic_private.key")
LIC_MAX_PENDING = 200
def lic_secret():
    k = rflic.secret_from_hex(os.environ.get("RF_LIC_KEY") or "")
    if k is None:
        try:
            with open(LIC_KEY_FILE, encoding="utf-8") as f: k = rflic.secret_from_hex(f.read())
        except OSError: k = None
    return k
LIC_NO_KEY = "The licence key is not set on this portal (or does not match the program) — set RF_LIC_KEY in the server environment"
def lic_view(r):
    return {"id": r["id"], "req": rflic.req_show(r["req"]), "pc": r["pc"] or "", "app": r["app"] or "", "ver": r["ver"] or "", "ip": r["ip"] or "", "at": r["at"], "seen": r["seen"],
            "status": r["status"], "by": r["dec_by"] or "", "dec_at": r["dec_at"], "note": r["note"] or "", "code": r["code"] if r["status"] == "approved" else "",
            "mname": r["mname"] or "", "mid": r["mid"] or "", "ping": r["ping"], "stats": lic_stats(r["stats"])}
def lic_stats(v):
    try: d = json.loads(v or "{}")
    except ValueError: d = {}
    return d if isinstance(d, dict) else {}
def lic_num(v, hi, as_int=True):
    try: f = float(v)
    except (TypeError, ValueError): return 0
    if f != f or f < 0 or f > hi: return 0
    return int(f) if as_int else round(f, 2)

@route("POST", "/api/lic/ping", "enroll")
def r_lic_ping(c):          # 0.9.9.8: chalu program har minute — portal batata hai licence chalu hai ya band, program apna haal deta hai
    enroll_rl(c.ip, c.t)
    req = rflic.clean(c.body.get("req")); need(rflic.req_ok(req), "Invalid request code")
    with LOCK:
        r = q1("SELECT id, status FROM lic WHERE req=?", req)
        if not r or r["status"] not in ("approved", "blocked"): return {"ok": True, "status": "unknown"}      # haath se bana code / list se hataya: kuch nahi badalta
        b = c.body
        st = {"n": lic_num(b.get("n"), 100000), "ok": lic_num(b.get("ok"), 100000), "ng": lic_num(b.get("ng"), 100000), "last": lic_num(b.get("last"), 5000, False),
              "unit": txt(b.get("unit"), 4), "lst": txt(b.get("lst"), 4), "lat": txt(b.get("lat"), 20), "day": txt(b.get("day"), 10)}
        ex("UPDATE lic SET seen=?, ping=?, ip=?, ver=?, mname=?, mid=?, stats=? WHERE id=?", c.t, c.t, c.ip, txt(b.get("ver"), 20), txt(b.get("mname"), 40), txt(b.get("mid"), 40), json.dumps(st), r["id"])
    return {"ok": True, "status": r["status"]}

@route("POST", "/api/lic/request", "enroll")
def r_lic_request(c):
    enroll_rl(c.ip, c.t)
    req = rflic.clean(c.body.get("req")); need(rflic.req_ok(req), "Invalid request code")
    pc = txt(c.body.get("pc"), 40); app = txt(c.body.get("app"), 40) or "hardness-tester"; ver = txt(c.body.get("ver"), 20)
    with LOCK:
        r = q1("SELECT * FROM lic WHERE req=?", req)
        if not r:
            enroll_rl(c.ip, c.t, new=True)
            need(q1("SELECT COUNT(*) n FROM lic WHERE status='pending'")["n"] < LIC_MAX_PENDING, "Too many pending requests — contact the super admin", 429)
            ex("INSERT INTO lic(req,pc,app,ver,ip,at,seen,status) VALUES(?,?,?,?,?,?,?,'pending')", req, pc, app, ver, c.ip, c.t, c.t)
            log("", "", "licence", f"Activation request {rflic.req_show(req)} from PC '{pc}' ({c.ip})")
            return {"ok": True, "status": "pending"}
        ex("UPDATE lic SET seen=?, ip=? WHERE id=?", c.t, c.ip, r["id"])
    if r["status"] == "approved" and r["code"]: return {"ok": True, "status": "approved", "code": r["code"]}
    return {"ok": True, "status": r["status"]}

@route("GET", "/api/admin/lic", "admin")
def r_lic_list(c):
    return {"ok": True, "key": lic_secret() is not None, "t": c.t,
            "list": [lic_view(r) for r in q("SELECT * FROM lic ORDER BY (status='pending') DESC, id DESC LIMIT 500")],
            "keys": [lic_key_view(r) for r in q("SELECT * FROM lic_keys ORDER BY id DESC LIMIT 500")]}

# 0.9.9.6 (user): LICENCE NUMBER — super admin sirf PC ka naam likhe -> portal ek number (HT-XXXXX-XXXXX-XXXXX) khud banaye.
# Customer wo number program me likhta hai -> program number + apna request code bhejta hai -> number usi PEHLE PC se bandh jaata hai
# (ek number = ek PC; doosre PC par "already used"). Wahi PC dobara maange to wahi code milta hai (Windows dobara daalne par kaam aaye).
LIC_ABC = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"        # bina I O 0 1 — phone par bolne / padhne me galti na ho
def lic_key_show(k): return "HT-" + "-".join(k[2:][i:i + 5] for i in range(0, 15, 5))
def lic_key_view(r):
    st = q1("SELECT status FROM lic WHERE req=?", r["used_req"]) if r["used_req"] else None
    return {"id": r["id"], "key": lic_key_show(r["k"]), "pc": r["pc"] or "", "at": r["at"], "by": r["by_name"] or "", "used": bool(r["used_req"]),
            "st": (st["status"] if st else "removed") if r["used_req"] else "new",
            "req": rflic.req_show(r["used_req"]) if r["used_req"] else "", "used_at": r["used_at"], "used_pc": r["used_pc"] or ""}

@route("POST", "/api/admin/lic_key_new", "admin")
def r_lic_key_new(c):
    pc = txt(c.body.get("pc"), 40); need(pc, "Enter the PC / customer name")
    need(lic_secret() is not None, LIC_NO_KEY, 409)
    k = "HT" + "".join(secrets.choice(LIC_ABC) for _ in range(15))
    kid = ex("INSERT INTO lic_keys(k,pc,at,by_name) VALUES(?,?,?,?)", k, pc, c.t, uname(c))
    log(uname(c), "", "licence", f"Licence number created for PC '{pc}'")          # number khud log me nahi
    return {"ok": True, "key": lic_key_view(q1("SELECT * FROM lic_keys WHERE id=?", kid))}

@route("POST", "/api/admin/lic_key_del", "admin")
def r_lic_key_del(c):
    r = q1("SELECT * FROM lic_keys WHERE id=?", c.body.get("id")); need(r, "Licence number not found", 404)
    ex("DELETE FROM lic_keys WHERE id=?", r["id"])
    log(uname(c), "", "licence", f"Licence number removed (PC '{r['pc'] or '-'}', {'was used' if r['used_req'] else 'never used — it no longer works'})")
    return {"ok": True}

@route("POST", "/api/lic/redeem", "enroll")
def r_lic_redeem(c):
    enroll_rl(c.ip, c.t)
    k = rflic.clean(c.body.get("key")); req = rflic.clean(c.body.get("req"))
    need(rflic.req_ok(req), "Invalid request code"); need(len(k) == 17 and k.startswith("HT"), "This licence number is not valid", 404)
    wpc = txt(c.body.get("pc"), 40)
    with LOCK:
        r = q1("SELECT * FROM lic_keys WHERE k=?", k)
        if not r:
            enroll_rl(c.ip, c.t, new=True)          # galat number ki ginti (andaza lagane wale ko roko)
            raise ApiErr("This licence number is not valid", 404)
        need(not r["used_req"] or r["used_req"] == req, "This licence number is already used on another PC", 409)
        # 0.9.9.7 (user): number daalne se seedha activate NAHI — request "Waiting for approval" me aati hai, super admin Approve kare tab code milta hai
        row = q1("SELECT * FROM lic WHERE req=?", req)
        if not r["used_req"]:
            ex("UPDATE lic_keys SET used_req=?, used_at=?, used_pc=?, used_ip=? WHERE id=?", req, c.t, wpc, c.ip, r["id"])
            note = "Licence number entered" + (f" - Windows name: {wpc}" if wpc else "")
            if row and row["status"] != "approved": ex("UPDATE lic SET status='pending', code=NULL, pc=?, seen=?, ip=?, at=?, note=? WHERE id=?", r["pc"], c.t, c.ip, c.t, note, row["id"])
            elif not row:
                need(q1("SELECT COUNT(*) n FROM lic WHERE status='pending'")["n"] < LIC_MAX_PENDING, "Too many pending requests - contact the company", 429)
                ex("INSERT INTO lic(req,pc,app,ver,ip,at,seen,status,note) VALUES(?,?,?,?,?,?,?,'pending',?)",
                   req, r["pc"], txt(c.body.get("app"), 40) or "hardness-tester", txt(c.body.get("ver"), 20), c.ip, c.t, c.t, note)
            log("", "", "licence", f"Licence number for PC '{r['pc'] or '-'}' entered on {rflic.req_show(req)} (Windows name '{wpc or '-'}', {c.ip}) - waiting for approval")
            row = q1("SELECT * FROM lic WHERE req=?", req)
        elif row: ex("UPDATE lic SET seen=?, ip=? WHERE id=?", c.t, c.ip, row["id"])
    if row and row["status"] == "approved" and row["code"]: return {"ok": True, "status": "approved", "code": row["code"]}
    return {"ok": True, "status": row["status"] if row else "rejected"}       # row hata di gayi = mana

@route("POST", "/api/admin/lic_decide", "admin")
def r_lic_decide(c):
    r = q1("SELECT * FROM lic WHERE id=?", c.body.get("id")); need(r, "Request not found", 404)
    note = txt(c.body.get("note"), 120)
    if c.body.get("block"):         # 0.9.9.8: chalu PC ka licence band — program agle minute khud band ho jata hai (PC par internet ho to)
        need(r["status"] == "approved", "Only an activated PC can be blocked")
        ex("UPDATE lic SET status='blocked', dec_by=?, dec_at=?, note=? WHERE id=?", uname(c), c.t, note or r["note"], r["id"])
        log(uname(c), "", "licence", f"Licence BLOCKED for {rflic.req_show(r['req'])} (PC '{r['pc'] or '-'}')")
    elif c.body.get("ok"):
        k = lic_secret(); need(k is not None, LIC_NO_KEY, 409)
        code = rflic.make_code(k, r["req"]); need(rflic.code_ok(code, r["req"]), "Could not make a valid code")
        ex("UPDATE lic SET status='approved', code=?, dec_by=?, dec_at=?, note=? WHERE id=?", code, uname(c), c.t, note or r["note"], r["id"])
        log(uname(c), "", "licence", f"Activation APPROVED for {rflic.req_show(r['req'])} (PC '{r['pc'] or '-'}')")
    else:
        ex("UPDATE lic SET status='rejected', code=NULL, dec_by=?, dec_at=?, note=? WHERE id=?", uname(c), c.t, note or r["note"], r["id"])
        log(uname(c), "", "licence", f"Activation REJECTED for {rflic.req_show(r['req'])} (PC '{r['pc'] or '-'}')")
    return {"ok": True, "lic": lic_view(q1("SELECT * FROM lic WHERE id=?", r["id"]))}

@route("POST", "/api/admin/lic_make", "admin")
def r_lic_make(c):          # PC par internet nahi: request code yahan haath se -> code (phone / WhatsApp se bhejo)
    req = rflic.clean(c.body.get("req")); need(rflic.req_ok(req), "Request code: 16 letters / digits, like ABCD-EFGH-IJKL-MNOP")
    k = lic_secret(); need(k is not None, LIC_NO_KEY, 409)
    pc = txt(c.body.get("pc"), 40); note = txt(c.body.get("note"), 120); code = rflic.make_code(k, req)
    with LOCK:
        r = q1("SELECT * FROM lic WHERE req=?", req)
        if r: ex("UPDATE lic SET status='approved', code=?, dec_by=?, dec_at=?, pc=?, note=? WHERE id=?", code, uname(c), c.t, pc or r["pc"], note or r["note"], r["id"])
        else: ex("INSERT INTO lic(req,pc,app,ver,ip,at,seen,status,code,dec_by,dec_at,note) VALUES(?,?,?,?,?,?,?,'approved',?,?,?,?)", req, pc, "hardness-tester", "", "", c.t, None, code, uname(c), c.t, note)
    log(uname(c), "", "licence", f"Activation code made by hand for {rflic.req_show(req)} (PC '{pc or '-'}')")
    return {"ok": True, "lic": lic_view(q1("SELECT * FROM lic WHERE req=?", req))}

@route("POST", "/api/admin/lic_del", "admin")
def r_lic_del(c):
    r = q1("SELECT * FROM lic WHERE id=?", c.body.get("id")); need(r, "Request not found", 404)
    ex("DELETE FROM lic WHERE id=?", r["id"]); log(uname(c), "", "licence", f"Licence entry removed: {rflic.req_show(r['req'])} (PC '{r['pc'] or '-'}', was {r['status']})")
    return {"ok": True}

# ---------- firmware (cloud OTA) — sirf super admin upload; har .bin ke saath .rfsig (super admin ke PC ki gupt key se) ----------
@route("POST", "/api/admin/fw_upload", "admin")
def r_fw_upload(c):
    Q = pubkey(); need(Q, "fw_pubkey.txt is missing on the portal — on your PC run: python tools\\fwsign.py keygen (only once), then put fw_pubkey.txt in the portal folder")
    try: binb = base64.b64decode(str(c.body.get("bin") or ""), validate=True)
    except ValueError: raise ApiErr("Could not read the .bin file")
    need(65536 <= len(binb) <= 0x300000, "Wrong .bin size (64 KB to 3 MB) — choose the *.ino.bin (not merged.bin)")
    sj = c.body.get("sig")
    if isinstance(sj, str):
        try: sj = json.loads(sj)
        except ValueError: raise ApiErr("Invalid .rfsig file (not JSON)")
    need(isinstance(sj, dict), "Also choose the .rfsig file (SIGN_FIRMWARE.bat created it next to the .bin)")
    ok, why, ver = rfsig.check_sig(binb, sj, Q); need(ok, why)
    need(fw_tuple(ver) >= (2, 7) or is_ffw(ver), f"{ver}: cloud OTA needs Universal U2.7 or newer (or FACTORY F1.0+)")
    need(is_ffw(ver) or fw_tuple(ver) < (3, 3) or link_ok(binb, ver), f"{ver}: no portal-link code (RFLINK) in this .bin — U3.3+ must keep the portal link")
    kind = "FACTORY (only new boards in factory mode take it automatically)" if is_ffw(ver) else "Universal (machine)"
    h = hashlib.sha256(binb).hexdigest()
    with LOCK:
        d = q1("SELECT id, ver FROM firmware WHERE sha=? AND active=1", h); need(not d, f"This firmware already exists (#{d['id']} {d['ver']})" if d else "")
        fn = h + ".bin"; tmp = os.path.join(FW_DIR, fn + ".tmp")
        with open(tmp, "wb") as f: f.write(binb)
        os.replace(tmp, os.path.join(FW_DIR, fn))
        fid = ex("INSERT INTO firmware(ver,size,sha,sig,keyid,file,note,by_name,at,active) VALUES(?,?,?,?,?,?,?,?,?,1)", ver, len(binb), h, str(sj["sig"]).lower(),
                 rfsig.pub_id(Q), fn, txt(c.body.get("note"), 200), uname(c), c.t)
    log(uname(c), "", "firmware", f"Firmware #{fid} {ver} uploaded — {kind} ({len(binb) // 1024} KB, signature OK)")
    return {"ok": True, "id": fid, "ver": ver, "kind": "factory" if is_ffw(ver) else "uni"}

@route("GET", "/api/fw", "any")
def r_fw_list(c):
    adm = c.user["role"] == "admin"
    rows = q("SELECT * FROM firmware " + ("" if adm and (c.q.get("all") or [""])[0] == "1" else "WHERE active=1 ") + "ORDER BY id DESC LIMIT 100")
    out = []
    for r in rows:
        if not adm and is_ffw(r["ver"]): continue           # FACTORY firmware engineer ke kaam ka nahi (machine par OTA nahi hota)
        o = {"id": r["id"], "ver": r["ver"], "size": r["size"], "note": r["note"] or "", "at": r["at"], "active": r["active"], "kind": "factory" if is_ffw(r["ver"]) else "uni"}
        if adm: o.update(sha=r["sha"], keyid=r["keyid"], by=r["by_name"], used=q1("SELECT COUNT(*) n FROM ota WHERE fw_id=? AND status='done'", r["id"])["n"])
        out.append(o)
    return {"ok": True, "list": out, "key": bool(pubkey())}

@route("POST", "/api/admin/fw_set", "admin")
def r_fw_set(c):
    f = q1("SELECT * FROM firmware WHERE id=?", c.body.get("id")); need(f, "Firmware not found", 404)
    a = 1 if c.body.get("active") else 0
    if not a: need(not q1("SELECT 1 FROM ota WHERE fw_id=? AND status IN ('pending','approved','running','restarting')", f["id"]), "An OTA with this firmware is running / waiting — let it finish or cancel it first")
    ex("UPDATE firmware SET active=? WHERE id=?", a, f["id"]); log(uname(c), "", "firmware", f"Firmware #{f['id']} {f['ver']} " + ("back in the list" if a else "removed from the list"))
    return {"ok": True}

# ---------- 0.9.5: engineer apni compile ki .bin (Arduino IDE -> Export Compiled Binary) machine page se upload kare ----------
# .bin bina signature aati hai -> "pending" -> super admin Approve = portal khud sign kare (is PC ki gupt key) + us machine ka OTA (wahi purane niyam:
# machine RUNNING nahi, board signature dobara jaanche, 2 min me theek na chale = purana code wapas). Reject = wajah engineer ko dikhe.
def bin_check(binb):
    """engineer ki .bin: ESP32-S3 app image (16 MB flash) + RECTROFIT Universal version tag -> version"""
    need(65536 <= len(binb) <= 0x300000, f"Wrong .bin size ({len(binb) // 1024} KB) — choose the *.ino.bin from Sketch → Export Compiled Binary (about 1.6 MB), not merged / bootloader / partitions")
    need(binb[0] == 0xE9, "This is not an ESP32 firmware .bin — choose the *.ino.bin (Sketch → Export Compiled Binary)")
    need(binb[0x8000:0x8002] != b"\xAA\x50", "This is the merged.bin (bootloader + partitions + app) — choose the *.ino.bin without 'merged'")
    chip = binb[12] | (binb[13] << 8)
    need(chip == 9, f"This .bin was compiled for another chip (chip id {chip}, ESP32-S3 = 9) — in Arduino IDE choose board 'ESP32S3 Dev Module', then Export Compiled Binary again")
    need(binb[3] >> 4 == 4, "This .bin was compiled for a smaller flash — in Arduino IDE set Tools → Flash Size: 16MB and Partition Scheme: 16M Flash (3MB APP/9.9MB FATFS)")
    try: ver = rfsig.fw_ver(binb)
    except ValueError: raise ApiErr("No RECTROFIT version tag in this .bin — only the RECTROFIT Universal code can be uploaded (it has FW_VERSION). Did you export another sketch?")
    need(not is_ffw(ver), f"{ver} is FACTORY firmware — it never goes to a machine")
    need(fw_tuple(ver) >= (3, 0), f"{ver}: an upload from the machine page must be Universal U3.0 or newer")
    need(fw_tuple(ver) < (3, 3) or link_ok(binb, ver), f"{ver}: the portal-link code (RF_LINK_TAG / cloud link) was removed from this firmware — a board must always stay linked to the portal. Start from the official RECTROFIT_Universal.ino")
    return ver
def sign_key():
    """(d, Q) ya None + wajah. Gupt key ka koi hissa kabhi wapas / log me nahi jaata"""
    try:
        with open(SIGN_KEY_FILE, encoding="utf-8") as f: k = json.load(f)
        d = int(str(k["d"]), 16); Q = rfsig._aff(rfsig._mul(d, rfsig.G))
    except (OSError, ValueError, KeyError, TypeError, AttributeError): return None, "The firmware signing key is not on this portal PC (RECTROFIT\\_FW_SIGN_KEY)"
    P = pubkey()
    if not Q or not P or rfsig.pub_bytes(Q) != rfsig.pub_bytes(P): return None, "The signing key on this PC does not match the portal public key (fw_pubkey.txt) — boards would refuse it"
    return (d, Q), ""
def freq_view(r, adm):
    o = {k: r[k] for k in ("id", "serial", "ver", "size", "note", "by_name", "at", "status", "dec_by", "dec_at", "dec_note", "fw_id", "ota_id", "ota_err", "kind", "err")}
    o["kind"] = o["kind"] or "bin"
    if adm: o["sha"] = r["sha"]
    return o
def freq_rm(r):
    if not r["file"]: return
    try: os.remove(os.path.join(FW_REQ_DIR, os.path.basename(r["file"])))
    except OSError: pass

# ---- 0.9.6: .ino seedha upload -> portal compile. Safety: compile ke waqt koi .ino portal PC ki doosri file (jaise gupt key) andar na le sake ----
INC_OK = re.compile(r'^[ \t]*#[ \t]*include[ \t]*(?:<[A-Za-z0-9_+\-/]+\.(?:h|hpp)>|"[A-Za-z0-9_+\-/]+\.(?:h|hpp)")[ \t]*(?://[^\n]*)?$', re.M)
VER_DEF = re.compile(r'^[ \t]*#[ \t]*define[ \t]+FW_VERSION[ \t]+"([^"\n]{1,20})"', re.M)
def ino_check(src):
    """engineer ki .ino -> version. Sirf seedhe #include <a/b.h> / "a.h" (folder ..\\ / C:\\ / macro / comment-chaal nahi), asm sirf symbol-naam"""
    need(isinstance(src, str) and 1000 <= len(src.encode("utf-8", "replace")) <= 1_500_000, "Choose your edited RECTROFIT_Universal.ino (1 KB to 1.5 MB)")
    need("\x00" not in src, "This is not a text .ino file")
    t = re.sub(r"\\\r?\n", "", src)                      # "\ + Enter" line-jod pehle (warna #inc\<Enter>lude chhup jaata)
    need(len(re.findall(r"\binclude\b", t)) == len(INC_OK.findall(t)),
         "Only plain #include lines are allowed: #include <name.h> or #include \"name.h\" on their own line (no ..\\ or C:\\ paths, no macros, "
         "no comments inside the line) — and the word 'include' may not appear anywhere else in the code")
    for w in ("incbin", "embed", "__has_include", "include_next", "__asm", "__asm__", "_Pragma"):
        need(not re.search(r"\b" + w + r"\b", t), f"'{w}' is not allowed in an uploaded .ino")
    need(len(re.findall(r"\basm\b", t)) == len(re.findall(r'\basm[ \t]*\([ \t]*"[A-Za-z_][A-Za-z0-9_]*"[ \t]*\)', t)),
         "asm(...) is only allowed as a symbol name, e.g. asm(\"_binary_x509_crt_bundle_start\")")
    m = VER_DEF.findall(t); need(len(m) == 1, "#define FW_VERSION \"U3.x\" not found (exactly once) — upload the RECTROFIT Universal .ino")
    ver = m[0]; need(rfsig.TAG_RE.fullmatch(b"RFFW:" + ver.encode() + b":RFFW"), f"FW_VERSION \"{ver[:20]}\" is not valid — use e.g. U3.3")
    need(not is_ffw(ver), f"{ver} is FACTORY firmware — it never goes to a machine")
    need(fw_tuple(ver) >= (3, 0), f"{ver}: an upload from the machine page must be Universal U3.0 or newer")
    if fw_tuple(ver) >= (3, 3):                          # 0.9.9.2: portal-link code hamesha rahe
        for w in ("RF_LINK_TAG", "cldTask", "cldLinked", "cldLocalRoute", "CLD_DEFAULT_URL"):
            need(re.search(r"\b" + w + r"\b", t), f"'{w}' is missing — the portal-link code may not be removed (the board must always stay linked to the portal). Start from the official RECTROFIT_Universal.ino")
    return ver
def compiler_ok(): return bool(FAKE_COMPILER) or os.path.isfile(ARDUINO_CLI)
def compile_cmd(sk, out):
    if FAKE_COMPILER: return [sys.executable, FAKE_COMPILER, sk, out]
    return [ARDUINO_CLI] + (["--config-file", ARDUINO_CFG] if os.path.isfile(ARDUINO_CFG) else []) + [
        "compile", "--fqbn", UNI_FQBN, "--build-path", os.path.join(BUILD_DIR, "obj"), "--build-cache-path", os.path.join(BUILD_DIR, "_core_cache"),
        "--output-dir", out, "--warnings", "none", "--jobs", "0", sk]
def clean_log(txt):
    """compile log -> engineer ke liye sirf uski .ino ki galtiyan (line + wajah); PC ke poore path nahi"""
    out = []
    for line in txt.splitlines():
        m = re.match(r'^(?:.*[\\/])?RECTROFIT_Universal\.ino:(\d+):(?:(\d+):)?\s*((?:fatal )?error:.*)$', line.strip())
        if m: out.append(f"line {m.group(1)}: {m.group(3)}"[:300])
        if len(out) >= 25: break
    if not out:
        for line in txt.splitlines():
            if re.search(r"error|undefined reference|overflow|exceeds", line, re.I):
                out.append(re.sub(r"(?:[A-Za-z]:)?[\\/](?:[^\s:'\"\\/]+[\\/])*([^\s:'\"\\/]+)", r"\1", line.strip())[:300])
            if len(out) >= 15: break
    return "\n".join(out) or "Compile failed (no error line found)"
def fw_compile(rid):
    """background: ek waqt ek compile (sab jagah wahi official .h/.cpp + engineer ki .ino) -> pending ya failed"""
    with COMPILE_LOCK:
        r = q1("SELECT * FROM fw_req WHERE id=?", rid)
        if not r or r["status"] != "compiling": return
        sk = os.path.join(BUILD_DIR, "sk", "RECTROFIT_Universal"); out = os.path.join(BUILD_DIR, "out"); err = ""; binb = None; t0 = time.time()
        try:
            shutil.rmtree(sk, ignore_errors=True); shutil.rmtree(out, ignore_errors=True); os.makedirs(sk); os.makedirs(out)
            for f in os.listdir(UNI_SRC):
                p = os.path.join(UNI_SRC, f)
                if os.path.isfile(p) and f.lower().endswith((".h", ".hpp", ".c", ".cpp")): shutil.copy2(p, sk)       # official saathi files (mtime wahi = dobara compile nahi)
            shutil.copyfile(os.path.join(FW_REQ_DIR, os.path.basename(r["src"])), os.path.join(sk, "RECTROFIT_Universal.ino"))
            kw = {"creationflags": 0x08000000} if sys.platform.startswith("win") else {}
            p = subprocess.run(compile_cmd(sk, out), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=1200, **kw)
            if p.returncode != 0: err = clean_log(p.stdout.decode("utf-8", "replace"))
            else:
                with open(os.path.join(out, "RECTROFIT_Universal.ino.bin"), "rb") as fi: binb = fi.read()
        except subprocess.TimeoutExpired: err = "The compile took more than 20 min — stopped"
        except Exception as e: err = f"The compile could not run on the portal ({type(e).__name__})"
        if binb is not None and not err:
            try:
                ver = bin_check(binb)
                if ver != r["ver"]: err = f"The compiled firmware says {ver}, but FW_VERSION in the .ino is {r['ver']}"
            except ApiErr as e: err = e.msg
        h = hashlib.sha256(binb).hexdigest() if binb is not None and not err else ""
        with LOCK:
            cur = q1("SELECT status FROM fw_req WHERE id=?", rid)
            if not cur or cur["status"] != "compiling": return          # beech me cancel
            if not err:
                d = q1("SELECT id, ver FROM firmware WHERE sha=? AND active=1", h)
                if d: err = f"Identical to firmware #{d['id']} {d['ver']} already on the portal — request that one instead"
            if err: ex("UPDATE fw_req SET status='failed', err=? WHERE id=?", err[:3000], rid)
            else:
                fn = h + ".bin"; tmp = os.path.join(FW_REQ_DIR, fn + ".tmp")
                with open(tmp, "wb") as fo: fo.write(binb)
                os.replace(tmp, os.path.join(FW_REQ_DIR, fn))
                ex("UPDATE fw_req SET status='pending', size=?, sha=?, file=?, err=NULL WHERE id=?", len(binb), h, fn, rid)
        took = int(time.time() - t0)
        log("portal", r["serial"], "ota", f"Code upload #{rid} ({r['ver']}): " + (f"compile FAILED after {took} s — the engineer sees the error lines" if err else
            f"compiled in {took} s ({len(binb) // 1024} KB) — waiting for the super admin (approve = the portal signs it + OTA)"))

@route("POST", "/api/machine/fw_req", "any")
def r_fw_req(c):
    b = access(c, c.body.get("serial")); need_perm(c, "code"); need(not locked(c, b), "Warranty expired — OTA is blocked. Renew it first", 403)
    adm = c.user["role"] == "admin"
    need(ota_capable(b["fw"]), f"Board has {b['fw'] or 'an old firmware'} — portal OTA needs U2.7 or newer. Install it once with Studio (LAN OTA) at the machine")
    need(pubkey(), "fw_pubkey.txt is missing on the portal — tell the super admin")
    note = txt(c.body.get("note"), 200); need(adm or len(note) >= 3, "Write what you changed in the code (note) — the super admin reads it before approving")
    if c.body.get("ino") is not None:                     # 0.9.6: .ino -> portal compile (background), phir wahi approve
        need(compiler_ok(), "The compiler (arduino-cli) is not on this portal PC — upload a .bin instead (Arduino IDE → Sketch → Export Compiled Binary)")
        need(os.path.isdir(UNI_SRC), "The official RECTROFIT_Universal folder is not on this portal PC — upload a .bin instead")
        src = c.body.get("ino"); ver = ino_check(src)
        need(ver != b["fw"], f"The board already runs {ver} — change FW_VERSION in the .ino to a new version (e.g. higher than {b['fw']}), save, then upload again")
        with LOCK:
            p = q1("SELECT id, status FROM fw_req WHERE serial=? AND status IN ('pending','compiling')", b["serial"])
            need(not p, f"Upload #{p['id']} for this machine is already {p['status']} — wait, or cancel it first" if p else "")
            need(q1("SELECT COUNT(*) n FROM fw_req WHERE status IN ('pending','compiling')")["n"] < 20, "20 uploads are already waiting — try again later")
            sn = f"{c.t}_{secrets.token_hex(4)}.ino"
            with open(os.path.join(FW_REQ_DIR, sn), "w", encoding="utf-8", newline="") as fo: fo.write(src)
            rid = ex("INSERT INTO fw_req(serial,ver,size,sha,file,note,by_name,by_uid,at,status,kind,src) VALUES(?,?,0,'',NULL,?,?,?,?,'compiling','ino',?)",
                     b["serial"], ver, note, uname(c), c.user["id"], c.t, sn)
        log(uname(c), b["serial"], "ota", f"Code upload #{rid}: RECTROFIT_Universal.ino ({ver}, {len(src.encode('utf-8', 'replace')) // 1024} KB) for this machine — the portal is compiling it")
        threading.Thread(target=fw_compile, args=(rid,), daemon=True).start()
        return {"ok": True, "id": rid, "ver": ver, "status": "compiling"}
    try: binb = base64.b64decode(str(c.body.get("bin") or ""), validate=True)
    except ValueError: raise ApiErr("Could not read the .bin file")
    ver = bin_check(binb)
    need(ver != b["fw"], f"The board already runs {ver} — change FW_VERSION in the code to a new version, compile, Export Compiled Binary, then upload again")
    h = hashlib.sha256(binb).hexdigest()
    with LOCK:
        f = q1("SELECT id, ver FROM firmware WHERE sha=? AND active=1", h)
        need(not f, f"This exact firmware is already on the portal (#{f['id']} {f['ver']}) — select it in the list above and request the OTA" if f else "")
        p = q1("SELECT id, status FROM fw_req WHERE serial=? AND status IN ('pending','compiling')", b["serial"])
        need(not p, f"Upload #{p['id']} for this machine is already {p['status']} — wait, or cancel it first" if p else "")
        need(q1("SELECT COUNT(*) n FROM fw_req WHERE status IN ('pending','compiling')")["n"] < 20, "20 uploads are already waiting for the super admin — try again later")
        fn = h + ".bin"; tmp = os.path.join(FW_REQ_DIR, fn + ".tmp")
        with open(tmp, "wb") as fo: fo.write(binb)
        os.replace(tmp, os.path.join(FW_REQ_DIR, fn))
        rid = ex("INSERT INTO fw_req(serial,ver,size,sha,file,note,by_name,by_uid,at,status) VALUES(?,?,?,?,?,?,?,?,?,'pending')",
                 b["serial"], ver, len(binb), h, fn, note, uname(c), c.user["id"], c.t)
    log(uname(c), b["serial"], "ota", f"Firmware upload #{rid}: {ver} ({len(binb) // 1024} KB, not signed) for this machine" +
        (" — super admin: signing now" if adm else " — waiting for the super admin (approve = the portal signs it + OTA)"))
    if adm: return dict(fw_req_approve(c, q1("SELECT * FROM fw_req WHERE id=?", rid), True, note), id=rid)
    return {"ok": True, "id": rid, "ver": ver, "status": "pending"}

def fw_req_approve(c, r, want_ota, note):
    kp, why = sign_key(); need(kp, why + " — or sign it on the PC instead: SIGN_FIRMWARE.bat, then upload the .bin + .rfsig in the Firmware tab")
    try:
        with open(os.path.join(FW_REQ_DIR, os.path.basename(r["file"] or "")), "rb") as fi: binb = fi.read()
    except OSError: raise ApiErr("The uploaded file is missing on the portal — reject it and ask the engineer to upload again", 404)
    need(hashlib.sha256(binb).hexdigest() == r["sha"], "The uploaded file has changed on the portal disk — reject it and ask the engineer to upload again")
    ver = bin_check(binb)
    try: sj = rfsig.make_sig(binb, kp[0], kp[1])
    except Exception: raise ApiErr("Signing failed")
    Q = pubkey(); ok, why2, _ = rfsig.check_sig(binb, sj, Q); need(ok, "Signature check failed: " + why2)
    with LOCK:
        need(q1("SELECT status FROM fw_req WHERE id=?", r["id"])["status"] == "pending", f"Upload #{r['id']} was already decided")
        cur = q1("SELECT id FROM firmware WHERE sha=? AND active=1", r["sha"])
        if cur: fid = cur["id"]
        else:
            fn = r["sha"] + ".bin"; tmp = os.path.join(FW_DIR, fn + ".tmp")
            with open(tmp, "wb") as fo: fo.write(binb)
            os.replace(tmp, os.path.join(FW_DIR, fn))
            fnote = ((r["note"] or "") + f" · upload #{r['id']} by {r['by_name']} for {r['serial']}")[:200]
            fid = ex("INSERT INTO firmware(ver,size,sha,sig,keyid,file,note,by_name,at,active) VALUES(?,?,?,?,?,?,?,?,?,1)", ver, len(binb), r["sha"], str(sj["sig"]).lower(),
                     rfsig.pub_id(Q), fn, fnote, f"{r['by_name']} — " + (".ino compiled + " if r["kind"] == "ino" else "") + f"signed by portal, approved by {uname(c)}", c.t)
        ex("UPDATE fw_req SET status='approved', dec_by=?, dec_at=?, dec_note=?, fw_id=? WHERE id=?", uname(c), c.t, note or None, fid, r["id"])
    freq_rm(r)
    log(uname(c), r["serial"], "ota", f"Firmware upload #{r['id']} ({ver}) approved — the portal signed it, firmware #{fid}")
    log(uname(c), "", "firmware", f"Firmware #{fid} {ver}: engineer upload #{r['id']} ({r['by_name']}) approved + signed by the portal ({len(binb) // 1024} KB)")
    oid, oerr = None, ""
    if want_ota:
        b = q1("SELECT * FROM boards WHERE serial=?", r["serial"]); f = q1("SELECT * FROM firmware WHERE id=?", fid)
        try:
            need(b, "Board not found", 404); oid = ota_make(c, b, f, (note or r["note"] or f"upload #{r['id']}")[:200])["id"]
        except ApiErr as e: oerr = e.msg
        ex("UPDATE fw_req SET ota_id=?, ota_err=? WHERE id=?", oid, oerr or None, r["id"])
    return {"ok": True, "fw_id": fid, "ver": ver, "ota_id": oid, "ota_err": oerr, "status": "approved"}

@route("GET", "/api/admin/fw_reqs", "admin")
def r_fw_reqs(c):
    al = (c.q.get("status") or ["pending"])[0] == "all"
    rows = q("SELECT r.*, b.machine_name, b.machine_id, b.fw bfw FROM fw_req r LEFT JOIN boards b ON b.serial=r.serial " + ("" if al else "WHERE r.status IN ('pending','compiling') ") + "ORDER BY r.id DESC LIMIT 100")
    kp, why = sign_key()
    return {"ok": True, "list": [dict(freq_view(r, True), machine=r["machine_name"] or r["machine_id"] or "", board_fw=r["bfw"] or "") for r in rows], "key": bool(kp), "key_err": why,
            "compiler": compiler_ok()}

@route("GET", "/api/admin/fw_req_src", "admin")
def r_fw_req_src(c):
    """0.9.6: .ino upload me official RECTROFIT_Universal.ino se kya badla (approve se pehle super admin dekhe)"""
    try: r = q1("SELECT * FROM fw_req WHERE id=?", int((c.q.get("id") or ["0"])[0]))
    except ValueError: r = None
    need(r and r["kind"] == "ino" and r["src"], "This upload has no .ino", 404)
    try:
        with open(os.path.join(FW_REQ_DIR, os.path.basename(r["src"])), encoding="utf-8", errors="replace") as f: new = f.read()
    except OSError: raise ApiErr("The uploaded .ino is missing on the portal", 404)
    try:
        with open(os.path.join(UNI_SRC, "RECTROFIT_Universal.ino"), encoding="utf-8", errors="replace") as f: old = f.read()
        ov = (VER_DEF.findall(old) or ["?"])[0]; has = True
    except OSError: old, ov, has = "", "", False
    d = list(difflib.unified_diff(old.splitlines(), new.splitlines(), f"official RECTROFIT_Universal.ino ({ov or 'not found'})",
                                  f"upload #{r['id']} ({r['ver']}, {r['by_name']})", n=3, lineterm=""))
    add = sum(1 for l in d if l.startswith("+") and not l.startswith("+++")); rem = sum(1 for l in d if l.startswith("-") and not l.startswith("---"))
    return {"ok": True, "id": r["id"], "ver": r["ver"], "by": r["by_name"], "note": r["note"] or "", "official": has, "official_ver": ov,
            "added": add, "removed": rem, "diff": "\n".join(d[:6000]), "cut": len(d) > 6000}

@route("POST", "/api/admin/fw_req_decide", "admin")
def r_fw_req_decide(c):
    r = q1("SELECT * FROM fw_req WHERE id=?", c.body.get("id")); need(r, "Upload not found", 404)
    need(r["status"] != "compiling", f"Upload #{r['id']} is still compiling — wait until it shows 'Waiting for the super admin'")
    need(r["status"] == "pending", f"Upload #{r['id']} is already {r['status']}")
    note = txt(c.body.get("note"), 200)
    if c.body.get("ok"): return fw_req_approve(c, r, c.body.get("ota", True) is not False, note)
    need(note, "Write the reason — the engineer sees it")
    with LOCK:
        need(q1("SELECT status FROM fw_req WHERE id=?", r["id"])["status"] == "pending", f"Upload #{r['id']} was already decided")
        ex("UPDATE fw_req SET status='rejected', dec_by=?, dec_at=?, dec_note=? WHERE id=?", uname(c), c.t, note, r["id"])
    freq_rm(r); log(uname(c), r["serial"], "ota", f"Firmware upload #{r['id']} ({r['ver']}) rejected: {note}")
    return {"ok": True, "status": "rejected"}

@route("POST", "/api/machine/fw_req_cancel", "any")
def r_fw_req_cancel(c):
    r = q1("SELECT * FROM fw_req WHERE id=?", c.body.get("id")); need(r, "Upload not found", 404); access(c, r["serial"])
    need(c.user["role"] == "admin" or r["by_uid"] == c.user["id"], "Only the engineer who uploaded it (or the super admin) can cancel it", 403)
    with LOCK:
        r = q1("SELECT * FROM fw_req WHERE id=?", r["id"])            # taaza (compile abhi khatam hua ho to .bin bhi hatani hai)
        need(r["status"] in ("pending", "compiling"), f"Upload #{r['id']} is already {r['status']}")
        ex("UPDATE fw_req SET status='cancelled', dec_by=?, dec_at=? WHERE id=?", uname(c), c.t, r["id"])
    freq_rm(r); log(uname(c), r["serial"], "ota", f"Firmware upload #{r['id']} ({r['ver']}) cancelled")
    return {"ok": True}

@route("GET", "/api/admin/ota", "admin")
def r_ota_list(c):
    st = (c.q.get("status") or ["pending"])[0]
    rows = q("SELECT o.*, b.machine_name, b.machine_id, b.fw bfw, b.safe FROM ota o LEFT JOIN boards b ON b.serial=o.serial " +
             ("WHERE o.status='pending' " if st == "pending" else "") + "ORDER BY o.id DESC LIMIT 200")
    return {"ok": True, "list": [dict(ota_view(r), serial=r["serial"], machine=r["machine_name"] or r["machine_id"] or "", board_fw=r["bfw"] or "", safe=r["safe"]) for r in rows]}

@route("POST", "/api/admin/ota_decide", "admin")
def r_ota_decide(c):
    j = q1("SELECT * FROM ota WHERE id=?", c.body.get("id")); need(j, "OTA not found", 404); need(j["status"] == "pending", "This OTA has already been decided")
    ok = bool(c.body.get("ok"))
    ex("UPDATE ota SET status=?, dec_by=?, dec_at=? WHERE id=?", "approved" if ok else "rejected", uname(c), c.t, j["id"])
    log(uname(c), j["serial"], "ota", f"OTA #{j['id']} ({j['ver']}) " + ("APPROVED — the board installs it itself when the machine is not RUNNING" if ok else "REJECTED"))
    return {"ok": True}

# ---------- machine (super admin = sab, engineer = jo token se khola) ----------
def tok_open(c, b): return any(x[0] == b["serial"] and x[1] == b["token"] for x in jl(c.sess["mach"], []))
def access(c, serial, view=False):
    """view=True: sirf dekhna (live, setup, Studio view) — engineer ki post me "all" tick ho to bina token bhi (sirf machine wale board)"""
    b = board(serial)
    if c.user["role"] == "admin": return b
    if tok_open(c, b): return b
    vw = (can(c, "all") or can(c, "token")) and bool(b["machine_id"])      # "token" tick wala token dekh hi sakta hai — dekhna bhi
    need(view and vw, "Enter this machine token first (or the machine token has changed)" + (" — without the token you can only view this machine" if vw else ""), 403)
    return b
def locked(c, b): return c.user["role"] != "admin" and bool(b["warranty_end"]) and c.t > b["warranty_end"]

@route("POST", "/api/eng/open", "eng")
def r_open(c):
    need_perm(c, "open")
    s = c.sess; need(s["tok_lock"] <= c.t, "5 wrong machine tokens — try again in 5 min", 429)
    tok = norm_tok(c.body.get("token")); b = q1("SELECT * FROM boards WHERE token=?", tok) if tok else None
    if not b:
        bad = s["bad_tok"] + 1
        if bad >= 5: ex("UPDATE sessions SET bad_tok=0, tok_lock=? WHERE sh=?", c.t + 300, s["sh"]); log(uname(c), "", "token", "5 wrong machine tokens — locked for 5 min")
        else: ex("UPDATE sessions SET bad_tok=? WHERE sh=?", bad, s["sh"])
        raise ApiErr("Wrong machine token", 404)
    m = [x for x in jl(s["mach"], []) if x[0] != b["serial"]] + [[b["serial"], b["token"]]]
    ex("UPDATE sessions SET mach=?, bad_tok=0 WHERE sh=?", json.dumps(m[-30:]), s["sh"])
    upd(b["serial"], {"last_eng": f"{c.user['name'] or c.user['login']} · {post_name(c.user)}", "last_eng_at": c.t}); log(uname(c), b["serial"], "token", "Opened the machine with its machine token")
    return {"ok": True, "serial": b["serial"]}

@route("GET", "/api/eng/list", "eng")
def r_eng_list(c):
    out = []; seen = set()
    for x in jl(c.sess["mach"], []):
        b = q1("SELECT * FROM boards WHERE serial=?", x[0])
        if b and b["token"] == x[1]: out.append(dict(bview(b, c.t, False), tok=True)); seen.add(b["serial"])
    allm = []
    if can(c, "all"):                # 0.9.9: "all" tick = baaki machines bhi (sirf dekhna)
        allm = [dict(bview(b, c.t, False), tok=False) for b in q("SELECT * FROM boards WHERE machine_id IS NOT NULL AND machine_id<>'' ORDER BY machine_name, serial") if b["serial"] not in seen]
    return {"ok": True, "boards": out, "all": allm}

@route("GET", "/api/machine", "any")
def r_machine(c):
    b = access(c, (c.q.get("serial") or [""])[0], True); adm = c.user["role"] == "admin"; lk = locked(c, b)
    ch = q("SELECT * FROM changes WHERE serial=? ORDER BY id DESC LIMIT 40", b["serial"])
    lg = q("SELECT at,who,kind,what FROM log WHERE serial=? " + ("" if adm else "AND kind IN ('note','change','warranty','assign','ota') ") + "ORDER BY id DESC LIMIT 60", b["serial"])
    oj = q("SELECT * FROM ota WHERE serial=? ORDER BY id DESC LIMIT 15", b["serial"])
    fr = q("SELECT * FROM fw_req WHERE serial=? ORDER BY id DESC LIMIT 8", b["serial"])
    return {"ok": True, "card": bview(b, c.t, adm), "locked": lk, "data": {} if lk else jl(b["data"]), "cfg": {} if lk else jl(b["cfg"]), "cfg_at": b["cfg_at"] or 0,
            "safe": b["safe"], "ota": [ota_view(j) for j in oj], "ota_ok": ota_capable(b["fw"]),
            "fwreq": [dict(freq_view(r, adm), mine=r["by_uid"] == c.user["id"]) for r in fr], "compiler": compiler_ok(),
            "want_cfg": b["want_cfg"] or 0, "changes": [{"id": r["id"], "kv": jl(r["kv"]), "note": r["note"] or "", "by": r["by_name"], "at": r["at"], "status": r["status"],
                                                         "dec_by": r["dec_by"] or "", "result": jl(r["result"])} for r in ch],
            "log": [dict(r) for r in lg], "t": c.t, "perms": perms_of(c.user), "tok": adm or tok_open(c, b)}

@route("POST", "/api/machine/fetch", "any")
def r_fetch(c):
    b = access(c, c.body.get("serial"), True); need(not locked(c, b), "Warranty expired — renew it first", 403)
    upd(b["serial"], {"want_cfg": 1}); log(uname(c), b["serial"], "fetch", "Requested full settings from the board"); return {"ok": True}

@route("POST", "/api/machine/change", "any")
def r_change(c):
    b = access(c, c.body.get("serial")); need_perm(c, "change"); need(not locked(c, b), "Warranty expired — changes are blocked. Renew it first", 403)
    kv = c.body.get("kv"); need(isinstance(kv, dict) and 0 < len(kv) <= 40, "At least 1 and at most 40 settings")
    clean = {}; known = jl(b["cfg"]) if b["cfg_at"] else {}
    for k, v in kv.items():
        k = str(k).strip(); need(KEY_RE.match(k), f"Invalid setting name: {k[:20]}"); need(k not in SECRET_KEYS, f"{k} cannot be changed from the portal (secret) — change it in Studio")
        need(k not in NET_KEYS, f"{k} is a network setting — changing it remotely can take the board offline. Change it in Studio at the machine")
        need(k not in CLOUD_KEYS, f"{k} is a cloud / warranty setting — only from Studio at the machine")
        need(k not in RO_KEYS, f"{k} is read-only (reported by the board)")
        need(not known or k in known, f"This board has no setting named {k} — request the full settings from the board to see the correct names")
        v = "" if v is None else str(v); need(len(v) <= 200 and not re.search(r"[\r\n]", v), f"{k}: value up to 200 characters, single line")
        clean[k] = v
    adm = c.user["role"] == "admin" or can(c, "direct")          # 0.9.9: post me "direct" tick = seedha
    cid = ex("INSERT INTO changes(serial,kv,note,by_name,by_role,at,status,dec_by,dec_at) VALUES(?,?,?,?,?,?,?,?,?)", b["serial"], json.dumps(clean), txt(c.body.get("note"), 200),
             uname(c), c.user["role"], c.t, "approved" if adm else "pending", uname(c) if adm else None, c.t if adm else None)
    log(uname(c), b["serial"], "change", f"Change #{cid}: " + ", ".join(f"{k}={v}" for k, v in clean.items())[:300] + ((" (super admin — approved directly)" if c.user["role"] == "admin" else " (approved directly — the post allows it)") if adm else " — awaiting approval"))
    return {"ok": True, "id": cid, "status": "approved" if adm else "pending"}

def ota_make(c, b, f, note):
    """EK chuni hui machine par OTA job (machine page, ya Firmware tab me tick ki hui machines) — saari jaanch yahin"""
    need(not (b["warranty_end"] and c.t > b["warranty_end"]), "Warranty expired — OTA is blocked. Renew it first", 403)
    need(not is_ffw(f["ver"]), f"{f['ver']} is FACTORY firmware — it is never installed on a machine (only new boards in factory mode take it)")
    need(ota_capable(b["fw"]), f"Board has {b['fw'] or 'an old firmware'} — portal OTA needs U2.7 or newer (or FACTORY firmware). Install U2.7 once with Studio (LAN OTA) at the machine")
    need(b["fw"] != f["ver"], f"Board is already running {f['ver']}")
    need(fw_tuple(b["fw"]) < (3, 3) or fw_tuple(f["ver"]) >= (3, 3), f"Board runs {b['fw']} (always linked to the portal) — it cannot go back to {f['ver']}, which has no portal lock. Choose U3.3 or newer")
    adm = c.user["role"] == "admin" or can(c, "direct")          # 0.9.9: post me "direct" tick = seedha
    with LOCK:
        a = q1("SELECT id, status FROM ota WHERE serial=? AND status IN ('pending','approved','running','restarting')", b["serial"])
        need(not a, f"OTA #{a['id']} is already '{a['status']}' — let it finish or cancel it first" if a else "")
        jid = ex("INSERT INTO ota(serial,fw_id,ver,from_ver,note,by_name,by_role,at,status,dec_by,dec_at,st) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", b["serial"], f["id"], f["ver"],
                 b["fw"] or "", note, uname(c), c.user["role"], c.t, "approved" if adm else "pending", uname(c) if adm else None, c.t if adm else None, "")
    log(uname(c), b["serial"], "ota", f"OTA #{jid}: {b['fw']} → {f['ver']}" + ((" (super admin — approved directly; installs when the machine is not RUNNING)" if c.user["role"] == "admin" else " (approved directly — the post allows it; installs when the machine is not RUNNING)") if adm else " — awaiting approval"))
    return {"ok": True, "id": jid, "status": "approved" if adm else "pending"}
@route("POST", "/api/machine/ota", "any")
def r_m_ota(c):
    b = access(c, c.body.get("serial")); need_perm(c, "ota")
    f = q1("SELECT * FROM firmware WHERE id=? AND active=1", c.body.get("fw_id")); need(f, "Choose a firmware")
    return ota_make(c, b, f, txt(c.body.get("note"), 200))
# 0.7: Firmware tab — super admin pehle machine(s) TICK kare, sirf unhi par OTA (upload khud kisi board par nahi jata)
@route("POST", "/api/admin/ota_many", "admin")
def r_ota_many(c):
    f = q1("SELECT * FROM firmware WHERE id=? AND active=1", c.body.get("fw_id")); need(f, "Choose a firmware")
    need(not is_ffw(f["ver"]), f"{f['ver']} is FACTORY firmware — it is never installed on a machine (only new boards in factory mode take it)")
    ss = c.body.get("serials"); need(isinstance(ss, list) and 0 < len(ss) <= 200, "Select at least 1 machine (max 200)")
    ss = list(dict.fromkeys(str(s or "").strip() for s in ss if str(s or "").strip())); need(ss, "Select at least 1 machine")
    note = txt(c.body.get("note"), 200); out = []
    for s in ss:
        try: r = ota_make(c, board(s), f, note); out.append({"serial": s, "ok": True, "id": r["id"]})
        except ApiErr as e: out.append({"serial": s, "ok": False, "err": e.msg})
    n = sum(1 for x in out if x["ok"])
    log(uname(c), "", "ota", f"Firmware #{f['id']} {f['ver']} sent to {n} of {len(out)} selected machine(s): " + ", ".join(x["serial"] for x in out if x["ok"])[:300])
    return {"ok": True, "results": out, "n_ok": n}

@route("POST", "/api/machine/ota_cancel", "any")
def r_m_ota_cancel(c):
    j = q1("SELECT * FROM ota WHERE id=?", c.body.get("id")); need(j, "OTA not found", 404); access(c, j["serial"])
    need(j["status"] in ("pending", "approved"), "Download already started / finished — it cannot be cancelled now")
    ex("UPDATE ota SET status='cancelled', done_at=? WHERE id=?", c.t, j["id"]); log(uname(c), j["serial"], "ota", f"OTA #{j['id']} cancelled")
    return {"ok": True}

@route("POST", "/api/machine/live", "any")
def r_m_live(c):
    """Live / Studio khula: board har 2 s poora data bheje (LIVE_S tak; page har 2 s badhata rehta hai)"""
    b = access(c, c.body.get("serial"), True); need(not locked(c, b), "Warranty expired — renew it first", 403)
    if c.body.get("on", 1): ex("UPDATE boards SET live_until=? WHERE serial=?", c.t + LIVE_S, b["serial"])
    online = bool(b["last_seen"]) and c.t - b["last_seen"] <= ONLINE_S
    return {"ok": True, "t": c.t, "online": online, "fw": b["fw"] or "", "live": jl(b["live"]) if b["live"] else None, "live_at": b["live_at"] or 0,
            "last_seen": b["last_seen"] or 0, "safe": b["safe"], "live2": fw_tuple(b["fw"]) >= (2, 7)}

@route("GET", "/api/machine/studio", "any")
def r_m_studio(c):
    """Studio view: board ki setting board jaisi (/api/config) — secret kabhi nahi"""
    b = access(c, (c.q.get("serial") or [""])[0], True); need(not locked(c, b), "Warranty expired — renew it first", 403)
    return {"ok": True, "cfg": jl(b["cfg_raw"]) if b["cfg_raw"] else None, "cfg_at": b["cfg_at"] or 0, "want_cfg": b["want_cfg"] or 0, "fw": b["fw"] or "",
            "serial": b["serial"], "machine": b["machine_name"] or b["machine_id"] or "", "t": c.t,
            "deny": sorted(SECRET_KEYS | NET_KEYS | CLOUD_KEYS | RO_KEYS)}

@route("POST", "/api/machine/note", "any")
def r_note(c):
    b = access(c, c.body.get("serial")); n = txt(c.body.get("note"), 300); need(n, "Enter a note")
    log(uname(c), b["serial"], "note", n); return {"ok": True}

@route("POST", "/api/machine/renew", "any")
def r_m_renew(c):
    b = access(c, c.body.get("serial")); need_perm(c, "warranty"); code = re.sub(r"\D", "", str(c.body.get("code") or ""))
    s = c.sess; need(s["tok_lock"] <= c.t, "5 wrong codes — try again in 5 min", 429)
    r = q1("SELECT * FROM codes WHERE serial=? AND h=? AND used=0 AND exp>=?", b["serial"], sha(b["serial"] + ":" + code), c.t) if len(code) == 6 else None
    if not r:
        bad = s["bad_tok"] + 1
        if bad >= 5: ex("UPDATE sessions SET bad_tok=0, tok_lock=? WHERE sh=?", c.t + 300, s["sh"])
        else: ex("UPDATE sessions SET bad_tok=? WHERE sh=?", bad, s["sh"])
        raise ApiErr("Wrong code, or older than 1 min — get a new code from the super admin")
    ex("UPDATE codes SET used=1 WHERE id=?", r["id"]); ex("UPDATE sessions SET bad_tok=0 WHERE sh=?", s["sh"])
    return {"ok": True, "warranty_end": extend(b["serial"], WARRANTY_D, uname(c), f"with code (code issued by: {r['by_name']})")}

# ---------------- HTTP ----------------
STATIC = {"/": ("index.html", "text/html; charset=utf-8"), "/index.html": ("index.html", "text/html; charset=utf-8"), "/app.js": ("app.js", "text/javascript; charset=utf-8")}
CSP = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
# Studio view: Studio ka apna ui.html (web/studio/ui.html, tools/sync_studio.py) portal ke andar SANDBOX iframe me.
# Na cookie, na network (connect-src none, sandbox = alag origin) — sirf parent (portal) se postMessage; parent har kaam khud jaanchta hai.
CSP_STUDIO = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; connect-src 'none'; frame-src 'none'; "
              "form-action 'none'; base-uri 'none'; frame-ancestors 'self'; sandbox allow-scripts allow-modals")
def studio_page():
    src = open(os.path.join(WEB, "studio", "ui.html"), encoding="utf-8").read()
    src = re.sub(r'<link rel="stylesheet" href="cm/[^"]+">|<script src="cm/[^"]+"></script>', "", src)        # Code editor yahan nahi
    shim = open(os.path.join(WEB, "studio_shim.js"), encoding="utf-8").read(); css = open(os.path.join(WEB, "studio_shim.css"), encoding="utf-8").read()
    need("</script" not in shim.lower() and "</style" not in css.lower(), "Invalid Studio shim", 500)
    inj = "<style>" + css + "</style><script>" + shim + "</script>"
    i = src.find("<head>")
    return (src[:i + 6] + inj + src[i + 6:]) if i >= 0 else inj + src
class H(BaseHTTPRequestHandler):
    server_version = "RECTROFIT-Cloud"; sys_version = ""
    def log_message(self, *a): pass
    def _send(self, code, body, ct, cookie=None, studio=False):
        b = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b)))
        for k, v in (("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "SAMEORIGIN" if studio else "DENY"),
                     ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy", CSP_STUDIO if studio else CSP)):
            self.send_header(k, v)
        if cookie is not None:
            self.send_header("Set-Cookie", f"rfs={cookie}; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if SECURE else "") + (f"; Max-Age={SESSION_S}" if cookie else "; Max-Age=0"))
        self.end_headers(); self.wfile.write(b)
    def j(self, o, code=200):
        ck = o.pop("_cookie", None) if isinstance(o, dict) else None
        self._send(code, json.dumps(o, ensure_ascii=False), "application/json; charset=utf-8", ck)
    def session(self):
        m = re.search(r"(?:^|;\s*)rfs=([A-Za-z0-9_-]{20,})", self.headers.get("Cookie") or "")
        if not m: return None, None
        s = q1("SELECT * FROM sessions WHERE sh=? AND exp>?", sha(m.group(1)), now())
        u = q1("SELECT * FROM users WHERE id=? AND active=1", s["uid"]) if s else None
        return (s, u) if u else (None, None)
    def client_ip(self):
        ip = self.client_address[0]
        if TRUST_PROXY and ip in ("127.0.0.1", "::1"):
            xf = (self.headers.get("X-Forwarded-For") or "").split(",")[-1].strip()
            if IP_RE.match(xf): ip = xf
        return ip
    def do_GET(self): self.handle_req("GET")
    def do_POST(self): self.handle_req("POST")
    def handle_req(self, method):
        u = urlparse(self.path); p = u.path
        if method == "GET" and p == "/studio/ui.html":
            try: return self._send(200, studio_page(), "text/html; charset=utf-8", studio=True)
            except (OSError, ApiErr): return self._send(500, "Studio file missing — run python tools\\sync_studio.py", "text/plain; charset=utf-8")
        if method == "GET" and not p.startswith("/api/"):
            f = STATIC.get(p)
            if not f: return self._send(404, "Not found", "text/plain; charset=utf-8")
            try: return self._send(200, open(os.path.join(WEB, f[0]), "rb").read(), f[1])
            except OSError: return self._send(500, "Web file missing", "text/plain; charset=utf-8")
        r = ROUTES.get((method, p))
        if not r: return self.j({"ok": False, "err": "Not found"}, 404)
        f, role = r
        if method == "POST" and role not in ("dev", "factory", "enroll") and self.headers.get("X-RF") != "1":
            return self.j({"ok": False, "err": "X-RF header required"}, 403)          # doosri website se form-post (CSRF) band
        if method == "POST" and role not in ("dev", "factory", "enroll", None) and self.headers.get("X-RF-App") != APPV:
            return self.j({"ok": False, "reload": 1, "err": "The portal has been updated — this page is out of date. Press F5 (refresh), then try again"}, 409)
        body = {}
        if method == "POST":
            try: n = int(self.headers.get("Content-Length") or 0)
            except ValueError: n = -1
            if n < 0 or n > (6 * 1024 * 1024 if p in ("/api/admin/fw_upload", "/api/machine/fw_req") else 262144): return self.j({"ok": False, "err": "Request too large"}, 413)
            try: body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError: return self.j({"ok": False, "err": "Invalid JSON"}, 400)
            if not isinstance(body, dict): return self.j({"ok": False, "err": "JSON object required"}, 400)
        c = Ctx(q=parse_qs(u.query), body=body, t=now(), ip=self.client_ip(), user=None, sess=None, board=None)
        if role == "dev":
            b = q1("SELECT * FROM boards WHERE serial=?", self.headers.get("X-Serial") or "")
            k = self.headers.get("X-Key") or ""
            if not b or not k or not hmac.compare_digest(b["key_hash"] or "", sha(k)): return self.j({"ok": False, "err": "Wrong board key"}, 401)
            c.board = b
        elif role == "factory":
            if not hmac.compare_digest(self.headers.get("X-Factory-Key") or "", meta("factory_key") or "-"): return self.j({"ok": False, "err": "Wrong factory key"}, 401)
        elif role == "enroll": pass                  # 0.4: FACTORY firmware — khula, par rate-limit + super admin approval (key sirf nonce wale ko)
        else:
            c.sess, c.user = self.session()
            if role and not c.user: return self.j({"ok": False, "auth": 1, "err": "Please log in"}, 401)
            if role in ("admin", "eng") and c.user["role"] != role: return self.j({"ok": False, "err": "Not allowed for your role"}, 403)
            if role and role.startswith("p:") and not any(can(c, k) for k in role[2:].split("|")):      # 0.9.9: post ke tick se (super admin = sab)
                return self.j({"ok": False, "err": f"Your post ({post_name(c.user)}) does not allow this — ask the super admin to tick it"}, 403)
        try: res = f(c)
        except ApiErr as e: return self.j({"ok": False, "err": e.msg}, e.code)
        except Exception as e:
            sys.stderr.write(f"[ERR] {p}: {type(e).__name__}: {e}\n"); return self.j({"ok": False, "err": "Server error"}, 500)
        if isinstance(res, dict) and "_raw" in res: return self._send(200, res["_raw"], res.get("_ct", "application/octet-stream"))
        self.j(res)

class Srv(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"      # Windows par reuse = do portal ek hi port par chal jaate (request kabhi idhar kabhi udhar) — mana
    def server_bind(self):
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"): self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()
def main():
    try: srv = Srv((HOST, PORT), H)
    except OSError as e:
        print(f"\n  PORT {PORT} IS ALREADY IN USE - the portal is probably already running in another window.\n  Close that window (or this one), then start it only ONCE.   ({e})\n", flush=True); sys.exit(1)
    print(f"RECTROFIT Cloud {VERSION}  ->  http://{'127.0.0.1' if HOST in ('0.0.0.0', '') else HOST}:{PORT}   (DB {DB_PATH})", flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
if __name__ == "__main__": main()
