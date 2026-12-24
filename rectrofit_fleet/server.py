#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RECTROFIT Fleet  —  ITSYBIZZ   (Ubuntu plant-PC server)

Ek jagah se saare RECTROFIT boards:
  * live status grid (har 5 s /api/data poll)            -> /
  * board ka poora dashboard + Settings remote se         -> /b/<ip>/   (proxy)
  * code edit (browser me) + compile (arduino-cli) -> .bin
  * firmware library + OTA deploy (ek ya kai boards par)
  * LAN scan / manual add
Bahar se (ghar/office) access: Ubuntu PC par Tailscale -> http://<tailscale-ip>:8090   (README)

Run:  python3 server.py          (config.json same folder)
"""
import os, sys, json, time, threading, subprocess, shutil, re, ipaddress, datetime, hashlib, secrets, glob
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, request, jsonify, render_template, Response, session, redirect, send_file, abort
import requests
try:
    import serial, serial.tools.list_ports
except Exception:
    serial = None

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, "config.json")
DATA = os.path.join(HERE, "data"); FW_DIR = os.path.join(DATA, "firmware"); SK_DIR = os.path.join(DATA, "sketches"); BUILD_DIR = os.path.join(DATA, "build")
for d in (DATA, FW_DIR, SK_DIR, BUILD_DIR): os.makedirs(d, exist_ok=True)

DEFAULT_CFG = {
    "port": 8090,
    "password": "CHANGE_ME",                       # web login
    "ota_password": "CHANGE_ME",                   # board OTA password
    "subnet": "192.168.2.0/24",
    "poll_sec": 5,
    "scan_timeout": 2.0,                          # VPN par 2 s, LAN par 0.7 kaafi
    "scan_workers": 24,
    "arduino_cli": "arduino-cli",                 # ya full path ~/bin/arduino-cli
    "fqbn": "esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi",
    "fqbn_note": "Arduino IDE ke Tools menu jaisa hi rakho (USB CDC On Boot, Flash Size, Partition Scheme) — warna OTA .bin board par boot nahi hoga",
}
def load_cfg():
    c = dict(DEFAULT_CFG)
    try:
        with open(CFG_PATH, encoding="utf-8") as f: c.update(json.load(f))
    except Exception: pass
    if not os.path.exists(CFG_PATH):
        with open(CFG_PATH, "w", encoding="utf-8") as f: json.dump(c, f, indent=2)
    return c
CFG = load_cfg()

def find_cli():
    """config.json ka path, ya PATH, ya Arduino IDE 2 ka bundled arduino-cli (Windows/Linux/Mac)"""
    c = CFG.get("arduino_cli", "arduino-cli")
    if os.path.isabs(c) and os.path.exists(c): return c
    w = shutil.which(c)
    if w: return w
    cands = [os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Arduino IDE", "resources", "app", "lib", "backend", "resources", "arduino-cli.exe"),
             os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "Arduino IDE", "resources", "app", "lib", "backend", "resources", "arduino-cli.exe"),
             os.path.expanduser("~/bin/arduino-cli"), "/usr/local/bin/arduino-cli",
             "/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli"]
    for x in cands:
        if x and os.path.exists(x): return x
    return None
def cli_args():
    for c in (os.path.expanduser("~/.arduinoIDE/arduino-cli.yaml"), os.path.join(os.environ.get("USERPROFILE", ""), ".arduinoIDE", "arduino-cli.yaml")):
        if c and os.path.exists(c): return ["--config-file", c]      # IDE ke installed cores reuse
    return []

BOARDS_PATH = os.path.join(DATA, "boards.json")
lock = threading.Lock()
boards = {}      # ip -> {"ip","name","id","note","added"}
status = {}      # ip -> {"ok":bool,"t":epoch,"data":{...}}
def load_boards():
    global boards
    try:
        with open(BOARDS_PATH, encoding="utf-8") as f: boards = json.load(f)
    except Exception: boards = {}
def save_boards():
    with open(BOARDS_PATH, "w", encoding="utf-8") as f: json.dump(boards, f, indent=2)
load_boards()

app = Flask(__name__, template_folder=os.path.join(HERE, "templates"))
app.secret_key = hashlib.sha256((CFG["password"] + "rectrofit").encode()).hexdigest()

# ---------------- auth ----------------
def logged_in(): return session.get("ok") is True
@app.before_request
def _auth():
    if request.endpoint in ("login", "static") or request.path.startswith("/static/"): return
    if not logged_in():
        if request.path.startswith("/api/") or request.path.startswith("/b/"): return jsonify({"error": "login"}), 401
        return redirect("/login")
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if secrets.compare_digest(request.form.get("password", ""), CFG["password"]):
            session["ok"] = True; session.permanent = True; return redirect("/")
        return render_template("login.html", err="Galat password")
    return render_template("login.html", err="")
@app.route("/logout")
def logout(): session.clear(); return redirect("/login")

# ---------------- poller ----------------
def fetch_board(ip, timeout=2.5):
    r = requests.get(f"http://{ip}/api/data", timeout=timeout)
    if r.status_code != 200: raise RuntimeError(f"HTTP {r.status_code}")
    return r.json()
def poll_loop():
    while True:
        ips = list(boards.keys())
        def one(ip):
            try:
                d = fetch_board(ip)
                with lock:
                    status[ip] = {"ok": True, "t": time.time(), "data": d}
                    b = boards.get(ip)
                    if b is not None:
                        if d.get("machine"): b["name"] = d["machine"]
                        if d.get("machineId"): b["id"] = d["machineId"]
                        if d.get("site"): b["site"] = d["site"]
            except Exception as e:
                with lock:
                    st = status.get(ip, {}); st.update({"ok": False, "err": str(e)[:80], "t": time.time()}); status[ip] = st
        if ips:
            with ThreadPoolExecutor(max_workers=16) as ex: list(ex.map(one, ips))
        time.sleep(CFG.get("poll_sec", 5))
threading.Thread(target=poll_loop, daemon=True).start()

# ---------------- pages ----------------
@app.route("/")
def index(): return render_template("index.html", cfg={k: CFG[k] for k in ("subnet", "fqbn", "fqbn_note", "ota_password")})

@app.route("/api/boards")
def api_boards():
    out = []
    with lock:
        for ip, b in boards.items():
            st = status.get(ip, {}); d = st.get("data", {}) if st.get("ok") else {}
            out.append({"ip": ip, "name": b.get("name") or d.get("machine") or ip, "id": b.get("id") or d.get("machineId", ""), "site": b.get("site", ""), "note": b.get("note", ""),
                        "online": bool(st.get("ok")), "age": int(time.time() - st.get("t", 0)) if st else None, "err": st.get("err", ""),
                        "state": d.get("state", ""), "count": d.get("count", ""), "powerOk": d.get("powerOk"), "estop": d.get("estop", 0),
                        "reason": (d.get("rsn") or {}).get("need"), "uptime": d.get("uptime"), "ethIp": d.get("ethIp"), "fw": d.get("fw", ""), "temp": d.get("temp"),
                        "press": (d.get("press") or {}).get("bar") if (d.get("press") or {}).get("ok") else None})
    out.sort(key=lambda x: (not x["online"], x["name"]))
    return jsonify(out)
@app.route("/api/boards/add", methods=["POST"])
def api_board_add():
    ip = request.form.get("ip", "").strip(); note = request.form.get("note", "").strip()
    try: ipaddress.ip_address(ip)
    except Exception: return jsonify({"error": "IP galat"}), 400
    with lock:
        boards.setdefault(ip, {"ip": ip, "name": ip, "id": "", "added": time.time()})
        if note: boards[ip]["note"] = note
        save_boards()
    return jsonify({"ok": True})
@app.route("/api/boards/remove", methods=["POST"])
def api_board_remove():
    ip = request.form.get("ip", "")
    with lock: boards.pop(ip, None); status.pop(ip, None); save_boards()
    return jsonify({"ok": True})
@app.route("/api/scan", methods=["POST"])
def api_scan():
    try: net = ipaddress.ip_network(request.form.get("subnet", CFG["subnet"]).strip(), strict=False)
    except Exception: return jsonify({"error": "subnet galat"}), 400
    found = []
    tmo = float(request.form.get("timeout", CFG.get("scan_timeout", 2.0)))     # VPN par 2 s
    def probe(ip):
        try:
            r = requests.get(f"http://{ip}/api/data", timeout=tmo)
            if r.status_code == 200 and "machine" in r.text:
                d = r.json(); found.append((str(ip), d.get("machine", ""), d.get("machineId", ""), d.get("site", "")))
        except Exception: pass
    with ThreadPoolExecutor(max_workers=int(CFG.get("scan_workers", 24))) as ex: list(ex.map(probe, net.hosts()))   # VPN/SonicWall: kam parallel
    with lock:
        for ip, name, mid, site in found:
            b = boards.setdefault(ip, {"ip": ip, "added": time.time()}); b.update({"name": name, "id": mid, "site": site})
        save_boards()
    return jsonify({"found": [{"ip": f[0], "name": f[1], "id": f[2]} for f in found]})

# ---------------- board proxy (poora dashboard remote se) ----------------
@app.route("/b/<ip>/", defaults={"path": ""}, methods=["GET", "POST"])
@app.route("/b/<ip>/<path:path>", methods=["GET", "POST"])
def proxy(ip, path):
    try: ipaddress.ip_address(ip)
    except Exception: abort(404)
    url = f"http://{ip}/{path}"
    try:
        if request.method == "POST":
            files = {k: (v.filename, v.stream, v.mimetype) for k, v in request.files.items()} or None
            if files:
                r = requests.post(url, params=request.args, files=files, timeout=180 if path.startswith("update") else 15)
            else:
                raw = request.get_data()
                r = requests.post(url, params=request.args, data=raw, headers={"Content-Type": request.headers.get("Content-Type", "application/x-www-form-urlencoded")}, timeout=15)
        else:
            r = requests.get(url, params=request.args, timeout=15)
    except Exception as e:
        return Response(f"Board {ip} reachable nahi: {e}", status=502, mimetype="text/plain")
    ct = r.headers.get("Content-Type", "text/plain")
    body = r.content
    if "text/html" in ct:
        h = r.text
        pre = f"/b/{ip}"
        h = h.replace("var API_BASE='';", f"var API_BASE='{pre}';").replace("window.IS_PREVIEW=(", "window.IS_PREVIEW=false;window.IS_PREVIEW_ORIG=(")
        h = h.replace('href="/update"', f'href="{pre}/update"').replace("x.open('POST','/update?pw='", f"x.open('POST','{pre}/update?pw='").replace("location.href='/'", f"location.href='{pre}/'")
        body = h.encode("utf-8")
    mt = ct.split(";")[0].strip()
    resp = Response(body, status=r.status_code, content_type=(mt + "; charset=utf-8") if mt.startswith("text/") or mt == "application/json" else mt)
    return resp

# ---------------- firmware library ----------------
def fw_list():
    out = []
    for p in sorted(glob.glob(os.path.join(FW_DIR, "*.bin")), key=os.path.getmtime, reverse=True):
        st = os.stat(p); n = os.path.basename(p)
        out.append({"name": n, "size": st.st_size, "mtime": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y %H:%M"),
                    "ota": n.lower().endswith(".ino.bin") or not n.lower().endswith("merged.bin")})
    return out
@app.route("/api/fw")
def api_fw(): return jsonify(fw_list())
@app.route("/api/fw/upload", methods=["POST"])
def api_fw_upload():
    f = request.files.get("file")
    low = (f.filename or "").lower() if f else ""
    if low.endswith(".bin.rfsig"):            # U3.0: .bin ki signature (Studio 3.5 bhejta hai) — OTA me saath jaati hai
        raw = f.read(8192)
        try: sj = json.loads(raw.decode("utf-8")); okj = isinstance(sj, dict) and re.fullmatch(r"[0-9a-fA-F]{128}", str(sj.get("sig", ""))) and re.fullmatch(r"[0-9a-fA-F]{64}", str(sj.get("sha256", "")))
        except Exception: okj = False
        if not okj: return jsonify({"error": "invalid .rfsig"}), 400
        name = re.sub(r"[^A-Za-z0-9._-]", "_", os.path.basename(f.filename))
        with open(os.path.join(FW_DIR, name), "w", encoding="utf-8") as o: json.dump(sj, o)
        return jsonify({"ok": True, "name": name})
    if not f or not low.endswith(".bin"): return jsonify({"error": ".bin chahiye"}), 400
    name = re.sub(r"[^A-Za-z0-9._-]", "_", f.filename); f.save(os.path.join(FW_DIR, name))
    old = os.path.join(FW_DIR, name + ".rfsig")
    if os.path.exists(old): os.remove(old)      # naya .bin = purani signature uski nahi
    return jsonify({"ok": True, "name": name})
@app.route("/api/fw/delete", methods=["POST"])
def api_fw_delete():
    n = os.path.basename(request.form.get("name", "")); p = os.path.join(FW_DIR, n)
    for x in (p, p + ".rfsig"):
        if os.path.exists(x): os.remove(x)
    return jsonify({"ok": True})
@app.route("/api/fw/download/<name>")
def api_fw_download(name): return send_file(os.path.join(FW_DIR, os.path.basename(name)), as_attachment=True)

# ---------------- OTA deploy ----------------
deploy_jobs = {}   # id -> {"log":[...], "done":bool}
def ota_one(ip, path, log):
    try:
        prm = {"pw": CFG["ota_password"]}
        sp = path + ".rfsig"                    # U3.0 board: sirf signed firmware — .rfsig ho to sha + sig saath
        if os.path.exists(sp):
            try:
                with open(sp, encoding="utf-8") as sf: sj = json.load(sf)
                prm.update(sha=str(sj.get("sha256", "")), sig=str(sj.get("sig", "")))
            except Exception as e: log.append(f"[{ip}] .rfsig unreadable: {e}")
        else: log.append(f"[{ip}] note: no .rfsig for this .bin — boards with U3.0+ will refuse it")
        with open(path, "rb") as f:
            r = requests.post(f"http://{ip}/update", params=prm, files={"update": (os.path.basename(path), f, "application/octet-stream")}, timeout=240)
        log.append(f"[{ip}] HTTP {r.status_code}: {r.text.strip()[:120]}")
        return r.status_code == 200
    except Exception as e:
        log.append(f"[{ip}] ERROR: {e}"); return False
@app.route("/api/deploy", methods=["POST"])
def api_deploy():
    name = os.path.basename(request.form.get("name", "")); ips = [x for x in request.form.get("ips", "").split(",") if x.strip()]
    path = os.path.join(FW_DIR, name)
    if not os.path.exists(path) or not ips: return jsonify({"error": "firmware ya board missing"}), 400
    if name.lower().endswith("merged.bin"): return jsonify({"error": "merged.bin OTA se nahi jaata — *.ino.bin chuno"}), 400
    jid = secrets.token_hex(4); job = {"log": [f"Deploy {name} -> {len(ips)} board(s)"], "done": False}; deploy_jobs[jid] = job
    def work():
        okc = 0
        for ip in ips:
            job["log"].append(f"[{ip}] uploading ({os.path.getsize(path)//1024} KB)…")
            if ota_one(ip, path, job["log"]): okc += 1
            time.sleep(1)
        job["log"].append(f"DONE: {okc}/{len(ips)} OK — boards 15 s me restart"); job["done"] = True
    threading.Thread(target=work, daemon=True).start()
    return jsonify({"job": jid})
@app.route("/api/job/<jid>")
def api_job(jid):
    j = deploy_jobs.get(jid) or build_jobs.get(jid)
    return jsonify(j or {"log": ["no such job"], "done": True})

# ---------------- sketches + compile ----------------
def sk_list():
    out = []
    for d in sorted(os.listdir(SK_DIR)):
        p = os.path.join(SK_DIR, d)
        if os.path.isdir(p):
            inos = glob.glob(os.path.join(p, "*.ino"))
            out.append({"name": d, "files": sorted(os.path.basename(x) for x in glob.glob(os.path.join(p, "*")) if os.path.isfile(x)), "ok": bool(inos)})
    return out
@app.route("/api/sketches")
def api_sketches(): return jsonify(sk_list())
@app.route("/api/sketch/upload", methods=["POST"])
def api_sketch_upload():
    f = request.files.get("file")
    if not f or not f.filename.lower().endswith(".ino"): return jsonify({"error": ".ino chahiye"}), 400
    name = re.sub(r"[^A-Za-z0-9_]", "_", os.path.splitext(os.path.basename(f.filename))[0])
    d = os.path.join(SK_DIR, name); os.makedirs(d, exist_ok=True); f.save(os.path.join(d, name + ".ino"))
    return jsonify({"ok": True, "name": name})
@app.route("/api/sketch/<name>/<fname>", methods=["GET", "POST"])
def api_sketch_file(name, fname):
    p = os.path.join(SK_DIR, os.path.basename(name), os.path.basename(fname))
    if request.method == "POST":
        txt = request.get_data(as_text=True)
        if os.path.exists(p):   # backup
            bdir = os.path.join(os.path.dirname(p), ".bak"); os.makedirs(bdir, exist_ok=True)
            shutil.copy2(p, os.path.join(bdir, f"{fname}.{datetime.datetime.now():%Y%m%d_%H%M%S}"))
        with open(p, "w", encoding="utf-8", newline="\n") as f: f.write(txt)
        return jsonify({"ok": True, "size": len(txt)})
    if not os.path.exists(p): abort(404)
    return send_file(p, mimetype="text/plain")
@app.route("/api/sketch/<name>/delete", methods=["POST"])
def api_sketch_delete(name):
    shutil.rmtree(os.path.join(SK_DIR, os.path.basename(name)), ignore_errors=True); return jsonify({"ok": True})

build_jobs = {}
@app.route("/api/compile", methods=["POST"])
def api_compile():
    name = os.path.basename(request.form.get("name", "")); fqbn = request.form.get("fqbn", "").strip() or CFG["fqbn"]
    sk = os.path.join(SK_DIR, name)
    if not glob.glob(os.path.join(sk, "*.ino")): return jsonify({"error": "sketch nahi mila"}), 400
    jid = secrets.token_hex(4); job = {"log": [f"arduino-cli compile  {name}  ({fqbn})"], "done": False, "ok": False}; build_jobs[jid] = job
    out = os.path.join(BUILD_DIR, name)
    def work():
        try:
            os.makedirs(out, exist_ok=True)
            for old in glob.glob(os.path.join(out, '*.bin')): os.remove(old)
            cli = find_cli()
            if not cli: raise FileNotFoundError("arduino-cli")
            bp = os.path.join(out, "obj")
            cmd = [cli] + cli_args() + ["compile", "--fqbn", fqbn, "--build-path", bp, "--output-dir", out, "--warnings", "none", "--jobs", "0", sk]
            job["log"].append("> " + " ".join(cmd))
            kw = {"creationflags": 0x08000000} if sys.platform.startswith("win") else {}
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, **kw)
            for line in p.stdout:
                line = line.rstrip()
                if line: job["log"].append(line)
            p.wait()
            if p.returncode == 0:
                stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M")
                copied = []
                for src in glob.glob(os.path.join(out, "*.bin")):
                    bn = os.path.basename(src)
                    if bn.endswith(".ino.bin") or bn.endswith(".merged.bin"):
                        dst = os.path.join(FW_DIR, bn.replace(".ino.bin", f"_{stamp}.ino.bin").replace(".ino.merged.bin", f"_{stamp}.ino.merged.bin"))
                        shutil.copy2(src, dst); copied.append(os.path.basename(dst))
                job["log"].append("BUILD OK ✔  -> firmware library: " + ", ".join(copied)); job["ok"] = True
            else:
                job["log"].append(f"BUILD FAILED ✖ (exit {p.returncode}) — upar error dekho")
        except FileNotFoundError:
            job["log"].append("arduino-cli nahi mila — install.sh chalao ya config.json me 'arduino_cli' ka full path do")
        except Exception as e:
            job["log"].append(f"ERROR: {e}")
        job["done"] = True
    threading.Thread(target=work, daemon=True).start()
    return jsonify({"job": jid})

# ---------------- USB on server (board Ubuntu PC ke USB me) ----------------
usb = {"ser": None, "port": "", "lines": [], "seq": 0, "lock": threading.Lock(), "running": False}
BOARD_CHIPS = {"esp32s3": 0x0, "esp32": 0x1000, "esp32s2": 0x1000, "esp32c3": 0x0, "esp32c6": 0x0}
def esptool_cmd():
    for c in ([sys.executable, "-m", "esptool"], ["esptool.py"], ["esptool"]):
        try:
            r = subprocess.run(c + ["version"], capture_output=True, text=True, timeout=15)
            if r.returncode == 0: return c, r.stdout.strip().splitlines()[-1]
        except Exception: pass
    return None, ""
def _cmdname(n, ver):
    try: major = int(str(ver).split(".")[0].strip("v") or 4)
    except Exception: major = 4
    return n.replace("_", "-") if major >= 5 else n
@app.route("/api/usb/ports")
def api_usb_ports():
    out = []
    if serial:
        for p in serial.tools.list_ports.comports():
            out.append({"dev": p.device, "desc": p.description or ""})
    c, v = esptool_cmd()
    return jsonify({"ports": out, "esptool": v or "esptool nahi (pip install esptool)", "pyserial": bool(serial), "serial_open": usb["running"], "serial_port": usb["port"]})
def usb_serial_close():
    usb["running"] = False
    try:
        if usb["ser"]: usb["ser"].close()
    except Exception: pass
    usb["ser"] = None
@app.route("/api/usb/serial/open", methods=["POST"])
def api_usb_open():
    if serial is None: return jsonify({"error": "pyserial nahi"}), 500
    port = request.form.get("port", ""); baud = int(request.form.get("baud", "115200"))
    usb_serial_close()
    try:
        ser = serial.Serial(port, baud, timeout=0.2, dsrdtr=False, rtscts=False)
        try: ser.dtr = False; ser.rts = False
        except Exception: pass
    except Exception as e: return jsonify({"error": f"open fail: {e}"}), 500
    usb.update({"ser": ser, "port": port, "running": True})
    def reader():
        buf = b""
        while usb["running"] and usb["ser"] is ser:
            try: data = ser.read(512)
            except Exception as e:
                with usb["lock"]: usb["seq"] += 1; usb["lines"].append((usb["seq"], f"--- port error: {e} ---"))
                usb["running"] = False; return
            if not data: continue
            buf += data
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1); t = line.decode("utf-8", "replace").rstrip("\r")
                if t.startswith("@@DATA ") or t.startswith("@@REASONS "): continue
                with usb["lock"]:
                    usb["seq"] += 1; usb["lines"].append((usb["seq"], t))
                    if len(usb["lines"]) > 3000: usb["lines"] = usb["lines"][-2500:]
    threading.Thread(target=reader, daemon=True).start()
    return jsonify({"ok": True})
@app.route("/api/usb/serial/close", methods=["POST"])
def api_usb_close(): usb_serial_close(); return jsonify({"ok": True})
@app.route("/api/usb/serial/read")
def api_usb_read():
    since = int(request.args.get("since", "0"))
    with usb["lock"]: lines = [(q, t) for q, t in usb["lines"] if q > since]
    return jsonify({"lines": lines, "seq": usb["seq"], "running": usb["running"]})
@app.route("/api/usb/serial/send", methods=["POST"])
def api_usb_send():
    if not (usb["running"] and usb["ser"]): return jsonify({"error": "serial band"}), 400
    try: usb["ser"].write((request.form.get("text", "") + "\n").encode()); return jsonify({"ok": True})
    except Exception as e: return jsonify({"error": str(e)}), 500
@app.route("/api/usb/flash", methods=["POST"])
def api_usb_flash():
    """firmware library ki file USB se flash (esptool). name=<file in library>, port, chip, erase, baud"""
    name = os.path.basename(request.form.get("name", "")); port = request.form.get("port", ""); chip = request.form.get("chip", "esp32s3")
    erase = request.form.get("erase", "0") == "1"; baud = request.form.get("baud", "460800")
    path = os.path.join(FW_DIR, name)
    if not os.path.exists(path) or not port: return jsonify({"error": "firmware ya port missing"}), 400
    cmd, ver = esptool_cmd()
    if not cmd: return jsonify({"error": "esptool nahi: ./venv/bin/pip install esptool"}), 500
    usb_serial_close()
    low = name.lower(); parts = []
    if low.endswith(".ino.merged.bin"):
        base = path[:-len(".ino.merged.bin")]; app_, bl, pt = base + ".ino.bin", base + ".ino.bootloader.bin", base + ".ino.partitions.bin"
        if not erase and all(os.path.exists(x) for x in (app_, bl, pt)): path, low = app_, app_.lower()
        else: parts = [("0x0", path)]
    if not parts:
        base = path[:-8] if low.endswith(".ino.bin") else os.path.splitext(path)[0]
        bl, pt = base + ".ino.bootloader.bin", base + ".ino.partitions.bin"
        if os.path.exists(bl) and os.path.exists(pt):
            b0 = os.path.join(FW_DIR, "boot_app0.bin")
            if not os.path.exists(b0) or os.path.getsize(b0) != 8192:
                with open(b0, "wb") as f: f.write(b"\xff" * 8192)
            parts = [(hex(BOARD_CHIPS.get(chip, 0)), bl), ("0x8000", pt), ("0xe000", b0), ("0x10000", path)]
        else:
            if erase: return jsonify({"error": "Erase ke saath app-only nahi — merged.bin lo"}), 400
            parts = [("0x10000", path)]
    argv = cmd + ["--chip", chip, "--port", port, "--baud", baud, "--before", _cmdname("default_reset", ver), "--after", _cmdname("hard_reset", ver), _cmdname("write_flash", ver)]
    if erase: argv.append("--erase-all")
    argv += ["-z", _cmdname("--flash_size", ver), "detect"]
    for off, pth in parts: argv += [off, pth]
    jid = secrets.token_hex(4); job = {"log": ["> " + " ".join(argv)], "done": False, "ok": False}; build_jobs[jid] = job
    def work():
        try:
            p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            for line in p.stdout:
                for l in line.replace("\r", "\n").split("\n"):
                    if l.strip(): job["log"].append(l.rstrip())
            p.wait(); job["ok"] = p.returncode == 0
            job["log"].append("DONE OK ✔" if job["ok"] else "FAILED ✖ — BOOT dabake rakho aur dobara, ya baud 115200")
        except Exception as e: job["log"].append(f"ERROR: {e}")
        job["done"] = True
    threading.Thread(target=work, daemon=True).start()
    return jsonify({"job": jid})

@app.route("/api/sysinfo")
def api_sysinfo():
    cli = find_cli()
    try: v = (cli + "\n" + subprocess.run([cli] + cli_args() + ["version"], capture_output=True, text=True, timeout=10).stdout.strip()) if cli else "arduino-cli nahi mila (Arduino IDE 2 install karo ya config.json me path do)"
    except Exception as e: v = f"arduino-cli error: {e}"
    try: cores = subprocess.run([cli] + cli_args() + ["core", "list"], capture_output=True, text=True, timeout=20).stdout.strip() if cli else ""
    except Exception: cores = ""
    return jsonify({"cli": v, "cores": cores, "fqbn": CFG["fqbn"], "boards": len(boards), "time": datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")})

if __name__ == "__main__":
    print(f"RECTROFIT Fleet  http://0.0.0.0:{CFG['port']}   (login password config.json me)")
    app.run(host="0.0.0.0", port=int(CFG["port"]), threaded=True)