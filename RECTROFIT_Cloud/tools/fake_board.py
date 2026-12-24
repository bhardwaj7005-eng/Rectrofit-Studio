#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Naqli board (DEMO) — asli ESP32 ki jagah cloud portal ko data bhejta hai, taaki poora flow PC par dekh sakein.

  python tools/fake_board.py                 4 naqli board, har 15 s hello  (server http://127.0.0.1:8800)
  python tools/fake_board.py --n 6 --every 5
  python tools/fake_board.py --factory --n 2   0.4: naye board, FACTORY firmware (F1.0) jaise: self-test -> /api/dev/enroll -> portal par
                                               super admin approve -> serial + key -> apne aap universal OTA (factory key nahi chahiye)

Asli board (U2.6) bhi yahi karega:
  1. pehli baar (serial nahi)  -> /api/dev/register (factory key)  -> serial + board key NVS me
  2. har 15 s                  -> /api/dev/hello: live data; server jawab: approved badlav, setting mangi, warranty / lock
  3. lock = 1 (warranty khatam) -> chalti machine nahi rukti; RUNNING khatam hote hi agla START band (permit DO off)
Factory key: --factory-key, warna (sirf demo, isi PC par) data/cloud.db se padh leta hai.
"""
import os, sys, json, time, random, sqlite3, argparse, hashlib, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import rfsig
FW = "U2.6-sim"
FWF = "F1.0"                                               # FACTORY firmware (RECTROFIT_Factory.ino)
TESTS = ["flash", "psram", "ota", "fs", "tca", "rtc", "ads", "temp", "eth", "rst", "di", "portal"]

def get_raw(url, path, hdr):
    req = urllib.request.Request(url.rstrip("/") + path, headers=hdr)
    try:
        with urllib.request.urlopen(req, timeout=20) as r: return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
    except OSError as e: return -1, str(e).encode()
def call(url, path, body, hdr):
    req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(body).encode(), method="POST",
                                 headers=dict({"Content-Type": "application/json"}, **hdr))
    try:
        with urllib.request.urlopen(req, timeout=6) as r: return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read() or b"{}")
        except ValueError: return {"ok": False, "err": "HTTP %d" % e.code}
    except (OSError, ValueError) as e: return {"ok": False, "err": "net: %s" % e, "net": 1}

# board ki setting — asli firmware ke cfgSet() jaisi jaanch (0 = anjaan, 3 = galat value)
def _int(lo, hi):
    def f(v):
        try: n = int(str(v).strip())
        except ValueError: return None
        return str(min(hi, max(lo, n)))
    return f
def _rng(lo, hi):
    def f(v):
        try: n = int(str(v).strip())
        except ValueError: return None
        return str(n) if lo <= n <= hi else None
    return f
def _txt(n): return lambda v: str(v).strip()[:n]
def _ip(v):
    p = str(v).strip().split(".")
    return ".".join(p) if v == "" or (len(p) == 4 and all(x.isdigit() and int(x) < 256 for x in p)) else None
def _hhmm(v):
    v = str(v).strip(); return v if len(v) == 5 and v[2] == ":" and v[:2].isdigit() and v[3:].isdigit() and int(v[:2]) < 24 and int(v[3:]) < 60 else None
CHECK = {"id": _txt(16), "name": _txt(32), "type": _txt(16), "site": _txt(16), "target": _int(0, 10_000_000), "batch": _int(0, 60000), "ideal": _int(0, 60000),
         "hrtgt": _int(0, 60000), "sh1": _hhmm, "sh2": _hhmm, "sh3": _hhmm, "op": _txt(24), "nstep": _int(1, 8), "gap": _int(0, 60000), "cycmin": _int(0, 36000),
         "runhold": _int(1, 36000), "offstop": _int(0, 36000), "alstuck": _int(0, 36000), "aldead": _int(0, 1440), "alcyc": _int(0, 36000),
         "stsrc": _rng(0, 2), "sturl": _txt(120), "strun": _txt(96), "stidle": _txt(96), "ststop": _txt(96), "sttag": _int(0, 16),
         "mbmode": _rng(0, 2), "mbip": _ip, "mbport": _rng(1, 65535), "mbuid": _rng(0, 255), "mbpoll": _int(100, 60000), "mbtmo": _int(50, 5000),
         "api": _rng(0, 1), "apiurl": _txt(120), "apisec": _int(5, 3600), "phstop": _int(0, 600), "phtgt": _int(0, 100), "rsnsec": _int(0, 7200)}
CHECK.update({"sn%d" % i: _txt(16) for i in range(8)})
# asli U2.6 board ki tarah: ye setting cloud se kabhi nahi (secret / network / cloud-lock)
DENY = {"pw", "bpw", "wpass", "wssid", "wifi", "board", "ethip", "ethgw", "ethmask", "apikey", "tgtok", "mlpass", "cldon", "cldurl", "cldser", "cldkey", "clddo", "cldinv"}

class Board:
    TPL = {}                                               # --cfg: asli board jaisi poori setting (Studio ki machine file) — test ke liye
    def __init__(s, url, mac, store, n):
        s.url, s.mac, s.store, s.n = url, mac, store, n
        st = store.get(mac, {})
        s.serial, s.key = st.get("serial"), st.get("key")
        s.cfg = st.get("cfg") or {"id": "NEW%02d" % n, "name": "Sim %d" % n, "type": "CNC", "site": "PLANT", "target": "400", "batch": "0", "ideal": "450", "hrtgt": "50",
                                  "sh1": "06:00", "sh2": "14:00", "sh3": "22:00", "op": "Guest", "nstep": "3", "gap": "0", "cycmin": "20", "runhold": "60", "offstop": "300",
                                  "alstuck": "120", "aldead": "30", "alcyc": "0", "stsrc": "0", "sturl": "http://192.168.1.10/status", "strun": "RUNNING", "stidle": "IDLE",
                                  "ststop": "STOPPED", "sttag": "0", "mbmode": "0", "mbip": "", "mbport": "502", "mbuid": "1", "mbpoll": "1000", "mbtmo": "300",
                                  "api": "1", "apiurl": "", "apisec": "30", "phstop": "10", "phtgt": "0", "rsnsec": "120"}
        if not st.get("cfg"):
            for k, v in Board.TPL.items():
                if k == "sn" and isinstance(v, list): s.cfg.update({"sn%d" % i: str(x) for i, x in enumerate(v[:8])})
                elif not isinstance(v, (list, dict)) and k != "fw": s.cfg[k] = str(int(v) if isinstance(v, bool) else v)
        for i in range(8): s.cfg.setdefault("sn%d" % i, "S%d" % (i + 1))
        s.count = st.get("count", random.randint(1000, 9000)); s.today = 0
        s.state = "RUNNING"; s.lock = 0; s.blocked = False; s.applied = []; s.send_cfg = False; s.t0 = time.time(); s.next_cyc = time.time() + random.uniform(4, 9)
        s.days = None; s.mid = ""; s.last_err = ""
        # U2.7 jaisa: live (portal par koi dekh raha = poora data) + cloud OTA (machine ruki ho tab, SHA-256 + signature)
        s.fw = st.get("fw") or FW; s.live_s = 0; s.job = None; s.ota_st = ""; s.ota_err = ""; s.ota_pct = 0; s.ota_fail = 0; s.boot_job = 0
        s.rollback = False; s.pubkey = None; s.restart_now = False
        # 0.9.3: universal "up" (minute) — portal OTA ✅ tabhi deta hai jab up >= 3 (naya firmware pakka). boot_up = restart ke baad
        # kitne second "chal chuka" maana jaye (600 = turant pakka, purane test jaise; 0 = abhi-abhi chalu hua)
        s.boot_up = 600; s.boot_t = time.time() - 600
        s.factory = False; s.nonce = st.get("nonce") or os.urandom(32).hex(); s.fail = set(); s.enr_st = ""; s.bad401 = 0; s.ferr = ""; s.ffail = None
        s.usblock = 0; s.lockerr = ""                      # F1.3: USB lock (eFuse) — approve jawab "lock":1 + hardware OK = jala
        s.bpw = ""                                         # F1.4: is board ka apna password (approve jawab "bpw") — asli board universal ki setting me likhta hai
        s.io_ch = "PPPPPPPP"; s.io_pol = "L"; s.io_done = 0; s.io = None    # F1.5: I/O jig test (portal "iot" par) — --io PPNPPPPP = CH3 no DI
    def save(s):
        s.store[s.mac] = {"serial": s.serial, "key": s.key, "cfg": s.cfg, "count": s.count, "fw": s.fw, "nonce": s.nonce}
    def is_fac(s): return str(s.fw).startswith("F")
    def tests(s):                                          # asli F1.0 ka self-test (yahan naqli; --fail rtc = RTC fail)
        return [{"n": n, "ok": 0 if n in s.fail else 1, "v": "simulated FAIL" if n in s.fail else ("16 MB" if n == "flash" else "")} for n in TESTS]
    def enroll(s):                                         # FACTORY firmware: approval maango (har 10 s); approve = serial + key ek hi baar
        body = {"mac": s.mac, "bmac": s.mac[:-1] + "0", "nonce": s.nonce, "fw": s.fw, "kind": "uni", "ip": "192.168.1.%d" % (150 + s.n),
                "di": 0, "up": int(time.time() - s.t0), "usblock": s.usblock, "tests": s.tests()}
        if s.ferr: body["ferr"] = s.ferr
        if s.io: body["io"] = s.io
        r = call(s.url, "/api/dev/enroll", body, {})
        st = r.get("st") or ("" if r.get("ok") else "err")
        if st != s.enr_st: s.say("ENROLL: %s %s" % (st, r.get("msg") or r.get("err") or "")); s.enr_st = st
        if st == "pending" and r.get("iot") and r["iot"] != s.io_done and s.fw >= "F1.5":     # asli F1.5: request -> test -> nateeja agle enroll me
            s.io_done = r["iot"]; s.io_run(r["iot"]); return s.enroll()
        if st == "approved":
            k = str(r.get("key") or "")
            if len(k) == 32 and all(c in "0123456789abcdef" for c in k) and r.get("serial"):
                s.serial, s.key = r["serial"], k; s.save(); s.say("APPROVED -> serial %s — the portal will now send the Universal OTA" % s.serial)
                pw = str(r.get("bpw") or "")
                if 10 <= len(pw) <= 32 and pw.isalnum() and pw.isascii(): s.bpw = pw; s.say("own board password saved (LAN OTA + USB)")
                if r.get("lock") == 1:                     # asli F1.3 lockTry(): hardware FAIL = mana
                    hw = sorted(x for x in s.fail if x not in ("eth", "portal", "usb", "di", "rst", "ads", "cpu", "aota"))
                    if hw: s.lockerr = "refused: hardware FAIL (%s)" % ", ".join(hw); s.say("USB LOCK " + s.lockerr)
                    else: s.usblock = 1; s.lockerr = ""; s.say("USB LOCK burned (simulated eFuse)")
        elif isinstance(r.get("fota"), dict) and r["fota"].get("ver") != s.ffail:    # F1.1: portal par naya FACTORY firmware -> khud update (SHA + signature)
            j = r["fota"]; why = ""
            if not str(j.get("url", "")).startswith("/api/dev/ffw"): why = "invalid URL"
            else:
                code, b = get_raw(s.url, j["url"], {})
                if code != 200: why = "download HTTP %d" % code
                elif len(b) != j.get("size") or b[:1] != b"\xE9": why = "wrong size / not a .bin"
                else:
                    h = hashlib.sha256(b).digest()
                    try: sig = bytes.fromhex(j.get("sig") or "")
                    except ValueError: sig = b""
                    if h.hex() != j.get("sha"): why = "SHA-256 mismatch"
                    elif not s.pubkey or not rfsig.verify_hash(s.pubkey, h, sig): why = "SIGNATURE INVALID"
            if why: s.ffail = j.get("ver"); s.ferr = "%s: %s" % (j.get("ver"), why); s.say("FACTORY update FAIL " + s.ferr)
            else: s.say("FACTORY update %s -> %s (restart)" % (s.fw, j.get("ver"))); s.fw = j.get("ver"); s.ferr = ""; s.save()
        return r
    def io_run(s, req):                                    # naqli jig test (asli: ek ek DO 0.15 s, 2 round)
        ch = s.io_ch; st = "nojig" if ch == "NNNNNNNN" else "pass" if ch == "PPPPPPPP" and s.io_pol == "L" else "fail"
        s.io = {"rid": random.randint(1, 2 ** 32 - 1), "req": req, "st": st, "ch": ch, "x": [0] * 8, "pol": "-" if st == "nojig" else s.io_pol,
                "v": "8/8 OK (DO1-8 -> DI1-8)" if st == "pass" else "simulated " + st, "ms": 3900}
        s.say("I/O TEST %s %s" % (st, ch))
    def say(s, m): print("[%s] %-12s %s" % (time.strftime("%H:%M:%S"), s.serial or s.mac, m), flush=True)

    def register(s, fkey):
        r = call(s.url, "/api/dev/register", {"mac": s.mac, "kind": "uni", "fw": FW}, {"X-Factory-Key": fkey or ""})
        if r.get("ok"):
            s.serial, s.key = r["serial"], r["key"]; s.save(); s.say("REGISTER -> serial %s%s" % (s.serial, "" if r.get("new") else " (existing board, new key)"))
        else: s.say("register FAIL: %s" % r.get("err"))
        return r

    def apply(s, ch):                                      # asli board (U2.6 cldApply): har setting cfgSet(); jo sahi woh lagi, baaki ka hisaab
        unknown, bad, deny, n = [], [], [], 0
        for k, v in (ch.get("kv") or {}).items():
            k = str(k).strip().lower()
            if k in DENY: deny.append(k); continue
            f = CHECK.get(k) or (_txt(120) if k in Board.TPL and not isinstance(Board.TPL[k], (list, dict)) else None)
            if not f: unknown.append(k); continue
            x = f(v)
            if x is None: bad.append(k); continue
            s.cfg[k] = x; n += 1
        if n: s.save()
        good = not unknown and not bad and not deny
        s.applied.append({"id": ch["id"], "ok": good, "n": n, "reboot": 0, "unknown": unknown, "bad": bad, "deny": deny})
        s.say("CHANGE #%s %s %s" % (ch["id"], "APPLIED" if good else ("PARTIAL" if n else "FAIL"), json.dumps(ch.get("kv"))[:120] + ("" if good else " unknown=%s invalid=%s denied=%s" % (unknown, bad, deny))))
    def cfg_out(s):                                        # asli board jaisa: sensor naam list me ("sn":[...])
        c = {k: v for k, v in Board.TPL.items() if isinstance(v, (list, dict))}
        c.update({k: v for k, v in s.cfg.items() if not (k.startswith("sn") and k[2:].isdigit())})
        c["sn"] = [s.cfg.get("sn%d" % i, "S%d" % (i + 1)) for i in range(8)]
        c["fw"] = s.fw                                     # asli cfgJson pehli key fw
        return c

    def step(s):                                           # machine ki naqli chaal
        if s.is_fac(): return                              # factory firmware: machine nahi, sirf test
        t = time.time()
        if s.state == "RUNNING" and t >= s.next_cyc:
            s.count += 1; s.today += 1; s.next_cyc = t + int(s.cfg.get("ideal") or 450) / 10.0 * random.uniform(0.9, 1.4) / 40
            if random.random() < 0.04: s.state = random.choice(["IDLE", "STOPPED"]); s.say("machine %s" % s.state)
        elif s.state != "RUNNING" and random.random() < 0.08:
            if s.lock: s.blocked = True                    # warranty khatam: agla START band
            else: s.state = "RUNNING"; s.blocked = False; s.next_cyc = t + 3

    def data(s):
        up = int((time.time() - s.t0) / 60); tgt = int(s.cfg.get("target") or 0)
        if s.is_fac(): return {"state": "FACTORY", "count": 0, "today": 0, "up": up, "time": "", "fw": s.fw, "test": ("%d FAIL" % len(s.fail)) if s.fail else "all OK", "di": 0}
        d = {"state": s.state, "count": s.count, "today": s.today, "target": tgt, "shift": "A", "oee": round(random.uniform(55, 88), 1), "part": "P-100",
             "alm": "", "plc": "OK" if s.cfg.get("mbmode") != "0" else "off", "up": int((time.time() - s.boot_t) / 60), "fw": s.fw}
        if getattr(s, "nrst", 0): d["nrst"] = s.nrst        # U3.2: LAN watchdog ne is boot me Ethernet itni baar dobara chalu kiya
        if s.lock: d["alm"] = "WARRANTY EXPIRED — START blocked" if s.blocked or s.state != "RUNNING" else "WARRANTY EXPIRED — cycle may finish, then START is blocked"
        elif s.days is not None and s.days <= 30: d["alm"] = "Warranty expires in %d days" % s.days
        return d

    def full_data(s):                                      # asli board ka /api/data jaisa (Studio Live isi se banta hai)
        di = [1 if (s.state == "RUNNING" and random.random() < .5) else 0 for _ in range(8)]
        return {"auto": 1, "fw": s.fw, "machine": s.cfg.get("name"), "machineId": s.cfg.get("id"), "state": s.state, "stateWhy": "sim", "count": s.count,
                "todayCount": s.today, "di": di, "relays": [1 if s.state == "RUNNING" else 0] + [0] * 7, "sen": {"n": [s.cfg.get("sn%d" % i) for i in range(8)]},
                "seq": {"stage": 0, "steps": []}, "x": {"run": 1}, "cld": {"live": s.live_s}}
    def safe(s): return s.is_fac() or s.state != "RUNNING"     # asli: RUNNING nahi + cycle beech me nahi, 60 s se (factory = hamesha)
    def ota_download(s):                                   # 0 = sahi, 1 = baad me, 2 = fail
        j = s.job
        if not str(j.get("url", "")).startswith("/api/dev/fw"): return 2, "firmware only from our own portal"
        code, b = get_raw(s.url, j["url"], {"X-Serial": s.serial, "X-Key": s.key})
        if code != 200: return (2 if code in (404, 410) else 1), "download HTTP %d" % code
        if len(b) != j.get("size"): return 2, "size mismatch"
        if b[:1] != b"\xE9": return 2, "not an ESP32 app .bin"
        h = hashlib.sha256(b).digest()
        if h.hex() != j.get("sha"): return 2, "SHA-256 mismatch (file corrupted / modified)"
        try: sig = bytes.fromhex(j.get("sig") or "")
        except ValueError: sig = b""
        if not s.pubkey or not rfsig.verify_hash(s.pubkey, h, sig): return 2, "SIGNATURE INVALID - not signed with our key"
        return 0, ""
    def ota_after(s):                                      # hello ke baad (asli cldTask jaisa): wait -> dl (portal ko batao) -> download
        if not s.job or s.ota_st in ("ok", "fail"): return False
        if s.ota_st == "wait" and s.safe(): s.ota_st = "dl"; s.ota_pct = 0; return True
        if s.ota_st == "dl":
            if not s.safe(): s.ota_st = "wait"; s.ota_err = "machine started - after it stops"; return True
            res, why = s.ota_download(); s.ota_st = ("ok", "wait", "fail")[res]; s.ota_err = why; s.ota_pct = 100 if res == 0 else s.ota_pct
            s.say("OTA job %s: %s %s" % (s.job["id"], s.ota_st, why)); return True
        return False
    def hello(s, fkey=None, _d=0):
        if not s.serial:
            if s.factory and s.is_fac():
                if not s.enroll().get("st") == "approved" or not s.serial: return None
            elif not s.register(fkey).get("ok"): return None
        body = {"fw": s.fw, "ip": "192.168.1.%d" % (100 + s.n), "data": s.data(), "applied": s.applied, "safe": 1 if s.safe() else 0}
        if s.factory and s.is_fac():                       # F1.3 hello: USB lock haal
            body["data"]["usblock"] = s.usblock
            if s.lockerr: body["data"]["lockerr"] = s.lockerr
        if s.send_cfg: body["cfg"] = s.cfg_out()
        if s.live_s > 0: body["live"] = s.full_data()
        if s.job: body["ota"] = {"id": s.job["id"], "st": s.ota_st, "pct": s.ota_pct, "err": s.ota_err}
        elif s.boot_job: body["ota"] = {"id": s.boot_job, "st": "boot", "pct": 100, "err": ""}
        r = call(s.url, "/api/dev/hello", body, {"X-Serial": s.serial, "X-Key": s.key})
        if s.job and s.ota_st == "ok":                     # "ok" bata diya -> count save + restart (naya code; rollback = purana)
            old = s.fw; s.boot_job = s.job["id"]
            if not s.rollback: s.fw = s.job.get("ver") or s.fw
            s.boot_t = time.time() - s.boot_up                 # restart = uptime naye sire se
            s.say("RESTART (OTA) %s -> %s" % (old, s.fw)); s.job = None; s.ota_st = ""; s.ota_err = ""; s.live_s = 0; s.save()
            return r
        if not r.get("ok"):
            if r.get("err") != s.last_err: s.say("hello FAIL: %s" % r.get("err")); s.last_err = r.get("err")
            if r.get("err") == "Wrong board key":
                if s.factory and s.is_fac():                # asli F1.0: 3 baar 401 -> wapas approval (wahi nonce)
                    s.bad401 += 1
                    if s.bad401 >= 3 and not s.job: s.bad401 = 0; s.serial = s.key = None; s.enr_st = ""; s.say("wrong key 3 times -> asking for approval again")
                else: s.serial = s.key = None             # server ne pehchana nahi -> dobara register
            return r
        s.last_err = ""; s.boot_job = 0; s.bad401 = 0
        s.live_s = int(r.get("live") or 0)
        if s.job and s.ota_st == "fail": s.ota_fail = s.job["id"]; s.job = None; s.ota_st = ""; s.ota_err = ""
        o = r.get("ota")
        if isinstance(o, dict):
            if o.get("id") and (not s.job or o["id"] != s.job["id"]) and o["id"] != s.ota_fail:
                s.job = dict(o); s.ota_st = "wait"; s.ota_err = ""; s.ota_pct = 0; s.say("OTA job %s: %s (when the machine stops)" % (o["id"], o.get("ver")))
        elif s.job and s.ota_st == "wait": s.say("OTA job %s cancelled" % s.job["id"]); s.job = None; s.ota_st = ""
        if s.send_cfg: s.say("sent full settings (%d)" % len(s.cfg))
        s.applied = []; s.send_cfg = False
        if r.get("machine_id") != s.mid: s.mid = r.get("machine_id") or ""; s.say("assign: %s %s" % (s.mid, r.get("machine_name") or ""))
        if r.get("lock") != s.lock:
            s.lock = r.get("lock"); s.say("LOCK — warranty expired: a running machine is not stopped, the next START is blocked" if s.lock else "UNLOCK — renewed, START allowed again")
            if not s.lock: s.blocked = False
        s.days = r.get("days_left")
        if r.get("want_cfg"): s.send_cfg = True
        for ch in r.get("changes") or []: s.apply(ch)
        kick = s.ota_after()
        if (s.applied or s.send_cfg or kick) and _d < 8: return s.hello(fkey, _d + 1)     # turant jawab (asli board bhi turant bhejega)
        return r

def factory_key_from_db(db):
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
        r = con.execute("SELECT v FROM meta WHERE k='factory_key'").fetchone(); con.close(); return r[0] if r else None
    except sqlite3.Error: return None

def main():
    ap = argparse.ArgumentParser(description="Simulated RECTROFIT board (demo)")
    ap.add_argument("--url", default="http://127.0.0.1:8800"); ap.add_argument("--n", type=int, default=4); ap.add_argument("--every", type=float, default=15)
    ap.add_argument("--factory-key"); ap.add_argument("--db", default=os.path.join(ROOT, "data", "cloud.db"))
    ap.add_argument("--state", default=os.path.join(ROOT, "data", "sim_boards.json"))
    ap.add_argument("--flaky", type=int, default=1, help="the last N boards go offline now and then (to show a red card)")
    ap.add_argument("--fw", default=FW, help="firmware name for new boards (U2.7-sim = with cloud OTA + live)")
    ap.add_argument("--pubkey", default=os.path.join(ROOT, "fw_pubkey.txt"), help="public key for the cloud OTA signature")
    ap.add_argument("--cfg", help="template with the full settings for new boards (JSON) — secret / network keys are removed automatically")
    ap.add_argument("--factory", action="store_true", help="0.4: new boards act like FACTORY firmware (F1.0) — they ask for approval on the portal")
    ap.add_argument("--fail", default="", help="factory: report these self-tests as FAIL (e.g. rtc,ads) — only on the last board")
    ap.add_argument("--io", default="", help="factory F1.5: I/O jig result of the last board, 8 letters (P ok, N no DI, S short ...), e.g. PPNPPPPP")
    a = ap.parse_args()
    if a.factory:
        if a.state == os.path.join(ROOT, "data", "sim_boards.json"): a.state = os.path.join(ROOT, "data", "sim_factory.json")
        if a.every == 15: a.every = 10                     # F1.0: approval tak har 10 s
    if a.cfg:
        t = json.load(open(a.cfg, encoding="utf-8")); t = t.get("cfg", t) if isinstance(t, dict) else {}
        Board.TPL = {k: v for k, v in t.items() if not k.startswith("_") and k not in DENY | {"stkey", "emac", "fw", "mlhost", "mluser", "tgchat", "apiurl", "sturl", "mbip"}}
    fkey = None if a.factory else (a.factory_key or factory_key_from_db(a.db))
    if not fkey and not a.factory: print("Factory key not found — start the server first (python server.py) or pass --factory-key"); return 1
    try: store = json.load(open(a.state, encoding="utf-8"))
    except (OSError, ValueError): store = {}
    try: pk = rfsig.pub_from_hex(open(a.pubkey, encoding="utf-8").read())
    except (OSError, ValueError): pk = None
    boards = [Board(a.url, ("02:52:46:F0:%02X:%02X" if a.factory else "02:52:46:00:%02X:%02X") % (a.n, i + 1), store, i + 1) for i in range(a.n)]
    for b in boards:
        b.pubkey = pk; b.factory = a.factory
        if b.mac not in store: b.fw = FWF if a.factory else a.fw
    if a.factory and a.fail: boards[-1].fail = {x.strip() for x in a.fail.split(",") if x.strip()}
    if a.factory and len(a.io) == 8: boards[-1].io_ch = a.io.upper()
    print("%d simulated board(s) -> %s  (hello every %g s; Ctrl+C = stop)" % (a.n, a.url, a.every), flush=True)
    nxt = {b.mac: 0 for b in boards}; t0 = time.time()
    try:
        while True:
            t = time.time()
            for i, b in enumerate(boards):
                b.step()
                flaky = i >= a.n - a.flaky and not a.factory
                if flaky and int((t - t0) // 180) % 2 == 1:   # 3 min online, 3 min offline
                    continue
                if t >= nxt[b.mac]:
                    b.hello(fkey); nxt[b.mac] = time.time() + (2 if b.live_s > 0 else a.every)      # portal par Live khula = har 2 s
            json.dump(store, open(a.state, "w", encoding="utf-8"), indent=1)
            time.sleep(1)
    except KeyboardInterrupt: pass
    return 0
if __name__ == "__main__": sys.exit(main())
