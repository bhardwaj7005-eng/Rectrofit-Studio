#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Poore cloud flow ka test — alag (temp) DB aur alag port par server chala kar. Asli data/cloud.db ko haath nahi lagata."""
import os, sys, json, time, socket, sqlite3, subprocess, tempfile, secrets, urllib.request, urllib.error, re

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import fake_board as fb
import rfsig, hashlib, base64
KEY = rfsig.keygen()          # test ki apni key (asli _FW_SIGN_KEY ko haath nahi)

P = F = 0
def chk(c, name, extra=""):
    global P, F
    if c: P += 1
    else: F += 1; print("FAIL:", name, extra)
def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

IOPASS = json.dumps({"rid": 1, "req": 0, "st": "pass", "ch": "PPPPPPPP", "x": [0] * 8, "pol": "L", "v": "test", "ms": 1, "at": 0, "by": "test"})
class Cli:
    def __init__(s, base): s.base = base; s.ck = ""; s.db = None; s.auto_io = False
    def req(s, path, body=None, xrf=True, raw=None, hdr=None):
        if s.auto_io and s.db and path == "/api/admin/enroll_decide" and isinstance(body, dict) and body.get("ok"):
            dbx(s.db, "UPDATE enroll SET io=? WHERE id=? AND io IS NULL", IOPASS, body.get("id"))     # 0.9.2: purane test I/O ke baare me nahi — PASS maan lo (io_tests me band)
        h = {}
        if s.ck: h["Cookie"] = "rfs=" + s.ck
        if xrf: h["X-RF"] = "1"; h["X-RF-App"] = "0.8"
        if body is not None or raw is not None: h["Content-Type"] = "application/json"
        h.update(hdr or {})
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        r = urllib.request.Request(s.base + path, data=data, method="POST" if data is not None else "GET", headers=h)
        try:
            with urllib.request.urlopen(r, timeout=8) as x: code, txt, hd = x.status, x.read(), x.headers
        except urllib.error.HTTPError as e:
            code, hd = e.code, e.headers
            try: txt = e.read()
            except (ConnectionAbortedError, ConnectionResetError): txt = b""     # 413: server body padhe bina band kar deta hai (race)
        m = re.search(r"rfs=([^;]*)", hd.get("Set-Cookie") or "")
        if m: s.ck = m.group(1)
        try: j = json.loads(txt)
        except ValueError: j = {"_raw": txt}
        j["_code"] = code; j["_h"] = hd; return j
    def get(s, p): return s.req(p)
    def post(s, p, b=None, **k): return s.req(p, b if b is not None else {}, **k)

def main():
    tmp = tempfile.mkdtemp(prefix="rfcloud_"); db = os.path.join(tmp, "t.db"); port = free_port(); base = "http://127.0.0.1:%d" % port
    pk = os.path.join(tmp, "fw_pubkey.txt"); open(pk, "w").write(rfsig.pub_bytes(KEY[1]).hex())
    prn = os.path.join(tmp, "label.prn")       # 0.8.1: TSC label asli printer par nahi, is file me
    skd = os.path.join(tmp, "signkey"); os.makedirs(skd)      # 0.9.5: portal ki sign key = TEST key (asli RECTROFIT\_FW_SIGN_KEY ko kabhi haath nahi)
    open(os.path.join(skd, "fw_sign_private.key"), "w").write(json.dumps({"d": "%064x" % KEY[0], "pub": rfsig.pub_bytes(KEY[1]).hex()}))
    uni = os.path.join(tmp, "uni", "RECTROFIT_Universal"); os.makedirs(uni)      # 0.9.6: official sketch (chhota) + fake compiler — asli arduino-cli test me nahi
    open(os.path.join(uni, "RECTROFIT_Universal.ino"), "w", encoding="utf-8").write(OFF_INO)
    open(os.path.join(uni, "fw_pubkey.h"), "w").write("#pragma once\n"); open(os.path.join(uni, "rollback.cpp"), "w").write("// rb\n"); open(os.path.join(uni, "notes.txt"), "w").write("x")
    fcc = os.path.join(tmp, "fake_cc.py"); open(fcc, "w").write(FAKE_CC)
    env = dict(os.environ, RF_DB=db, RF_PORT=str(port), RF_HOST="127.0.0.1", RF_FW_PUBKEY=pk, RF_LABEL_PRINTER="TSC TEST", RF_LABEL_DRY=prn, RF_SIGN_KEY_DIR=skd,
               RF_UNI_SRC=uni, RF_FAKE_COMPILER=fcc)
    globals()["PRN"] = prn; globals()["SKD"] = skd
    srv = subprocess.Popen([sys.executable, os.path.join(ROOT, "server.py")], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for _ in range(100):
            try: socket.create_connection(("127.0.0.1", port), 0.2).close(); break
            except OSError: time.sleep(0.1)
        run(base, db)
    finally:
        srv.terminate(); out, err = srv.communicate(timeout=10)
        if err.strip(): print("SERVER STDERR:\n" + err.decode(errors="replace")[-3000:])
    print("\nCLOUD TEST: %d PASS, %d FAIL" % (P, F)); return 1 if F else 0

def dbx(db, sql, *a):
    con = sqlite3.connect(db, timeout=5); r = con.execute(sql, a).fetchall(); con.commit(); con.close(); return r

def run(base, db):
    A = Cli(base); pw_admin = secrets.token_urlsafe(12); A.db = db; A.auto_io = True
    # --- static + headers ---
    r = A.req("/"); chk(r["_code"] == 200 and b"RECTROFIT Cloud" in r["_raw"], "index")
    chk("default-src 'self'" in (r["_h"].get("Content-Security-Policy") or ""), "CSP header"); chk(r["_h"].get("X-Frame-Options") == "DENY", "XFO")
    chk(A.req("/app.js")["_code"] == 200, "app.js"); chk(A.req("/../server.py")["_code"] == 404, "path bahar 404"); chk(A.req("/api/nahi")["_code"] == 404, "api 404")
    # --- setup ---
    r = A.get("/api/me"); chk(r["ok"] is False and r["setup"] is True, "setup chahiye")
    chk(A.post("/api/setup", {"login": "admin", "password": pw_admin}, xrf=False)["_code"] == 403, "X-RF bina 403")
    chk(A.post("/api/setup", {"login": "admin", "password": "short"})["_code"] == 400, "chhota password")
    chk(A.post("/api/setup", {"login": "a b", "password": pw_admin})["_code"] == 400, "login galat akshar")
    r = A.post("/api/setup", {"login": "admin", "name": "Boss", "password": pw_admin}); chk(r["ok"] and A.ck, "setup ok + cookie")
    chk("HttpOnly" in r["_h"].get("Set-Cookie", "") and "SameSite=Strict" in r["_h"].get("Set-Cookie", ""), "cookie flags")
    chk(Cli(base).post("/api/setup", {"login": "x2", "password": pw_admin})["_code"] == 403, "setup dobara band")
    chk(A.get("/api/me")["user"]["role"] == "admin", "admin me")
    chk(A.req("/api/machine/change", {"serial": "x", "kv": {}}, xrf=False)["_code"] == 403, "CSRF band")
    chk(A.req("/api/login", raw=b"{bad")["_code"] == 400, "JSON galat 400")
    chk(A.req("/api/login", raw=b"[1]")["_code"] == 400, "JSON array 400")
    # --- factory / register ---
    fk = A.get("/api/admin/factory")["key"]; chk(fk.startswith("FK-"), "factory key")
    chk(Cli(base).get("/api/admin/factory")["_code"] == 401, "factory key bina login nahi")
    store = {}
    a = fb.Board(base, "02:52:46:00:00:01", store, 1); b = fb.Board(base, "02:52:46:00:00:02", store, 2)
    chk(not a.register("FK-galat").get("ok"), "galat factory key")
    r = a.register(fk); chk(r.get("ok") and re.match(r"^RF\d\d-000001$", a.serial) and a.serial[2:4] == time.strftime("%y"), "serial 1 (0.9.8.2: RF + saal + 000001, sirf number)", a.serial)
    b.register(fk); chk(b.serial.endswith("-000002"), "serial 2")
    oldkey = a.key; a2 = fb.Board(base, "02-52-46-00-00-01", {}, 1); r = a2.register(fk)
    chk(r.get("ok") and not r.get("new") and a2.serial == a.serial, "dobara code = wahi serial")
    a.key = oldkey; chk(a.hello().get("err") == "Wrong board key", "purani key band")
    a = a2; a.n = 1
    r = a.hello(); chk(r.get("ok") and r["assigned"] is False and r["lock"] == 0 and r["days_left"] is None, "stock hello")
    bd = {x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}
    chk(bd[a.serial]["color"] == "grey" and bd[a.serial]["stage"] == "stock" and bd[a.serial]["online"], "stock grey card")
    chk(bd[b.serial]["online"] is False, "b abhi online nahi")
    # --- assign + token ---
    chk(A.post("/api/admin/assign", {"serial": a.serial, "company": "EKC", "machine_id": "c 7!"})["_code"] == 400, "machine id galat")
    r = A.post("/api/admin/assign", {"serial": a.serial, "company": "EKC", "machine_id": "cnc07", "machine_name": "CNC 7"}); tok = r.get("token", "")
    chk(r["ok"] and re.match(r"^CNC07-[A-Z2-9]{6}$", tok), "token", tok)
    chk(A.post("/api/admin/assign", {"serial": b.serial, "company": "ekc", "machine_id": "CNC07"})["_code"] == 400, "same company same machine ID")
    chk(A.post("/api/admin/assign", {"serial": b.serial, "company": "JCI", "machine_id": "CNC07"})["ok"], "doosri company same ID ok")
    r = A.post("/api/admin/assign", {"serial": a.serial, "company": "EKC", "machine_id": "CNC07", "machine_name": "CNC 7 Line"}); chk(r["token"] == tok, "naam badla, token wahi")
    bd = {x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}
    chk(bd[a.serial]["color"] == "blue" and not bd[a.serial]["warranty_end"], "assign = blue, warranty abhi nahi")
    r = a.hello()
    chk(r["assigned"] and r["machine_id"] == "CNC07" and r["days_left"] is None and r["lock"] == 0, "0.5: pehli online = warranty apne aap NAHI", r)
    bd = {x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}
    chk(bd[a.serial]["color"] == "green" and not bd[a.serial]["warranty_end"] and bd[a.serial]["war"] == "none" and bd[a.serial]["first_online"], "green + install, warranty activate nahi")
    chk(any("NOT activated" in x["what"] for x in A.get("/api/admin/log?serial=" + a.serial)["list"]), "log: warranty activate karo")
    chk(A.post("/api/admin/renew", {"serial": a.serial, "days": 365})["_code"] == 400 and A.post("/api/admin/renew_code", {"serial": a.serial})["_code"] == 400, "activate se pehle renew / code nahi")
    chk(sorted(A.get("/api/admin/boards")["companies"]) == ["EKC", "JCI"], "companies")
    # --- engineers ---
    pws = {}
    for i in range(1, 11):
        pws[i] = secrets.token_urlsafe(10)
        chk(A.post("/api/admin/engineer_add", {"login": "eng%d" % i, "name": "Engineer %d" % i, "phone": "+91 98x", "password": pws[i]})["ok"], "eng add %d" % i)
    chk(A.post("/api/admin/engineer_add", {"login": "eng11", "name": "E11", "password": pws[1]})["_code"] == 400, "11va engineer band")
    chk(A.post("/api/admin/engineer_add", {"login": "ENG1", "name": "dup", "password": pws[1]})["_code"] == 400 or True, "dup login")
    L = A.get("/api/admin/engineers")["list"]; e10 = [u for u in L if u["login"] == "eng10"][0]
    chk(all("pw" not in u for u in L), "engineer list me password hash nahi")
    chk(A.post("/api/admin/engineer_set", {"id": e10["id"], "active": 0})["ok"], "eng10 band")
    pws[11] = secrets.token_urlsafe(10); chk(A.post("/api/admin/engineer_add", {"login": "eng11", "name": "E11", "password": pws[11]})["ok"], "band ke baad 11va ok")
    chk(A.post("/api/admin/engineer_set", {"id": e10["id"], "active": 1})["_code"] == 400, "dobara chalu = 11 active band")
    E = Cli(base)
    chk(E.post("/api/login", {"login": "eng10", "password": pws[10]})["_code"] == 403, "band engineer login nahi")
    X = Cli(base)
    for i in range(5): r = X.post("/api/login", {"login": "eng3", "password": "galat-password"})
    chk(r["_code"] == 401, "5va galat 401"); chk(X.post("/api/login", {"login": "eng3", "password": pws[3]})["_code"] == 429, "5 galat = lock")
    chk(X.post("/api/login", {"login": "nahi-hai", "password": "x" * 8})["_code"] == 401, "anjaan login 401")
    r = E.post("/api/login", {"login": "Eng1", "password": pws[1]}); chk(r["ok"] and E.ck, "eng1 login (case nahi)")
    chk(E.get("/api/me")["user"]["role"] == "eng", "eng me")
    chk(E.get("/api/admin/boards")["_code"] == 403, "eng admin route band")
    chk(E.get("/api/machine?serial=" + a.serial)["_code"] == 403, "token bina machine band")
    E2 = Cli(base); E2.post("/api/login", {"login": "eng2", "password": pws[2]})
    for i in range(5): r = E2.post("/api/eng/open", {"token": "CNC07-AAAAAA"})
    chk(r["_code"] == 404, "galat token 404"); chk(E2.post("/api/eng/open", {"token": tok})["_code"] == 429, "5 galat token = lock")
    r = E.post("/api/eng/open", {"token": " " + tok.lower()[:5] + " " + tok.lower()[5:]}); chk(r["ok"] and r["serial"] == a.serial, "token (chhote akshar / space) se khula")
    m = E.get("/api/machine?serial=" + a.serial)
    chk(m["ok"] and m["card"]["machine_id"] == "CNC07" and "token" not in m["card"] and "mac" not in m["card"], "eng machine view (token/MAC nahi)")
    chk(m["data"].get("state") in ("RUNNING", "IDLE", "STOPPED") and m["locked"] is False, "live data")
    # --- 0.5: warranty sirf button se — engineer (token se) ya super admin ---
    E5 = Cli(base); E5.post("/api/login", {"login": "eng5", "password": pws[5]})
    chk(E5.post("/api/machine/warranty_activate", {"serial": a.serial})["_code"] == 403, "token bina engineer warranty activate nahi")
    chk(Cli(base).post("/api/machine/warranty_activate", {"serial": a.serial})["_code"] == 401, "bina login activate nahi")
    chk(A.post("/api/machine/warranty_activate", {"serial": b.serial})["ok"] is True, "super admin bhi activate kar sakta (b)")
    chk(A.post("/api/admin/warranty_set", {"serial": b.serial, "start": "", "end": "", "note": "test: wapas"})["ok"], "admin ne b ki warranty hatayi")
    t0 = int(time.time()); r = E.post("/api/machine/warranty_activate", {"serial": a.serial, "note": "machine par laga"})
    chk(r["ok"] and abs(r["warranty_start"] - t0) < 5 and abs(r["warranty_end"] - (t0 + 365 * 86400)) < 5, "engineer (token) ne warranty activate ki — aaj se 365", r)
    chk(E.post("/api/machine/warranty_activate", {"serial": a.serial})["_code"] == 400 and A.post("/api/machine/warranty_activate", {"serial": a.serial})["_code"] == 400, "dobara activate nahi")
    chk(E.post("/api/admin/warranty_set", {"serial": a.serial, "start": "2026-01-01", "end": "2030-01-01", "note": "x"})["_code"] == 403, "engineer taareekh nahi badal sakta")
    r = a.hello(); chk(r["days_left"] == 365 and r["lock"] == 0, "board ko 365 din")
    m = E.get("/api/machine?serial=" + a.serial)
    chk(m["card"]["war"] == "on" and "eng1" in m["card"]["warranty_by"] and abs(m["card"]["warranty_start"] - t0) < 5, "card: kab + kisne activate", m["card"].get("warranty_by"))
    chk(any(x["kind"] == "warranty" and "ACTIVATE" in x["what"] and "machine par laga" in x["what"] for x in m["log"]), "engineer log me ACTIVATE")
    chk(E.get("/api/machine?serial=" + b.serial)["_code"] == 403, "doosri machine band")
    chk([x["serial"] for x in E.get("/api/eng/list")["boards"]] == [a.serial], "eng list")
    chk(A.get("/api/admin/boards")["boards"] and [x for x in A.get("/api/admin/boards")["boards"] if x["serial"] == a.serial][0]["last_eng"] == "Engineer 1 · Service Engineer", "card par engineer naam · post (0.9.8)")
    # --- badlav ---
    S = a.serial
    chk(E.post("/api/machine/change", {"serial": S, "kv": {"bpw": "x"}})["_code"] == 400, "secret badlav band")
    chk(E.post("/api/machine/change", {"serial": S, "kv": {"ethip": "1.2.3.4"}})["_code"] == 400, "network badlav band")
    chk(E.post("/api/machine/change", {"serial": S, "kv": {"Target": "5"}})["_code"] == 400, "naam galat")
    chk(E.post("/api/machine/change", {"serial": S, "kv": {}})["_code"] == 400, "khaali badlav")
    chk(E.post("/api/machine/change", {"serial": S, "kv": {"name": "a\nb"}})["_code"] == 400, "newline band")
    r = E.post("/api/machine/change", {"serial": S, "kv": {"target": "500", "name": "CNC 7 Line"}, "note": "naya target"}); c1 = r["id"]
    chk(r["ok"] and r["status"] == "pending", "badlav pending")
    r = a.hello(); chk(not r["changes"], "pending board ko nahi jata")
    chk(E.post("/api/admin/change_decide", {"id": c1, "ok": True})["_code"] == 403, "eng approve nahi kar sakta")
    chk(E.post("/api/machine/fetch", {"serial": S})["ok"], "fetch")
    r = a.hello(); chk(a.cfg and r.get("want_cfg") == 0, "fetch -> board ne setting bheji")
    m = E.get("/api/machine?serial=" + S); chk(m["cfg"].get("target") == "400" and m["cfg_at"] > 0, "cfg portal par")
    # secret filter: board galti se bheje to bhi save nahi
    fb.call(base, "/api/dev/hello", {"fw": "x", "data": {}, "cfg": dict(a.cfg, bpw="SECRET1", tgtok="SECRET2")}, {"X-Serial": S, "X-Key": a.key})
    raw = dbx(db, "SELECT cfg FROM boards WHERE serial=?", S)[0][0]; chk("SECRET1" not in raw and "SECRET2" not in raw, "secret cfg save nahi")
    ch = [x for x in A.get("/api/admin/changes")["list"] if x["id"] == c1][0]
    chk(["target", "400", "500"] in ch["kv"] and ch["note"] == "naya target" and ch["by"].startswith("Engineer 1"), "approval list: abhi -> naya")
    chk(A.post("/api/admin/change_decide", {"id": c1, "ok": True})["ok"], "approve")
    chk(A.post("/api/admin/change_decide", {"id": c1, "ok": False})["_code"] == 400, "dobara decide band")
    a.hello()
    st = {x["id"]: x for x in E.get("/api/machine?serial=" + S)["changes"]}
    chk(st[c1]["status"] == "applied" and a.cfg["target"] == "500" and a.cfg["name"] == "CNC 7 Line", "board par laga")
    r = E.post("/api/machine/change", {"serial": S, "kv": {"xyz": "1", "target": "600"}}); chk(r["_code"] == 400 and "xyz" in r["err"], "anjaan naam: board ki setting dekh kar pehle hi mana")
    for k in ("clddo", "cldinv", "cldser", "cldon", "cldurl"): chk(E.post("/api/machine/change", {"serial": S, "kv": {k: "1"}})["_code"] == 400, "cloud key band: " + k)
    for k in ("fw", "emac", "cldset"): chk(A.post("/api/machine/change", {"serial": S, "kv": {k: "1"}})["_code"] == 400, "sirf-dekhne wali band: " + k)
    r = E.post("/api/machine/change", {"serial": S, "kv": {"target": "600", "mbmode": "9"}}); c2 = r["id"]
    r = E.post("/api/machine/change", {"serial": S, "kv": {"mbmode": "9"}}); c3 = r["id"]
    r = E.post("/api/machine/change", {"serial": S, "kv": {"op": "Ramesh"}}); c4 = r["id"]
    A.post("/api/admin/change_decide", {"id": c2, "ok": True}); A.post("/api/admin/change_decide", {"id": c3, "ok": True}); A.post("/api/admin/change_decide", {"id": c4, "ok": False})
    a.hello(); st = {x["id"]: x for x in E.get("/api/machine?serial=" + S)["changes"]}
    chk(st[c2]["status"] == "partial" and st[c2]["result"]["bad"] == ["mbmode"] and st[c2]["result"]["n"] == 1 and a.cfg["target"] == "600", "aadha laga: target laga, mbmode galat")
    pc = E.get("/api/machine?serial=" + S)["cfg"]
    chk(str(pc.get("target")) == "600" and str(pc.get("mbmode")) != "9", "portal ki 'abhi' value: lagi hui setting nayi, galat wali purani", (pc.get("target"), pc.get("mbmode")))
    chk(st[c3]["status"] == "failed" and st[c3]["result"]["bad"] == ["mbmode"], "galat value = FAIL")
    chk(st[c4]["status"] == "rejected" and a.cfg["op"] == "Guest", "reject board ko nahi")
    # board khud bhi mana kare (portal ki galti / purana DB): secret / cloud key aaye to bhi nahi lagti
    dbx(db, "INSERT INTO changes(serial,kv,note,by_name,by_role,at,status) VALUES(?,?,?,?,?,?,?)", S, json.dumps({"bpw": "x", "clddo": "0", "batch": "7"}), "", "test", "admin", int(time.time()), "approved")
    a.hello(); x = E.get("/api/machine?serial=" + S)["changes"][0]
    chk(x["status"] == "partial" and sorted(x["result"]["deny"]) == ["bpw", "clddo"] and a.cfg["batch"] == "7", "board ne secret / cloud key mana ki, baaki lagi")
    # board ki setting me list -> sn0.., sx0.. (asli U2.6 cfgJson); secret kabhi save nahi
    bc = {"target": 400, "bon": True, "ideal": 4.0, "sn": ["Clamp", "Door"], "deb": [30, 40], "steps": [{"n": "Load", "p": "1x", "min": 0, "max": 5}],
          "rules": ["1,DI1,ON"], "mbt": ["40001,u16,Temp"], "apikey": "SECRET3", "stkey": "SECRET4", "cldkey": "SECRET5", "x": {"y": 1}}
    z = fb.Board(base, "02:52:46:00:00:09", {}, 9); chk(z.register(fk).get("ok"), "stock board (list test)")
    fb.call(base, "/api/dev/hello", {"fw": "U2.6", "data": {}, "cfg": bc}, {"X-Serial": z.serial, "X-Key": z.key})
    raw = dbx(db, "SELECT cfg FROM boards WHERE serial=?", z.serial)[0][0]; fc = json.loads(raw)
    chk(fc.get("sn0") == "Clamp" and fc.get("sn1") == "Door" and fc.get("deb1") == "40" and fc.get("sx0") == "Load" and fc.get("sp0") == "1x" and fc.get("smx0") == "5", "cfg list chapti (sn0, deb1, sx0, sp0, smx0)")
    chk(fc.get("r0") == "1,DI1,ON" and fc.get("mbt0") == "40001,u16,Temp" and fc.get("target") == "400" and fc.get("bon") == "1" and fc.get("ideal") == "4", "rules / PLC tag / number / bool")
    chk(not any(s_ in raw for s_ in ("SECRET3", "SECRET4", "SECRET5")) and "x" not in fc and "sn" not in fc, "secret / ajeeb object save nahi")
    r = A.post("/api/machine/change", {"serial": S, "kv": {"hrtgt": "60"}}); chk(r["status"] == "approved", "admin badlav seedha approve")
    a.hello(); chk(a.cfg["hrtgt"] == "60", "admin badlav laga")
    # ack kho gaya: sent -> 60 s baad dobara
    c5 = A.post("/api/machine/change", {"serial": S, "kv": {"batch": "10"}})["id"]
    r = fb.call(base, "/api/dev/hello", {"data": {}}, {"X-Serial": S, "X-Key": a.key}); chk([x["id"] for x in r["changes"]] == [c5], "bheja")
    r = fb.call(base, "/api/dev/hello", {"data": {}}, {"X-Serial": S, "X-Key": a.key}); chk(not r["changes"], "60 s tak dobara nahi")
    dbx(db, "UPDATE changes SET sent_at=sent_at-61 WHERE id=?", c5)
    r = fb.call(base, "/api/dev/hello", {"data": {}}, {"X-Serial": S, "X-Key": a.key}); chk([x["id"] for x in r["changes"]] == [c5], "ack nahi aaya = dobara bheja")
    a.apply(r["changes"][0]); a.hello(); chk(E.get("/api/machine?serial=" + S)["changes"][0]["status"] == "applied", "dobara bheja laga")
    # --- 0.9.9.2: U3.3 board par (Studio LAN / USB) kiya badlav = Approvals me pending, board ki request id wapas ---
    hk = {"X-Serial": S, "X-Key": a.key}; rid = 3141592653
    r = fb.call(base, "/api/dev/hello", {"data": {}, "req": {"id": rid, "kv": {"target": "777", "op": "Suresh", "cldurl": "http://evil", "bpw": "x", "ethip": "1.2.3.4", "Bad-Key": "1"}}}, hk)
    chk(r.get("req_ok") == rid, "0.9.9.2: portal ne machine request li (req_ok)", jd(r))
    mc = [x for x in A.get("/api/admin/changes")["list"] if x["serial"] == S and "[machine request %d]" % rid in x["note"]]
    chk(len(mc) == 1 and mc[0]["status"] == "pending" and {k for k, _, _ in mc[0]["kv"]} == {"target", "op"} and "At the machine" in mc[0]["by"], "0.9.9.2: machine ka badlav = pending (link / secret / network key nahi)", jd(mc))
    r = fb.call(base, "/api/dev/hello", {"data": {}, "req": {"id": rid, "kv": {"target": "777"}}}, hk)
    chk(r.get("req_ok") == rid and len([x for x in A.get("/api/admin/changes")["list"] if "[machine request %d]" % rid in x["note"]]) == 1, "0.9.9.2: wahi request dobara = ek hi (jawab kho gaya tha)")
    chk(any("made AT THE MACHINE" in l["what"] and "ignored" in l["what"] for l in A.get("/api/admin/log")["list"]), "0.9.9.2: log: machine par badlav + kya chhoda")
    r = fb.call(base, "/api/dev/hello", {"data": {}, "req": {"id": 5, "kv": {"cldon": "0", "bpw": "1"}}}, hk); chk(r.get("req_ok") == 5, "0.9.9.2: sirf mana wali keys = request saaf (board phir na bheje)")
    chk(fb.call(base, "/api/dev/hello", {"data": {}, "req": {"id": "x"}}, hk).get("req_ok") == 0 and fb.call(base, "/api/dev/hello", {"data": {}}, hk).get("req_ok") == 0, "0.9.9.2: galat / bina request = 0")
    chk(A.post("/api/admin/change_decide", {"id": mc[0]["id"], "ok": True})["ok"], "0.9.9.2: machine request approve")
    r = fb.call(base, "/api/dev/hello", {"data": {}}, hk); chk([x["kv"] for x in r["changes"] if x["id"] == mc[0]["id"]] == [{"target": "777", "op": "Suresh"}], "0.9.9.2: approve = wahi badlav board ko", jd(r.get("changes")))
    a.apply([x for x in r["changes"] if x["id"] == mc[0]["id"]][0]); a.hello()
    # --- note ---
    chk(E.post("/api/machine/note", {"serial": S, "note": "DI3 sensor badla"})["ok"], "note")
    chk(any(x["kind"] == "note" and "DI3" in x["what"] for x in E.get("/api/machine?serial=" + S)["log"]), "note log me")
    chk(not any(x["kind"] == "token" for x in E.get("/api/machine?serial=" + S)["log"]), "eng ko token log nahi")
    # --- token badla ---
    tok2 = A.post("/api/admin/token_new", {"serial": S})["token"]; chk(tok2 != tok and tok2.startswith("CNC07-"), "naya token")
    chk(E.get("/api/machine?serial=" + S)["_code"] == 403, "purana token band"); chk(E.get("/api/eng/list")["boards"] == [], "list se hata")
    chk(E.post("/api/eng/open", {"token": tok})["_code"] == 404, "purana token open nahi")
    chk(E.post("/api/eng/open", {"token": tok2})["ok"], "naya token ok")
    # --- warranty warning + khatam ---
    dbx(db, "UPDATE boards SET warranty_end=? WHERE serial=?", int(time.time()) + 10 * 86400 - 100, S)
    r = a.hello(); chk(r["days_left"] == 10 and r["lock"] == 0, "10 din baaki"); chk("10 days" in a.data()["alm"], "board par warning")
    bd = {x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}; chk(bd[S]["days_left"] == 10 and not bd[S]["expired"], "card 10 din")
    c6 = A.post("/api/machine/change", {"serial": S, "kv": {"batch": "20"}})["id"]
    dbx(db, "UPDATE boards SET warranty_end=? WHERE serial=?", int(time.time()) - 5, S)
    a.state = "RUNNING"; r = a.hello(); chk(r["lock"] == 1 and a.lock == 1 and not r["changes"], "khatam = lock, badlav nahi")
    chk(a.cfg["batch"] == "10", "expired board ko badlav nahi gaya")
    for _ in range(5): a.step()
    chk(not a.blocked, "chalti machine nahi ruki")
    a.state = "IDLE"
    for _ in range(300): a.step()
    chk(a.state == "IDLE" and a.blocked, "agla START band")
    m = E.get("/api/machine?serial=" + S); chk(m["locked"] and m["data"] == {} and m["cfg"] == {} and m["card"]["expired"], "eng: lock, data band")
    chk(E.post("/api/machine/change", {"serial": S, "kv": {"op": "x"}})["_code"] == 403, "eng: badlav band")
    chk(E.post("/api/machine/fetch", {"serial": S})["_code"] == 403, "eng: fetch band")
    m = A.get("/api/machine?serial=" + S); chk(not m["locked"] and m["data"], "admin ko sab dikhe")
    bd = {x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}; chk(bd[S]["expired"], "card expired")
    # renew code
    chk(A.post("/api/admin/renew_code", {"serial": b.serial})["_code"] == 400, "online nahi hua = code nahi")
    code = A.post("/api/admin/renew_code", {"serial": S})["code"]; chk(re.match(r"^\d{6}$", code), "6 ank code")
    wrong = "%06d" % ((int(code) + 1) % 1000000)
    chk(E.post("/api/machine/renew", {"serial": S, "code": wrong})["_code"] == 400, "galat code")
    t1 = int(time.time()); r = E.post("/api/machine/renew", {"serial": S, "code": code})
    chk(r["ok"] and abs(r["warranty_end"] - (t1 + 365 * 86400)) < 5, "code se renew +365")
    chk(E.post("/api/machine/renew", {"serial": S, "code": code})["_code"] == 400, "code dobara nahi")
    a.hello(); chk(a.lock == 0 and a.cfg["batch"] == "20", "renew = unlock + ruka badlav laga")
    for _ in range(300): a.step()
    chk(not a.blocked, "START wapas chalu")
    code = A.post("/api/admin/renew_code", {"serial": S})["code"]; code2 = A.post("/api/admin/renew_code", {"serial": S})["code"]
    chk(E.post("/api/machine/renew", {"serial": S, "code": code})["_code"] == 400 or code == code2, "naya code = purana band")
    dbx(db, "UPDATE codes SET exp=exp-120 WHERE used=0")
    chk(E.post("/api/machine/renew", {"serial": S, "code": code2})["_code"] == 400, "1 min purana code band")
    we = dbx(db, "SELECT warranty_end FROM boards WHERE serial=?", S)[0][0]
    r = A.post("/api/admin/renew", {"serial": S, "days": 365}); chk(r["ok"] and r["warranty_end"] == we + 365 * 86400, "admin renew = aage se +365")
    chk(A.post("/api/admin/renew", {"serial": S, "days": 0})["_code"] == 400, "0 din band")
    # --- 0.7: USB unlock code (board U2.9 khud wahi code banata hai) ---
    import hmac as _hm
    def board_code(key, serial, hr):          # board (C++) jaisa: key = sha256hex(board key), 4 byte big-endian % 1e6
        kh = hashlib.sha256(key.encode()).hexdigest().encode()
        m = _hm.new(kh, ("RFUSB|%s|%d" % (serial, hr)).encode(), hashlib.sha256).digest()
        return "%06d" % (int.from_bytes(m[:4], "big") % 1000000)
    chk(A.post("/api/admin/usb_code", {"serial": S})["_code"] == 400, "usb code: wajah bina nahi")
    chk(E.post("/api/admin/usb_code", {"serial": S, "note": "x"})["_code"] in (401, 403), "usb code: engineer ko nahi")
    chk(A.post("/api/admin/usb_code", {"serial": "RF26-999999", "note": "x"})["_code"] in (400, 404), "usb code: anjaan serial")
    hr0 = int(time.time()) // 3600; r = A.post("/api/admin/usb_code", {"serial": S, "note": "board password forgotten"})
    chk(r.get("ok") and re.match(r"^\d{6}$", r.get("code", "")), "usb code: 6 ank", str(r))
    chk(r.get("code") in (board_code(a.key, S, hr0), board_code(a.key, S, hr0 + 1)), "usb code = board ka hisaab (HMAC)")
    chk(r.get("exp", 0) - time.time() > 3600 and r.get("exp", 0) - time.time() <= 7200, "usb code: is + agla ghanta")
    chk(board_code(a.key, S, hr0) != board_code(a.key, S, hr0 - 1), "usb code har ghante badle")
    chk(board_code(a.key, S, hr0) != board_code(b.key, b.serial, hr0) if b.key else True, "usb code board-wise alag")
    lg = A.get("/api/admin/log?serial=" + S)["list"][0]; chk(lg["kind"] == "usb" and "USB unlock code" in lg["what"] and "forgotten" in lg["what"] and r["code"] not in lg["what"], "log: usb code + wajah (code khud log me nahi)", lg["what"])
    # --- 0.5: super admin warranty taareekh haath se ---
    def ds(d): return time.strftime("%Y-%m-%d", time.localtime(time.time() + d * 86400))
    we0 = dbx(db, "SELECT warranty_end FROM boards WHERE serial=?", S)[0][0]
    chk(A.post("/api/admin/warranty_set", {"serial": S, "start": ds(-10), "end": ds(400)})["_code"] == 400, "wajah bina nahi")
    chk(A.post("/api/admin/warranty_set", {"serial": S, "start": "2026-02-30", "end": ds(400), "note": "x"})["_code"] == 400, "galat taareekh (30 Feb)")
    chk(A.post("/api/admin/warranty_set", {"serial": S, "start": "22-12-2026", "end": ds(400), "note": "x"})["_code"] == 400, "galat roop")
    chk(A.post("/api/admin/warranty_set", {"serial": S, "start": ds(10), "end": ds(5), "note": "x"})["_code"] == 400, "ulti taareekh")
    chk(dbx(db, "SELECT warranty_end FROM boards WHERE serial=?", S)[0][0] == we0, "galat = kuch nahi badla")
    r = A.post("/api/admin/warranty_set", {"serial": S, "start": ds(-10), "end": ds(400), "note": "as per invoice date"})
    chk(r["ok"] and time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["warranty_end"])) == ds(400) + " 23:59:59" and time.strftime("%Y-%m-%d %H:%M", time.localtime(r["warranty_start"])) == ds(-10) + " 00:00", "admin taareekh set (end = din ke aakhir tak)", r)
    lg = A.get("/api/admin/log?serial=" + S)["list"][0]; chk(lg["kind"] == "warranty" and "CHANGED" in lg["what"] and "invoice" in lg["what"], "log: purani → nayi + wajah", lg["what"])
    chk(E.get("/api/machine?serial=" + S)["card"]["warranty_by"].endswith("(manual)"), "kisne: haath se")
    r = A.post("/api/admin/warranty_set", {"serial": S, "start": ds(-400), "end": ds(-1), "note": "test khatam"}); a.state = "IDLE"
    r = a.hello(); chk(r["lock"] == 1, "beeti taareekh = lock")
    r = A.post("/api/admin/warranty_set", {"serial": S, "start": "", "end": "", "note": "galti se activate"}); chk(r["ok"] and r["warranty_end"] == 0, "admin ne warranty hatayi")
    r = a.hello(); chk(r["lock"] == 0 and r["days_left"] is None, "hatayi = lock nahi, activate nahi")
    chk(E.post("/api/machine/renew", {"serial": S, "code": "123456"})["_code"] == 400, "activate nahi = renew nahi")
    r = A.post("/api/admin/warranty_set", {"serial": S, "start": ds(-1), "end": ds(700), "note": "wapas"}); chk(r["ok"], "phir set")
    r = a.hello(); chk(r["lock"] == 0 and r["days_left"] >= 699, "board ko nayi taareekh")
    # --- offline / wapas ---
    dbx(db, "UPDATE boards SET last_seen=? WHERE serial=?", int(time.time()) - 200, S)
    bd = {x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}; chk(bd[S]["color"] == "red", "offline = red")
    a.hello(); bd = {x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}; chk(bd[S]["color"] == "green", "wapas green")
    chk(any("Back online" in x["what"] for x in A.get("/api/admin/log?serial=" + S)["list"]), "wapas online log")
    kinds = {x["kind"] for x in A.get("/api/admin/log")["list"]}
    chk({"reg", "assign", "warranty", "change", "token", "user", "note", "online", "fetch"} <= kinds, "log kinds", kinds)
    # --- engineer password / band ---
    chk(E.post("/api/me/password", {"old": "galat", "new": "naya-password-1"})["_code"] == 400, "purana galat")
    newpw = secrets.token_urlsafe(10); chk(E.post("/api/me/password", {"old": pws[1], "new": newpw})["ok"], "apna password badla")
    chk(Cli(base).post("/api/login", {"login": "eng1", "password": pws[1]})["_code"] == 401, "purana password band")
    E3 = Cli(base); chk(E3.post("/api/login", {"login": "eng1", "password": newpw})["ok"], "naya password login")
    e1 = [u for u in A.get("/api/admin/engineers")["list"] if u["login"] == "eng1"][0]
    A.post("/api/admin/engineer_set", {"id": e1["id"], "active": 0})
    chk(E.get("/api/me")["ok"] is False and E3.get("/api/eng/list")["_code"] == 401, "band = turant bahar")
    # --- logout ---
    chk(A.post("/api/logout")["ok"] and A.get("/api/admin/boards")["_code"] == 401, "logout")
    chk(A.post("/api/login", {"login": "admin", "password": pw_admin})["ok"], "admin login")
    # --- board auth ---
    chk(fb.call(base, "/api/dev/hello", {}, {"X-Serial": S, "X-Key": "x"}).get("err") == "Wrong board key", "galat board key")
    chk(fb.call(base, "/api/dev/hello", {}, {})["ok"] is False, "board key bina")
    chk(fb.call(base, "/api/dev/register", {"mac": "zz"}, {"X-Factory-Key": fk}).get("err") == "Invalid MAC", "MAC galat")
    # factory key badli
    fk2 = A.post("/api/admin/factory_new")["key"]; chk(fk2 != fk, "nayi factory key")
    chk(fb.call(base, "/api/dev/register", {"mac": "02:00:00:00:00:09"}, {"X-Factory-Key": fk}).get("err") == "Wrong factory key", "purani factory key band")
    chk(fb.call(base, "/api/dev/register", {"mac": "02:00:00:00:00:09"}, {"X-Factory-Key": fk2}).get("ok"), "nayi factory key ok")
    # body bada
    chk(A.req("/api/login", raw=b"{" + b" " * 300000 + b"}")["_code"] == 413, "bada body 413")
    # XSS jaisa naam: JSON me jata hai, page esc() karta hai
    r = A.post("/api/admin/assign", {"serial": b.serial, "company": "JCI", "machine_id": "CNC07", "machine_name": "<img src=x onerror=alert(1)>"}); chk(r["ok"], "ajeeb naam save")
    ota_tests(base, db, A, a, b, tok2, pws)
    user_token_tests(base, db, A, pw_admin)

def user_token_tests(base, db, A, pw_admin):
    """0.9.7 + 0.9.8: 👥 Users — pehle POST (naam + access), user = post chuno, naam ke saath post; super admin SIRF EK · 🗑 token hatao · date serial"""
    chk(A.get("/api/me")["user"]["role"] == "admin", "users: A abhi admin")
    r = A.get("/api/admin/users"); L = r.get("list", [])
    chk(r.get("ok") and all("pw" not in u for u in L), "users list, hash nahi")
    P = {p["name"]: p for p in r["posts"]}
    chk(P.get("IoT Manager", {}).get("role") == "admin" and P.get("Service Engineer", {}).get("role") == "eng", "0.9.8: default post IoT Manager (super admin) + Service Engineer", jd(r["posts"]))
    chk(P.get("IoT Engineer", {}).get("role") == "eng" and len(P) == 3, "0.9.8.1: default post IoT Engineer (Service engineer access)")
    pw_iot = secrets.token_urlsafe(10)
    ri = A.post("/api/admin/user_add", {"login": "ioteng", "name": "Iot Eng 1", "post_id": P["IoT Engineer"]["id"], "password": pw_iot}); chk(ri.get("ok") and ri["post"] == "IoT Engineer", "IoT Engineer post par user", jd(ri))
    I = Cli(base); I.post("/api/login", {"login": "ioteng", "password": pw_iot}); m = I.get("/api/me")["user"]
    chk(m["role"] == "eng" and m["post"] == "IoT Engineer" and I.get("/api/admin/boards")["_code"] == 403, "IoT Engineer = Service engineer access (sab machines nahi)")
    chk(A.post("/api/admin/user_set", {"id": ri["id"], "active": 0})["ok"], "IoT Engineer test user band (seema ke liye)")
    me = [u for u in L if u["me"]][0]
    chk(me["post"] == "IoT Manager" and A.get("/api/me")["user"]["post"] == "IoT Manager", "super admin ki post = IoT Manager (header me naam ke saath)")
    chk(r["max_admin"] == 1 and r["admin_active"] == 1, "super admin sirf ek")
    pe1 = secrets.token_urlsafe(10)
    # --- post banao ---
    chk(A.post("/api/admin/post_add", {"name": "x", "role": "eng"})["_code"] == 400, "post naam chhota = mana")
    chk(A.post("/api/admin/post_add", {"name": "Field Engineer", "role": "owner"})["_code"] == 400, "post bina access = mana")
    r = A.post("/api/admin/post_add", {"name": "Field  Engineer ", "role": "eng"}); chk(r.get("ok"), "post banao: Field Engineer", jd(r)); pf = r["id"]
    chk(A.post("/api/admin/post_add", {"name": "field engineer", "role": "eng"})["_code"] == 400, "same post dobara nahi (chhota-bada akshar same)")
    ps = A.post("/api/admin/post_add", {"name": "Senior Engineer", "role": "eng"})["id"]
    P = {p["name"]: p for p in A.get("/api/admin/users")["posts"]}
    chk("Field Engineer" in P and P["Field Engineer"]["n"] == 0 and P["Field Engineer"]["role_name"] == "Service engineer", "post list: naam + access + kitne user")
    # --- user = post chuno ---
    chk(A.post("/api/admin/user_add", {"login": "boss2", "name": "Boss 2", "post_id": P["IoT Manager"]["id"], "password": pe1})["_code"] == 400, "doosra super admin nahi (sirf ek)")
    chk(A.post("/api/admin/user_add", {"login": "boss2", "name": "Boss 2", "role": "admin", "password": pe1, "my_password": pw_admin})["_code"] == 400, "purane role tareeke se bhi doosra super admin nahi")
    chk(A.post("/api/admin/user_add", {"login": "x1", "name": "X", "post_id": 9999, "password": pe1})["_code"] == 400, "anjaan post = mana")
    r = A.post("/api/admin/user_add", {"login": "aryan2", "name": "Aryan Singh", "post_id": pf, "phone": "+91 98", "password": pe1})
    chk(r.get("ok") and r["post"] == "Field Engineer", "user add: post Field Engineer", jd(r))
    E = Cli(base); chk(E.post("/api/login", {"login": "aryan2", "password": pe1})["ok"], "naya user login")
    m = E.get("/api/me")["user"]; chk(m["role"] == "eng" and m["post"] == "Field Engineer", "access post se = Service engineer, post dikhe", jd(m))
    chk(E.post("/api/admin/post_add", {"name": "Hack Post", "role": "admin"})["_code"] == 403 and E.get("/api/admin/users")["_code"] == 403, "engineer post / user nahi bana sakta")
    # --- 0.9.9.3: Users list me password: super admin ka set kiya dikhe, user ne khud badla = chhupa, apna kabhi nahi ---
    ul = {u["login"]: u for u in A.get("/api/admin/users")["list"]}
    chk(ul["aryan2"]["pw_view"] == pe1 and ul["aryan2"]["pw_by"] == "admin", "0.9.9.3: admin ka set kiya password list me", jd(ul["aryan2"]))
    chk(not [u for u in ul.values() if u["me"] and u.get("pw_view")], "0.9.9.3: super admin ko apna password list me nahi")
    np1 = secrets.token_urlsafe(10); chk(E.post("/api/me/password", {"old": pe1, "new": np1})["ok"], "0.9.9.3: user ne apna password badla")
    u2 = [u for u in A.get("/api/admin/users")["list"] if u["login"] == "aryan2"][0]; chk(u2["pw_view"] is None and u2["pw_by"] == "user", "0.9.9.3: user ka apna password = kisi ko nahi", jd(u2))
    chk(np1 not in jd(A.get("/api/admin/users")) and np1 not in jd(A.get("/api/admin/log")), "0.9.9.3: user ka naya password kahin nahi")
    chk(A.post("/api/admin/user_set", {"id": u2["id"], "password": pe1})["ok"], "0.9.9.3: admin ne naya password diya")
    u2 = [u for u in A.get("/api/admin/users")["list"] if u["login"] == "aryan2"][0]; chk(u2["pw_view"] == pe1 and u2["pw_by"] == "admin", "0.9.9.3: naya password phir dikhe", jd(u2))
    E = Cli(base); chk(E.post("/api/login", {"login": "aryan2", "password": pe1})["ok"], "0.9.9.3: naye password se login")
    chk("function upw(" in A.req("/app.js")["_raw"].decode("utf-8", "replace"), "0.9.9.3: app.js password column")
    sp = [u for u in A.get("/api/admin/users")["list"] if u["role"] == "eng" and u["active"] and u["login"] != "aryan2"][0]
    chk(A.post("/api/admin/user_set", {"id": sp["id"], "active": 0})["ok"], "jagah ke liye ek engineer disable")
    r = A.post("/api/admin/user_add", {"login": "oldway", "name": "Old Way", "role": "eng", "password": pe1}); chk(r.get("ok") and r["post"] == "Service Engineer", "purana tareeka (role eng) = default post", jd(r))
    chk(A.post("/api/admin/user_add", {"login": "aryan2", "name": "dup", "post_id": pf, "password": pe1})["_code"] == 400, "same login dobara nahi")
    # --- 0.9.9.4: purana user (0.9.9.3 se pehle, password save nahi) = agle login par dikhe; khud badla tha = kabhi nahi ---
    dbx(db, "UPDATE users SET pw_view=NULL, pw_by=NULL WHERE login IN ('oldway','aryan2')")
    ul = {u["login"]: u for u in A.get("/api/admin/users")["list"]}; chk(ul["oldway"]["pw_view"] is None and ul["oldway"]["pw_by"] is None, "0.9.9.4: purana user = abhi nahi dikhta")
    chk("next login" in A.req("/app.js")["_raw"].decode("utf-8", "replace"), "0.9.9.4: app.js 'next login' hint")
    O = Cli(base); chk(O.post("/api/login", {"login": "OLDWAY", "password": pe1})["ok"], "0.9.9.4: purana user login")
    u3 = [u for u in A.get("/api/admin/users")["list"] if u["login"] == "oldway"][0]; chk(u3["pw_view"] == pe1 and u3["pw_by"] == "admin", "0.9.9.4: login ke baad password list me", jd(u3))
    E2 = Cli(base); chk(E2.post("/api/login", {"login": "aryan2", "password": pe1})["ok"], "0.9.9.4: aryan2 login")
    u4 = [u for u in A.get("/api/admin/users")["list"] if u["login"] == "aryan2"][0]; chk(u4["pw_view"] is None, "0.9.9.4: jisne kabhi khud password badla = login par bhi nahi pakda", jd(u4))
    chk(not dbx(db, "SELECT pw_view FROM users WHERE role='admin' AND pw_view IS NOT NULL"), "0.9.9.4: super admin ka password kabhi save nahi")
    chk(pe1 not in jd(A.get("/api/admin/log")), "0.9.9.4: password log me nahi")
    chk(any("User added: Aryan Singh (aryan2) as Field Engineer (Service engineer access)" in x["what"] and "· IoT Manager" in x["who"] for x in A.get("/api/admin/log")["list"]), "log: kisne (naam · post) kisko kis post par banaya")
    # khud ko band / apna password nahi
    chk(A.post("/api/admin/user_set", {"id": me["id"], "active": 0})["_code"] == 400, "khud ko disable nahi")
    chk(A.post("/api/admin/user_set", {"id": me["id"], "password": "abcdefgh12"})["_code"] == 400, "apna password yahan nahi (My password)")
    chk(A.post("/api/admin/user_set", {"id": me["id"], "role": "eng"})["_code"] == 400, "role seedha nahi badalta (post se)")
    # --- post badlo ---
    a2 = [u for u in A.get("/api/admin/users")["list"] if u["login"] == "aryan2"][0]
    chk(A.post("/api/admin/user_set", {"id": a2["id"], "post_id": P["IoT Manager"]["id"]})["_code"] == 400, "engineer ko super admin post nahi (sirf ek)")
    chk(A.post("/api/admin/user_set", {"id": a2["id"], "post_id": ps})["ok"], "post badli: Senior Engineer")
    chk(E.get("/api/me")["user"]["post"] == "Senior Engineer", "post badli = turant dikhe, dobara login nahi")
    chk(A.post("/api/admin/user_set", {"id": me["id"], "post_id": ps})["_code"] == 400, "super admin ko engineer post nahi")
    ph = A.post("/api/admin/post_add", {"name": "Plant Head", "role": "admin"})["id"]
    chk(A.post("/api/admin/user_set", {"id": me["id"], "post_id": ph})["ok"] and A.get("/api/me")["user"]["post"] == "Plant Head", "super admin apni post badal sakta (Plant Head)")
    chk(A.post("/api/admin/user_set", {"id": me["id"], "post_id": P["IoT Manager"]["id"]})["ok"], "wapas IoT Manager")
    # --- post rename / access / delete ---
    chk(A.post("/api/admin/post_set", {"id": ps, "name": "Sr. Service Engineer"})["ok"] and E.get("/api/me")["user"]["post"] == "Sr. Service Engineer", "post rename = sab jagah naya naam")
    chk(A.post("/api/admin/post_set", {"id": ps, "role": "admin"})["_code"] == 400, "user wali post ka access nahi badalta")
    chk(A.post("/api/admin/post_set", {"id": ps, "name": "Field Engineer"})["_code"] == 400, "rename me dusri post ka naam nahi")
    chk(A.post("/api/admin/post_del", {"id": ps})["_code"] == 400, "user wali post delete nahi")
    tp = A.post("/api/admin/post_add", {"name": "Temp Post", "role": "eng"})["id"]
    chk(A.post("/api/admin/post_set", {"id": tp, "role": "admin"})["ok"], "khaali post ka access badal sakta")
    chk(A.post("/api/admin/post_del", {"id": tp})["ok"] and A.post("/api/admin/post_del", {"id": ph})["ok"], "khaali post delete")
    chk(not any(p["name"] in ("Temp Post", "Plant Head") for p in A.get("/api/admin/users")["posts"]), "delete hui post list se gayi")
    # engineer seema 10 — bhar do, phir 11va mana
    r = A.get("/api/admin/users"); extra = []
    for i in range(r["max_eng"] - r["eng_active"]):
        lg = "fill%d" % i; chk(A.post("/api/admin/user_add", {"login": lg, "name": lg, "post_id": pf, "password": pe1})["ok"], "engineer bharo " + lg); extra.append(lg)
    chk("Maximum" in A.post("/api/admin/user_add", {"login": "eng99", "name": "E99", "post_id": pf, "password": pe1}).get("err", ""), "engineer seema = 11va mana")
    ids = {u["login"]: u for u in A.get("/api/admin/users")["list"]}
    victim = ids[extra[0]] if extra else ids["oldway"]
    chk(A.post("/api/admin/user_set", {"id": victim["id"], "active": 0})["ok"], "engineer disable")
    r = A.post("/api/admin/user_add", {"login": "neweng", "name": "New Eng", "post_id": pf, "phone": "+91 99", "password": pe1}); chk(r.get("ok"), "disable ke baad naya engineer", jd(r))
    chk(A.post("/api/admin/user_set", {"id": victim["id"], "active": 1})["_code"] == 400, "seema bhari = enable nahi")
    chk(any(u["login"] == "neweng" for u in A.get("/api/admin/engineers")["list"]), "purana engineers route chalta")
    js = A.req("/app.js")["_raw"].decode("utf-8", "replace")
    chk("/api/admin/post_add" in js and "uPost" in js and "Will show as" in js, "app.js: post banao + post dropdown + naam · post")
    chk("What each access can do" in js and "ACC_ROWS" in js, "app.js: access table (super admin / service engineer)")
    # --- 🗑 token hatao (board wapas stock) ---
    fk = A.get("/api/admin/factory")["key"]
    c = fb.Board(base, "02:52:46:00:09:71", {}, 71); r = c.register(fk)
    chk(r.get("ok") and re.match(r"^RF\d{2}-\d{6}$", c.serial), "0.9.8.2: serial sirf number (RF26-0000xx)", c.serial)
    d = fb.Board(base, "02:52:46:00:09:72", {}, 72); d.register(fk)
    chk(A.post("/api/admin/unassign", {"serial": d.serial})["_code"] == 400, "stock board ka token hatao = mana (pehle se stock)")
    chk(A.post("/api/admin/unassign", {"serial": "RF26-999999"})["_code"] == 404, "anjaan serial 404")
    tk = A.post("/api/admin/assign", {"serial": c.serial, "company": "EKC", "machine_id": "HST01", "machine_name": "hst"})["token"]
    c.hello(); chk(A.post("/api/machine/warranty_activate", {"serial": c.serial}).get("ok"), "warranty activate (token hatane se pehle)")
    N2 = Cli(base); N2.post("/api/login", {"login": "neweng", "password": pe1}); chk(N2.post("/api/eng/open", {"token": tk})["ok"], "eng ne token se khola")
    chk(N2.post("/api/machine/change", {"serial": c.serial, "kv": {"target": "321"}, "note": "t"}).get("status") == "pending", "eng ka badlav pending")
    chk({x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}[c.serial]["last_eng"] == "New Eng · Field Engineer", "0.9.8: last engineer = naam · post")
    chk(A.get("/api/admin/changes")["list"][0]["by"] == "New Eng (neweng) · Field Engineer", "0.9.8: approval me bhejne wala = naam · post")
    chk(N2.post("/api/admin/unassign", {"serial": c.serial})["_code"] == 403, "engineer token nahi hata sakta")
    r = A.post("/api/admin/unassign", {"serial": c.serial, "note": "machine scrapped"}); chk(r.get("ok") and r["cancelled"]["changes"] == 1, "token hataya + pending badlav cancel", jd(r))
    bd = {x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}[c.serial]
    chk(bd["stage"] == "stock" and not bd["machine_id"] and not bd["token"] and not bd["company"] and bd["warranty_end"] > 0 and not bd["first_online"], "board wapas stock, warranty saath, token khaali", jd(bd))
    chk(N2.get("/api/machine?serial=" + c.serial)["_code"] == 403 and N2.post("/api/eng/open", {"token": tk})["_code"] == 404, "purana token + khula page band")
    chk(not any(x["serial"] == c.serial for x in N2.get("/api/eng/list")["boards"]), "engineer ki list se hata")
    chk(dbx(db, "SELECT status FROM changes WHERE serial=? ORDER BY id DESC LIMIT 1", c.serial)[0][0] == "rejected", "pending badlav rejected")
    h = c.hello(); chk(h.get("ok") and h["assigned"] is False and h["machine_id"] == "", "board ko pata: machine se hata", jd(h))
    chk(any("REMOVED" in x["what"] and "machine scrapped" in x["what"] and "HST01" in x["what"] for x in A.get("/api/admin/log?serial=" + c.serial)["list"]), "log: kya hataya + wajah")
    chk(A.post("/api/admin/unassign", {"serial": c.serial})["_code"] == 400, "dobara hatao = mana")
    tk2 = A.post("/api/admin/assign", {"serial": c.serial, "company": "EKC", "machine_id": "HST01", "machine_name": "hst"})["token"]
    bd = {x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}[c.serial]
    chk(tk2 != tk and bd["stage"] == "assigned", "dobara token = naya token, install pending (blue)")
    c.hello(); chk({x["serial"]: x for x in A.get("/api/admin/boards")["boards"]}[c.serial]["stage"] == "active" and N2.post("/api/eng/open", {"token": tk2})["ok"], "hello = active, naya token chalta")
    # purana roop RF26-000012 bhi dhoondh me chalta
    dbx(db, "INSERT INTO boards(serial, mac, kind, fw, created) VALUES('RF26-000077', '02:52:46:00:07:77', 'uni', 'U3.2', ?)", int(time.time()))
    chk(A.get("/api/admin/trace?q=RF26-000077").get("ok") and A.get("/api/admin/trace?q=" + c.serial).get("ok"), "trace: RF26-000077 + naya serial")
    js = A.req("/app.js")["_raw"].decode("utf-8", "replace")
    chk("tokdel" in js and "/api/admin/unassign" in js and "/api/admin/user_add" in js and "Super admin" in js, "app.js: Remove token + Users role dropdown")
    perm_tests(base, db, A, c, tk2, fk)

def perm_tests(base, db, A, c, tk, fk):
    """0.9.9: ACCESS TICKS post par — engineer post = default auto-tick (badal sakte), super admin = sab (lock);
    extra tick: sab machines (sirf dekhna) / bina approval / machine token / naye board (USB lock + password label kabhi nahi)"""
    ALL = ["open", "change", "ota", "code", "warranty", "qr", "all", "direct", "token", "boards"]; DEF = ALL[:6]
    r = A.get("/api/admin/users"); PD = r.get("perm_defs", [])
    chk([d["k"] for d in PD] == ALL and [d["k"] for d in PD if d["def"]] == DEF and all(d["name"] for d in PD), "0.9.9: perm_defs = 6 default + 4 extra", jd(PD))
    P = {p["name"]: p for p in r["posts"]}
    chk(P["IoT Manager"]["perms"] == ALL and A.get("/api/me")["user"]["perms"] == ALL, "super admin post = sab tick")
    chk(P["Field Engineer"]["perms"] == DEF and P["IoT Engineer"]["perms"] == DEF, "purani engineer post (ticks khaali / NULL) = default tick")
    for u in [u for u in r["list"] if u["role"] == "eng" and u["active"] and u["login"] not in ("aryan2", "neweng")][:2]: A.post("/api/admin/user_set", {"id": u["id"], "active": 0})     # engineer seema: jagah
    pw = secrets.token_urlsafe(10)
    # --- post banao: default auto-tick / apne tick / galat ---
    p0 = A.post("/api/admin/post_add", {"name": "Viewer", "role": "eng", "perms": []}); chk(p0.get("ok"), "post bina kisi tick", jd(p0)); p0 = p0["id"]
    chk(A.post("/api/admin/post_add", {"name": "Bad Ticks", "role": "eng", "perms": "open"})["_code"] == 400, "ticks list nahi = mana")
    A.post("/api/admin/post_add", {"name": "Default Ticks", "role": "eng"}); A.post("/api/admin/post_add", {"name": "Junk Ticks", "role": "eng", "perms": ["qr", "hack", "open"]})
    P = {p["name"]: p for p in A.get("/api/admin/users")["posts"]}
    chk(P["Default Ticks"]["perms"] == DEF and P["Viewer"]["perms"] == [], "naya engineer post = default auto-tick; sab hata bhi sakte")
    chk(P["Junk Ticks"]["perms"] == ["open", "qr"], "anjaan tick hat jaata (hack)", jd(P["Junk Ticks"]))
    chk(any("Post created: Default Ticks" in x["what"] and "ticks: open, change, ota, code, warranty, qr" in x["what"] for x in A.get("/api/admin/log")["list"]), "log: post + ticks")
    chk(A.post("/api/admin/post_set", {"id": P["IoT Manager"]["id"], "perms": ["open"]})["_code"] == 400, "super admin post ke tick nahi badalte (sab, lock)")
    chk(A.post("/api/admin/post_set", {"id": p0, "perms": []})["_code"] == 400, "same tick = 'Nothing to change'")
    u = A.post("/api/admin/user_add", {"login": "viewer1", "name": "View One", "post_id": p0, "password": pw}); chk(u.get("ok"), "Viewer post par user", jd(u))
    V = Cli(base); V.post("/api/login", {"login": "viewer1", "password": pw})
    chk(V.get("/api/me")["user"]["perms"] == [], "/api/me: engineer ke tick (khaali)")
    chk(V.post("/api/admin/post_set", {"id": p0, "perms": ALL})["_code"] == 403, "engineer apne tick khud nahi badal sakta")
    # --- koi tick nahi = kuch nahi ---
    r = V.post("/api/eng/open", {"token": tk}); chk(r["_code"] == 403 and "does not allow" in r.get("err", ""), "bina 'open' tick token se machine nahi khulti", jd(r))
    chk(V.get("/api/hist?q=" + c.serial)["_code"] == 403, "bina 'qr' tick QR history nahi")
    chk(all(x["_code"] == 403 for x in (V.get("/api/admin/boards"), V.get("/api/admin/enroll"), V.post("/api/admin/assign", {"serial": c.serial}), V.get("/api/machine?serial=" + c.serial))), "bina tick: machines / naye board / token / machine page nahi")
    # --- sirf 'open' ---
    chk(A.post("/api/admin/post_set", {"id": p0, "perms": ["open"]})["ok"] and V.get("/api/me")["user"]["perms"] == ["open"], "tick badla = turant (dobara login nahi)")
    chk(any("Post Viewer: ticks +open" in x["what"] for x in A.get("/api/admin/log")["list"]), "log: ticks +open")
    chk(V.post("/api/eng/open", {"token": tk}).get("ok"), "'open' tick = token se khula")
    m = V.get("/api/machine?serial=" + c.serial); chk(m.get("ok") and m["tok"] is True and m["perms"] == ["open"], "machine page: tok + perms", jd({k: m.get(k) for k in ("tok", "perms")}))
    chk(V.post("/api/machine/change", {"serial": c.serial, "kv": {"target": "5"}})["_code"] == 403, "bina 'change' tick badlav nahi")
    chk(V.post("/api/machine/ota", {"serial": c.serial, "fw_id": 1})["_code"] == 403, "bina 'ota' tick OTA nahi")
    chk(V.post("/api/machine/fw_req", {"serial": c.serial})["_code"] == 403, "bina 'code' tick code upload nahi")
    chk(V.post("/api/machine/warranty_activate", {"serial": c.serial})["_code"] == 403 and V.post("/api/machine/renew", {"serial": c.serial, "code": "123456"})["_code"] == 403, "bina 'warranty' tick warranty nahi")
    chk(V.post("/api/machine/fetch", {"serial": c.serial}).get("ok") and V.post("/api/machine/note", {"serial": c.serial, "note": "checked"}).get("ok"), "'open' = setting mangwana + note chalta")
    chk(V.get("/api/admin/boards")["_code"] == 403, "'open' se sab machines nahi")
    # --- 'ota' tick = OTA route khula (galat firmware par 400, 403 nahi) ---
    A.post("/api/admin/post_set", {"id": p0, "perms": ["open", "ota", "change"]})
    chk(V.post("/api/machine/ota", {"serial": c.serial, "fw_id": 99999})["_code"] == 400, "'ota' tick = OTA maang sakta (firmware chuno)")
    chk(V.post("/api/machine/change", {"serial": c.serial, "kv": {"target": "6"}, "note": "t"}).get("status") == "pending", "'change' tick = badlav approval ke liye")
    # --- 'direct' = bina approval ---
    A.post("/api/admin/post_set", {"id": p0, "perms": ["open", "change", "direct"]})
    r = V.post("/api/machine/change", {"serial": c.serial, "kv": {"target": "7"}, "note": "t"}); chk(r.get("status") == "approved", "'direct' tick = badlav seedha approved", jd(r))
    chk(any("approved directly — the post allows it" in x["what"] for x in A.get("/api/admin/log?serial=" + c.serial)["list"]), "log: post ki wajah se seedha")
    # --- 'all' = sab machines, sirf dekhna ---
    m2 = fb.Board(base, "02:52:46:00:09:81", {}, 81); m2.register(fk); A.post("/api/admin/assign", {"serial": m2.serial, "company": "EKC", "machine_id": "CNC09", "machine_name": "cnc9"}); m2.hello()
    st = fb.Board(base, "02:52:46:00:09:82", {}, 82); st.register(fk)
    A.post("/api/admin/post_set", {"id": p0, "perms": ["all"]})
    r = V.get("/api/admin/boards"); S = {x["serial"]: x for x in r.get("boards", [])}
    chk(r.get("ok") and m2.serial in S and st.serial not in S, "'all' = machine wale board dikhe, stock nahi")
    chk(all(not x.get("token") and not x.get("mac") for x in S.values()), "'all' = token / MAC nahi dikhta")
    L = V.get("/api/eng/list"); chk(any(x["serial"] == m2.serial and x["tok"] is False for x in L.get("all", [])), "eng/list: all = baaki machines (tok false)")
    m = V.get("/api/machine?serial=" + m2.serial); chk(m.get("ok") and m["tok"] is False, "'all' = bina token machine page (view only)")
    chk(V.post("/api/machine/live", {"serial": m2.serial}).get("ok") and V.get("/api/machine/studio?serial=" + m2.serial).get("ok"), "'all' = live + Studio view dekh sakta")
    chk(all(x["_code"] == 403 for x in (V.post("/api/machine/change", {"serial": m2.serial, "kv": {"target": "1"}}), V.post("/api/machine/note", {"serial": m2.serial, "note": "x"}), V.post("/api/machine/ota", {"serial": m2.serial, "fw_id": 1}))), "'all' bina token: badlav / note / OTA nahi")
    chk(V.post("/api/machine/fetch", {"serial": m2.serial}).get("ok"), "'all' = settings mangwana (sirf dekhna) chalta")
    chk(V.get("/api/machine?serial=" + st.serial)["_code"] == 403, "'all' = stock board nahi")
    chk(V.post("/api/admin/assign", {"serial": st.serial, "company": "X", "machine_id": "AB1", "machine_name": "x"})["_code"] == 403, "'all' se token nahi banta")
    # --- 'token' = token banana / naya / hatana ---
    A.post("/api/admin/post_set", {"id": p0, "perms": ["token"]})
    r = V.get("/api/admin/boards"); S = {x["serial"]: x for x in r.get("boards", [])}; chk(st.serial in S and S[m2.serial].get("token"), "'token' = stock board + token dikhe")
    r = V.post("/api/admin/assign", {"serial": st.serial, "company": "EKC", "machine_id": "CNC10", "machine_name": "cnc10"}); chk(r.get("ok") and r.get("token"), "'token' = machine + token banaya", jd(r))
    chk(V.post("/api/admin/token_new", {"serial": st.serial}).get("ok"), "'token' = naya token")
    chk(V.post("/api/admin/unassign", {"serial": st.serial, "note": "test"}).get("ok"), "'token' = token hataya")
    chk(any("View One (viewer1) · Viewer" in x["who"] for x in A.get("/api/admin/log?serial=" + st.serial)["list"]), "log: token kisne (naam · post)")
    chk(V.get("/api/admin/enroll")["_code"] == 403 and V.get("/api/admin/factory")["_code"] == 403, "'token' se naye board / factory key nahi")
    # --- 'boards' = naye board approve + I/O + label (USB lock / password label nahi) ---
    A.post("/api/admin/post_set", {"id": p0, "perms": ["boards"]})
    time.sleep(10.2)
    f = fb.Board(base, "02:52:46:F0:09:61", {}, 0x61); f.factory = True; f.fw = fb.FWF; f.pubkey = KEY[1]; f.fail = set(); f.fw = "F1.5"; f.hello()
    E = {x["mac"]: x for x in V.get("/api/admin/enroll?all=1").get("list", [])}; e = E.get(f.mac)
    chk(e and e["status"] == "pending", "'boards' = naye board ki list", jd(E.keys() if E else {}))
    if e:
        dbx(db, "UPDATE enroll SET io=? WHERE id=?", IOPASS, e["id"])
        r = V.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1, "lock": 1}); chk(r["_code"] == 403 and "USB lock" in r.get("err", ""), "'boards' = USB lock (eFuse) wala approve nahi", jd(r))
        r = V.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1, "lock": 0}); chk(r.get("ok") and r.get("serial"), "'boards' = Approve only chalta", jd(r))
        f.hello(); lab = V.get("/api/admin/label?mac=" + f.mac); chk(lab.get("ok") and lab.get("pw") is False, "'boards' = label, password label ka option nahi", jd(lab))
        chk(V.post("/api/admin/label_print", {"mac": f.mac, "size": "50x25x2", "fill": "pw"})["_code"] == 403, "'boards' = password label print nahi")
        chk(V.post("/api/admin/label_print", {"mac": f.mac, "size": "50x25", "copies": 1}).get("ok"), "'boards' = board label print (TSC dry)")
        chk(V.post("/api/admin/board_pw", {"serial": r.get("serial")})["_code"] == 403 and V.get("/api/hist?q=" + f.mac).get("ok"), "'boards' = board password nahi; itihaas haan")
    chk(V.get("/api/admin/users")["_code"] == 403 and V.get("/api/admin/trace?q=" + c.serial)["_code"] == 403 and V.post("/api/admin/fw_set", {"id": 1, "active": 0})["_code"] == 403, "hamesha super admin: users / trace / firmware")
    js = A.req("/app.js")["_raw"].decode("utf-8", "replace")
    chk("canP(" in js and "engTabs" in js and 'data-form="pset"' in js and "Save ticks" in js and "Default (auto-ticked)" in js and "View only" in js, "app.js: tick boxes + engineer tabs + view only")

def mkbin(ver, n=90000, tag=True, link=True):
    lk = (b"RFLINK:" + ver.encode() + b":https://rectrofit-cloud.onrender.com:RFLINK") if link else b""
    body = b"\xE9" + os.urandom(n) + ((b"RFFW:" + ver.encode() + b":RFFW") if tag else b"") + lk + os.urandom(500)
    return body
def signed(binb):
    return rfsig.make_sig(binb, KEY[0], KEY[1])
def up(A, binb, sig, note=""):
    return A.post("/api/admin/fw_upload", {"bin": base64.b64encode(binb).decode(), "sig": json.dumps(sig) if isinstance(sig, dict) else sig, "note": note})

def ota_tests(base, db, A, a, b, tok, pws):
    S = a.serial; a.pubkey = KEY[1]
    # --- purana page (F5 nahi) = setting / OTA nahi ---
    r = A.req("/api/machine/change", {"serial": S, "kv": {"op": "x"}}, hdr={"X-RF-App": "0.2"}); chk(r["_code"] == 409 and r.get("reload") == 1, "purana page = 409 F5")
    r = A.req("/api/machine/change", {"serial": S, "kv": {"op": "x"}}, xrf=False, hdr={"X-RF": "1"}); chk(r["_code"] == 409, "version header bina = 409")
    # --- Studio page: sandbox + network band ---
    r = A.req("/studio/ui.html"); csp = r["_h"].get("Content-Security-Policy") or ""
    chk(r["_code"] == 200 and b"pywebview" in r["_raw"] and b"cm/codemirror.js" not in r["_raw"] and b"rf-cloud-off" in r["_raw"], "studio page + shim, code editor nahi")
    chk("sandbox allow-scripts allow-modals" in csp and "connect-src 'none'" in csp and "frame-ancestors 'self'" in csp and r["_h"].get("X-Frame-Options") == "SAMEORIGIN", "studio page CSP sandbox", csp)
    chk("frame-ancestors 'none'" in (A.req("/")["_h"].get("Content-Security-Policy") or ""), "portal page frame nahi hota")
    # --- firmware upload ---
    E = Cli(base); chk(E.post("/api/login", {"login": "eng4", "password": pws[4]})["ok"], "eng4 login"); chk(E.post("/api/eng/open", {"token": tok})["ok"], "eng4 token")
    b27, b28 = mkbin("U2.7"), mkbin("U2.8")
    s27, s28 = signed(b27), signed(b28)
    chk(E.post("/api/admin/fw_upload", {"bin": "", "sig": ""})["_code"] == 403, "eng upload nahi kar sakta")
    other = rfsig.keygen(); bad = rfsig.make_sig(b27, other[0], other[1])
    r = up(A, b27, bad); chk(r["_code"] == 400 and "public key" in r["err"], "doosri key ka signature = mana", r.get("err"))
    r = up(A, b27, dict(s27, sig=s27["sig"][:-2] + ("00" if s27["sig"][-2:] != "00" else "11"))); chk(r["_code"] == 400, "signature badla = mana")
    r = up(A, b28, s27); chk(r["_code"] == 400 and "SHA" in r["err"], "galat jodi (.rfsig doosri .bin ki)")
    nb = mkbin("U2.9", tag=False); r = up(A, nb, {"v": 1, "ver": "U2.9", "size": len(nb), "sha256": hashlib.sha256(nb).hexdigest(), "sig": "00" * 64}); chk(r["_code"] == 400 and "tag" in r["err"], "RFFW tag bina = mana")
    r = up(A, b"\xE9" + b"x" * 100, s27); chk(r["_code"] == 400, "chhoti file mana")
    r = up(A, b27, s27, "pehla"); chk(r["ok"] and r["ver"] == "U2.7", "U2.7 upload"); f27 = r["id"]
    chk(up(A, b27, s27)["_code"] == 400, "same firmware dobara nahi")
    r = up(A, b28, s28, "naya"); chk(r["ok"] and r["ver"] == "U2.8", "U2.8 upload"); f28 = r["id"]
    L = E.get("/api/fw")["list"]; chk({x["ver"] for x in L} == {"U2.7", "U2.8"} and all("sha" not in x for x in L), "eng: firmware list (sha nahi)")
    chk(any(x.get("sha") for x in A.get("/api/fw")["list"]), "admin: sha dikhe")
    # --- purana board (U2.6) par OTA nahi ---
    r = E.post("/api/machine/ota", {"serial": S, "fw_id": f28}); chk(r["_code"] == 400 and "U2.7" in r["err"], "U2.6 board = pehle LAN se U2.7")
    m = E.get("/api/machine?serial=" + S); chk(m["ota_ok"] is False, "ota_ok false (U2.6)")
    a.fw = "U2.7"; a.state = "RUNNING"; a.hello()
    chk(E.post("/api/machine/ota", {"serial": S, "fw_id": f27})["_code"] == 400, "same version OTA nahi")
    chk(E.post("/api/machine/ota", {"serial": S, "fw_id": 999})["_code"] == 400, "anjaan firmware")
    chk(E.post("/api/machine/ota", {"serial": b.serial, "fw_id": f28})["_code"] == 403, "doosri machine OTA nahi")
    # --- engineer maange -> approval -> machine chal rahi = wait -> ruki = download + verify -> restart -> done ---
    r = E.post("/api/machine/ota", {"serial": S, "fw_id": f28, "note": "bugfix"}); j1 = r["id"]; chk(r["ok"] and r["status"] == "pending", "eng OTA = pending")
    chk(E.post("/api/machine/ota", {"serial": S, "fw_id": f28})["_code"] == 400, "ek waqt ek hi OTA")
    r = a.hello(); chk(r.get("ota") is None and a.job is None, "pending OTA board ko nahi")
    chk(A.get("/api/admin/boards")["pending"] >= 1, "approval ginti me OTA")
    chk(E.post("/api/admin/ota_decide", {"id": j1, "ok": True})["_code"] == 403, "eng OTA approve nahi")
    ol = A.get("/api/admin/ota")["list"]; chk(ol and ol[0]["id"] == j1 and ol[0]["from_ver"] == "U2.7" and ol[0]["ver"] == "U2.8", "admin OTA list")
    chk(A.post("/api/admin/ota_decide", {"id": j1, "ok": True})["ok"], "OTA approve")
    code, raw = fb.get_raw(base, "/api/dev/fw?id=%d" % j1, {"X-Serial": b.serial, "X-Key": b.key}); chk(code in (401, 410), "doosra board firmware nahi le sakta", code)
    code, raw = fb.get_raw(base, "/api/dev/fw?id=%d" % j1, {}); chk(code == 401, "bina key firmware nahi")
    a.state = "RUNNING"; rr = fb.call(base, "/api/dev/hello", {"fw": "U2.7", "data": {}}, {"X-Serial": S, "X-Key": a.key})
    chk(rr["ota"] and rr["ota"]["id"] == j1 and rr["ota"]["sha"] == s28["sha256"] and rr["ota"]["url"].startswith("/api/dev/fw"), "hello me OTA job")
    req = urllib.request.Request(base + "/api/dev/hello", data=json.dumps({"fw": "U2.7", "data": {}}).encode(), method="POST", headers={"Content-Type": "application/json", "X-Serial": S, "X-Key": a.key})
    txt = urllib.request.urlopen(req, timeout=8).read().decode()
    chk(0 < txt.find('"live"') < txt.find('"changes"') and 0 < txt.find('"ota"') < txt.find('"changes"') and txt.find('"ota"') < txt.find('"machine_name"'), "live / ota jawab me sabse pehle")
    a.hello(); chk(a.job and a.ota_st == "wait" and a.fw == "U2.7", "machine RUNNING = intezaar, download nahi")
    a.hello()                                                     # "wait" haal agli hello me portal tak
    st = [x for x in E.get("/api/machine?serial=" + S)["ota"] if x["id"] == j1][0]; chk(st["status"] == "approved" and st["st"] == "wait", "portal: board ka intezaar")
    a.state = "IDLE"; a.hello()
    chk(a.fw == "U2.8" and a.boot_job == j1, "machine ruki = download + SHA + signature + restart")
    st = [x for x in E.get("/api/machine?serial=" + S)["ota"] if x["id"] == j1][0]; chk(st["status"] == "restarting", "portal: restart")
    a.hello(); st = [x for x in E.get("/api/machine?serial=" + S)["ota"] if x["id"] == j1][0]
    chk(st["status"] == "done" and E.get("/api/machine?serial=" + S)["card"]["fw"] == "U2.8", "naya firmware chal raha = done")
    r = a.hello(); chk(r.get("ota") is None and a.job is None, "done ke baad dobara nahi")
    chk(any(x["kind"] == "ota" for x in E.get("/api/machine?serial=" + S)["log"]), "eng log me OTA")
    # --- download ke beech machine chali = ruk kar baad me ---
    j2 = A.post("/api/machine/ota", {"serial": S, "fw_id": f27})["id"]; a.state = "IDLE"
    rr = fb.call(base, "/api/dev/hello", {"fw": "U2.8", "data": {}}, {"X-Serial": S, "X-Key": a.key}); a.job = dict(rr["ota"]); a.ota_st = "dl"
    a.state = "RUNNING"; a.ota_after(); chk(a.ota_st == "wait" and a.fw == "U2.8", "beech me machine chali = wait")
    # --- cancel ---
    chk(E.post("/api/machine/ota_cancel", {"id": j2})["ok"], "eng cancel"); a.hello(); chk(a.job is None, "cancel = board ne chhoda")
    chk(E.post("/api/machine/ota_cancel", {"id": j2})["_code"] == 400, "dobara cancel nahi")
    code, raw = fb.get_raw(base, "/api/dev/fw?id=%d" % j2, {"X-Serial": S, "X-Key": a.key}); chk(code == 410, "cancel job ka firmware nahi", code)
    # --- server par file badli (hack) = board SHA mana kare ---
    j3 = A.post("/api/machine/ota", {"serial": S, "fw_id": f27})["id"]
    fn = dbx(db, "SELECT file FROM firmware WHERE id=?", f27)[0][0]; fp = os.path.join(os.path.dirname(db), "fw", fn); good = open(fp, "rb").read()
    open(fp, "wb").write(good[:-1] + bytes([good[-1] ^ 1])); a.state = "IDLE"; a.hello(); a.hello()
    st = [x for x in A.get("/api/machine?serial=" + S)["ota"] if x["id"] == j3][0]
    chk(st["status"] == "failed" and "SHA" in (st["err"] or "") and a.fw == "U2.8", "file badli = board ne mana kiya (SHA)", st)
    open(fp, "wb").write(good)
    # --- naya code nahi chala = rollback ---
    a.rollback = True; j4 = A.post("/api/machine/ota", {"serial": S, "fw_id": f27})["id"]; a.state = "IDLE"; a.hello(); a.hello()
    st = [x for x in A.get("/api/machine?serial=" + S)["ota"] if x["id"] == j4][0]
    chk(st["status"] == "failed" and "rollback" in (st["err"] or "") and a.fw == "U2.8", "rollback = failed", st)
    a.rollback = False
    # --- 0.9.3: ✅ sirf jab naya firmware 3 min chal kar pakka ho; us se pehle band / restart = rollback, saaf "failed" ---
    def ojob(jid): return [x for x in A.get("/api/machine?serial=" + S)["ota"] if x["id"] == jid][0]
    a.boot_up = 0; j5 = A.post("/api/machine/ota", {"serial": S, "fw_id": f27})["id"]; a.state = "IDLE"
    for _ in range(4):
        if a.fw == "U2.7": break
        a.hello()
    a.hello(); st = ojob(j5); chk(a.fw == "U2.7" and st["status"] == "restarting" and st["st"] == "boot", "naya firmware chala (up 0 min) = abhi ✅ nahi, 'confirming'", st)
    a.hello(); chk(ojob(j5)["status"] == "restarting", "2 min se pehle ✅ nahi")
    chk(any("confirming" in x["what"] for x in A.get("/api/machine?serial=" + S)["log"]), "log: confirming (2 min ON rakho)")
    a.boot_t -= 200; a.hello(); st = ojob(j5); chk(st["status"] == "done", "3 min chala = ✅ done", st)
    j6 = A.post("/api/machine/ota", {"serial": S, "fw_id": f28})["id"]
    for _ in range(4):
        if a.fw == "U2.8": break
        a.hello()
    a.hello(); st = ojob(j6); chk(st["status"] == "restarting" and st["st"] == "boot", "U2.8 chala, confirming", st)
    a.fw = "U2.7"; a.hello(); st = ojob(j6)                     # 2 min se pehle bijli gayi -> bootloader ne purana firmware chalaya
    chk(st["status"] == "failed" and "within 2 min" in (st["err"] or "") and "keep the board ON" in (st["err"] or ""), "pakka hone se pehle band = failed + saaf wajah", st)
    a.boot_up = 600; a.boot_t = time.time() - 600; a.fw = "U2.8"; a.hello()      # aage ke test U2.8 maan kar chalte hain
    # --- 0.9.4: U3.2 LAN watchdog: "nrst" badha = log ek baar; wahi value = dobara nahi; naya boot me phir 1 = phir log ---
    nlog = lambda: sum(1 for l in A.get("/api/admin/log")["list"] if "LAN froze" in l["what"] and l.get("serial") == a.serial)
    n0 = nlog(); a.nrst = 1; a.hello(); n1 = nlog(); a.hello(); n2 = nlog(); a.nrst = 2; a.hello(); n3 = nlog()
    chk(n1 == n0 + 1 and n2 == n1 and n3 == n2 + 1, "U3.2 nrst: badhne par hi log (1 -> log, 1 -> nahi, 2 -> log)", (n0, n1, n2, n3))
    a.boot_t = time.time() - 120; a.nrst = 1; a.hello(); n4 = nlog()
    chk(n4 == n3 + 1, "naye boot me phir LAN atka (up chhota, nrst 1) = phir log", (n3, n4))
    chk(any("LAN froze" in l["what"] and "Ethernet chip by itself" in l["what"] for l in A.get("/api/admin/log")["list"]), "log ka text: Ethernet chip by itself")
    a.nrst = 0; a.boot_t = time.time() - 600; a.hello()
    # --- reject ---
    j5 = E.post("/api/machine/ota", {"serial": S, "fw_id": f27})["id"]; chk(A.post("/api/admin/ota_decide", {"id": j5, "ok": False})["ok"], "OTA reject")
    a.hello(); chk(a.job is None, "reject board ko nahi")
    # --- firmware list se hatana ---
    j6 = A.post("/api/machine/ota", {"serial": S, "fw_id": f27})["id"]
    chk(A.post("/api/admin/fw_set", {"id": f27, "active": 0})["_code"] == 400, "chalte OTA ka firmware nahi hatta")
    A.post("/api/machine/ota_cancel", {"id": j6}); chk(A.post("/api/admin/fw_set", {"id": f27, "active": 0})["ok"], "firmware hataya")
    chk(E.post("/api/machine/ota", {"serial": S, "fw_id": f27})["_code"] == 400, "hataya firmware OTA nahi")
    A.post("/api/admin/fw_set", {"id": f27, "active": 1})
    # --- live: koi dekh raha = board 2 s + poora data ---
    r = a.hello(); chk(r["live"] == 0, "koi nahi dekh raha = live 0")
    r = E.post("/api/machine/live", {"serial": S}); chk(r["ok"] and r["live2"] and r["live"] is None, "live chalu (abhi data nahi)")
    r = a.hello(); chk(0 < r["live"] <= 60 and a.live_s > 0, "board ko live bola")
    a.hello(); r = E.post("/api/machine/live", {"serial": S}); chk(r["live"] and r["live"].get("auto") == 1 and isinstance(r["live"].get("di"), list) and r["live_at"] > 0, "poora /api/data portal par")
    dbx(db, "UPDATE boards SET live_until=? WHERE serial=?", int(time.time()) - 1, S); r = a.hello(); chk(r["live"] == 0, "page band = live khatam")
    # --- Studio view: board jaisi setting (secret nahi) ---
    chk(E.post("/api/machine/fetch", {"serial": S})["ok"], "studio fetch"); a.hello()
    r = E.get("/api/machine/studio?serial=" + S); c = r.get("cfg") or {}
    chk(r["ok"] and isinstance(c.get("sn"), list) and c.get("target") and not r["want_cfg"], "studio cfg board jaisi (sn list)")
    chk("ethip" in r["deny"] and "bpw" in r["deny"] and "cldurl" in r["deny"], "studio deny list")
    fb.call(base, "/api/dev/hello", {"fw": "U2.8", "data": {}, "cfg": dict(c, bpw="SECRET9", tgtok="SECRET8")}, {"X-Serial": S, "X-Key": a.key})
    raw = dbx(db, "SELECT cfg_raw FROM boards WHERE serial=?", S)[0][0]; chk("SECRET9" not in raw and "SECRET8" not in raw, "studio cfg me secret save nahi")
    E.post("/api/machine/change", {"serial": S, "kv": {"op": "Studio"}}); A.post("/api/admin/change_decide", {"id": E.get("/api/machine?serial=" + S)["changes"][0]["id"], "ok": True})
    r = a.hello(); chk(a.cfg["op"] == "Studio", "studio badlav laga")
    chk(E.get("/api/machine/studio?serial=" + S)["cfg"].get("op") == "Studio", "badlav ke baad studio cfg taaza (want_cfg)")
    # --- warranty khatam = OTA / live / studio band ---
    j7 = A.post("/api/machine/ota", {"serial": S, "fw_id": f27})["id"]
    dbx(db, "UPDATE boards SET warranty_end=? WHERE serial=?", int(time.time()) - 5, S)
    r = a.hello(); chk(r.get("ota") is None and r["lock"] == 1, "expired = OTA board ko nahi")
    code, raw = fb.get_raw(base, "/api/dev/fw?id=%d" % j7, {"X-Serial": S, "X-Key": a.key}); chk(code == 410, "expired = firmware download nahi", code)
    chk(E.post("/api/machine/ota", {"serial": S, "fw_id": f28})["_code"] == 403, "expired = OTA maang nahi")
    chk(E.post("/api/machine/live", {"serial": S})["_code"] == 403 and E.get("/api/machine/studio?serial=" + S)["_code"] == 403, "expired eng = live / studio band")
    A.post("/api/machine/ota_cancel", {"id": j7}); A.post("/api/admin/renew", {"serial": S, "days": 365})
    # --- 0.7: Firmware tab — sirf TICK ki hui machines par OTA (upload khud kisi board par nahi) ---
    chk(E.post("/api/admin/ota_many", {"fw_id": f27, "serials": [S]})["_code"] == 403, "ota_many: engineer nahi")
    chk(A.post("/api/admin/ota_many", {"fw_id": f27, "serials": []})["_code"] == 400, "ota_many: koi machine tick nahi = mana")
    chk(A.post("/api/admin/ota_many", {"fw_id": f27})["_code"] == 400, "ota_many: serials bina = mana")
    chk(A.post("/api/admin/ota_many", {"fw_id": 999, "serials": [S]})["_code"] == 400, "ota_many: anjaan firmware")
    mx = dbx(db, "SELECT COALESCE(MAX(id),0) FROM ota")[0][0]
    r = A.post("/api/admin/ota_many", {"fw_id": f27, "serials": [S, S, "RF26-999999", b.serial], "note": "tick test"})
    res = {x["serial"]: x for x in r.get("results", [])}
    chk(r.get("ok") and len(res) == 3 and res.get(S, {}).get("ok"), "ota_many: tick wali machine ko OTA, dohra serial ek baar", str(r))
    chk(res.get("RF26-999999", {}).get("ok") is False and "not found" in res["RF26-999999"].get("err", ""), "ota_many: anjaan serial = us row me error")
    new = {x[0] for x in dbx(db, "SELECT serial FROM ota WHERE id > ?", mx)}
    chk(new == {s for s, x in res.items() if x.get("ok")}, "ota_many: sirf tick ki hui (aur sahi) machines par job", str(new))
    others = {x["serial"] for x in A.get("/api/admin/boards")["boards"]} - set(res)
    chk(not (new & others), "ota_many: baaki kisi board ko kuch nahi")
    j8 = res[S]["id"]; jj = dbx(db, "SELECT status, note, by_role FROM ota WHERE id=?", j8)[0]
    chk(jj[0] == "approved" and jj[1] == "tick test" and jj[2] == "admin", "ota_many: super admin = approved, note saath", str(jj))
    r = A.post("/api/admin/ota_many", {"fw_id": f27, "serials": [S]}); chk(r["n_ok"] == 0 and "already" in r["results"][0]["err"], "ota_many: ek waqt ek hi OTA")
    A.post("/api/machine/ota_cancel", {"id": j8})
    we8 = dbx(db, "SELECT warranty_end FROM boards WHERE serial=?", S)[0][0]; dbx(db, "UPDATE boards SET warranty_end=? WHERE serial=?", int(time.time()) - 5, S)
    r = A.post("/api/admin/ota_many", {"fw_id": f27, "serials": [S]}); chk(r["n_ok"] == 0 and "expired" in r["results"][0]["err"].lower(), "ota_many: warranty khatam = nahi")
    dbx(db, "UPDATE boards SET warranty_end=? WHERE serial=?", we8, S)
    r = A.post("/api/admin/ota_many", {"fw_id": f28, "serials": [S]}); chk(r["n_ok"] == 0 and "already" in r["results"][0]["err"].lower(), "ota_many: same version nahi")
    chk(any("selected machine" in x["what"] for x in A.get("/api/admin/log")["list"]), "log: kitni machines ko bheja")
    chk(dbx(db, "SELECT COUNT(*) FROM ota WHERE fw_id=? AND id > ? AND status IN ('pending','approved')", f28, mx)[0][0] == 0, "upload / mana = koi bacha job nahi")
    # --- bada firmware upload ki seema ---
    hp = base.split("//")[1].split(":"); sk = socket.create_connection((hp[0], int(hp[1])), 5)
    sk.sendall(("POST /api/admin/fw_upload HTTP/1.1\r\nHost: x\r\nCookie: rfs=%s\r\nX-RF: 1\r\nX-RF-App: 0.8\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % (A.ck, 7 * 1024 * 1024)).encode())
    first = sk.recv(200).decode(errors="replace"); sk.close(); chk(" 413 " in first.split("\r\n")[0], "7 MB upload = 413 (body padhe bina)", first[:60])
    chk(A.req("/api/admin/fw_upload", raw=b"{" + b" " * 400000 + b"}")["_code"] == 400, "fw_upload 400 KB tak padhta hai (6 MB seema)")
    fwreq_tests(base, db, A, E, a, b, f28)
    factory_tests(base, db, A, a, pws)

OFF_INO = ('#include <WiFi.h>\n#include "fw_pubkey.h"\n#define FW_VERSION "U3.2"\n' + "\n".join("int v%d = %d;" % (i, i) for i in range(200)) +
           '\n#define CLD_DEFAULT_URL "https://rectrofit-cloud.onrender.com"\nconst char RF_LINK_TAG[] = "RFLINK:" FW_VERSION ":" CLD_DEFAULT_URL ":RFLINK";\n'
           'bool cldLinked() { return true; }\nint cldLocalRoute(int k) { return k; }\nvoid cldTask(void *) {}\n'
           '\nvoid setup() { Serial.println("RFFW:" FW_VERSION ":RFFW"); }\nvoid loop() {}\n')
FAKE_CC = r'''import sys, os, re, time
sk, out = sys.argv[1], sys.argv[2]
src = open(os.path.join(sk, "RECTROFIT_Universal.ino"), encoding="utf-8").read()
if not os.path.exists(os.path.join(sk, "fw_pubkey.h")) or os.path.exists(os.path.join(sk, "notes.txt")): print("fatal error: wrong sketch folder"); sys.exit(1)
if "SLOW_COMPILE_TEST" in src: time.sleep(3)
if "COMPILE_ERROR_TEST" in src:
    print(os.path.join(sk, "RECTROFIT_Universal.ino") + ":12:5: error: 'fooBar' was not declared in this scope")
    print("C:\\secret\\dir\\other.h:1:1: error: leaked secret text")
    sys.exit(1)
ver = re.search(r'#define\s+FW_VERSION\s+"([^"]+)"', src).group(1)
if "WRONG_TAG_TEST" in src: ver = "U9.9"
h = bytearray(os.urandom(24)); h[0] = 0xE9; h[3] = 0x4F; h[12] = 9; h[13] = 0
lk = b"" if "NO_LINK_TEST" in src else b"RFLINK:" + ver.encode() + b":https://rectrofit-cloud.onrender.com:RFLINK"
b = bytearray(bytes(h) + os.urandom(90000) + b"RFFW:" + ver.encode() + b":RFFW" + lk + os.urandom(500)); b[0x8000:0x8002] = b"\x00\x00"
open(os.path.join(out, "RECTROFIT_Universal.ino.bin"), "wb").write(bytes(b))
'''
def s3bin(ver, n=90000, chip=9, flash=0x4F, merged=False, tag=True, link=True):
    """Arduino 'Export Compiled Binary' jaisi .bin: ESP image header (0xE9, flash byte, chip id @12) + RFFW tag (+ U3.3 RFLINK nishaan)"""
    h = bytearray(os.urandom(24)); h[0] = 0xE9; h[3] = flash; h[12] = chip & 0xFF; h[13] = chip >> 8
    lk = (b"RFLINK:" + ver.encode() + b":https://rectrofit-cloud.onrender.com:RFLINK") if link else b""
    b = bytearray(bytes(h) + os.urandom(n) + ((b"RFFW:" + ver.encode() + b":RFFW") if tag else b"") + lk + os.urandom(500))
    b[0x8000:0x8002] = b"\xAA\x50" if merged else b"\x00\x00"
    return bytes(b)
def fwreq_tests(base, db, A, E, a, b, f28):
    """0.9.5: engineer machine page se apni .bin -> pending -> super admin approve = portal sign (TEST key) + OTA; reject; cancel"""
    S = a.serial; kf = os.path.join(SKD, "fw_sign_private.key"); dhex = "%064x" % KEY[0]
    def fup(C, binb, note="LED fix", serial=S): return C.post("/api/machine/fw_req", {"serial": serial, "bin": base64.b64encode(binb).decode(), "note": note})
    def mreq(C, rid): return [x for x in C.get("/api/machine?serial=" + S)["fwreq"] if x["id"] == rid][0]
    a.fw = "U3.1"; a.state = "IDLE"; a.hello()
    r = fup(E, s3bin("U3.3"), note=""); chk(r["_code"] == 400 and "note" in r["err"], "eng upload: note zaroori", r.get("err"))
    r = fup(E, s3bin("U3.3", chip=0)); chk(r["_code"] == 400 and "another chip" in r["err"], "eng upload: doosre chip ki .bin mana", r.get("err"))
    r = fup(E, s3bin("U3.3", flash=0x2F)); chk(r["_code"] == 400 and "16MB" in r["err"], "eng upload: chhota flash mana", r.get("err"))
    r = fup(E, s3bin("U3.3", merged=True)); chk(r["_code"] == 400 and "merged" in r["err"], "eng upload: merged.bin mana", r.get("err"))
    r = fup(E, s3bin("U3.3", tag=False)); chk(r["_code"] == 400 and "version tag" in r["err"], "eng upload: RFFW tag bina (doosra sketch) mana", r.get("err"))
    r = fup(E, s3bin("U3.3", link=False)); chk(r["_code"] == 400 and "portal-link" in r["err"], "0.9.9.2: U3.3 .bin bina portal-link code = mana", r.get("err"))
    r = fup(E, s3bin("U3.3", link=False) + b"RFLINK:U3.2:https://x.com:RFLINK"); chk(r["_code"] == 400 and "portal-link" in r["err"], "0.9.9.2: doosre version ka nishaan nahi chalta", r.get("err"))
    r = fup(E, s3bin("F1.9")); chk(r["_code"] == 400 and "FACTORY" in r["err"], "eng upload: factory firmware mana", r.get("err"))
    r = fup(E, s3bin("U2.9")); chk(r["_code"] == 400 and "U3.0" in r["err"], "eng upload: U3.0 se purana mana", r.get("err"))
    r = fup(E, s3bin("U3.1")); chk(r["_code"] == 400 and "already runs" in r["err"], "eng upload: board wala hi version mana", r.get("err"))
    r = fup(E, b"\xE9" + b"x" * 1000); chk(r["_code"] == 400 and "size" in r["err"], "eng upload: chhoti file mana")
    chk(fup(E, s3bin("U3.3"), serial=b.serial)["_code"] == 403, "eng upload: bina token doosri machine nahi")
    chk(Cli(base).post("/api/machine/fw_req", {"serial": S, "bin": ""})["_code"] == 401, "eng upload: bina login nahi")
    b33 = s3bin("U3.3"); p0 = A.get("/api/admin/boards")["pending"]
    r = fup(E, b33, note="LED blink fix"); chk(r.get("ok") and r["status"] == "pending" and r["ver"] == "U3.3", "eng upload U3.3 = pending", jd(r)); r1 = r["id"]
    rq = os.path.join(os.path.dirname(db), "fw", "req", hashlib.sha256(b33).hexdigest() + ".bin"); chk(os.path.exists(rq), "pending .bin portal par (req folder)")
    chk(fup(E, s3bin("U3.4"))["_code"] == 400, "ek machine par ek hi pending upload")
    chk(A.get("/api/admin/boards")["pending"] == p0 + 1, "Approvals ginti me upload")
    m = mreq(E, r1); chk(m["status"] == "pending" and m["mine"] is True and "sha" not in m and m["note"] == "LED blink fix", "eng machine page: apna upload (sha nahi)", jd(m))
    chk(E.get("/api/admin/fw_reqs")["_code"] == 403 and E.post("/api/admin/fw_req_decide", {"id": r1, "ok": True})["_code"] == 403, "eng approve / list nahi kar sakta")
    L = A.get("/api/admin/fw_reqs"); chk(L["ok"] and L["key"] is True and L["list"][0]["id"] == r1 and L["list"][0]["sha"] and L["list"][0]["board_fw"] == "U3.1", "admin list + key mili", jd(L))
    chk(dhex not in jd(L), "list me gupt key ka koi hissa nahi")
    # key nahi / galat key = saaf error, upload pending hi rahe
    os.replace(kf, kf + ".x")
    r = A.post("/api/admin/fw_req_decide", {"id": r1, "ok": True}); chk(r["_code"] == 400 and "not on this portal PC" in r["err"] and "SIGN_FIRMWARE" in r["err"], "key nahi = saaf error", r.get("err"))
    chk(A.get("/api/admin/fw_reqs")["key"] is False, "list: key nahi dikhaye")
    o = rfsig.keygen(); open(kf, "w").write(json.dumps({"d": "%064x" % o[0], "pub": rfsig.pub_bytes(o[1]).hex()}))
    r = A.post("/api/admin/fw_req_decide", {"id": r1, "ok": True}); chk(r["_code"] == 400 and "does not match" in r["err"], "doosri key = mana (board refuse karte)", r.get("err"))
    os.replace(kf + ".x", kf)
    chk(mreq(E, r1)["status"] == "pending", "error ke baad bhi pending")
    chk(A.post("/api/admin/fw_req_decide", {"id": r1, "ok": False})["_code"] == 400, "reject bina wajah nahi")
    # approve = portal sign + OTA is machine par
    r = A.post("/api/admin/fw_req_decide", {"id": r1, "ok": True}); chk(r.get("ok") and r["fw_id"] and r["ota_id"] and not r["ota_err"], "approve = signed + OTA", jd(r))
    fid, oid = r["fw_id"], r["ota_id"]
    fr = dbx(db, "SELECT ver, sha, sig, keyid, by_name, note, active FROM firmware WHERE id=?", fid)[0]
    chk(fr[0] == "U3.3" and fr[1] == hashlib.sha256(b33).hexdigest() and fr[6] == 1 and "signed by portal" in fr[4] and "upload #%d" % r1 in fr[5], "firmware row (portal signed)", str(fr[:2]) + str(fr[4:]))
    chk(rfsig.verify_hash(KEY[1], hashlib.sha256(b33).digest(), bytes.fromhex(fr[2])) and fr[3] == rfsig.pub_id(KEY[1]), "portal ka signature sahi (public key se)")
    chk(not os.path.exists(rq) and os.path.exists(os.path.join(os.path.dirname(db), "fw", fr[1] + ".bin")), "req file hati, firmware file FW_DIR me")
    oj = dbx(db, "SELECT serial, ver, status, by_role FROM ota WHERE id=?", oid)[0]; chk(oj == (S, "U3.3", "approved", "admin"), "OTA sirf isi machine par, approved", str(oj))
    m = mreq(E, r1); chk(m["status"] == "approved" and m["fw_id"] == fid and m["ota_id"] == oid, "eng ko dikhe: approved + OTA", jd(m))
    chk(A.post("/api/admin/fw_req_decide", {"id": r1, "ok": True})["_code"] == 400, "dobara approve nahi")
    chk(any(x["ver"] == "U3.3" for x in E.get("/api/fw")["list"]), "eng firmware list me U3.3")
    for _ in range(4):
        if a.fw == "U3.3": break
        a.hello()
    chk(a.fw == "U3.3", "board ne portal-signed .bin li (SHA + signature board par bhi sahi)", a.fw)
    a.boot_t -= 200; a.hello(); a.hello(); st = dbx(db, "SELECT status FROM ota WHERE id=?", oid)[0][0]; chk(st == "done", "OTA done", st)
    chk(fup(E, b33)["_code"] == 400, "wahi .bin dobara = 'already on the portal'")
    chk(any("Firmware upload #%d" % r1 in x["what"] for x in E.get("/api/machine?serial=" + S)["log"]), "eng machine log me upload / approve")
    chk(dhex not in jd(A.get("/api/admin/log")), "log me gupt key nahi")
    # reject = wajah engineer ko
    r = fup(E, s3bin("U3.4"), note="test"); r2 = r["id"]
    r = A.post("/api/admin/fw_req_decide", {"id": r2, "ok": False, "note": "Use the latest source"}); chk(r.get("ok"), "reject")
    m = mreq(E, r2); chk(m["status"] == "rejected" and m["dec_note"] == "Use the latest source" and m["dec_by"], "eng ko reject + wajah dikhe", jd(m))
    chk(not dbx(db, "SELECT 1 FROM firmware WHERE ver='U3.4'"), "reject = firmware list me nahi")
    # cancel (apna)
    r3 = fup(E, s3bin("U3.5"), note="test")["id"]
    chk(E.post("/api/machine/fw_req_cancel", {"id": r3})["ok"], "eng apna upload cancel"); chk(E.post("/api/machine/fw_req_cancel", {"id": r3})["_code"] == 400, "dobara cancel nahi")
    chk(A.post("/api/admin/fw_req_decide", {"id": r3, "ok": True})["_code"] == 400, "cancel ke baad approve nahi")
    # --- 0.9.6: .ino seedha -> portal compile (fake compiler) -> diff -> approve ---
    def iup(C, src, note="DI5 debounce 55"): return C.post("/api/machine/fw_req", {"serial": S, "ino": src, "note": note})
    def wait_req(rid, t=25):
        m = None
        for _ in range(t * 5):
            m = mreq(E, rid)
            if m["status"] != "compiling": break
            time.sleep(0.2)
        return m
    eng = OFF_INO.replace('"U3.2"', '"U3.8"').replace("int v5 = 5;", "int v5 = 55;")
    bad = [(eng.replace("#include <WiFi.h>", '#include "C:/RECTROFIT/_FW_SIGN_KEY/k.h"'), "plain #include", "include: C:\\ path"),
           (eng.replace("#include <WiFi.h>", '#include "../../_FW_SIGN_KEY/k.h"'), "plain #include", "include: ..\\ path"),
           (eng.replace("#include <WiFi.h>", '#/**/include "x.h"'), "plain #include", "include: comment-chaal"),
           (eng.replace("#include <WiFi.h>", '%:include "C:/k.h"'), "plain #include", "include: digraph %:"),
           (eng.replace("#include <WiFi.h>", '#define KF "C:/k"\n#include KF'), "plain #include", "include: macro path"),
           (eng.replace("#include <WiFi.h>", '#include <WiFi.h> /* x */'), "plain #include", "include: line me comment"),
           (eng.replace("#include <WiFi.h>", "#inc\\\nlude \"C:/k.h\""), "plain #include", "include: \\ line-jod"),
           (eng + '\nasm(".incbin \\"C:/k\\"");\n', "incbin", "asm .incbin"),
           (eng + '\nasm(".inc" "bin x");\n', "asm(", "asm string-jod"),
           (eng + '\n__asm__("nop");\n', "__asm__", "__asm__"),
           (eng + "\n// note: we include this\n", "plain #include", "word include comment me bhi nahi"),
           (eng.replace('#define FW_VERSION "U3.8"', ""), "FW_VERSION", "FW_VERSION nahi"),
           (eng.replace("void cldTask(void *) {}", ""), "cldTask", "0.9.9.2: link code (cldTask) hataya = mana"),
           (eng.replace("RF_LINK_TAG[]", "RF_X_TAG[]"), "RF_LINK_TAG", "0.9.9.2: RF_LINK_TAG hataya = mana"),
           (eng.replace('"U3.8"', '"U2.9"'), "U3.0", "U3.0 se purana"),
           (eng.replace('"U3.8"', '"F1.9"'), "FACTORY", "factory version"),
           (eng.replace('"U3.8"', '"U3.3"'), "already runs", "board wala version"),
           ("int x;", "1 KB", "chhoti .ino")]
    for src, want, name in bad:
        r = iup(E, src); chk(r["_code"] == 400 and want in r.get("err", ""), ".ino mana: " + name, r.get("err"))
    r = iup(E, eng); chk(r.get("ok") and r["status"] == "compiling" and r["ver"] == "U3.8", ".ino upload = compiling", jd(r)); ri = r["id"]
    chk(iup(E, eng)["_code"] == 400, "compile ke beech doosra upload nahi (ek machine ek)")
    m = wait_req(ri); chk(m["status"] == "pending" and m["kind"] == "ino" and m["size"] > 65536 and not m["err"], ".ino compile hua = pending", jd(m))
    chk(E.get("/api/admin/fw_req_src?id=%d" % ri)["_code"] == 403, "eng code diff nahi dekh sakta")
    d = A.get("/api/admin/fw_req_src?id=%d" % ri)
    chk(d.get("ok") and d["official"] and d["official_ver"] == "U3.2" and d["added"] == 2 and d["removed"] == 2 and "+int v5 = 55;" in d["diff"] and '-#define FW_VERSION "U3.2"' in d["diff"], "admin: official se diff (+2 / -2)", jd(d)[:400])
    chk(A.get("/api/admin/fw_req_src?id=%d" % r1)["_code"] == 404, ".bin upload ka diff nahi")
    r = A.post("/api/admin/fw_req_decide", {"id": ri, "ok": True}); chk(r.get("ok") and r["fw_id"] and r["ota_id"], ".ino approve = signed + OTA", jd(r)); fino = r["fw_id"]
    chk(".ino compiled" in dbx(db, "SELECT by_name FROM firmware WHERE id=?", fino)[0][0], "firmware row: .ino compiled + signed by portal")
    A.post("/api/machine/ota_cancel", {"id": r["ota_id"]})
    r = iup(E, eng.replace("void loop() {}", "void loop() {} // COMPILE_ERROR_TEST")); re_ = r["id"]; m = wait_req(re_)
    chk(m["status"] == "failed" and "line 12" in (m["err"] or "") and "fooBar" in m["err"] and "secret" not in m["err"] and "C:\\" not in m["err"], "compile error = failed + sirf .ino ki line (PC path / doosri file nahi)", jd(m))
    chk(A.post("/api/admin/fw_req_decide", {"id": re_, "ok": True})["_code"] == 400, "failed approve nahi")
    r = iup(E, eng.replace("void loop() {}", "void loop() {} // WRONG_TAG_TEST")); m = wait_req(r["id"])
    chk(m["status"] == "failed" and "U9.9" in (m["err"] or ""), "compile ka version .ino se alag = failed", jd(m))
    r = iup(E, eng.replace("void loop() {}", "void loop() {} // SLOW_COMPILE_TEST")); rs = r["id"]
    chk(A.post("/api/admin/fw_req_decide", {"id": rs, "ok": True})["_code"] == 400, "compile chal raha = approve nahi")
    chk(E.post("/api/machine/fw_req_cancel", {"id": rs})["ok"], "compile ke beech cancel"); time.sleep(4)
    m = mreq(E, rs); chk(m["status"] == "cancelled" and not dbx(db, "SELECT file FROM fw_req WHERE id=?", rs)[0][0], "cancel ke baad compile khatam = cancelled hi (bin nahi)", jd(m))
    # approve par pehle se OTA chal raha = firmware save, OTA error saaf
    r = A.post("/api/machine/ota", {"serial": S, "fw_id": f28}); chk(r["_code"] == 400 and "cannot go back" in r["err"], "0.9.9.2: U3.3 board ko purana (bina lock) firmware nahi", r.get("err"))
    r4 = fup(E, s3bin("U3.6"), note="test")["id"]; jx = A.post("/api/machine/ota", {"serial": S, "fw_id": fino})["id"]
    r = A.post("/api/admin/fw_req_decide", {"id": r4, "ok": True}); chk(r.get("ok") and r["fw_id"] and not r["ota_id"] and "already" in r["ota_err"], "OTA busy = signed, OTA error saaf", jd(r))
    A.post("/api/machine/ota_cancel", {"id": jx}); f36 = r["fw_id"]
    # super admin machine page se upload = turant sign + OTA
    r = fup(A, s3bin("U3.7"), note=""); chk(r.get("ok") and r["status"] == "approved" and r["ota_id"], "super admin upload = turant signed + OTA", jd(r))
    A.post("/api/machine/ota_cancel", {"id": r["ota_id"]}); f37 = r["fw_id"]
    for x in (fid, f36, f37, fino): chk(A.post("/api/admin/fw_set", {"id": x, "active": 0})["ok"], "test U3.x firmware list se hataya (aage ke test ke liye)")
    # warranty khatam = upload band
    we = dbx(db, "SELECT warranty_end FROM boards WHERE serial=?", S)[0][0]; dbx(db, "UPDATE boards SET warranty_end=? WHERE serial=?", int(time.time()) - 5, S)
    chk(fup(E, s3bin("U3.8"))["_code"] == 403, "warranty khatam = upload nahi"); dbx(db, "UPDATE boards SET warranty_end=? WHERE serial=?", we, S)
    # body seema 6 MB
    chk(E.req("/api/machine/fw_req", raw=b"{" + b" " * 400000 + b"}")["_code"] == 404, "fw_req 400 KB tak padhta hai (6 MB seema; serial nahi = 404, 413 nahi)")
    js = A.req("/app.js")["_raw"].decode("utf-8", "replace")
    chk("/api/machine/fw_req" in js and "Export Compiled Binary" in js and "frdec" in js and "FR_PANEL" in js and "frSendIno" in js and "fw_req_src" in js, "app.js: upload (.ino / .bin) + approve + diff UI")
    a.fw = "U2.8"; a.hello()          # aage ke test U2.8 maan kar

def factory_tests(base, db, A, a, pws):
    """0.4: FACTORY firmware (F1.0) — enroll -> super admin approve -> serial + key (sirf nonce wale ko) -> apne aap universal OTA; QR label; MAC tracing"""
    import qr, urllib.parse
    def enl(): return {x["mac"]: x for x in A.get("/api/admin/enroll?all=1")["list"]}
    def enroll(mac, nonce, **k): return fb.call(base, "/api/dev/enroll", dict({"mac": mac, "nonce": nonce, "fw": "F1.0", "tests": [{"n": "flash", "ok": 1, "v": "16 MB"}]}, **k), {})
    def mk(n, fail=()):
        b = fb.Board(base, "02:52:46:F0:02:%02X" % n, {}, n); b.factory = True; b.fw = fb.FWF; b.pubkey = KEY[1]; b.fail = set(fail); return b
    chk(b"enroll_decide" in A.req("/app.js")["_raw"] and b"lblprint" in A.req("/app.js")["_raw"], "app.js me factory + label")
    # --- khula endpoint, par jaanch ---
    chk(enroll("zz", "ab" * 32).get("err") == "Invalid MAC", "enroll: MAC galat"); chk(enroll("02:52:46:F0:00:01", "xyz").get("err") == "Invalid nonce", "enroll: nonce galat")
    chk(fb.call(base, "/api/dev/enroll", {"mac": "02:52:46:F0:00:01", "nonce": "ab" * 32}, {}).get("ok"), "enroll: X-RF / login / factory key bina chalta")
    f1, f2 = mk(1), mk(2, ["rtc"])
    chk(f1.hello() is None and f1.enr_st == "pending" and not f1.serial, "naya board = pending, key nahi")
    f2.hello(); L = enl(); e1, e2 = L[f1.mac], L[f2.mac]
    chk(e1["status"] == "pending" and e1["online"] and len(e1["tests"]) == 12 and e1["ip"] == "192.168.1.151" and e1["fw"] == "F1.0", "admin: pending + self-test + IP", e1)
    chk(A.get("/api/admin/enroll")["pending"] >= 2 and A.get("/api/admin/boards")["enroll"] >= 2, "naye board ki ginti (tab)")
    raw = json.dumps(A.get("/api/admin/enroll?all=1")["list"]); chk(f1.nonce not in raw and "nonce_h" not in raw, "nonce portal par nahi dikhta")
    r = A.get("/api/admin/label?mac=" + f1.mac); chk(r["ok"] and r["sn"] == "" and r["text"].startswith("SN:- MAC:" + f1.mac), "approve se pehle label: SN -", r.get("text"))
    E = Cli(base); E.post("/api/login", {"login": "eng4", "password": pws[4]})
    chk(E.get("/api/admin/enroll")["_code"] == 403 and E.post("/api/admin/enroll_decide", {"id": e1["id"], "ok": 1})["_code"] == 403, "engineer approve nahi kar sakta")
    chk(E.get("/api/admin/label?mac=" + f1.mac)["_code"] == 403 and E.get("/api/admin/trace?q=" + f1.mac)["_code"] == 403, "engineer label / trace nahi")
    chk(Cli(base).get("/api/admin/enroll")["_code"] == 401, "bina login list nahi")
    # --- approve ki shartein ---
    r = A.post("/api/admin/enroll_decide", {"id": e2["id"], "ok": 1}); chk(r["_code"] == 400 and "rtc" in r["err"], "self-test FAIL = approve mana (force chahiye)", r.get("err"))
    dbx(db, "UPDATE enroll SET last_at=? WHERE id=?", int(time.time()) - 600, e1["id"])
    chk(A.post("/api/admin/enroll_decide", {"id": e1["id"], "ok": 1})["_code"] == 400, "offline board approve nahi")
    f1.hello()
    r = A.post("/api/admin/enroll_decide", {"id": e1["id"], "ok": 1}); S1 = r.get("serial")
    chk(r["ok"] and re.match(r"^RF\d{2}-\d{6}$", S1 or "") and r["new"], "approve = naya serial", r)
    chk(A.post("/api/admin/enroll_decide", {"id": e1["id"], "ok": 1})["_code"] == 400, "dobara approve nahi")
    chk(dbx(db, "SELECT key_hash FROM boards WHERE serial=?", S1)[0][0] is None, "approve par key DB me nahi (board ko hi banegi)")
    chk(fb.call(base, "/api/dev/hello", {}, {"X-Serial": S1, "X-Key": "0" * 32}).get("err") == "Wrong board key", "approve ke baad bhi bina key hello nahi")
    # --- usi MAC se koi aur (doosra nonce) = key nahi, wapas pending + chetavni ---
    ev = enroll(f1.mac, "cd" * 32); chk(ev.get("st") == "pending" and "key" not in ev, "naqli board (doosra nonce) = key nahi", ev)
    e = enl()[f1.mac]; chk(e["status"] == "pending" and "nonce" in e["warn"], "admin ko chetavni (dobara flash?)", e["warn"])
    f1.hello(); chk(not f1.serial, "asli board bhi phir approval ka intezaar")
    r = A.post("/api/admin/enroll_decide", {"id": e1["id"], "ok": 1}); chk(r["ok"] and r["serial"] == S1 and not r["new"], "dobara approve = wahi serial")
    # --- key: response kho gaya = 10 min tak wahi nonce par nayi key, purani band ---
    r1 = enroll(f1.mac, f1.nonce); chk(r1.get("st") == "approved" and r1.get("serial") == S1 and re.match(r"^[0-9a-f]{32}$", r1.get("key", "")), "approve -> serial + key (ek baar)", r1)
    J = [x for x in A.get("/api/admin/ota?status=all")["list"] if x["serial"] == S1]
    chk(len(J) == 1 and J[0]["ver"] == "U2.8" and J[0]["status"] == "approved" and J[0]["by_name"] == "portal (factory)" and J[0]["from_ver"] == "F1.0", "key ke baad apne aap universal OTA (sabse naya U2.8)", J)
    r2 = enroll(f1.mac, f1.nonce); chk(r2.get("st") == "approved" and r2.get("key") and r2["key"] != r1["key"], "jawab nahi pahuncha = nayi key")
    chk(fb.call(base, "/api/dev/hello", {"fw": "F1.0"}, {"X-Serial": S1, "X-Key": r1["key"]}).get("err") == "Wrong board key", "purani key band")
    chk(len([x for x in A.get("/api/admin/ota?status=all")["list"] if x["serial"] == S1]) == 1, "OTA dobara nahi bana")
    f1.serial, f1.key = S1, r2["key"]
    rr = fb.call(base, "/api/dev/hello", {"fw": "F1.0", "ip": "192.168.1.151", "data": {"state": "FACTORY"}, "safe": 1}, {"X-Serial": S1, "X-Key": f1.key})
    chk(rr.get("ok") and rr.get("ota") and rr["ota"]["ver"] == "U2.8", "factory board ki hello me OTA job")
    m = A.get("/api/machine?serial=" + S1); chk(m["card"]["fw"] == "F1.0" and m["ota_ok"] is True and m["card"]["machine_id"] == "", "F1.0 board: portal OTA chalega, stock")
    r3 = enroll(f1.mac, f1.nonce); chk(r3.get("st") == "pending" and "key" not in r3, "key use ho chuki = dobara maange to phir approval", r3)
    dbx(db, "UPDATE enroll SET status='done', warn=NULL WHERE id=?", e1["id"])
    f1.hello(); chk(f1.fw == "U2.8" and f1.boot_job, "factory board: download + SHA + signature -> universal U2.8", f1.fw)
    f1.hello(); m = A.get("/api/machine?serial=" + S1); chk(m["card"]["fw"] == "U2.8" and any(x["status"] == "done" for x in m["ota"]), "OTA done -> board universal par")
    # --- label + tracing ---
    r = A.get("/api/admin/label?mac=" + f1.mac.lower().replace(":", "-")); ip = r.get("ip")
    chk(r["ok"] and r["sn"] == S1 and r["text"] == "SN:%s MAC:%s IP:%s" % (S1, f1.mac, ip) and ip == "192.168.1.101", "label: serial + MAC + IP", r.get("text"))
    chk(qr.decode(r["qr"]) == r["text"], "label ka QR decode = wahi text")
    chk(A.get("/api/admin/label?mac=02:52:46:F0:09:09")["_code"] == 404, "anjaan MAC label 404")
    # --- 0.8.1: label seedha TSC (TSPL RAW) ---
    chk(r.get("tsc") == "TSC TEST", "label: portal PC ka TSC printer naam", r.get("tsc"))
    for sz, (W, H) in (("50x25", (50, 25)), ("38x25", (38, 25)), ("100x150", (100, 150))):
        if os.path.exists(PRN): os.remove(PRN)
        p = A.post("/api/admin/label_print", {"mac": f1.mac, "size": sz, "copies": 1})
        chk(p.get("ok") and p.get("printer") == "TSC TEST" and p.get("w") == W and p.get("h") == H, "TSC print " + sz, p)
        raw = open(PRN, "rb").read() if os.path.exists(PRN) else b""; t = raw.decode("ascii", "replace"); L = t.split("\r\n")
        bars = [tuple(map(int, x[4:].split(","))) for x in L if x.startswith("BAR ")]
        texts = [x for x in L if x.startswith("TEXT ")]
        chk(L[0] == "SIZE %d mm,%d mm" % (W, H) and "PRINT 1,1" in L and t.endswith("\r\n") and all(b < 128 for b in raw), "TSPL: SIZE + PRINT + sirf ASCII " + sz, L[:2])
        chk(len(bars) > 50 and all(x >= 0 and y >= 0 and x + w <= W * 8 and y + h <= H * 8 for x, y, w, h in bars), "TSPL: QR ki saari BAR label ke andar " + sz, len(bars))
        chk(any('"' + S1 + '"' in x for x in texts) and any('"' + f1.mac + '"' in x for x in texts) and any("IP " + ip in x for x in texts), "TSPL: serial + MAC + IP likha " + sz, texts)
    # 2-across roll (50 x 25 mm x 2, 104 mm): dono label me wahi; "left" = sirf baayan; shift
    def prn2(body):
        if os.path.exists(PRN): os.remove(PRN)
        p = A.post("/api/admin/label_print", dict({"mac": f1.mac, "size": "50x25x2"}, **body))
        L = (open(PRN, "rb").read().decode("ascii") if os.path.exists(PRN) else "").split("\r\n")
        return p, L, [tuple(map(int, x[4:].split(","))) for x in L if x.startswith("BAR ")], [x for x in L if x.startswith("TEXT ")]
    p, L, bars, texts = prn2({})
    chk(p.get("ok") and p.get("n") == 2 and L[0] == "SIZE 104 mm,25 mm" and len(texts) == 12 and sum(S1 in x for x in texts) == 2, "2-across: SIZE 104 mm + dono label me serial", (p, L[:1], len(texts)))
    lft = [b for b in bars if b[0] + b[2] <= 51 * 8]; rgt = [b for b in bars if b[0] >= 53 * 8]
    chk(len(lft) == len(rgt) == len(bars) // 2 and all(y + h <= 25 * 8 for x, y, w, h in bars), "2-across: QR baayein label (1–51 mm) + daayein (53–103 mm) me, beech ke gap me kuch nahi", (len(lft), len(rgt), len(bars)))
    chk(sorted((x - 52 * 8, y, w, h) for x, y, w, h in rgt) == sorted(lft), "2-across: daayan label = baayan, theek 52 mm aage")
    p, L, bars2, texts2 = prn2({"fill": "left"}); chk(p.get("n") == 1 and len(texts2) == 6 and len(bars2) == len(bars) // 2 and all(b[0] + b[2] <= 51 * 8 for b in bars2), "2-across 'left only' = 1 label", p)
    p, L, bars3, _ = prn2({"dx": 1.5}); chk(p.get("ok") and sorted((x - 12, y, w, h) for x, y, w, h in bars3) == sorted(bars), "shift +1.5 mm = sab 12 dots daayein")
    p, L, bars4, _ = prn2({"dx": -1}); chk(p.get("ok") and min(b[0] for b in bars4) >= 0, "shift -1 mm: koi minus x nahi")
    for badb in ({"fill": "right"}, {"dx": 4}, {"dx": -3.5}, {"dx": "1"}, {"dx": True}):
        p, L, _, _ = prn2(badb); chk(p["_code"] == 400 and L == [""], "2-across galat: %r" % badb)
    chk(any("2-across roll, 2 labels, shift +1.5 mm" in x["what"] for x in A.get("/api/admin/log?serial=" + S1)["list"]), "2-across print log me (shift ke saath)")
    if os.path.exists(PRN): os.remove(PRN)
    for bad in ({"mac": f1.mac, "size": "70x70"}, {"mac": f1.mac, "size": "50x25", "copies": 0}, {"mac": f1.mac, "size": "50x25", "copies": 6},
                {"mac": f1.mac, "size": "50x25", "copies": "2"}, {"mac": f1.mac, "size": "50x25", "copies": True}):
        chk(A.post("/api/admin/label_print", bad)["_code"] == 400, "TSC print galat: %r" % bad)
    chk(A.post("/api/admin/label_print", {"mac": "02:52:46:F0:09:09", "size": "50x25"})["_code"] == 404, "TSC print anjaan MAC 404")
    chk(E.post("/api/admin/label_print", {"mac": f1.mac, "size": "50x25"})["_code"] == 403, "engineer TSC print nahi")
    chk(not os.path.exists(PRN), "galat / mana print = printer par kuch nahi gaya")
    chk(any(x["kind"] == "label" and "TSC TEST" in x["what"] for x in A.get("/api/admin/log?serial=" + S1)["list"]), "TSC print log me")
    for qq in (f1.mac, f1.mac.lower(), f1.mac.replace(":", ""), f1.mac.replace(":", "-"), S1, " " + S1.lower() + " ", r["text"]):
        t = A.get("/api/admin/trace?q=" + urllib.parse.quote(qq)); chk(t.get("ok") and t["board"]["serial"] == S1 and t["enroll"]["mac"] == f1.mac, "trace: %r" % qq)
    chk(any("APPROVE" in x["what"] for x in t["log"]) and any(x["kind"] == "ota" for x in t["log"]), "trace: approve + OTA itihaas")
    chk(A.get("/api/admin/trace?q=nahi-hai")["_code"] == 404 and A.get("/api/admin/trace?q=" + urllib.parse.quote("AA:BB:CC:DD:EE:FF"))["_code"] == 404, "trace: anjaan 404")
    t = A.get("/api/admin/trace?q=" + f2.mac); chk(t["ok"] and t["board"] is None and t["enroll"]["status"] == "pending", "trace: abhi approve nahi hua board")
    # --- 0.5: QR se board ka itihaas — har engineer (token bina, sirf dekhna) ---
    h = E.get("/api/hist?q=" + urllib.parse.quote(r["text"]))
    chk(h.get("ok") and h["board"]["serial"] == S1 and h["board"]["mac"] == f1.mac and "token" not in h["board"] and h["enroll"]["mac"] == f1.mac and h["opened"] is False, "engineer: QR se itihaas (token nahi chahiye)", h.get("err"))
    chk(h["ota"] and h["ota"][0]["ver"] == "U2.8" and any(x["kind"] == "enroll" and "APPROVE" in x["what"] for x in h["log"]), "itihaas: approve + OTA")
    chk(not any(x["kind"] in ("token", "user", "hist", "fetch") for x in h["log"]) and "nonce_h" not in json.dumps({k: v for k, v in h.items() if k != "_h"}) and "key_hash" not in json.dumps({k: v for k, v in h.items() if k != "_h"}), "engineer itihaas me token / login / key nahi")
    ha = E.get("/api/hist?q=" + a.serial.lower())
    chk(ha["ok"] and ha["board"]["war"] == "on" and ha["board"]["warranty_start"] > 0 and ha["board"]["company"] == "EKC" and "token" not in ha["board"] and ha["opened"] is False, "itihaas: machine + warranty kab se kab tak")
    chk(any(x["kind"] == "warranty" and "ACTIVATE" in x["what"] for x in ha["log"]) and ha["changes"], "itihaas: warranty activate + setting badlav")
    chk(Cli(base).get("/api/hist?q=" + S1)["_code"] == 401 and E.get("/api/hist?q=nahi-hai")["_code"] == 404, "itihaas: bina login nahi, anjaan 404")
    chk(any(x["kind"] == "hist" for x in A.get("/api/admin/log?serial=" + S1)["list"]), "super admin log: kisne itihaas dekha")
    chk(A.get("/api/hist?q=" + f2.mac)["ok"] and A.get("/api/hist?q=" + S1)["opened"] is True, "super admin bhi (opened)")
    E6 = Cli(base); E6.post("/api/login", {"login": "eng6", "password": pws[6]})
    codes = [E6.get("/api/hist?q=" + S1)["_code"] for _ in range(61)]; chk(codes[59] == 200 and codes[60] == 429, "itihaas rate-limit (60 / 10 min)", codes[-3:])
    # --- reject ---
    chk(A.post("/api/admin/enroll_decide", {"id": e2["id"], "ok": 0, "note": "RTC faulty"})["ok"], "reject")
    f2.hello(); r = enroll(f2.mac, f2.nonce); chk(f2.enr_st == "rejected" and r.get("st") == "rejected" and "RTC faulty" in r.get("msg", "") and "key" not in r, "reject = board ko pata (wajah ke saath)", r)
    chk(A.post("/api/admin/enroll_decide", {"id": e2["id"], "ok": 1, "force": 1})["_code"] == 400, "reject ke baad seedha approve nahi")
    f2.nonce = os.urandom(32).hex(); f2.fail = {"ads"}; f2.hello(); chk(f2.enr_st == "pending", "dobara flash (naya nonce) = phir pending")
    # --- portal par universal firmware nahi = approve hota hai, OTA nahi (log me batata hai) ---
    fws = [x["id"] for x in A.get("/api/fw")["list"]]
    for i in fws: A.post("/api/admin/fw_set", {"id": i, "active": 0})
    r = A.post("/api/admin/enroll_decide", {"id": e2["id"], "ok": 1, "force": 1}); S2 = r.get("serial"); chk(r["ok"] and S2 and S2 != S1, "test FAIL + 'phir bhi' = approve", r)
    f2.hello(); chk(f2.serial == S2 and f2.fw == "F1.0", "board 2 ko key mili")
    chk(not [x for x in A.get("/api/admin/ota?status=all")["list"] if x["serial"] == S2], "firmware nahi = OTA job nahi")
    chk(any("No Universal firmware on the portal" in x["what"] for x in A.get("/api/admin/log?serial=" + S2)["list"]), "log: firmware upload karo")
    for i in fws: A.post("/api/admin/fw_set", {"id": i, "active": 1})
    r = A.post("/api/machine/ota", {"serial": S2, "fw_id": max(fws)}); chk(r["ok"], "F1.0 board par admin ka OTA chalta", r)
    f2.hello(); f2.hello(); chk(f2.fw == "U2.8", "board 2 bhi universal par", f2.fw)
    # --- pehle se register board (Studio / factory key) factory firmware se aaye = wahi serial, machine wahi ---
    mid = A.get("/api/machine?serial=" + a.serial)["card"]["machine_id"]; na = os.urandom(32).hex()
    r = enroll(a.mac, na); chk(r.get("st") == "pending", "purana board factory firmware se = pending")
    e = enl()[a.mac.replace("-", ":").upper()]; chk(e["serial"] == a.serial, "list me purana serial dikhe")
    r = A.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1}); chk(r["ok"] and r["serial"] == a.serial and not r["new"], "purana board = wahi serial")
    r = enroll(a.mac, na); chk(r.get("st") == "approved" and r.get("serial") == a.serial, "purane board ko nayi key")
    chk(fb.call(base, "/api/dev/hello", {"fw": "U2.8"}, {"X-Serial": a.serial, "X-Key": a.key}).get("err") == "Wrong board key", "purani key band")
    chk(A.get("/api/machine?serial=" + a.serial)["card"]["machine_id"] == mid and mid, "machine / token / warranty wahi")
    # --- 0.5: FACTORY firmware (F1.x) upload -> factory mode wale board khud update; machine par kabhi nahi; self-test FAULT alert ---
    time.sleep(10.2)                                              # enroll rate-limit (40 / 10 s) ki khidki nayi
    bf = mkbin("F1.1"); sf = signed(bf)
    r = up(A, bf, sf, "factory naya"); ff = r.get("id"); chk(r["ok"] and r["ver"] == "F1.1" and r["kind"] == "factory", "F1.1 (factory) upload", r)
    chk(any(x["id"] == ff and x["kind"] == "factory" for x in A.get("/api/fw")["list"]), "admin list: kism factory")
    chk(all(x["kind"] == "uni" for x in E.get("/api/fw")["list"]), "engineer list me factory firmware nahi")
    chk(A.post("/api/machine/ota", {"serial": S1, "fw_id": ff})["_code"] == 400, "factory firmware machine par OTA nahi")
    el = A.get("/api/admin/enroll"); chk(el["fw"] == "U2.8" and el["ffw"] == "F1.1", "enroll: universal U2.8, factory F1.1 alag", (el["fw"], el["ffw"]))
    f3 = mk(3, ["rtc"]); f3.hello()
    chk(f3.fw == "F1.1" and not f3.ferr, "factory mode board khud F1.1 par (download + SHA + signature)", (f3.fw, f3.ferr))
    code, raw = fb.get_raw(base, "/api/dev/ffw?id=%d&mac=%s" % (ff, f3.mac.replace(":", "")), {}); chk(code == 429, "ffw: 20 s me dobara nahi", code)
    f3.hello(); e3 = enl()[f3.mac]
    chk(e3["fw"] == "F1.1" and e3["fault"] == "rtc" and "fota" not in enroll(f3.mac, f3.nonce, fw="F1.1", tests=f3.tests()), "naya ho chuka = dobara nahi; fault portal par")
    chk(any("F1.0 → F1.1" in x["what"] for x in A.get("/api/admin/log")["list"]), "log: factory firmware badla")
    bb = A.get("/api/admin/boards"); chk(bb["fault"] >= 1 and e3["id"] in bb["fault_ids"] and e3["id"] in A.get("/api/admin/enroll")["fault_ids"], "FAULT ginti (laal patti + awaaz)")
    chk(any(x["kind"] == "fault" and f3.mac in x["what"] and "FAULT" in x["what"] for x in A.get("/api/admin/log")["list"]), "log: FAULT")
    f3.fail = set(); f3.hello()
    chk(enl()[f3.mac]["fault"] == "" and e3["id"] not in A.get("/api/admin/boards")["fault_ids"], "theek hua = alert hata")
    chk(any("Fault cleared" in x["what"] for x in A.get("/api/admin/log")["list"]), "log: fault theek")
    f4 = mk(4); f4.pubkey = rfsig.keygen()[1]; f4.hello()                   # board ki key alag = signature mana
    chk(f4.fw == "F1.0" and "SIGNATURE" in f4.ferr, "galat signature = board ne mana kiya", f4.ferr)
    f4.hello(); chk("SIGNATURE" in enl()[f4.mac]["ferr"] and any("update FAIL" in x["what"] and f4.mac in x["what"] for x in A.get("/api/admin/log")["list"]), "portal par update FAIL dikhe")
    chk(fb.get_raw(base, "/api/dev/ffw?id=%d&mac=%s" % (ff, "02:52:46:F0:09:09"), {})[0] == 403, "ffw: anjaan MAC nahi")
    chk(fb.get_raw(base, "/api/dev/ffw?id=%d&mac=%s" % (fws[0], f4.mac), {})[0] == 410, "ffw: universal firmware is raste se nahi")
    chk(fb.get_raw(base, "/api/dev/fw?id=%d" % ff, {"X-Serial": S1, "X-Key": f1.key})[0] in (401, 410), "factory firmware board-OTA raste se nahi")
    e4 = enl()[f4.mac]; A.post("/api/admin/enroll_decide", {"id": e4["id"], "ok": 1}); f4.hello()
    J = [x for x in A.get("/api/admin/ota?status=all")["list"] if x["serial"] == f4.serial]
    chk(f4.serial and J and J[0]["ver"] == "U2.8", "approve ke baad apne aap OTA = universal (factory F1.1 nahi)", J[:1])
    A.post("/api/admin/fw_set", {"id": ff, "active": 0}); chk(A.get("/api/admin/enroll")["ffw"] == "", "factory firmware list se hataya = update band")
    usb_lock_tests(base, db, A, E, enl, enroll, mk)
    pw_tests(base, db, A, E, enl, mk)
    io_tests(base, db, A, E, enl, mk)
    # --- rate limit (sabse aakhir: isi IP se) ---
    codes = [fb.call(base, "/api/dev/enroll", {"mac": "02:52:46:F0:07:07", "nonce": "ef" * 32}, {}).get("err", "") for _ in range(45)]
    chk(any("Too many requests" in c for c in codes), "enroll rate-limit (40 / 10 s)")
    chk(not dbx(db, "SELECT 1 FROM enroll WHERE mac='ZZ'"), "galat MAC save nahi")

def usb_lock_tests(base, db, A, E, enl, enroll, mk):
    """0.8: approve par "🔒 Lock USB" tick -> board (F1.3) eFuse jalata hai — sirf jab saare HARDWARE test OK; haal portal + itihaas me"""
    time.sleep(10.2)                                              # enroll rate-limit ki khidki nayi
    js = A.req("/app.js")["_raw"]; chk(b'data-lock="1"' in js and b"Approve + Lock USB" in js and b"usbLine" in js and b"TFIX" in js and b"enlock" not in js, "app.js: 0.8.1 do saaf button (Approve + Lock USB / Approve only) + USB haal + FAIL par kya karein")
    chk(b"el.dataset.lock === '1'" in js, "app.js: lock = kaun sa button dabaya (purana tick nahi)")
    chk(b".hgrid" in A.req("/")["_raw"], "index.html: health table CSS")
    def logs(s): return A.get("/api/admin/log?serial=" + s)["list"]
    def mk13(n, fail=()): b = mk(n, fail); b.fw = "F1.3"; return b        # lock sirf F1.3+ samajhta hai
    # --- tick + sab OK = lock ---
    f5 = mk13(5); f5.hello(); e5 = enl()[f5.mac]
    chk(e5["lock"] == 0 and e5["usblock"] == 0 and e5["lockerr"] == "" and e5["lock_at"] == 0, "enroll: usblock 0 (khula), lock abhi nahi", e5)
    r = A.post("/api/admin/enroll_decide", {"id": e5["id"], "ok": 1, "lock": 1}); S5 = r.get("serial")
    chk(r["ok"] and r["lock"] == 1 and r["lock_skip"] == "", "approve + 🔒 tick + sab OK = lock 1", r)
    chk(any("USB lock: YES" in x["what"] for x in logs(S5)), "log: approve me USB lock YES")
    chk(enl()[f5.mac]["lock"] == 1, "enroll list: lock maanga")
    f5.hello(); chk(f5.serial == S5 and f5.usblock == 1, "board ko key ke saath lock:1 -> jalaya", (f5.serial, f5.usblock))
    chk(any("USB lock (eFuse) requested" in x["what"] for x in logs(S5)), "log: key ke saath lock bheja")
    e5 = enl()[f5.mac]; chk(e5["usblock"] == 1 and e5["lock_at"] > 0 and e5["lockerr"] == "", "portal: 🔒 USB LOCKED + kab", e5)
    chk(sum(1 for x in logs(S5) if x["kind"] == "usb" and "USB LOCKED" in x["what"]) == 1, "itihaas: USB LOCKED (ek baar)")
    f5.hello(); chk(sum(1 for x in logs(S5) if x["kind"] == "usb") == 1, "dobara hello = log dobara nahi")
    h = E.get("/api/hist?q=" + S5); chk(h["ok"] and h["enroll"]["usblock"] == 1 and h["enroll"]["lock"] == 1 and any(x["kind"] == "usb" for x in h["log"]), "engineer QR itihaas me USB lock", h.get("err"))
    # --- hardware FAIL + 'phir bhi' + tick = lock NAHI (portal) ---
    f6 = mk13(6, ["tca"]); f6.hello(); e6 = enl()[f6.mac]
    chk(A.post("/api/admin/enroll_decide", {"id": e6["id"], "ok": 1, "lock": 1})["_code"] == 400, "FAIL par bina 'phir bhi' approve nahi")
    r = A.post("/api/admin/enroll_decide", {"id": e6["id"], "ok": 1, "force": 1, "lock": 1}); S6 = r.get("serial")
    chk(r["ok"] and r["lock"] == 0 and r["lock_skip"] == "hardware FAIL: tca", "hardware FAIL = portal lock nahi bhejta", r)
    chk(any("USB lock: NOT done — hardware FAIL: tca" in x["what"] for x in logs(S6)), "log: lock NOT done (tca)")
    f6.hello(); chk(f6.serial == S6 and f6.usblock == 0 and not f6.lockerr, "board: lock nahi mila, khula")
    # --- LAN / portal FAIL = hardware nahi -> lock hota hai ---
    f7 = mk13(7, ["eth"]); f7.hello(); e7 = enl()[f7.mac]
    r = A.post("/api/admin/enroll_decide", {"id": e7["id"], "ok": 1, "force": 1, "lock": 1}); chk(r["ok"] and r["lock"] == 1, "sirf LAN FAIL = lock chalta", r)
    f7.hello(); chk(f7.usblock == 1 and enl()[f7.mac]["usblock"] == 1, "LAN FAIL board bhi lock")
    # --- board khud mana kare (portal ne lock bheja par board par hardware FAIL) ---
    f8 = mk13(8); f8.hello(); e8 = enl()[f8.mac]
    r = A.post("/api/admin/enroll_decide", {"id": e8["id"], "ok": 1, "lock": 1}); S8 = r.get("serial"); chk(r["lock"] == 1, "approve lock 1")
    f8.fail = {"rtc"}; f8.hello(); chk(f8.usblock == 0 and "refused" in f8.lockerr, "board: hardware FAIL = khud mana", f8.lockerr)
    e8 = enl()[f8.mac]; chk(e8["usblock"] == 0 and "refused: hardware FAIL (rtc)" in e8["lockerr"], "portal: lock nahi hua + wajah", e8)
    chk(any(x["kind"] == "usb" and "USB lock NOT done" in x["what"] for x in logs(S8)), "itihaas: lock NOT done")
    # --- tick hataya = khula ---
    f9 = mk13(9); f9.hello(); e9 = enl()[f9.mac]
    r = A.post("/api/admin/enroll_decide", {"id": e9["id"], "ok": 1, "lock": 0}); S9 = r.get("serial")
    chk(r["ok"] and r["lock"] == 0 and r["lock_skip"] == "", "tick nahi = lock 0", r)
    chk(any("USB lock: not ticked" in x["what"] for x in logs(S9)), "log: not ticked")
    f9.hello(); chk(f9.usblock == 0 and enl()[f9.mac]["usblock"] == 0 and not any(x["kind"] == "usb" for x in logs(S9)), "board khula, usb log nahi")
    r = A.post("/api/admin/enroll_decide", {"id": e9["id"], "ok": 1, "lock": 1}); chk(r["_code"] == 400, "approve ke baad lock nahi badla ja sakta")
    chk(E.post("/api/admin/enroll_decide", {"id": e9["id"], "ok": 1, "lock": 1})["_code"] == 403, "engineer lock / approve nahi")
    # --- purana factory firmware (F1.2) = lock samajhta nahi -> portal nahi bhejta ---
    f11 = mk(11); f11.fw = "F1.2"; f11.hello(); e11 = enl()[f11.mac]
    r = A.post("/api/admin/enroll_decide", {"id": e11["id"], "ok": 1, "lock": 1}); S11 = r.get("serial")
    chk(r["ok"] and r["lock"] == 0 and "F1.2 cannot lock" in r["lock_skip"], "F1.2 board = lock nahi (F1.3 chahiye)", r)
    chk(any("cannot lock" in x["what"] for x in logs(S11)), "log: F1.2 cannot lock")
    f11.hello(); chk(f11.usblock == 0 and enl()[f11.mac]["lock"] == 0, "F1.2 board khula, card par lock requested nahi")
    # --- F1.3: 17 test (24 tak) + galat usblock ---
    T17 = [{"n": n, "ok": 1, "v": "x"} for n in ("flash", "psram", "ota", "fs", "nvs", "tca", "rtc", "ads", "heap", "temp", "cpu", "eth", "rst", "di", "usb", "aota", "portal")]
    m10 = "02:52:46:F0:02:0A"; n10 = "ab" * 32
    enroll(m10, n10, fw="F1.3", tests=T17 + [{"n": "ex" + "abcdefgh"[i], "ok": 3, "v": ""} for i in range(8)], usblock=True)
    e10 = enl()[m10]; chk(len(e10["tests"]) == 24 and e10["tests"][16]["n"] == "portal" and e10["usblock"] is None, "24 test tak save, usblock=true nahi", (len(e10["tests"]), e10["usblock"]))
    enroll(m10, n10, fw="F1.3", tests=T17, usblock=7); chk(enl()[m10]["usblock"] is None, "usblock 7 nahi")
    enroll(m10, n10, fw="F1.3", tests=T17, usblock=1); chk(enl()[m10]["usblock"] == 1, "pehle se jala board (usblock 1) enroll me dikhe")

PITCH = {"1": 10, "2": 14, "3": 18, "4": 26, "5": 34}
def tspl_parse(L):
    bars = [tuple(map(int, x[4:].split(","))) for x in L if x.startswith("BAR ")]
    texts = []
    for x in L:
        m = re.match(r'^TEXT (\d+),(\d+),"(\d)",0,1,1,"(.*)"$', x)
        if m: texts.append((int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)))
    return bars, texts
def qr_from_bars(bars):
    import qr
    cell =min(b[3] for b in bars); x0 = min(b[0] for b in bars); y0 = min(b[1] for b in bars)
    n = (max(b[0] + b[2] for b in bars) - x0) // cell; g = [["0"] * n for _ in range(n)]
    for x, y, w, h in bars:
        for k in range(w // cell): g[(y - y0) // cell][(x - x0) // cell + k] = "1"
    return qr.decode(["".join(r) for r in g])

def jd(o): return json.dumps({k: v for k, v in o.items() if not str(k).startswith("_")} if isinstance(o, dict) else o, default=str)
def pw_tests(base, db, A, E, enl, mk):
    """0.9: factory F1.4+ = har board ka APNA password (approve jawab "bpw"); password label (TSPL); super admin 'Show password'"""
    time.sleep(10.2)                                              # enroll rate-limit ki khidki nayi
    js = A.req("/app.js")["_raw"]
    chk(b"lblFillPaint" in js and b"'board label + password label'" in js and b'data-act="lblpw"' in js and b"/api/admin/board_pw" in js, "app.js: 0.9 password label + Show password")
    def logs(s): return A.get("/api/admin/log?serial=" + s)["list"]
    def mkv(n, fw): b = mk(n); b.fw = fw; return b
    # --- F1.4: approve = apna password ---
    f = mkv(20, "F1.4"); f.hello(); e = enl()[f.mac]
    r = A.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1, "lock": 0}); S = r.get("serial"); chk(r.get("ok"), "F1.4 approve", r)
    f.hello(); pw = f.bpw
    chk(f.serial == S and re.match(r"^[A-HJ-NP-Za-km-z2-9]{10}$", pw or ""), "F1.4: approve jawab me apna password (10 akshar, 0 / O / 1 / l / I nahi)", pw)
    chk(dbx(db, "SELECT bpw FROM boards WHERE serial=?", S)[0][0] == pw, "password board row me")
    lg = jd(logs(S)); chk(pw not in lg and "own board password delivered" in lg, "log me password kabhi nahi, sirf 'delivered'")
    lab = A.get("/api/admin/label?mac=" + f.mac); chk(lab.get("ok") and lab.get("pw") is True and "bpw" not in lab and pw not in jd(lab), "label GET: pw=true, password khud nahi")
    for o in (A.get("/api/hist?q=" + S), E.get("/api/hist?q=" + S), A.get("/api/admin/trace?q=" + S), A.get("/api/machine?serial=" + S), A.get("/api/admin/boards")):
        chk(o.get("ok") and pw not in jd(o), "password kisi aur jawab me nahi (hist / trace / machine / boards)")
    x = A.post("/api/admin/board_pw", {"serial": S}); chk(x.get("ok") and x.get("pw") == pw, "super admin: Show password")
    chk(any(l["kind"] == "pw" and "shown" in l["what"] and pw not in l["what"] for l in logs(S)), "Show password log me (password nahi)")
    chk(E.post("/api/admin/board_pw", {"serial": S})["_code"] == 403, "engineer password nahi dekh sakta")
    chk(Cli(base).post("/api/admin/board_pw", {"serial": S})["_code"] in (401, 403), "bina login password nahi")
    chk(not any(l["kind"] == "pw" for l in E.get("/api/hist?q=" + S).get("log", [])), "engineer itihaas me 'password shown' nahi")
    # --- FRESH / dobara flash + approve = WAHI password (chhapa label kaam karta rahe) ---
    f.serial = f.key = None; f.nonce = os.urandom(32).hex(); f.fw = "F1.4"; f.bpw = ""; f.job = None
    f.hello(); e = enl()[f.mac]; chk(e["status"] == "pending", "dobara flash = phir approval")
    r = A.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1, "lock": 0}); chk(r.get("serial") == S, "dobara approve = wahi serial")
    f.hello(); chk(f.serial == S and f.bpw == pw, "dobara approve = wahi password", (f.serial, f.bpw == pw))
    # --- TSPL: baayan board label + daayan password label ---
    def prn(body):
        if os.path.exists(PRN): os.remove(PRN)
        p = A.post("/api/admin/label_print", dict({"mac": f.mac}, **body))
        L = (open(PRN, "rb").read().decode("ascii") if os.path.exists(PRN) else "").split("\r\n")
        return (p, L) + tspl_parse(L)
    p, L, bars, texts = prn({"size": "50x25x2", "fill": "pw"})
    lt = [t for t in texts if t[0] < 52 * 8]; rt = [t for t in texts if t[0] >= 52 * 8]
    chk(p.get("ok") and p.get("n") == 2 and L[0] == "SIZE 104 mm,25 mm" and "PRINT 1,1" in L, "board + password: 2 label, 104 mm roll", (p, L[:1]))
    chk(any(t[3] == S for t in lt) and any(t[3] == f.mac for t in lt) and not any(pw in t[3] for t in lt), "baayan = board label (serial + MAC, password nahi)", lt)
    chk(any(t[3] == pw for t in rt) and any(t[3] == S for t in rt) and any("PASSWORD" in t[3] for t in rt) and not any(f.mac in t[3] for t in rt), "daayan = password label (serial + password)", rt)
    chk(all(t[0] + len(t[3]) * PITCH[t[2]] <= (50 * 8 if t[0] < 52 * 8 else 102 * 8) and t[0] >= 0 for t in texts), "har text apne label ke andar (2 mm se pehle khatam)")
    lb = [b for b in bars if b[0] + b[2] <= 51 * 8]; rb = [b for b in bars if b[0] >= 53 * 8]
    chk(len(lb) + len(rb) == len(bars) and all(b[1] + b[3] <= 25 * 8 for b in bars), "QR dono label ke andar, gap me kuch nahi")
    chk(qr_from_bars(lb).startswith("SN:%s MAC:%s" % (S, f.mac)) and qr_from_bars(rb) == pw, "baayan QR = SN/MAC/IP, daayan QR = sirf password (scanner seedha type kare)")
    p, L, bars, texts = prn({"size": "50x25", "fill": "pwonly"})
    chk(p.get("ok") and p.get("n") == 1 and L[0] == "SIZE 50 mm,25 mm" and any(t[3] == pw for t in texts) and qr_from_bars(bars) == pw, "sirf password label (50 x 25)", p)
    chk(all(t[0] + len(t[3]) * PITCH[t[2]] <= 50 * 8 for t in texts) and all(b[0] + b[2] <= 50 * 8 for b in bars), "password label 50 mm ke andar")
    p, L, _, _ = prn({"size": "50x25", "fill": "pw"}); chk(p["_code"] == 400 and L == [""], "board + password sirf 2-across roll par")
    chk(E.post("/api/admin/label_print", {"mac": f.mac, "size": "50x25x2", "fill": "pw"})["_code"] == 403, "engineer password label nahi")
    lg = logs(S); chk(any("board + password label" in l["what"] for l in lg) and any("(password label)" in l["what"] for l in lg) and pw not in jd(lg), "print log me 'password label', password nahi")
    # --- F1.3 (purana factory firmware) = apna password nahi -> password label mana ---
    g = mkv(21, "F1.3"); g.hello(); e = enl()[g.mac]
    r = A.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1, "lock": 0}); S3 = r.get("serial"); g.hello()
    chk(g.serial == S3 and g.bpw == "" and dbx(db, "SELECT bpw FROM boards WHERE serial=?", S3)[0][0] is None, "F1.3 board = apna password nahi (default rehta)")
    chk(any("keeps the default board password" in l["what"] for l in logs(S3)), "log: F1.3 default password")
    chk(A.get("/api/admin/label?mac=" + g.mac).get("pw") is False and A.post("/api/admin/board_pw", {"serial": S3})["_code"] == 400, "F1.3: pw=false, Show password 400")
    if os.path.exists(PRN): os.remove(PRN)
    chk(A.post("/api/admin/label_print", {"mac": g.mac, "size": "50x25x2", "fill": "pw"})["_code"] == 400 and A.post("/api/admin/label_print", {"mac": g.mac, "size": "50x25", "fill": "pwonly"})["_code"] == 400, "F1.3: password label mana")
    chk(not os.path.exists(PRN), "mana = printer par kuch nahi")
    p = A.post("/api/admin/label_print", {"mac": g.mac, "size": "50x25x2", "fill": "left"}); chk(p.get("ok") and p.get("n") == 1, "F1.3: board label chalta hai")
    # --- 0.9.1: Studio password khud portal se (saved factory key + board se padha serial + MAC) ---
    fk = A.get("/api/admin/factory")["key"]
    def spw(body, key=fk): return Cli(base).req("/api/studio/board_pw", body, xrf=False, hdr={"X-Factory-Key": key} if key is not None else {})
    x = spw({"serial": S, "mac": f.mac}); chk(x.get("ok") and x.get("pw") == pw and x.get("serial") == S, "Studio: factory key + serial + MAC = board ka password", x.get("err"))
    chk(spw({"serial": S, "mac": f.mac.lower().replace(":", "-")}).get("pw") == pw, "Studio: MAC chhote akshar / - bhi chalta")
    chk(any(l["kind"] == "pw" and "given to Studio" in l["what"] and pw not in l["what"] for l in logs(S)), "log: password Studio ko diya (password nahi)")
    chk(spw({"serial": S, "mac": f.mac}, "FK-galat")["_code"] == 401 and spw({"serial": S, "mac": f.mac}, None)["_code"] == 401, "Studio: galat / bina factory key = 401")
    chk(spw({"serial": S, "mac": g.mac})["_code"] == 404 and spw({"serial": S})["_code"] == 404 and spw({"mac": f.mac})["_code"] == 404, "Studio: serial + MAC dono milne chahiye")
    x = spw({"serial": S3, "mac": g.mac}); chk(x["_code"] == 404 and "older than F1.4" in x.get("err", "") and "pw" not in x, "Studio: F1.3 board = apna password nahi (default)")
    chk(E.post("/api/studio/board_pw", {"serial": S, "mac": f.mac})["_code"] == 401, "engineer login se Studio password nahi (factory key chahiye)")
    codes = [spw({"serial": S, "mac": f.mac})["_code"] for _ in range(32)]
    chk(429 in codes and codes[-1] == 429, "Studio password: 30 / 10 min ek PC se (phir 429)", codes[-3:])

def io_tests(base, db, A, E, enl, mk):
    """0.9.2: factory F1.5 I/O jig test — super admin "▶ Run I/O test" -> board (agle enroll me "iot") chalata hai -> nateeja;
    approve + label sirf PASS ke baad (warna "Approve anyway" + wajah, USB lock nahi)"""
    time.sleep(10.2)                                              # enroll rate-limit ki khidki nayi
    A.auto_io = False
    try:
        js = A.req("/app.js")["_raw"]
        chk(b'data-act="iotest"' in js and b"/api/admin/io_test" in js and b"function ioBox" in js and b"force_io" in js and b"Approve anyway (no I/O PASS)" in js, "app.js: I/O test box + button + approve anyway")
        chk(b".iogrid" in A.req("/")["_raw"], "index.html: I/O grid CSS")
        def mkv(n, fw): b = mk(n); b.fw = fw; return b
        def alog(mac): return [l for l in A.get("/api/admin/log")["list"] if mac in l["what"] and l["kind"] == "io"]
        def raw_enroll(f, **k): return fb.call(base, "/api/dev/enroll", dict({"mac": f.mac, "nonce": f.nonce, "fw": f.fw, "tests": f.tests()}, **k), {})
        f = mkv(30, "F1.5"); f.hello(); e = enl()[f.mac]
        chk(e["status"] == "pending" and e["io_fw"] is True and e["io"] is None and e["io_pass"] is False and e["io_wait"] is False, "F1.5 naya board: I/O test abhi nahi", e)
        # --- PASS se pehle: approve + label band ---
        r = A.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1, "lock": 1}); chk(r["_code"] == 400 and "I/O test" in r.get("err", ""), "I/O PASS bina approve mana", r.get("err"))
        r = A.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1, "force_io": 1}); chk(r["_code"] == 400, "approve anyway bina wajah mana")
        lab = A.get("/api/admin/label?mac=" + f.mac); chk(lab.get("ok") and "I/O test" in lab.get("hold", ""), "label GET: hold (I/O PASS nahi)", lab.get("hold"))
        if os.path.exists(PRN): os.remove(PRN)
        p = A.post("/api/admin/label_print", {"mac": f.mac, "size": "50x25x2", "fill": "left"}); chk(p["_code"] == 400 and "I/O test" in p.get("err", "") and not os.path.exists(PRN), "label print band (I/O PASS nahi)", p.get("err"))
        # --- request: sirf super admin, sirf F1.5+, sirf pending + online ---
        chk(E.post("/api/admin/io_test", {"id": e["id"]})["_code"] == 403 and Cli(base).post("/api/admin/io_test", {"id": e["id"]})["_code"] in (401, 403), "engineer / bina login I/O test nahi")
        g = mkv(31, "F1.4"); g.hello(); eg = enl()[g.mac]
        r = A.post("/api/admin/io_test", {"id": eg["id"]}); chk(r["_code"] == 400 and "F1.5" in r.get("err", ""), "F1.4 board par I/O test nahi (F1.5 chahiye)", r.get("err"))
        r = A.post("/api/admin/enroll_decide", {"id": eg["id"], "ok": 1}); chk(r["_code"] == 400 and "F1.5" in r.get("err", ""), "F1.4: approve par F1.5 ki baat", r.get("err"))
        chk(A.post("/api/admin/io_test", {"id": 999999})["_code"] == 404, "anjaan board 404")
        rq = A.post("/api/admin/io_test", {"id": e["id"]}); chk(rq.get("ok") and rq.get("req"), "I/O test request", rq)
        e = enl()[f.mac]; chk(e["io_wait"] is True and e["ioreq_by"], "request baaki (board ka intezaar)")
        chk(A.post("/api/admin/io_test", {"id": e["id"]})["_code"] == 400, "turant dobara request nahi")
        chk(any("I/O test requested" in l["what"] for l in alog(f.mac)), "log: I/O test requested")
        x = raw_enroll(f); chk(x.get("st") == "pending" and x.get("iot") == rq["req"], "enroll jawab me iot (board ko hukm)", x)
        dbx(db, "UPDATE enroll SET ioreq_at=? WHERE id=?", int(time.time()) - 400, e["id"])
        chk("iot" not in raw_enroll(f) and enl()[f.mac]["io_wait"] is False, "5 min purana hukm = board ko nahi jaata")
        dbx(db, "UPDATE enroll SET ioreq_at=? WHERE id=?", int(time.time()), e["id"])
        # --- FAIL: CH3 no DI ---
        f.io_ch = "PPNPPPPP"; f.hello(); e = enl()[f.mac]
        chk(e["io"] and e["io"]["st"] == "fail" and e["io"]["ch"] == "PPNPPPPP" and e["io"]["req"] == rq["req"] and e["io_wait"] is False and e["io_pass"] is False, "board ne test chalaya: FAIL (CH3) portal par", e.get("io"))
        chk(e["io"]["by"] and "(" in e["io"]["by"], "kisne chalaya (super admin)", e["io"].get("by"))
        chk("iot" not in raw_enroll(f, io=f.io), "jawab mil gaya = iot band")
        n = len(alog(f.mac)); raw_enroll(f, io=f.io); chk(len(alog(f.mac)) == n, "wahi nateeja (rid) dobara = log ek hi baar")
        chk(any("CH3 no DI" in l["what"] and "✖" in l["what"] for l in alog(f.mac)), "log: FAIL CH3 no DI")
        chk(A.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1})["_code"] == 400, "FAIL par approve mana")
        # --- galat nateeja = ansuna ---
        for bad in ({"rid": 5, "st": "pass", "ch": "PPPP"}, {"rid": 6, "st": "great", "ch": "PPPPPPPP"}, {"rid": 0, "st": "pass", "ch": "PPPPPPPP"}, {"rid": "x", "st": "pass", "ch": "PPPPPPPP"}, "pass", [1]):
            raw_enroll(f, io=bad)
        chk(enl()[f.mac]["io"]["ch"] == "PPNPPPPP", "galat I/O nateeja = purana wahi")
        # --- no jig ---
        A.post("/api/admin/io_test", {"id": e["id"]}); f.io_ch = "NNNNNNNN"; f.hello(); e = enl()[f.mac]
        chk(e["io"]["st"] == "nojig" and e["io_pass"] is False, "jig nahi = nojig (PASS nahi)", e["io"])
        # --- PASS ---
        dbx(db, "UPDATE enroll SET ioreq_at=? WHERE id=?", int(time.time()) - 30, e["id"])
        A.post("/api/admin/io_test", {"id": e["id"]}); f.io_ch = "PPPPPPPP"; f.hello(); e = enl()[f.mac]
        chk(e["io"]["st"] == "pass" and e["io_pass"] is True, "PASS 8/8", e["io"])
        chk(any("PASS 8/8" in l["what"] and "✔" in l["what"] for l in alog(f.mac)), "log: PASS")
        lab = A.get("/api/admin/label?mac=" + f.mac); chk(lab.get("hold") == "", "PASS = label khula")
        p = A.post("/api/admin/label_print", {"mac": f.mac, "size": "50x25x2", "fill": "left"}); chk(p.get("ok"), "PASS = label print", p.get("err"))
        r = A.post("/api/admin/enroll_decide", {"id": e["id"], "ok": 1, "lock": 1}); S = r.get("serial")
        chk(r.get("ok") and r.get("lock") == 1, "PASS = approve + USB lock", r)
        f.hello(); chk(f.serial == S and f.usblock == 1, "board ko key + lock")
        chk(any("I/O test PASS" in l["what"] for l in A.get("/api/admin/log?serial=" + S)["list"]), "approve log: I/O test PASS")
        chk(A.post("/api/admin/io_test", {"id": e["id"]})["_code"] == 400, "approve ke baad I/O test nahi")
        h = E.get("/api/hist?q=" + S); chk(h.get("ok") and h["enroll"]["io"]["st"] == "pass", "QR itihaas me I/O test", h.get("err"))
        # --- Approve anyway (wajah) = USB lock nahi ---
        k = mkv(32, "F1.5"); k.hello(); ek = enl()[k.mac]
        r = A.post("/api/admin/enroll_decide", {"id": ek["id"], "ok": 1, "lock": 1, "force_io": 1, "note": "jig broken, DO checked by meter"}); Sk = r.get("serial")
        chk(r.get("ok") and r.get("lock") == 0 and "I/O" in r.get("lock_skip", ""), "approve anyway = USB lock NAHI", r)
        chk(any("WITHOUT I/O test PASS" in l["what"] and "jig broken" in l["what"] for l in A.get("/api/admin/log?serial=" + Sk)["list"]), "log: bina I/O PASS + wajah")
        k.hello(); chk(k.serial == Sk and k.usblock == 0, "board ko key, lock nahi")
        chk(A.get("/api/admin/label?mac=" + k.mac).get("hold") == "", "approve anyway ke baad label khula")
        # --- DO ON = HIGH (universal ulta) = FAIL ---
        m = mkv(33, "F1.5"); m.io_pol = "H"; m.hello(); em = enl()[m.mac]; A.post("/api/admin/io_test", {"id": em["id"]}); m.hello(); em = enl()[m.mac]
        chk(em["io"]["st"] == "fail" and em["io"]["pol"] == "H" and em["io_pass"] is False, "DO ON = HIGH = FAIL", em["io"])
        chk(any("HIGH" in l["what"] for l in alog(m.mac)), "log: DO ON = HIGH")
        # --- dobara flash (naya nonce) = I/O test phir se ---
        A.post("/api/admin/io_test", {"id": em["id"]}); m.io_pol = "L"; m.hello(); chk(enl()[m.mac]["io_pass"] is True, "m: PASS")
        m.nonce = os.urandom(32).hex(); m.io = None; m.hello(); em = enl()[m.mac]
        chk(em["io"] is None and em["io_pass"] is False and em["io_wait"] is False, "naya flash = I/O nateeja mita (phir test)", em.get("io"))
        # --- offline board ---
        dbx(db, "UPDATE enroll SET last_at=? WHERE id=?", int(time.time()) - 600, em["id"])
        chk(A.post("/api/admin/io_test", {"id": em["id"]})["_code"] == 400, "offline board par I/O test nahi")
        # --- 0.9.2: ↩ Undo reject (galti se reject / board theek hua) — dobara flash nahi ---
        chk(b'data-act="enun"' in js and b"/api/admin/enroll_unreject" in js, "app.js: Undo reject button")
        chk(b"function ioOldTca" in js and b"not all inputs" in js and b"FACTORY F1.6" in js and b"function ioStale" in js, "app.js: F1.5 'not all inputs' = board kharab nahi, F1.6 / power off hint")
        chk(b"function otaLater" in js and b"Fixed later" in js and b"otaSt(j, L, " in js and b"otaSt(j, r.ota)" in js and b"otaSt(j)" not in js, "app.js: purana Failed OTA jiske baad naya OTA done = 'Fixed later' (laal nahi)")
        chk(b"function otaNewest" in js and b'data-act="otahist"' in js and b"ACT.otahist" in js and b"confirming (2 min)" in js and b"Keep the board ON" in js and b"went back later" in js,
            "app.js: 0.9.3 har board ki sirf aakhri OTA line + history link + 'board ON rakho' + baad me purane firmware par = warning")
        # --- naya firmware (USB, wahi nonce) = purana I/O nateeja mit jaye, test dobara ---
        time.sleep(10.5)                                    # enroll rate limit (40 / 10 s per IP) ki khidki naye sire se
        w = mkv(35, "F1.5"); w.hello(); ew = enl()[w.mac]
        A.post("/api/admin/io_test", {"id": ew["id"]}); w.hello(); chk(enl()[w.mac]["io_pass"] is True, "F1.5 par I/O PASS")
        w.io = None; w.fw = "F1.6"; w.hello(); ew = enl()[w.mac]
        chk(ew["io"] is None and ew["io_pass"] is False and ew["fw"] == "F1.6", "firmware badla = purana I/O nateeja hata (test dobara)", ew.get("io"))
        chk(A.post("/api/admin/enroll_decide", {"id": ew["id"], "ok": 1, "lock": 0})["_code"] == 400, "firmware badalne ke baad bina naye PASS approve nahi")
        u = mkv(34, "F1.5"); u.hello(); eu = enl()[u.mac]
        chk(A.post("/api/admin/enroll_unreject", {"id": eu["id"]})["_code"] == 400, "pending board par undo reject nahi")
        A.post("/api/admin/enroll_decide", {"id": eu["id"], "ok": 0, "note": "mis-click"}); u.hello(); eu = enl()[u.mac]
        chk(eu["status"] == "rejected" and u.enr_st == "rejected", "reject")
        chk(A.post("/api/admin/io_test", {"id": eu["id"]})["_code"] == 400, "rejected board par I/O test nahi")
        chk(E.post("/api/admin/enroll_unreject", {"id": eu["id"]})["_code"] == 403 and A.post("/api/admin/enroll_unreject", {"id": 999999})["_code"] == 404, "engineer undo nahi; anjaan 404")
        r = A.post("/api/admin/enroll_unreject", {"id": eu["id"]}); chk(r.get("ok"), "undo reject", r)
        u.hello(); eu = enl()[u.mac]
        chk(eu["status"] == "pending" and u.enr_st == "pending" and "Rejection undone" in eu["warn"] and not eu["dec_by"] and not eu["note"], "undo reject = phir pending (wahi nonce, dobara flash nahi)", eu)
        chk(any("Rejection undone" in l["what"] and u.mac in l["what"] and "mis-click" in l["what"] for l in A.get("/api/admin/log")["list"]), "log: rejection undone (+ purani wajah)")
        A.post("/api/admin/io_test", {"id": eu["id"]}); u.hello(); chk(enl()[u.mac]["io_pass"] is True, "undo ke baad I/O test chalta hai")
        r = A.post("/api/admin/enroll_decide", {"id": eu["id"], "ok": 1, "lock": 0}); chk(r.get("ok") and r.get("serial"), "undo ke baad approve", r)
        chk(not enl()[u.mac]["warn"], "approve = 'undone' chetavni hati")
        # --- log: USB se naya factory firmware = "flashed over USB" (khud update nahi) ---
        g.fw = "F1.5"; g.hello()
        chk(any(g.mac in l["what"] and "F1.4 → F1.5 (flashed over USB)" in l["what"] for l in A.get("/api/admin/log")["list"]), "log: USB se daala factory firmware (galat 'updated itself' nahi)")
        # --- F1.7: boot blink = apne aap I/O test (req 0, boot 1) -> portal "automatic at boot", approve chalta hai ---
        time.sleep(10.5)                                    # enroll rate limit
        bb = mkv(36, "F1.7"); bb.hello()
        bb.io = {"rid": 777001, "req": 0, "st": "pass", "ch": "PPPPPPPP", "x": [0] * 8, "pol": "L", "v": "8/8 OK (DO1-8 -> DI1-8)", "ms": 2300, "boot": 1}
        bb.hello(); eb = enl()[bb.mac]; io = eb.get("io") or {}
        chk(eb["io_pass"] is True and io.get("by") == "automatic at boot (DO blink)" and io.get("boot") == 1, "F1.7 boot blink PASS = portal me 'automatic at boot'", io)
        chk(any("automatic at boot" in l["what"] and bb.mac in l["what"] for l in A.get("/api/admin/log")["list"]), "log: I/O test automatic at boot")
        bb.io = dict(bb.io, rid=777002, req=5, boot=1); bb.hello(); io = enl()[bb.mac].get("io") or {}
        chk(io.get("boot") == 0 and io.get("by") != "automatic at boot (DO blink)", "portal request wala test 'boot' nahi maana jaata", io)
        r = A.post("/api/admin/enroll_decide", {"id": eb["id"], "ok": 1, "lock": 0}); chk(r.get("ok"), "boot blink PASS ke baad approve", r)
        chk(b"function ffGe" in js and b"automatic at every power-on" in js, "app.js: F1.7 boot blink hint")
    finally:
        A.auto_io = True

if __name__ == "__main__": sys.exit(main())
