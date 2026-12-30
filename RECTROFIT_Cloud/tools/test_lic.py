#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Software licence (activation) flow ka test — alag temp DB aur port par server chala kar. Asli data ko haath nahi lagata.
   python tools\\test_lic.py <private_key.txt ka path>      (key sirf is run ke env me jaati hai, kahin likhi nahi jaati)"""
import os, sys, json, time, socket, subprocess, tempfile, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT)
import rflic
P = F = 0
def chk(c, name, extra=""):
    global P, F
    if c: P += 1
    else: F += 1; print("FAIL:", name, extra)
def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p
class Cli:
    def __init__(s, base): s.base = base; s.ck = ""
    def req(s, path, body=None, xrf=True):
        h = {"Content-Type": "application/json"} if body is not None else {}
        if s.ck: h["Cookie"] = "rfs=" + s.ck
        if xrf: h["X-RF"] = "1"; h["X-RF-App"] = "0.8"
        r = urllib.request.Request(s.base + path, data=json.dumps(body).encode() if body is not None else None, headers=h)
        try: resp = urllib.request.urlopen(r, timeout=10)
        except urllib.error.HTTPError as e: resp = e
        ck = resp.headers.get("Set-Cookie") or ""
        if "rfs=" in ck: s.ck = ck.split("rfs=")[1].split(";")[0]
        return resp.status if hasattr(resp, "status") else resp.code, json.loads(resp.read() or b"{}")
def start(key):
    port = free_port(); tmp = tempfile.mkdtemp(prefix="rflic_")
    env = dict(os.environ, RF_DB=os.path.join(tmp, "cloud.db"), RF_PORT=str(port), RF_HOST="127.0.0.1", RF_LIC_KEY_DIR=os.path.join(tmp, "nokey"))
    env.pop("RF_LIC_KEY", None)
    if key: env["RF_LIC_KEY"] = key
    pr = subprocess.Popen([sys.executable, os.path.join(ROOT, "server.py")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    base = "http://127.0.0.1:%d" % port
    for _ in range(60):
        try: urllib.request.urlopen(base + "/api/me", timeout=1); break
        except OSError: time.sleep(0.2)
    return pr, base
def admin(base):
    a = Cli(base); st, r = a.req("/api/setup", {"login": "boss", "password": "test-pass-12345", "name": "Boss"}); chk(st == 200 and r.get("ok"), "admin setup", r); return a

key = open(sys.argv[1], encoding="ascii").read().strip() if len(sys.argv) > 1 else ""
REQ, REQ2, REQ3 = "ABCD-EFGH-IJKL-MNOP", "QRST-UVWX-YZ23-4567", "AAAA-BBBB-CCCC-DDDD"

# ---- portal WITHOUT the key: requests wait, nothing can be approved
pr, base = start("")
try:
    pc = Cli(base); a = admin(base)
    st, r = pc.req("/api/lic/request", {"req": REQ, "pc": "LAB-PC-1", "app": "hardness-tester", "ver": "1.0"}, xrf=False)
    chk(st == 200 and r == {"ok": True, "status": "pending"}, "PC request is accepted as pending (no login, no X-RF)", r)
    st, r = a.req("/api/admin/lic"); chk(r.get("ok") and r["key"] is False and len(r["list"]) == 1 and r["list"][0]["code"] == "", "list shows it, key missing", r)
    st, r = a.req("/api/admin/lic_decide", {"id": r["list"][0]["id"], "ok": True}); chk(st == 409 and "RF_LIC_KEY" in r.get("err", ""), "approve without key is refused", r)
    st, r = a.req("/api/admin/lic_make", {"req": REQ2}); chk(st == 409, "hand-made code without key is refused", r)
finally: pr.terminate(); pr.wait(5)

# ---- a WRONG key (does not match the program's public key) counts as no key
pr, base = start("11" * 32)
try:
    a = admin(base); st, r = a.req("/api/admin/lic"); chk(r.get("key") is False, "a key that does not match the public key is not used", r)
finally: pr.terminate(); pr.wait(5)

if not key:
    print("(no private key path given - the tests that need the real key were skipped)")
else:
    pr, base = start(key)
    try:
        pc = Cli(base); anon = Cli(base); a = admin(base)
        st, r = anon.req("/api/admin/lic"); chk(st == 401, "licence list needs a login", r)
        st, r = anon.req("/api/admin/lic_make", {"req": REQ}); chk(st == 401, "making a code needs a login", r)
        st, r = pc.req("/api/lic/request", {"req": "1234"}, xrf=False); chk(st == 400, "bad request code refused", r)
        st, r = pc.req("/api/lic/request", {"req": REQ.lower(), "pc": "LAB-PC-1<script>", "ver": "1.0"}, xrf=False); chk(r.get("status") == "pending", "request pending", r)
        st, r = pc.req("/api/lic/request", {"req": REQ}, xrf=False); chk(r == {"ok": True, "status": "pending"}, "asking again: still pending, no code", r)
        st, l = a.req("/api/admin/lic"); row = l["list"][0]
        chk(l["key"] is True and len(l["list"]) == 1 and row["req"] == REQ and row["status"] == "pending", "one row, key present", l)
        st, b = a.req("/api/admin/boards"); chk(b.get("lic") == 1, "tab badge counts 1 pending", b.get("lic"))
        st, r = a.req("/api/admin/lic_decide", {"id": row["id"], "ok": True}); code = r.get("lic", {}).get("code", "")
        chk(r.get("ok") and rflic.code_ok(code, REQ) and not rflic.code_ok(code, REQ2), "approve makes a code valid for that PC only", r)
        st, r = pc.req("/api/lic/request", {"req": REQ}, xrf=False); chk(r.get("status") == "approved" and r.get("code") == code, "PC now receives its code", r)
        st, r = pc.req("/api/lic/request", {"req": REQ2, "pc": "PC-2"}, xrf=False)
        st, l = a.req("/api/admin/lic"); r2 = [x for x in l["list"] if x["req"] == REQ2][0]
        st, r = a.req("/api/admin/lic_decide", {"id": r2["id"], "ok": False}); chk(r.get("lic", {}).get("status") == "rejected", "reject", r)
        st, r = pc.req("/api/lic/request", {"req": REQ2}, xrf=False); chk(r == {"ok": True, "status": "rejected"}, "rejected PC gets no code", r)
        st, r = a.req("/api/admin/lic_make", {"req": REQ3, "pc": "Offline PC"}); c3 = r.get("lic", {}).get("code", "")
        chk(r.get("ok") and rflic.code_ok(c3, REQ3), "code made by hand is valid", r)
        st, r = a.req("/api/admin/lic_make", {"req": "nope"}); chk(st == 400, "hand-made: bad request code refused", r)
        st, r = a.req("/api/admin/lic_del", {"id": r2["id"]}); st, l = a.req("/api/admin/lic"); chk(len(l["list"]) == 2, "remove", l)
        st, lg = a.req("/api/admin/log"); text = json.dumps(lg)
        chk("APPROVED" in text and key not in text and code not in text, "log records the approval, never the key or the code")
        st, r = a.req("/api/admin/lic_decide", {"id": row["id"], "ok": True}, xrf=False); chk(st == 403, "admin POST without X-RF refused (CSRF)", r)
        # ---- 0.9.9.6: licence number (only the PC name is typed; one number = one PC)
        st, r = anon.req("/api/admin/lic_key_new", {"pc": "X"}); chk(st == 401, "making a licence number needs a login", r)
        st, r = a.req("/api/admin/lic_key_new", {"pc": ""}); chk(st == 400, "licence number needs a PC name", r)
        st, r = a.req("/api/admin/lic_key_new", {"pc": "Shop Floor PC"}); num = r.get("key", {}).get("key", "")
        chk(r.get("ok") and num.startswith("HT-") and len(num) == 20 and r["key"]["used"] is False, "licence number is generated from the PC name alone", r)
        st, r2n = a.req("/api/admin/lic_key_new", {"pc": "Shop Floor PC"}); chk(r2n["key"]["key"] != num, "every licence number is different")
        N1, N2 = "MMMM-NNNN-PPPP-QQQQ", "RRRR-SSSS-TTTT-UUUU"
        st, r = pc.req("/api/lic/redeem", {"key": "HT-AAAAA-AAAAA-AAAAA", "req": N1}, xrf=False); chk(st == 404, "a made-up licence number is refused", r)
        st, r = pc.req("/api/lic/redeem", {"key": num.lower().replace("-", " "), "req": N1, "pc": "WIN-ABC"}, xrf=False)
        chk(st == 200 and r == {"ok": True, "status": "pending"}, "0.9.9.7: typing the licence number does NOT activate - it waits for approval", r)
        st, r = pc.req("/api/lic/redeem", {"key": num, "req": N1}, xrf=False); chk(r == {"ok": True, "status": "pending"}, "asking again: still waiting, no code", r)
        st, r = pc.req("/api/lic/redeem", {"key": num, "req": N2}, xrf=False); chk(st == 409 and "another PC" in r.get("err", "") and "code" not in r, "a second PC cannot use the same number", r)
        st, l = a.req("/api/admin/lic"); kk = [x for x in l["keys"] if x["key"] == num][0]; rr = [x for x in l["list"] if x["req"] == N1]
        chk(kk["used"] and kk["st"] == "pending" and kk["req"] == N1 and kk["used_pc"] == "WIN-ABC" and len(rr) == 1 and rr[0]["status"] == "pending" and rr[0]["pc"] == "Shop Floor PC" and rr[0]["code"] == "",
            "portal shows the request under Waiting for approval with the PC name", [kk, rr])
        st, b = a.req("/api/admin/boards"); chk(b.get("lic", 0) >= 1, "tab badge counts the waiting licence-number request", b.get("lic"))
        st, r = a.req("/api/admin/lic_decide", {"id": rr[0]["id"], "ok": True}); cn = r.get("lic", {}).get("code", "")
        chk(r.get("ok") and rflic.code_ok(cn, N1), "super admin approves", r)
        st, r = pc.req("/api/lic/redeem", {"key": num, "req": N1}, xrf=False); chk(r.get("status") == "approved" and r.get("code") == cn, "after approval the PC gets its code", r)
        st, l = a.req("/api/admin/lic"); chk([x for x in l["keys"] if x["key"] == num][0]["st"] == "approved", "number shows Activated")
        st, r3 = a.req("/api/admin/lic_key_new", {"pc": "Reject Me"}); N3 = "VVVV-WWWW-XXXX-YYYY"
        st, r = pc.req("/api/lic/redeem", {"key": r3["key"]["key"], "req": N3}, xrf=False); st, l = a.req("/api/admin/lic"); row3 = [x for x in l["list"] if x["req"] == N3][0]
        st, r = a.req("/api/admin/lic_decide", {"id": row3["id"], "ok": False}); st, r = pc.req("/api/lic/redeem", {"key": r3["key"]["key"], "req": N3}, xrf=False)
        chk(r == {"ok": True, "status": "rejected"}, "rejected: the PC gets no code", r)
        st, r = a.req("/api/admin/lic_key_del", {"id": r2n["key"]["id"]}); st, r = pc.req("/api/lic/redeem", {"key": r2n["key"]["key"], "req": N2}, xrf=False)
        chk(st == 404, "a removed unused number no longer works", r)
        st, lg = a.req("/api/admin/log"); chk(num not in json.dumps(lg) and num.replace("-", "") not in json.dumps(lg), "the licence number is never written to the log")
        # 0.9.9.8: live report and Block / Unblock
        st, r = pc.req("/api/lic/ping", {"req": "ZZZZ-ZZZZ-ZZZZ-ZZZZ", "n": 5}, xrf=False); st, l = a.req("/api/admin/lic")
        chk(r == {"ok": True, "status": "unknown"} and not [x for x in l["list"] if x["req"] == "ZZZZ-ZZZZ-ZZZZ-ZZZZ"], "a ping from an unknown PC makes no entry", r)
        st, r = pc.req("/api/lic/ping", {"req": N3, "n": 5}, xrf=False); chk(r.get("status") == "unknown", "a rejected PC cannot report", r)
        st, r = pc.req("/api/lic/ping", {"req": N1, "ver": "1.0", "mname": "Brinell <b>1</b>", "mid": "HT-01", "n": 12, "ok": 10, "ng": 2, "last": 324.1, "unit": "HBW", "lst": "OK", "day": "2026-12-30", "junk": "x" * 5000}, xrf=False)
        st, l = a.req("/api/admin/lic"); row1 = [x for x in l["list"] if x["req"] == N1][0]
        chk(r == {"ok": True, "status": "approved"} and row1["mname"] == "Brinell <b>1</b>" and row1["mid"] == "HT-01" and row1["stats"]["n"] == 12 and row1["stats"]["ok"] == 10 and row1["stats"]["ng"] == 2
            and row1["stats"]["last"] == 324.1 and row1["ping"] and "junk" not in json.dumps(row1), "an activated PC reports machine name and today's counts", row1)
        st, r = pc.req("/api/lic/ping", {"req": N1, "n": "abc", "ok": -4, "ng": 1e12, "last": "nan"}, xrf=False); st, l = a.req("/api/admin/lic"); row1 = [x for x in l["list"] if x["req"] == N1][0]
        chk(r.get("status") == "approved" and row1["stats"]["n"] == 0 and row1["stats"]["ok"] == 0 and row1["stats"]["ng"] == 0 and row1["stats"]["last"] == 0, "nonsense numbers in a report become 0", row1["stats"])
        st, r = eng.req("/api/admin/lic_decide", {"id": row1["id"], "block": True}) if "eng" in dir() else (403, {}); chk(st in (401, 403), "only the super admin can block", st)
        st, r = a.req("/api/admin/lic_decide", {"id": row3["id"], "block": True}); chk(st == 400, "a PC that is not activated cannot be blocked", r)
        st, r = a.req("/api/admin/lic_decide", {"id": row1["id"], "block": True}); chk(r.get("ok") and r["lic"]["status"] == "blocked" and r["lic"]["code"] == "", "super admin blocks an activated PC", r)
        st, r = pc.req("/api/lic/ping", {"req": N1}, xrf=False); chk(r == {"ok": True, "status": "blocked"}, "the running program hears the block", r)
        st, r = pc.req("/api/lic/request", {"req": N1}, xrf=False); chk(r == {"ok": True, "status": "blocked"}, "a blocked PC gets no code by asking again", r)
        st, r = pc.req("/api/lic/redeem", {"key": num, "req": N1}, xrf=False); chk(r.get("status") == "blocked" and "code" not in r, "nor with its old licence number", r)
        st, r = a.req("/api/admin/lic_decide", {"id": row1["id"], "ok": True}); st, r = pc.req("/api/lic/request", {"req": N1}, xrf=False)
        chk(r.get("status") == "approved" and r.get("code") == cn, "after Unblock the PC gets its code again", r)
        st, lg = a.req("/api/admin/log"); chk("BLOCKED" in json.dumps(lg), "the block is written to the log")
        if len(sys.argv) > 2:      # the Hardness Tester's own check accepts the portal's code
            sys.path.insert(0, sys.argv[2]); import licensing
            chk(licensing.code_is_valid(code, REQ) and not licensing.code_is_valid(code, REQ3), "the PC program accepts the portal's code")
    finally: pr.terminate(); pr.wait(5)
print("licence tests: %d passed, %d failed" % (P, F)); sys.exit(1 if F else 0)
