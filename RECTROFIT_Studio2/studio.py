#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RECTROFIT Studio 2  —  ITSYBIZZ
Ek hi software me:  Dashboard (board ka live web UI)  ·  USB Flash  ·  Serial Terminal  ·  OTA  ·  Code editor + Compile  ·  Firmware library

Backend = Python (esptool, pyserial, requests, arduino-cli)   UI = ui.html (pywebview window)
Run:   python studio.py          Build exe:  build_exe.bat
"""
import os, sys, json, time, threading, queue, io, contextlib, datetime, socket, ipaddress, subprocess, glob, shutil, re, webbrowser, select
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

APP = "RECTROFIT Studio"; VERSION = "3.8"            # 3.8: U3.3 board portal se juda — LAN OTA nahi (portal OTA), setting badlav = portal approval, link code bina firmware sign nahi
LINK_RE = re.compile(rb"RFLINK:([UF]\d{1,2}\.\d{1,2}[A-Za-z0-9._-]{0,8}):(https?://[A-Za-z0-9.\-]{3,80}(?::\d{1,5})?):RFLINK")    # 3.8: U3.3+ portal-link nishaan
LINK_LOCK = {"cldon", "cldurl", "cldser", "cldkey", "clddo", "cldinv", "bpw"}                       # U3.3 linked: board par band
LINK_LOCAL = {"pw", "wpass", "wssid", "wifi", "board", "ethip", "ethgw", "ethmask", "apikey", "stkey", "tgtok", "mlpass"}   # site par hi (portal nahi bhejta)
# 3.7 note:            # 3.7: cloud portal (Render) built-in default — engineer ko URL daalna nahi padta · 3.6:
DEFAULT_PORTAL = "https://rectrofit-cloud.onrender.com"   # 3.7: company cloud portal (Render)
LEGACY_PORTAL = "http://192.168.1.33:8800"                 # purana office LAN portal — saved ho to bhi cloud portal use hota hai board password khud portal se (F1.4 boards, saved factory key) · 3.4: U2.9 USB password (AUTH) · 3.5: U3.0 LAN OTA sirf signed (.rfsig saath / PC key se sign)
HERE = os.path.dirname(os.path.abspath(sys.argv[0] if getattr(sys, "frozen", False) else __file__))
RES  = getattr(sys, "_MEIPASS", HERE)                       # pyinstaller: bundled ui.html
MC_DIR = os.path.join(HERE, "machines")                     # har machine ki ek setup file: machines\<ID>.json
NO_IP_MSG = "Board IP is empty — enter the Board IP at the top, or if the board is connected by USB cable, select USB (Port at the top)"
FW_DIR = os.path.join(HERE, "firmware"); SK_DIR = os.path.join(HERE, "sketches"); BUILD_DIR = os.path.join(HERE, "build"); CFG_FILE = os.path.join(HERE, "studio.json")
for d in (FW_DIR, SK_DIR, BUILD_DIR): os.makedirs(d, exist_ok=True)

try: import webview
except Exception:
    print("pywebview is not installed. Install it with:  pip install pywebview"); sys.exit(1)
try: import serial, serial.tools.list_ports
except Exception: serial = None
try:
    import esptool
    try: ESPTOOL_MAJOR = int(str(esptool.__version__).split(".")[0])
    except Exception: ESPTOOL_MAJOR = 4
except Exception: esptool = None; ESPTOOL_MAJOR = 0
try: import requests
except Exception: requests = None
try: import rfsig                                          # 3.5: firmware signature (sirf Python stdlib) — RECTROFIT_Cloud\rfsig.py ki copy
except Exception: rfsig = None

BOARDS = [
    ("Board 1 · POE-ETH-8DI-8DO · Input + Output (Universal)", "esp32s3", 0x0),
    ("Board 2 · ETH-8DI-8RO · Relay machine ON/OFF (CBR01)", "esp32s3", 0x0),
    ("ESP32-S3 (generic)", "esp32s3", 0x0),
    ("ESP32 (classic WROOM/WROVER)", "esp32", 0x1000),
    ("ESP32-S2", "esp32s2", 0x1000), ("ESP32-C3", "esp32c3", 0x0), ("ESP32-C6", "esp32c6", 0x0), ("ESP32-H2", "esp32h2", 0x0),
]
# BOARDS ke pehle 2 = RECTROFIT ke do boards: kaunsa firmware / sketch, Machine Setup me board type (1 = DO, 0 = relay)
BOARD_INFO = [
    {"kind": "universal", "type": 1, "out": "DO", "fw": "UNIVERSAL_RECTROFIT", "sketch": "RECTROFIT_Universal",
     "hint": "Universal firmware · sensors IN + DO1-DO8 OUT · logic from the Machine Setup tab"},
    {"kind": "cbr01", "type": 0, "out": "CH", "fw": "CBR-01_RECTROFIT", "sketch": "CBR01_Production_Counter",
     "hint": "CBR01 code · relay CH1 = START lock (machine ON/OFF) · settings from the Code tab / Dashboard"},
]
DISC_PORT = 48321      # U2.4: board dhoondho (Studio broadcast "RECTROFIT?" -> board apni pehchaan)
DEFAULT_FQBN = "esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc,FlashSize=16M,PartitionScheme=app3M_fat9M_16MB,PSRAM=opi"

def load_cfg():
    try:
        with open(CFG_FILE, encoding="utf-8") as f: return json.load(f)
    except Exception: return {}
def save_cfg(c):
    try:
        with open(CFG_FILE, "w", encoding="utf-8") as f: json.dump(c, f, indent=2)
    except Exception: pass

class LineWriter(io.TextIOBase):   # (cli_setup ke liye)
    def __init__(self, cb): self.cb = cb; self.buf = ""
    def write(self, s):
        if not s: return 0
        self.buf += s
        while True:
            i = [x for x in (self.buf.find("\n"), self.buf.find("\r")) if x >= 0]
            if not i: break
            i = min(i); line, self.buf = self.buf[:i], self.buf[i+1:]
            if line.strip(): self.cb(line)
        return len(s)
    def flush(self):
        if self.buf.strip(): self.cb(self.buf); self.buf = ""

def find_cli():
    for c in ("arduino-cli", "arduino-cli.exe", os.path.join(HERE, "arduino-cli.exe"), os.path.join(HERE, "arduino-cli"),
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Arduino IDE", "resources", "app", "lib", "backend", "resources", "arduino-cli.exe"),
              os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "Arduino IDE", "resources", "app", "lib", "backend", "resources", "arduino-cli.exe"),
              os.path.expanduser("~/bin/arduino-cli")):
        p = shutil.which(c) if os.path.basename(c) == c else (c if os.path.exists(c) else None)
        if p: return p
    return None
def cli_args():
    """Studio folder ka arduino-cli.yaml (portable) pehle; warna Arduino IDE 2 ka config (IDE ke installed ESP32 core/libraries reuse)"""
    for c in (os.path.join(HERE, "arduino-cli.yaml"), os.path.expanduser("~/.arduinoIDE/arduino-cli.yaml"), os.path.join(os.environ.get("USERPROFILE", ""), ".arduinoIDE", "arduino-cli.yaml")):
        if c and os.path.exists(c): return ["--config-file", c]
    return []

# ---- universal firmware ke status-URL logic ki Python copy (Studio "Test URL" wahi result dikhaye jo board dekhega) ----
def fw_json_path(b, path):
    """firmware jsonPath(): har key pehli baar jahan mile (pichhli key ke baad) — strict nesting nahi"""
    frm = 0; parts = [p.strip() for p in (path or "").split(".")]
    if not parts or not parts[0]: return None
    for n, k in enumerate(parts):
        s = '"' + k + '"'; i = b.find(s, frm)
        if i < 0: return None
        i = b.find(":", i + len(s))
        if i < 0: return None
        i += 1
        while i < len(b) and b[i] in " \n\r\t": i += 1
        if n == len(parts) - 1:
            if i < len(b) and b[i] == '"':
                e = b.find('"', i + 1); return b[i + 1:e] if e > 0 else ""
            e = i
            while e < len(b) and b[e] not in ",}]": e += 1
            return b[i:e].strip()
        frm = i
    return None
def fw_map_status(v, run, idle, stop):
    v = (v or "").strip()[:23].lower()
    if not v: return None
    lst = lambda s: [x.strip().lower() for x in (s or "").split(",") if x.strip()]
    if v in lst(run): return "RUNNING"
    if v in lst(stop): return "STOPPED"
    if v in lst(idle): return "IDLE"
    return None

# ---------- U2.5: PLC (Modbus TCP) — PC se seedha, SIRF PADHNA (FC 1/2/3/4), board jaisa hi decode ----------
MB_EXC = {1: "PLC: function not supported (illegal function)", 2: "PLC: address does not exist (illegal address)", 3: "PLC: invalid value / quantity",
          4: "PLC: device fault", 6: "PLC busy", 10: "Gateway: no path to the PLC", 11: "Gateway: no path to the PLC"}
def mb_tag_parse(s):
    """firmware tagParse() jaisa: 'naam,area,address[.bit],type,swap,scale,unit,neeche,upar' -> dict (area 0 = khaali tag)"""
    f = [x.strip() for x in (str(s or "").split(",") + [""] * 9)[:9]]
    def toint(x):
        m = re.match(r"^\s*[-+]?\d+", x or ""); return int(m.group(0)) if m else 0
    def tof(x):
        m = re.match(r"^\s*[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?", x or "")
        try: return float(m.group(0)) if m else 0.0
        except ValueError: return 0.0
    a = toint(f[1])
    t = {"area": a if 1 <= a <= 4 else 0, "name": "", "unit": "", "addr": 0, "bit": 255, "type": 2, "swap": False, "mul": 1.0, "lo": None, "hi": None}
    if not t["area"]: return t
    t["name"] = f[0][:16]
    ad = f[2]; dot = ad.find(".")
    av = toint(ad[:dot] if dot >= 0 else ad); t["addr"] = max(0, min(65535, av))
    if dot >= 0 and len(ad) > dot + 1:
        b = toint(ad[dot + 1:])
        if 0 <= b <= 15: t["bit"] = b
    ty = toint(f[3]); t["type"] = ty if 1 <= ty <= 6 else 2
    t["swap"] = toint(f[4]) != 0
    m = tof(f[5]) if f[5] else 1.0
    t["mul"] = m if 0.000001 <= abs(m) <= 1000000.0 else 1.0
    t["unit"] = f[6][:8]
    if f[7]: t["lo"] = max(-1e9, min(1e9, tof(f[7])))
    if f[8]: t["hi"] = max(-1e9, min(1e9, tof(f[8])))
    if t["area"] <= 2: t["type"] = 1; t["bit"] = 255
    if t["type"] != 1: t["bit"] = 255
    if t["type"] == 1: t["mul"] = 1.0
    if t["type"] < 4: t["swap"] = False
    return t
def mb_decode(t, d):
    """firmware mbDecode() jaisa. d = PLC ke data bytes. -> value ya None"""
    import struct
    if t["area"] <= 2: return float(d[0] & 1) if len(d) >= 1 else None
    if len(d) < 2: return None
    w0 = (d[0] << 8) | d[1]
    if t["type"] == 1: return float((w0 >> t["bit"]) & 1) if t["bit"] <= 15 else float(w0 != 0)
    if t["type"] == 2: return w0 * t["mul"]
    if t["type"] == 3: return (w0 - 65536 if w0 >= 32768 else w0) * t["mul"]
    if len(d) < 4: return None
    w1 = (d[2] << 8) | d[3]
    u = ((w1 << 16) | w0) if t["swap"] else ((w0 << 16) | w1)
    if t["type"] == 4: return u * t["mul"]
    if t["type"] == 5: return (u - (1 << 32) if u >= (1 << 31) else u) * t["mul"]
    f = struct.unpack(">f", u.to_bytes(4, "big"))[0]
    if f != f or f in (float("inf"), float("-inf")): return None
    return f * t["mul"]
def mb_num(v):
    """firmware mbNum() jaisa: poora ank ya 3 dashamlav tak"""
    if v is None or v != v: return "null"
    r = round(v)
    if abs(v - r) < 1e-9 and abs(v) < 1e15: return "%.0f" % r
    s = ("%.3f" % v).rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"
def mb_tcp_read(sock, tid, uid, fc, addr, qty, tmo):
    """ek Modbus TCP request. -> (err_text or '', data bytes). sock band karna caller ka kaam"""
    q = bytes([tid >> 8 & 255, tid & 255, 0, 0, 0, 6, uid & 255, fc, addr >> 8 & 255, addr & 255, qty >> 8 & 255, qty & 255])
    sock.setblocking(False)                          # pichhle timeout ka der se aaya jawab saaf karo (firmware jaisa)
    try:
        while sock.recv(512): pass
    except OSError: pass
    sock.settimeout(tmo); sock.sendall(q); t0 = time.time()
    def rd(n):
        b = b""
        while len(b) < n:
            left = tmo - (time.time() - t0)
            if left <= 0:
                if b: raise MbFrameError()
                raise socket.timeout()
            sock.settimeout(left)
            try: c = sock.recv(n - len(b))
            except socket.timeout:
                if b: raise MbFrameError()
                raise
            if not c: raise ConnectionError("PLC closed the connection")
            b += c
        return b
    while True:                                      # firmware mbTcpReq jaisa
        h = rd(7)
        ln = (h[4] << 8) | h[5]
        if h[2:4] != b"\x00\x00" or ln < 3 or ln > 260: raise MbFrameError()
        b = rd(ln - 1)
        if h[0:2] != q[0:2]: continue                # purane (timeout wale) request ka jawab — chhodo
        if b[0] == (fc | 0x80): return MB_EXC.get(b[1], f"PLC exception {b[1]}"), b""
        if b[0] != fc or ln != 3 + b[1]: raise MbFrameError()
        return "", b[2:2 + b[1]]
class MbFrameError(Exception):
    """jawab frame se bhatka (aadha / galat) — connection dobara jodo"""

# =====================================================================
class Api:
    # NOTE: sab attributes '_' se shuru — pywebview public attributes ko JS object me walk karta hai (Window object walk karne par UI freeze)
    def __init__(self):
        self._win = None; self._cfg = load_cfg()
        self._ser = None; self._ser_running = False
        self._busy = False
        self._ser_q = []; self._ser_lock = threading.Lock()
        self._usb_data = None; self._usb_data_t = 0; self._usb_reasons = '{"sec":0,"list":""}'; self._usb_poll = False
        self._usb_cfg = None; self._usb_cfg_t = 0      # universal firmware: CFGGET ka jawab (@@CFG)
        self._usb_live = None; self._usb_live_t = 0    # Live tab: LIVE ka jawab (@@LIVE)
        self._ser_hold = False                         # user ne port chhoda -> timer wale kaam dobara na kholein
        self._usb_ack = None; self._usb_ack_t = 0      # @@OK / @@ERR (Live: ginti 0)
        self._usb_ipc = None; self._usb_ipc_t = 0      # U2.5: IPCHECK ka jawab (@@IPCHECK)
        self._usb_mb = None; self._usb_mb_t = 0        # U2.5: MB (PLC link haal) ka jawab (@@MB)
        self._usb_cld = None; self._usb_cld_t = 0      # U2.6: CLOUD (portal link haal) ka jawab (@@CLOUD)
        self._live_mode = {}; self._live_sess = None; self._live_quiet_until = 0
        self._boards = {}          # ip -> last status (network boards grid)
        self._ota_pause = False
        self._bridge_port = self._start_bridge()
        threading.Thread(target=self._ser_flusher, daemon=True).start()
        threading.Thread(target=self._usb_poller, daemon=True).start()
        threading.Thread(target=self._board_poller, daemon=True).start()

    # ---------- USB dashboard bridge: local http -> serial ----------
    def _start_bridge(self):
        api = self
        dash_old = os.path.join(RES, "dash.html"); dash_uni = os.path.join(RES, "dash_u.html")
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def _send(self, code, body, ct="text/plain; charset=utf-8"):
                b = body.encode("utf-8") if isinstance(body, str) else body
                self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store"); self.send_header("Access-Control-Allow-Origin", "*"); self.end_headers(); self.wfile.write(b)
            def do_GET(self):
                u = urlparse(self.path)
                dash_path = dash_uni if (api._usb_data and '"auto":1' in api._usb_data and os.path.exists(dash_uni)) else dash_old
                if u.path in ("/", "/index.html"):
                    try:
                        h = open(dash_path, encoding="utf-8").read()
                    except Exception: return self._send(500, "dash.html missing")
                    nopw = "false" if api._usb_pw_board() else "true"          # U2.9+: USB par badlav = board password; purana firmware = cable hi kaafi
                    h = h.replace("window.IS_PREVIEW=(", "window.NO_PW=" + nopw + ";window.IS_PREVIEW=false;window.IS_PREVIEW_ORIG=(")
                    return self._send(200, h, "text/html; charset=utf-8")
                if u.path == "/api/data":
                    if api._usb_data and time.time() - api._usb_data_t < 15: return self._send(200, api._usb_data, "application/json")
                    return self._send(503, "USB: no data (connect in the Terminal tab)")
                if u.path == "/api/reasons": return self._send(200, api._usb_reasons, "application/json")
                if u.path == "/api/config":
                    js = api._usb_cmd_wait("CFGGET", "_usb_cfg", 3) or api._usb_cfg
                    return self._send(200, js, "application/json") if js else self._send(503, "USB: config not received")
                if u.path == "/api/mb":                                       # U2.5: PLC link haal (USB dashboard)
                    qq = {k: v[0] for k, v in parse_qs(u.query).items()}
                    if qq.get("cmd") == "poll": api.serial_send("MB POLL")
                    js = api._usb_cmd_wait("MB", "_usb_mb", 2.5)
                    return self._send(200, js, "application/json") if js else self._send(503, "USB: PLC status not received (U2.5?)")
                if u.path == "/api/cloud":                                    # U2.6: cloud portal haal (USB dashboard)
                    qq = {k: v[0] for k, v in parse_qs(u.query).items()}
                    if qq.get("cmd") == "hello": api.serial_send("CLOUD HELLO")
                    js = api._usb_cmd_wait("CLOUD", "_usb_cld", 2.5)
                    return self._send(200, js, "application/json") if js else self._send(503, "USB: cloud status not received (U2.6?)")
                if u.path == "/api/ipcheck":                                  # U2.5
                    qq = {k: v[0] for k, v in parse_qs(u.query).items()}
                    ipq = qq.get("ip", "").strip(); pq = qq.get("port", "0").strip()
                    if not re.match(r"^\d{1,3}(\.\d{1,3}){3}$", ipq) or not pq.isdigit(): return self._send(200, '{"ok":false,"err":"Invalid IP"}', "application/json")
                    js = api._usb_cmd_wait(f"IPCHECK {ipq} {pq}", "_usb_ipc", 5)
                    return self._send(200, js, "application/json") if js else self._send(503, "USB: no reply to IP check (U2.5?)")
                if u.path == "/bridge": return self._send(200, json.dumps({"serial": api._ser_running, "data_age": (time.time() - api._usb_data_t) if api._usb_data else None, "dash": os.path.exists(dash_path)}), "application/json")
                if u.path == "/update": return self._send(200, "<html><body style='font-family:sans-serif;padding:20px'>USB mode: use the <b>USB Flash</b> tab in Studio to load firmware.</body></html>", "text/html")
                return self._send(200, "[]" if u.path.startswith("/api/") else "", "application/json")
            def do_POST(self):
                u = urlparse(self.path); n = int(self.headers.get("Content-Length", 0)); body = self.rfile.read(n).decode("utf-8", "replace") if n else ""
                q = {k: v[0] for k, v in parse_qs(body).items()}; q.update({k: v[0] for k, v in parse_qs(u.query).items()})
                cmd = None
                gated = u.path in ("/api/config", "/api/ethcfg", "/api/shifts", "/api/reset", "/api/reboot") or (u.path == "/api/apiq" and q.get("do") == "clr") \
                    or (u.path == "/api/mnt" and q.get("do") == "reset") or (u.path == "/api/alert" and q.get("do") in ("test", "clr"))
                if gated:                                       # U2.9: dashboard ka pw = board ko AUTH (purana firmware = seedha)
                    g = api._usb_gate(q.get("pw", ""))
                    if g: return self._send(429 if g.get("lock") else 401 if g.get("auth") else 503, json.dumps(g), "application/json")
                if u.path == "/api/config":                     # universal firmware: U2.9 se USB par bhi password (upar gate)
                    kv = {k: v for k, v in q.items() if k != "pw"}
                    for k, v in kv.items(): api.serial_send(f"CFGSET {k}={v}".replace("\n", " ")); time.sleep(0.03)
                    ok = api.serial_send("CFGSAVE")
                    return self._send(200 if ok else 503, json.dumps({"ok": ok, "n": len(kv), "reboot": False}), "application/json")
                if u.path == "/api/act":                        # U2.0: Reject +1 / Batch reset / Operator call (dashboard ke button)
                    w = q.get("do", "")
                    if w == "part" and re.match(r"^\d{1,2}$", q.get("n", "")): w = "part " + q["n"]          # U2.3
                    elif w not in ("reject", "batch", "call", "callclr"):
                        return self._send(400, json.dumps({"ok": False, "err": "do = reject / batch / call / callclr / part"}), "application/json")
                    ok = api.serial_send("ACT " + w)
                    return self._send(200 if ok else 503, json.dumps({"ok": ok, "err": "" if ok else "USB not connected"}), "application/json")
                if u.path == "/api/reason" and (q.get("reason") or q.get("r")): cmd = "REASON " + (q.get("reason") or q.get("r"))
                elif u.path == "/api/setoperator": cmd = "OP " + q.get("op", "")
                elif u.path == "/api/procmin":
                    if "inonly" in q: cmd = "INONLY " + q["inonly"]
                    elif "cycto" in q: cmd = "CYCTO " + q["cycto"]
                    else: cmd = "PROCMIN " + q.get("sec", "0")
                elif u.path == "/api/invert":
                    for k in ("run", "seq", "pwr", "est"):
                        if k in q: api.serial_send(f"INVERT {k} {q[k]}")
                    return self._send(200, "OK")
                elif u.path == "/api/ethcfg":
                    ip = q.get("ip", "").strip()
                    cmd = "ETHCFG DHCP" if not ip else f"ETHCFG {ip} {q.get('gw','').strip()} {q.get('mask','').strip()}".strip()
                elif u.path == "/api/shifts":
                    cmd = "SHIFTRESET" if q.get("reset") else f"SHIFTS {q.get('s1','')} {q.get('s2','')} {q.get('s3','')}"
                elif u.path == "/api/reset": cmd = "RESET"
                elif u.path == "/api/apiq" and q.get("do") == "clr": cmd = "APIQ CLR"
                elif u.path == "/api/mnt" and q.get("do") == "reset" and re.match(r"^[0-3]$", q.get("i", "")):     # U2.3
                    ok = api.serial_send("MNT RESET " + q["i"])
                    return self._send(200 if ok else 503, json.dumps({"ok": ok, "err": "" if ok else "USB not connected"}), "application/json")
                elif u.path == "/api/alert" and q.get("do") in ("test", "clr"):                                     # U2.4
                    a = api._usb_cmd_wait("ALERT TEST" if q["do"] == "test" else "ALERT CLR", "_usb_ack", 2.5)
                    ok = bool(a and a.startswith("@@OK"))
                    err = "" if ok else ("USB: board did not reply" if a is None else (a[len("@@ERR alert"):].strip() if a.startswith("@@ERR alert") else "This firmware has no phone alerts (install U2.4)"))
                    return self._send(200 if ok else 400, json.dumps({"ok": ok, "err": err}), "application/json")
                elif u.path == "/api/reboot": cmd = "REBOOT"
                elif u.path == "/api/reasons":
                    return self._send(200, "USB mode: connect over LAN/WiFi to change the reason list/time")
                if cmd:
                    ok = api.serial_send(cmd); return self._send(200 if ok else 503, "OK" if ok else "USB not connected")
                return self._send(200, "USB mode: this setting works only over LAN/WiFi")
        class Srv(ThreadingHTTPServer):
            allow_reuse_address = False      # Windows: reuse = doosra Studio bhi wahi port le leta (USB dashboard galat Studio se baat karta)
        for port in range(8765, 8790):
            try:
                srv = Srv(("127.0.0.1", port), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); return port
            except OSError: continue
        return 0
    def _usb_poller(self):
        n = 0
        while True:
            time.sleep(2)
            if self._usb_poll and self._ser_running and self._ser:
                self.serial_send("JSON"); n += 1
                if n % 15 == 1: self.serial_send("REASONS")
    def usb_dash(self, on, port="", baud="115200"):
        self._usb_poll = bool(on)
        if on:
            if not self._ser_running and port:
                r = self.serial_open(port, baud)
                if r != "OK": return {"port": self._bridge_port, "err": r}
                time.sleep(0.3)
            if self._ser_running: self.serial_send("PING"); self.serial_send("JSON"); self.serial_send("REASONS")
        return {"port": self._bridge_port, "serial": self._ser_running}
    def usb_status(self):
        return {"serial": self._ser_running, "fresh": bool(self._usb_data and time.time() - self._usb_data_t < 6), "port": self._bridge_port}

    # ---------- network boards grid ----------
    def boards_list(self):
        out = []; bp = self._cfg.get("board_plant", {}); plants = self.plants_list()
        for ip, b in list(self._boards.items()):
            d = b.get("data") or {}
            site = d.get("site", "")
            plant = bp.get(ip) or (site if site in plants else "")
            out.append({"ip": ip, "online": b.get("ok", False), "name": d.get("machine") or b.get("name") or ip, "id": d.get("machineId", ""), "site": site, "plant": plant, "state": str(d.get("state", "")).upper(), "count": d.get("count", ""), "powerOk": d.get("powerOk"), "estop": d.get("estop", 0), "err": b.get("err", "")})
        out.sort(key=lambda x: (not x["online"], x["name"])); return out
    # ---------- plants (JCI / EKC / ...) ----------
    def plants_list(self):
        pl = self._cfg.get("plants")
        if not isinstance(pl, list) or not pl: pl = ["EKC", "JCI"]; self._cfg["plants"] = pl; save_cfg(self._cfg)
        try:   # sketches me jo SITE_NAME mile wo plant list me apne aap
            for d in os.listdir(SK_DIR) if os.path.isdir(SK_DIR) else []:
                for f in glob.glob(os.path.join(SK_DIR, d, "*.ino")):
                    site = self._sk_ident(f)[1]
                    if site and site not in pl: pl.append(site); self._cfg["plants"] = pl; save_cfg(self._cfg)
        except Exception: pass
        return pl
    def plant_cur(self, name=None):
        if name is not None: self._cfg["cur_plant"] = name; save_cfg(self._cfg)
        return self._cfg.get("cur_plant", "")
    def plants_add(self, name):
        name = (name or "").strip()[:24]
        if not name: return False
        pl = self.plants_list()
        if name not in pl: pl.append(name); self._cfg["plants"] = pl; save_cfg(self._cfg)
        return True
    def plants_remove(self, name):
        pl = [x for x in self.plants_list() if x != name]; self._cfg["plants"] = pl or ["EKC"]
        bp = self._cfg.get("board_plant", {}); self._cfg["board_plant"] = {k: v for k, v in bp.items() if v != name}; save_cfg(self._cfg); return True
    def plants_rename(self, old, new):
        new = (new or "").strip()[:24]
        if not new or old == new: return False
        self._cfg["plants"] = [new if x == old else x for x in self.plants_list()]
        bp = self._cfg.get("board_plant", {}); self._cfg["board_plant"] = {k: (new if v == old else v) for k, v in bp.items()}; save_cfg(self._cfg); return True
    def boards_set_plant(self, ip, plant):
        bp = self._cfg.get("board_plant", {})
        if plant: bp[ip] = plant
        else: bp.pop(ip, None)
        self._cfg["board_plant"] = bp; save_cfg(self._cfg); return True
    def discover(self, wait=1.2, targets=None, add=False):
        """U2.4: har PC network par UDP broadcast "RECTROFIT?" -> U2.4+ board naam / ID / IP / MAC bata dete hain (1-2 s, IP likhna nahi).
        add = mile hue board grid me jodo (Scan button). IP badli (MAC wahi) = purani IP ki jagah nayi (grid, plant, password)."""
        socks, found, locs = [], {}, []
        try:
            if targets is None:
                locs = self._pc_ips(); prim = self._pc_ip_for("8.8.8.8")
                if prim and prim not in locs and not prim.startswith(("127.", "169.254.")): locs.append(prim)
            else: locs = ["127.0.0.1"]
            for lip in locs:
                try:
                    sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                except OSError: continue
                try:
                    sk.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1); sk.bind((lip, 0)); sk.setblocking(False)
                    dst = [tuple(t) for t in targets] if targets is not None else [("255.255.255.255", DISC_PORT), (".".join(lip.split(".")[:3]) + ".255", DISC_PORT)]
                    for d in dst:
                        try: sk.sendto(b"RECTROFIT?", d)
                        except OSError: pass
                    socks.append(sk)
                except OSError:
                    sk.close()
            end = time.time() + min(max(float(wait or 1.2), 0.3), 4.0)
            while socks and time.time() < end:
                rd, _, _ = select.select(socks, [], [], max(0.02, end - time.time()))
                for sk in rd:
                    try: data, addr = sk.recvfrom(2048)
                    except OSError: continue
                    try: j = json.loads(data.decode("utf-8", "replace"))
                    except ValueError: continue
                    if not isinstance(j, dict) or j.get("rf") != 1: continue
                    mac = str(j.get("mac") or "").upper()
                    if not re.match(r"^[0-9A-F]{2}(:[0-9A-F]{2}){5}$", mac): continue
                    t = lambda k, n=40: str(j.get(k) or "")[:n]
                    b = {"mac": mac, "ip": addr[0], "lan": t("ip", 15), "wifi": t("wifiIp", 15), "ap": t("apIp", 15), "id": t("id", 24), "name": t("name"),
                         "site": t("site", 24), "fw": t("fw", 12), "state": t("state", 10).upper(), "count": j.get("count") if isinstance(j.get("count"), int) else "",
                         "new": bool(j.get("new")), "board": j.get("board") if isinstance(j.get("board"), int) else 0, "via": sk.getsockname()[0]}
                    o = found.get(mac)
                    if not o or (b["ip"] == b["lan"] and o["ip"] != o["lan"]): found[mac] = b      # LAN wali IP pehle
        finally:
            for sk in socks:
                try: sk.close()
                except Exception: pass
        l = sorted(found.values(), key=lambda b: (b["new"], b["name"].lower(), b["ip"]))
        moved = self._disc_apply(l, bool(add))
        return {"ok": True, "boards": l, "moved": moved, "pc": locs}
    def _disc_apply(self, l, add):
        mm = dict(self._cfg.get("board_mac") or {}); moved = []; ch = False
        for b in l:
            mac, new = b["mac"], b["ip"]; old = mm.get(mac)
            if old and old != new:
                moved.append({"mac": mac, "old": old, "new": new, "name": b["name"] or b["id"]})
                if old in self._boards: self._boards.pop(old, None); self._boards.setdefault(new, {"ok": False, "name": b["name"]})
                bp = dict(self._cfg.get("board_plant") or {})
                if old in bp and new not in bp: bp[new] = bp.pop(old); self._cfg["board_plant"] = bp
                pm = dict(self._cfg.get("pw_map") or {})
                if old in pm and new not in pm: pm[new] = pm.pop(old); self._cfg["pw_map"] = pm
                if self._cfg.get("ip") == old: self._cfg["ip"] = new
                ch = True
            if old != new: mm[mac] = new; ch = True
            if add and new not in self._boards: self._boards.setdefault(new, {"ok": False, "name": b["name"]}); ch = True
        if ch:
            self._cfg["board_mac"] = mm; self._cfg["boards"] = sorted(self._boards.keys()); save_cfg(self._cfg)
        return moved
    def boards_add(self, ip, name=""):
        ip = ip.strip()
        try: ipaddress.ip_address(ip)
        except Exception: return False
        self._boards.setdefault(ip, {"ok": False, "name": name}); self._cfg["boards"] = sorted(self._boards.keys()); save_cfg(self._cfg); return True
    def boards_remove(self, ip):
        self._boards.pop(ip, None); self._cfg["boards"] = sorted(self._boards.keys()); save_cfg(self._cfg); return True
    def _board_poller(self):
        for ip in self._cfg.get("boards", []): self._boards.setdefault(ip, {"ok": False})
        while True:
            if self._ota_pause: time.sleep(1); continue
            ips = list(self._boards.keys())
            def one(ip):
                try:
                    r = requests.get(f"http://{ip}/api/data", timeout=2.5); r.raise_for_status()
                    self._boards[ip] = {"ok": True, "data": r.json(), "t": time.time()}
                except Exception as e:
                    b = self._boards.get(ip, {}); b.update({"ok": False, "err": str(e)[:60]}); self._boards[ip] = b
            if ips and requests:
                with ThreadPoolExecutor(max_workers=16) as ex: list(ex.map(one, ips))
            time.sleep(5)

    # ---------- push to UI ----------
    def _js(self, fn, *args):
        try: self._win.evaluate_js(f"{fn}({','.join(json.dumps(a) for a in args)})")
        except Exception: pass
    def _log(self, where, line, cls=""): self._js("uiLog", where, line, cls)
    def _ser_flusher(self):
        while True:
            time.sleep(0.12)
            with self._ser_lock:
                if not self._ser_q: continue
                batch, self._ser_q = self._ser_q, []
            self._js("uiSerial", batch)

    # ---------- config ----------
    def get_cfg(self):
        c = dict(self._cfg); c.setdefault("fqbn", DEFAULT_FQBN); c.setdefault("ota_pw", "CHANGE_ME"); c.setdefault("code_pw", "CHANGE_ME"); c.setdefault("subnet", self._guess_subnet())
        c["boards"] = [b[0] for b in BOARDS]; c["board_info"] = BOARD_INFO; c["esptool"] = bool(esptool); c["pyserial"] = bool(serial); c["cli"] = find_cli() or ""
        c["version"] = VERSION; c["fw_dir"] = FW_DIR; c["sk_dir"] = SK_DIR
        return c
    def set_cfg(self, kv):
        self._cfg.update(kv); save_cfg(self._cfg); return True
    def _guess_subnet(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]; s.close()
            return str(ipaddress.ip_network(ip + "/24", strict=False))
        except Exception: return "192.168.2.0/24"
    def pick_file(self, kind="bin", save=False, name=""):
        ft = {"bin": ("Firmware (*.bin)",), "json": ("Machine profile (*.json)",), "fw": ("Firmware or sketch (*.bin;*.ino)", "Firmware (*.bin)", "Arduino sketch (*.ino)"), "ino": ("Arduino sketch (*.ino)",), "txt": ("Text (*.txt)",), "any": ("All files (*.*)",)}.get(kind, ("All files (*.*)",))
        try:
            if save:
                r = self._win.create_file_dialog(webview.SAVE_DIALOG, save_filename=name)
            else:
                r = self._win.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=ft)
        except Exception as e: return ""
        if isinstance(r, (list, tuple)): r = r[0] if r else ""
        return r or ""
    def open_url(self, u): webbrowser.open(u); return True
    def open_folder(self, which):
        p = FW_DIR if which == "fw" else SK_DIR
        try:
            if sys.platform.startswith("win"): os.startfile(p)
            elif sys.platform == "darwin": os.system(f'open "{p}"')
            else: os.system(f'xdg-open "{p}"')
        except Exception: pass
        return True

    # ---------- ports ----------
    def list_ports(self):
        out = []
        if serial:
            for p in serial.tools.list_ports.comports():
                out.append({"dev": p.device, "desc": (p.description or "").replace("(" + p.device + ")", "").strip(), "esp": any(k in (p.description or "").lower() for k in ("esp", "usb jtag", "ch340", "cp210", "silicon", "serial"))})
        return out

    # ---------- esptool ----------
    def _cmd(self, n): return n.replace("_", "-") if ESPTOOL_MAJOR >= 5 else n
    def _after(self, chip):
        # ESP32-S3 USB (JTAG/serial) par Windows me RTS wala "hard reset" board ko download mode me chhod deta hai
        # (RGB band, serial chup, firmware nahi chalta). Watchdog reset chip ko seedha flash se chalata hai.
        if chip == "esp32s3" and ESPTOOL_MAJOR >= 5: return "watchdog-reset"
        return self._cmd("hard_reset")
    def _base(self, chip, port, baud=None):
        a = ["--chip", chip, "--port", port]
        if baud: a += ["--baud", str(baud)]
        a += ["--before", self._cmd("default_reset"), "--after", self._after(chip)]
        return a
    def _run_esptool(self, argv, title):
        if esptool is None: self._log("flash", "esptool is not installed:  pip install esptool", "err"); return False
        if self._busy: self._log("flash", "Another task is still running", "err"); return False
        if self._ser_running: self.serial_close(); self._js("uiSerialClosed")
        self._busy = True; self._js("uiBusy", True)
        self._log("flash", f"===== {title}  {datetime.datetime.now():%H:%M:%S} =====", "info"); self._log("flash", "> esptool " + " ".join(argv), "info")
        def work():
            ok = False
            try:
                # alag process me (frozen exe: khud ko --esptool mode me chalao), taaki stdout/threads me jhol na ho
                cmd = ([sys.executable, "--esptool"] if getattr(sys, "frozen", False) else [sys.executable, "-m", "esptool"]) + argv
                kw = {}
                if sys.platform.startswith("win"): kw["creationflags"] = 0x08000000     # CREATE_NO_WINDOW
                p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, **kw)
                for line in p.stdout:
                    for l in line.replace("\r", "\n").split("\n"):
                        l = l.rstrip()
                        if l: self._log("flash", l, "err" if re.search(r"error|fail", l, re.I) else ("ok" if re.search(r"verified|Hard resetting|erase completed|Leaving", l) else ""))
                p.wait(); ok = (p.returncode == 0)
            except Exception as e: self._log("flash", f"ERROR: {e}", "err")
            self._log("flash", "===== " + ("DONE OK ✔" if ok else "FAILED ✖ — hold the BOOT button and FLASH again, or use speed 115200") + " =====", "ok" if ok else "err")
            if ok and "--after" in argv and argv[argv.index("--after") + 1] != "no-reset":
                self._log("flash", "Board restarted by itself. If the RGB LED does not light up within 5 s, press the RST button on the board (or unplug and reconnect the USB cable).", "info")
            self._busy = False; self._js("uiBusy", False)
        threading.Thread(target=work, daemon=True).start(); return True
    def chip_info(self, port, board):
        chip = BOARDS[int(board)][1]; return self._run_esptool(self._base(chip, port) + [self._cmd("chip_id")], "CHIP INFO")
    def erase(self, port, board):
        chip = BOARDS[int(board)][1]; return self._run_esptool(self._base(chip, port) + [self._cmd("erase_flash")], "ERASE FLASH")
    def _boot_app0(self):
        p = os.path.join(FW_DIR, "boot_app0.bin")
        if not os.path.exists(p) or os.path.getsize(p) != 8192:
            with open(p, "wb") as f: f.write(b"\xff" * 8192)
        return p
    def flash(self, port, board, fw, erase, baud):
        if not port: self._log("flash", "Select a port", "err"); return False
        if not fw or not os.path.exists(fw): self._log("flash", "Select a firmware .bin", "err"); return False
        name, chip, boot_off = BOARDS[int(board)]
        low = fw.lower()
        if low.endswith(".ino.merged.bin") and not erase:
            # merged = poori 16 MB image -> settings (static IP, WiFi, count) mit jaate. Saath me app+bootloader+partitions ho to wahi likho (settings bache)
            base = fw[:-len(".ino.merged.bin")]
            app, bl, pt = base + ".ino.bin", base + ".ino.bootloader.bin", base + ".ino.partitions.bin"
            if all(os.path.exists(x) for x in (app, bl, pt)):
                self._log("flash", "Writing bootloader+partitions+app instead of merged.bin -> board settings (IP/WiFi/count) stay safe. For the full image, tick 'Erase'.", "info")
                fw = app; low = fw.lower()
            else:
                self._log("flash", "WARNING: merged.bin writes the whole flash -> static IP / WiFi / count will be erased (set them again in Settings afterwards)", "err")
        if low.endswith("merged.bin"):
            parts = [("0x0", fw)]
        else:
            base = fw[:-8] if low.endswith(".ino.bin") else os.path.splitext(fw)[0]
            bl = next((x for x in (base + ".ino.bootloader.bin", base + ".bootloader.bin") if os.path.exists(x)), None)
            pt = next((x for x in (base + ".ino.partitions.bin", base + ".partitions.bin") if os.path.exists(x)), None)
            if bl and pt:
                parts = [(hex(boot_off), bl), ("0x8000", pt), ("0xe000", self._boot_app0()), ("0x10000", fw)]
            else:
                if erase: self._log("flash", "An app-only .bin cannot be used with Erase — use merged.bin (or keep bootloader+partitions in the same folder)", "err"); return False
                parts = [("0x10000", fw)]; self._log("flash", "app only @0x10000 (the bootloader must already be on the board)", "info")
        argv = self._base(chip, port, baud) + [self._cmd("write_flash")]
        if erase: argv.append("--erase-all")
        argv += ["-z", self._cmd("--flash_size"), "detect"]
        for off, p in parts: argv += [off, p]
        kb = sum(os.path.getsize(p) for _, p in parts) // 1024
        return self._run_esptool(argv, f"FLASH {chip}  {len(parts)} file  {kb} KB")

    # ---------- serial ----------
    def serial_open(self, port, baud):
        if serial is None: return "pyserial is not installed"
        if self._ser_running: self.serial_close()
        if self._busy: return "Flash is in progress"
        try:
            # DTR/RTS pehle se LOW -> port kholne par board RESET nahi hota (count / state chalta rahe)
            s = serial.Serial(); s.port = port; s.baudrate = int(baud); s.timeout = 0.2; s.dsrdtr = False; s.rtscts = False
            try: s.dtr = False; s.rts = False
            except Exception: pass
            s.open(); self._ser = s
        except Exception as e: return f"Could not open the port: {e}  (close Arduino Serial Monitor / any other program using it)"
        self._ser_running = True; self._ser_hold = False
        def reader():
            buf = b""
            while self._ser_running and self._ser:
                try: data = self._ser.read(512)
                except Exception as e:
                    with self._ser_lock: self._ser_q.append(f"--- port error: {e} ---")
                    self._ser_running = False; self._js("uiSerialClosed"); return
                if not data: continue
                buf += data
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    t = line.decode("utf-8", "replace").rstrip("\r")
                    if t.startswith("@@LIVE "):                       # Live tab (universal U1.1+)
                        self._usb_live = t[7:].strip(); self._usb_live_t = time.time(); continue
                    if t.startswith("@@DATA "):
                        js = t[7:].strip()
                        try:
                            json.loads(js); self._usb_data = js; self._usb_data_t = time.time()
                            if time.time() > getattr(self, "_live_quiet_until", 0):
                                with self._ser_lock: self._ser_q.append(f"--- USB dashboard data OK ({len(js)} bytes) ---")
                        except Exception as e:
                            with self._ser_lock: self._ser_q.append(f"--- USB data JSON INVALID ({len(js)} bytes): {e} | {js[:80]}… ---")
                        continue
                    if t.startswith("@@REASONS "): self._usb_reasons = t[10:]; continue
                    if t.startswith("@@IPCHECK "): self._usb_ipc = t[10:].strip(); self._usb_ipc_t = time.time(); continue   # U2.5
                    if t.startswith("@@MB "): self._usb_mb = t[5:].strip(); self._usb_mb_t = time.time(); continue
                    if t.startswith("@@CLOUD "): self._usb_cld = t[8:].strip(); self._usb_cld_t = time.time(); continue
                    if t.startswith("@@AUTH ") or t == "@@ERR unknown: AUTH?": self._usb_ack = t; self._usb_ack_t = time.time(); continue   # U2.9 USB password haal (terminal me nahi)
                    if t.startswith("@@OK ") or t.startswith("@@ERR "): self._usb_ack = t; self._usb_ack_t = time.time()   # Live: SENCLR / RESET ka jawab
                    if t.startswith("@@CFG "):
                        self._usb_cfg = t[6:].strip(); self._usb_cfg_t = time.time()
                        with self._ser_lock: self._ser_q.append(f"--- machine config received ({len(self._usb_cfg)} bytes) ---")
                        continue
                    with self._ser_lock: self._ser_q.append(t)
        threading.Thread(target=reader, daemon=True).start(); return "OK"
    def serial_close(self):
        self._ser_running = False
        try:
            if self._ser: self._ser.close()
        except Exception: pass
        self._ser = None; return True
    def serial_release(self):
        """User ne port chhoda (Terminal Disconnect / '⏏ Port chhodo'): band karo aur Live / Setup apne aap dobara na kholein"""
        self._usb_poll = False; self.serial_close(); self._ser_hold = True; return True
    def serial_state(self):
        op = bool(self._ser_running and self._ser)
        out = {"open": op, "port": (getattr(self._ser, "port", "") or "") if op else "", "hold": self._ser_hold, "busy": bool(self._busy)}
        if op:                 # USB par laga board: uski IP seedhi dikhao (har 10 s ek chupchap JSON, terminal me line nahi)
            now = time.time()
            if now - self._usb_data_t > 8 and now - getattr(self, "_usb_ip_ask", 0) > 10 and not self._busy:
                self._usb_ip_ask = now; self._live_quiet_until = max(getattr(self, "_live_quiet_until", 0), now + 3); self.serial_send("JSON")
            if self._usb_data and now - self._usb_data_t < 30:
                try:
                    d = json.loads(self._usb_data); ok = lambda v: str(v or "") if str(v or "") not in ("", "0.0.0.0") else ""
                    out["usb"] = {"name": str(d.get("machine") or "")[:40], "id": str(d.get("machineId") or "")[:24], "fw": str(d.get("fw") or "")[:12],
                                  "ip": ok(d.get("ip")), "wifi": ok(d.get("wifiIp")), "mac": str(d.get("mac") or "")[:17]}
                except Exception: pass
        return out
    def serial_send(self, text):
        if not (self._ser_running and self._ser): return False
        try: self._ser.write((text + "\n").encode()); return True
        except Exception: return False
    def save_text(self, text, name):
        p = self.pick_file("txt", save=True, name=name)
        if not p: return ""
        with open(p, "w", encoding="utf-8") as f: f.write(text)
        return p

    # ---------- network check (OTA / setup se pehle) ----------
    @staticmethod
    def _pc_ip_for(target):
        """PC ka woh IP jis raaste se 'target' tak packet jayega (sirf route lookup, packet nahi bhejta)"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect((target, 80)); ip = s.getsockname()[0]; s.close(); return ip
        except Exception: return ""
    @staticmethod
    def _pc_ips():
        ips = set()
        try:
            for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET): ips.add(a[4][0])
        except Exception: pass
        return sorted(x for x in ips if not x.startswith("127.") and not x.startswith("169.254."))
    def net_check(self, ip):
        """board tak raasta hai? nahi to kyun (alag subnet / VPN / board off) — saaf Hinglish message"""
        ip = (ip or "").strip()
        try: ipaddress.ip_address(ip)
        except Exception: return {"ok": False, "msg": "Invalid board IP"}
        pcs = self._pc_ips(); via = self._pc_ip_for(ip)
        same = any(ipaddress.ip_address(ip) in ipaddress.ip_network(x + "/24", strict=False) for x in pcs)
        out = {"ok": False, "pc": pcs, "via": via, "same": same}
        t0 = time.time()
        try:
            with socket.create_connection((ip, 80), timeout=3.0): pass
            out["ok"] = True; out["ms"] = int((time.time() - t0) * 1000)
        except Exception as e:
            net = ".".join(ip.split(".")[:3]) + ".x"
            if not same:
                out["msg"] = (f"No route to board {ip}. IPs of this PC: {', '.join(pcs) or '?'} — the board network {net} is different. "
                              f"Connect the PC to the plant LAN ({net}) (LAN cable / plant WiFi), connect the VPN if you use one, or do the OTA via the Fleet server.")
            else:
                out["msg"] = f"Board {ip} is not responding ({str(e)[:50]}). Same network — is the board ON? LAN cable? Correct IP? (try Scan LAN)"
            return out
        try:
            d = requests.get(f"http://{ip}/api/data", timeout=5).json()
            out.update({"name": d.get("machine", ""), "id": d.get("machineId", ""), "fw": d.get("fw", ""), "state": d.get("state", ""), "universal": d.get("auto") == 1, "ethCfg": d.get("ethCfg") or {}, "site": d.get("site", "")})
            out["msg"] = f"Board found ({out['ms']} ms): {out['name'] or '?'} ({out['id']}) · FW {out['fw'] or 'old (per-machine)'}"
        except Exception as e:
            out["msg"] = f"Board port 80 is open but /api/data was not found ({str(e)[:60]})"
        return out

    # ---------- 3.5: firmware signature (U3.0 board LAN par sirf signed firmware leta hai) ----------
    @staticmethod
    def _sign_key_file():
        """is PC par gupt sign key (fwsign.py keygen -> RECTROFIT\\_FW_SIGN_KEY\\). Mili = Studio OTA se pehle khud sign kare. Key ka andar ka data kabhi log nahi."""
        c = []; e = (os.environ.get("RF_SIGN_KEY_DIR") or "").strip()
        if e: c.append(os.path.join(e, "fw_sign_private.key"))
        d = HERE
        for _ in range(4): c.append(os.path.join(d, "_FW_SIGN_KEY", "fw_sign_private.key")); d = os.path.dirname(d)
        return next((p for p in c if os.path.isfile(p)), "")
    @staticmethod
    def _load_sign_key(path):
        with open(path, encoding="utf-8") as f: k = json.load(f)
        d = int(k["d"], 16); Q = rfsig._aff(rfsig._mul(d, rfsig.G))
        if rfsig.pub_bytes(Q).hex() != k.get("pub"): raise ValueError("signing key file is corrupted (public key does not match)")
        return d, Q
    def _fw_sig(self, fw, sign=True):
        """-> (signature dict ya None, .bin ka version, message). .bin ke saath wali .rfsig mile aur match kare = wahi;
        warna (sign=True aur is PC par key) = abhi sign karke .rfsig bana do (purani galat .rfsig -> .rfsig.old)"""
        if rfsig is None: return None, "", "signature module missing in Studio"
        try:
            with open(fw, "rb") as f: b = f.read()
        except OSError as e: return None, "", str(e)
        try: ver = rfsig.fw_ver(b)
        except ValueError as e: return None, "", str(e)
        if ver.startswith("U") and self._fw_ge(ver, 3, 3) and not any(m.group(1).decode() == ver for m in LINK_RE.finditer(b)):    # 3.8
            return None, ver, "the portal-link code was removed from this firmware (no RFLINK mark) — U3.3+ must stay linked to the company portal, so it is not signed / not sent"
        sp = fw + ".rfsig"; bad = ""
        if os.path.exists(sp):
            try:
                with open(sp, encoding="utf-8") as f: sj = json.load(f)
                good, bad, _ = rfsig.check_sig(b, sj)
            except Exception as e: good, bad = False, f"unreadable .rfsig ({str(e)[:60]})"
            if good: return sj, ver, f"signed ({os.path.basename(sp)}, key {sj.get('key') or '?'})"
        kp = self._sign_key_file()
        if not kp: return None, ver, (f"{os.path.basename(sp)} is wrong: {bad}" if bad else "not signed (no .rfsig next to the .bin)") + " — and no signing key on this PC"
        if not sign: return None, ver, ("the .rfsig does not match — " if bad else "not signed yet — ") + "Studio signs it with this PC's key at upload"
        try:
            d, Q = self._load_sign_key(kp); sj = rfsig.make_sig(b, d, Q)
            if bad and os.path.exists(sp): os.replace(sp, sp + ".old")
            with open(sp, "w", encoding="utf-8") as f: json.dump(sj, f)
            return sj, ver, f"signed now with this PC's key (id {sj['key']}) -> {os.path.basename(sp)}" + (f" (old .rfsig did not match: {bad} — kept as .rfsig.old)" if bad else "")
        except Exception as e: return None, ver, f"signing failed: {str(e)[:100]}"
    def fw_sig_info(self, path):
        """OTA tab: chuni .bin signed hai? (sign nahi karta)"""
        path = (path or "").strip()
        if not path or not os.path.isfile(path): return {"ok": False}
        sj, ver, msg = self._fw_sig(path, sign=False)
        return {"ok": True, "ver": ver, "signed": bool(sj), "can_sign": bool(self._sign_key_file()), "msg": msg, "u3": self._fw_ge(ver, 3, 0)}

    # ---------- OTA / scan ----------
    def ota(self, ip, pw, fw, keep_ip=True):
        if requests is None: return "requests is not installed"
        ip = (ip or "").strip()
        if not ip or not fw or not os.path.exists(fw): return "Both IP and .bin are required"
        if fw.lower().endswith("merged.bin"): return "merged.bin cannot be sent by OTA — choose *.ino.bin"
        try:
            with open(fw, "rb") as f:
                if f.read(1) != b"\xe9": return "This does not look like an ESP32 app .bin (first byte is not 0xE9) — choose *.ino.bin"
        except Exception as e: return str(e)
        if self._busy: return "busy"
        self._busy = True; self._js("uiBusy", True)
        uni_fw = "UNIVERSAL" in os.path.basename(fw).upper()
        def work():
            saved_poll = self._usb_poll; ok = False; auth_fail = None
            try:
                self._log("ota", f"===== OTA {os.path.basename(fw)} ({os.path.getsize(fw)//1024} KB) -> {ip}   {datetime.datetime.now():%H:%M:%S} =====", "info")
                chk = self.net_check(ip)
                if not chk["ok"]:
                    self._log("ota", "✖ " + chk["msg"], "err"); self._log("ota", "Upload not done. (The PC must be able to reach the board first.)", ""); return
                self._log("ota", "✔ " + chk["msg"] + (f" · PC {chk['via']}" if chk.get("via") else ""), "ok")
                try: lk = int((requests.get(f"http://{ip}/api/config", timeout=5).json() or {}).get("cldlink") or 0)      # 3.8: U3.3 board portal se juda?
                except Exception: lk = 0
                if lk:
                    self._log("ota", "✖ This board is linked to the company portal (U3.3+) — new firmware goes ONLY through portal OTA, with approval "
                                     "(portal → machine page → OTA, or Firmware tab → Send to machines). Nothing was sent; the board keeps its current firmware.", "err"); return
                old = chk
                # 3.5: U3.0+ board LAN par sirf SIGNED Universal U3.0+ leta hai -> upload se pehle hi saaf bata do
                bfw = chk.get("fw") or ""; b3 = self._fw_ge(bfw, 3, 0)
                sig, bver, smsg = self._fw_sig(fw, sign=True)
                if sig: self._log("ota", f"🔏 {bver}: {smsg}", "ok")
                elif b3:
                    self._log("ota", f"✖ Board has {bfw}: it takes only SIGNED firmware over LAN — {smsg}. Sign the .bin with SIGN_FIRMWARE.bat on the PC that has the key and keep the .rfsig next to the .bin (or update this board from the portal).", "err"); return
                else: self._log("ota", f"Firmware not signed ({smsg}) — this board ({bfw or 'old firmware'}) still takes it, boards with U3.0+ would refuse it", "")
                if b3 and not (bver.startswith("U") and self._fw_ge(bver, 3, 0)):
                    self._log("ota", f"✖ Board has {bfw}: over LAN it takes only Universal U3.0 or newer — {bver or 'this .bin'} would be refused (an older U2.x would accept unsigned code again). An older version only from the portal (super admin).", "err"); return
                prm = {"pw": pw}
                if sig: prm.update(sha=sig["sha256"], sig=sig["sig"])
                # purane per-machine firmware se universal par: IP code me tha (Preferences me nahi) -> pehle save karwa do, warna board DHCP par chala jayega
                if uni_fw and keep_ip and not chk.get("universal"):
                    ec = chk.get("ethCfg") or {}; eip = (ec.get("ip") or ip).strip(); egw = (ec.get("gw") or "").strip(); emk = (ec.get("mask") or "255.255.255.0").strip()
                    if not egw: egw = ".".join(eip.split(".")[:3]) + ".1"
                    try:
                        r = requests.post(f"http://{ip}/api/ethcfg", data={"ip": eip, "gw": egw, "mask": emk}, timeout=6)
                        self._log("ota", f"IP lock: {eip} / gw {egw} saved on the board ({r.status_code} {r.text.strip()[:40]}) — universal firmware will come up on this IP", "ok" if r.status_code == 200 else "err")
                    except Exception as e: self._log("ota", f"IP not saved ({e}) — after the OTA the board may switch to DHCP!", "err")
                self._usb_poll = False; self._ota_pause = True; self._js("uiOtaStart"); time.sleep(2.5)
                refused = False
                for attempt in (1, 2):
                    try:
                        t0 = time.time()
                        with open(fw, "rb") as f:
                            r = requests.post(f"http://{ip}/update", params=prm, files={"update": (os.path.basename(fw), f, "application/octet-stream")}, timeout=(8, 300), headers={"Connection": "close"})
                        txt = r.text.strip()[:240]
                        if r.status_code == 403 and "portal" in txt.lower():      # 3.8: U3.3 board portal se juda
                            self._log("ota", f"HTTP 403: {txt} — use portal OTA (with approval). Nothing was installed.", "err"); refused = True; break
                        if r.status_code == 403:      # 3.5: U3.0 board ne signature / version ki wajah se mana kiya (password sahi tha)
                            self._log("ota", f"HTTP 403: {txt} — the board refused this firmware (signature / version). Nothing was installed; the board keeps running its current firmware.", "err"); refused = True; break
                        if r.status_code in (401, 429) or "password" in txt.lower():
                            self._log("ota", f"HTTP {r.status_code}: {txt} — wrong board password (was it changed in Machine Setup → card 5?)", "err")
                            auth_fail = 1 if r.status_code == 429 else 0; break     # 3.4: UI password poochhe, board-wise yaad rakhe, OTA dobara
                        self._log("ota", f"HTTP {r.status_code}: {txt}  ({time.time()-t0:.0f} s)", "ok" if r.status_code == 200 else "err")
                        ok = r.status_code == 200 and "FAIL" not in txt.upper()
                        break
                    except requests.exceptions.ConnectTimeout:
                        self._log("ota", f"ERROR (try {attempt}): connect timeout to the board", "err")
                    except Exception as e:
                        self._log("ota", f"ERROR (try {attempt}): {str(e)[:160]}", "err")
                    if attempt == 1: self._log("ota", "Retrying in 10 s…", ""); time.sleep(10)
                if not ok:
                    if not refused: self._log("ota", "Check: correct password? *.ino.bin for the correct board? If the network is slow / on VPN, do the OTA via the Fleet server.", "")
                    return
                self._log("ota", "Upload OK — board is restarting, waiting for it to come back online (up to 60 s)…", "ok")
                back = None
                for _ in range(20):
                    time.sleep(3)
                    try: back = requests.get(f"http://{ip}/api/data", timeout=3).json(); break
                    except Exception: pass
                if not back:
                    self._log("ota", "Board did not come back within 60 s — check Dashboard / Scan LAN after 1-2 min. If it is not found, flash over USB.", "err"); return
                self._log("ota", f"✔ Board back online: {back.get('machine','?')} ({back.get('machineId','')}) · FW {back.get('fw') or 'old'} · {back.get('state','')}", "ok")
                # purane firmware ka naam / ID / site universal config me daal do (taaki NEW01 na dikhe)
                if back.get("auto") == 1 and not old.get("universal") and old.get("id"):
                    kv = {"pw": pw, "id": old.get("id", ""), "name": old.get("name", ""), "site": old.get("site", "")}
                    try:
                        r = requests.post(f"http://{ip}/api/config", data=kv, timeout=6)
                        self._log("ota", f"Machine name/ID copied to the universal config: {old.get('name')} ({old.get('id')}) — HTTP {r.status_code}. Now set sensors / steps / status URL in the 'Machine Setup' tab.", "ok")
                    except Exception as e: self._log("ota", f"Name/ID copy failed: {e}", "err")
            finally:
                self._ota_pause = False; self._usb_poll = saved_poll
                self._busy = False; self._js("uiBusy", False); self._js("uiOtaEnd")
                if auth_fail is not None: self._js("uiOtaAuth", ip, auth_fail)
        threading.Thread(target=work, daemon=True).start(); return "OK"
    def ota_fleet(self, fleet_url, fleet_pw, ips, fw):
        """PC board tak nahi pahunch sakta (VPN / alag network) -> Fleet server (plant LAN par) se OTA"""
        if requests is None: return "requests is not installed"
        fleet_url = (fleet_url or "").strip().rstrip("/")
        if fleet_url and not re.match(r"^https?://", fleet_url, re.I): fleet_url = "http://" + fleet_url
        ips = [x.strip() for x in re.split(r"[,\s]+", ips or "") if x.strip()]
        if not fleet_url or not ips or not fw or not os.path.exists(fw): return "Fleet URL, board IP and .bin are required"
        if fw.lower().endswith("merged.bin"): return "merged.bin cannot be sent by OTA — choose *.ino.bin"
        if self._busy: return "busy"
        self._cfg["fleet_url"] = fleet_url; save_cfg(self._cfg)
        self._busy = True; self._js("uiBusy", True)
        def work():
            try:
                s = requests.Session()
                self._log("ota", f"===== Fleet OTA: {os.path.basename(fw)} via {fleet_url} -> {', '.join(ips)} =====", "info")
                try: r = s.post(fleet_url + "/login", data={"password": fleet_pw}, timeout=(6, 15), allow_redirects=False)
                except Exception as e:
                    self._log("ota", f"✖ Could not reach the Fleet server: {str(e)[:120]} — check the Fleet URL / VPN", "err"); return
                if r.status_code not in (301, 302, 303) or r.headers.get("Location", "").rstrip("/").endswith("/login"):
                    self._log("ota", "✖ Fleet login failed — wrong password?", "err"); return
                self._log("ota", "✔ Fleet login OK, uploading firmware…", "ok")
                if self._cfg.get("fleet_pw") != fleet_pw: self._cfg["fleet_pw"] = fleet_pw; save_cfg(self._cfg)   # 3.4: sahi Fleet password yaad (har baar daalna nahi)
                with open(fw, "rb") as f:
                    r = s.post(fleet_url + "/api/fw/upload", files={"file": (os.path.basename(fw), f, "application/octet-stream")}, timeout=(6, 180))
                j = r.json() if r.headers.get("Content-Type", "").startswith("application/json") else {}
                if not j.get("ok"): self._log("ota", f"✖ upload failed: HTTP {r.status_code} {r.text[:120]}", "err"); return
                name = j.get("name") or os.path.basename(fw)
                # 3.5: U3.0+ board sirf signed leta hai -> .rfsig bhi Fleet server par (wo OTA ke saath bhejta hai)
                sig, bver, smsg = self._fw_sig(fw, sign=True)
                if sig:
                    try:
                        r2 = s.post(fleet_url + "/api/fw/upload", files={"file": (name + ".rfsig", json.dumps(sig).encode(), "application/json")}, timeout=(6, 30))
                        j2 = r2.json() if r2.headers.get("Content-Type", "").startswith("application/json") else {}
                    except Exception as e: j2 = {"error": str(e)[:80]}
                    if j2.get("ok"): self._log("ota", f"🔏 {bver}: {smsg} — .rfsig sent to the Fleet server", "ok")
                    else: self._log("ota", f"⚠ The Fleet server did not take the .rfsig ({j2.get('error') or 'old Fleet server'}) — boards with U3.0+ will refuse this OTA. Update rectrofit_fleet\\server.py on the Fleet PC.", "err")
                else: self._log("ota", f"⚠ Firmware not signed ({smsg}) — boards with U3.0+ will refuse it", "err")
                r = s.post(fleet_url + "/api/deploy", data={"name": name, "ips": ",".join(ips)}, timeout=(6, 20)); j = r.json()
                if not j.get("job"): self._log("ota", f"✖ deploy failed: {j.get('error') or r.text[:120]}", "err"); return
                jid = j["job"]; seen = 0; t0 = time.time()
                while time.time() - t0 < 900:
                    time.sleep(2)
                    try: j = s.get(f"{fleet_url}/api/job/{jid}", timeout=10).json()
                    except Exception: continue
                    lg = j.get("log", [])
                    for line in lg[seen:]: self._log("ota", "[fleet] " + line, "err" if re.search(r"ERROR|FAIL|HTTP [45]", line) else ("ok" if "DONE" in line or "HTTP 200" in line else ""))
                    seen = len(lg)
                    if j.get("done"): break
            except Exception as e: self._log("ota", f"ERROR: {e}", "err")
            finally: self._busy = False; self._js("uiBusy", False)
        threading.Thread(target=work, daemon=True).start(); return "OK"

    # ---------- Machine Setup (RECTROFIT UNIVERSAL firmware: /api/config ya USB CFGGET/CFGSET) ----------
    def _usb_cmd_wait(self, cmd, attr, timeout=4.0):
        if not (self._ser_running and self._ser): return None
        t0 = time.time(); self.serial_send(cmd)
        while time.time() - t0 < timeout:
            if getattr(self, attr + "_t", 0) > t0: return getattr(self, attr)
            time.sleep(0.05)
        return None
    def _usb_ensure(self, port, baud, user=True):
        """user=False (timer se, jaise Live ka har poll): port chhoda hua ho to dobara mat kholo"""
        if self._ser_running: return "OK"
        if not port: return "USB: select the Port at the top"
        if self._ser_hold and not user: return "HOLD: The port was released — press '▶ Live start' or 'Connect' in the Terminal tab"
        r = self.serial_open(port, baud)
        if r == "OK": time.sleep(0.5)
        return r
    def mc_read(self, target, ip, port="", baud="115200", store=True):
        """store=False: sirf padho (Compare) — machines\\ID.json ko mat chhedo"""
        try:
            if target == "usb":
                r = self._usb_ensure(port, baud)
                if r != "OK": return {"ok": False, "err": r}
                js = self._usb_cmd_wait("CFGGET", "_usb_cfg", 4)
                if not js: return {"ok": False, "err": "Board did not reply to CFGGET — does it have RECTROFIT UNIVERSAL firmware? (see the Terminal tab)", "nofw": True}
                c = json.loads(js)
                return {"ok": True, "cfg": c, "file": self.mc_store(c, "", "usb") if store and c.get("id") != "NEW01" else ""}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": NO_IP_MSG}
            try: r = requests.get(f"http://{ip}/api/config", timeout=5)
            except Exception: return {"ok": False, "err": self.net_check(ip).get("msg", "board not found")}
            if not r.text.strip().startswith("{"):
                return {"ok": False, "nofw": True, "err": "This board does not have universal firmware (/api/config not found) — press '⬆ Install Universal firmware' (OTA), then come back here."}
            c = r.json()
            return {"ok": True, "cfg": c, "file": self.mc_store(c, ip, "net") if store and c.get("id") != "NEW01" else ""}
        except Exception as e: return {"ok": False, "err": f"{type(e).__name__}: {e}"}
    @staticmethod
    def _fw_ge(fw, a, b):
        m = re.match(r"^U(\d+)\.(\d+)", fw or "")
        return bool(m) and (int(m.group(1)), int(m.group(2))) >= (a, b)
    def _rules_fw_check(self, target, ip, kv, port, baud):
        """U2.1 wale rule (M / C / edge / DO / 17-24) purane firmware par kabhi mat bhejo: U2.0 unhe "Hamesha" samajh kar DO ON kar deta."""
        need, r16 = [], []
        for k, v in kv.items():
            m = re.match(r"^r(\d+)$", k)
            if not m: continue
            a = (v.split(",") + ["0"] * 11)[:11]
            try: a = [int(x or 0) for x in a]
            except ValueError: a = [1] + [99] * 10
            used = any((a[0], a[1], a[8])); n = int(m.group(1))
            if n >= 16: r16.append(k)
            if used and (n >= 16 or a[1] > 26 or a[4] > 26 or a[8] > 13): need.append(n + 1)
        u23 = [k for k, v in kv.items() if re.match(r"^(pt\d|mt\d|hrtgt)$", k) or (re.match(r"^fn\d$", k) and v == "7")]
        u24 = [k for k in kv if re.match(r"^(tgon|tgtok|tgchat|mlon|mlhost|mlport|mluser|mlpass|mlto|phstop|phalm|phtgt|phsh)$", k)]
        r21 = []                                               # U2.4: rule action 21 = "Phone par message"
        for k, v in kv.items():
            m = re.match(r"^r(\d+)$", k)
            if not m: continue
            a = (v.split(",") + ["0"] * 11)[:11]
            try:
                if int(a[8] or 0) == 21 and (int(a[0] or 0) or int(a[1] or 0)): r21.append(int(m.group(1)) + 1)
            except ValueError: pass
        u25 = [k for k in kv if re.match(r"^(mbmode|mbip|mbport|mbuid|mbbaud|mbfmt|mbpoll|mbtmo|mbapi|mbalm|sttag|mbt\d{1,2})$", k)]
        r25 = []                                               # U2.5: rule condition 35-39 = PLC tag
        for k, v in kv.items():
            m = re.match(r"^r(\d+)$", k)
            if not m: continue
            a = (v.split(",") + ["0"] * 11)[:11]
            try:
                if (int(a[0] or 0) or int(a[1] or 0) or int(a[8] or 0)) and (35 <= int(a[1] or 0) <= 39 or 35 <= int(a[4] or 0) <= 39): r25.append(int(m.group(1)) + 1)
            except ValueError: pass
        plc_on = kv.get("mbmode", "0") not in ("", "0") or kv.get("stsrc") == "2"
        u26 = [k for k in kv if re.match(r"^cld(on|url|ser|key|do|inv)$", k)]
        cld_on = kv.get("cldon", "0") not in ("", "0") or kv.get("clddo", "0") not in ("", "0")
        if not need and not r16 and "apiq" not in kv and not u23 and not u24 and not r21 and not u25 and not r25 and not plc_on and not u26: return ""
        r = self.mc_read(target, ip, port, baud, False)
        if not r.get("ok"): return r.get("err") or "Board not found"
        fw = (r.get("cfg") or {}).get("fw") or ""
        if not self._fw_ge(fw, 2, 6):                          # U2.6 se pehle cloud portal / START permit nahi
            if cld_on: return f"Cloud portal / START permit DO (card 11) needs U2.6 on the board — it now has {fw or 'old firmware'}. First press '⬆ Install Universal firmware'. Nothing was saved."
            for k in u26: kv.pop(k, None)
        if not self._fw_ge(fw, 2, 5):                          # U2.5 se pehle PLC link (Modbus) nahi
            if r25: return f"Rule {', '.join(map(str, sorted(r25)))} uses a PLC tag condition — the board has {fw or 'old firmware'}. First press '⬆ Install Universal firmware' (U2.5). Nothing was saved."
            if plc_on: return f"PLC / Modbus link (or status from the PLC) needs U2.5 on the board — it now has {fw or 'old firmware'}. First press '⬆ Install Universal firmware'. Nothing was saved."
            for k in u25: kv.pop(k, None)
        if not self._fw_ge(fw, 2, 2): kv.pop("apiq", None)      # U2.2 se pehle offline jama hai hi nahi (warning mat dikhao)
        if not self._fw_ge(fw, 2, 3):                          # U2.3 se pehle part / maintenance / ghante ka target / "Part agla" nahi
            for k in u23: kv.pop(k, None)
        if not self._fw_ge(fw, 2, 4):                          # U2.4 se pehle phone alert nahi
            if r21: return f"Rule {', '.join(map(str, sorted(r21)))} uses '📱 Phone message' — the board has {fw or 'old firmware'}. First press '⬆ Install Universal firmware' (U2.4). Nothing was saved."
            for k in u24: kv.pop(k, None)
        if self._fw_ge(fw, 2, 1): return ""
        if need: return f"Rule {', '.join(map(str, sorted(need)))} uses new PLC features (M / C / edge / more than 16 rules) — the board has {fw or 'old firmware'}. First press '⬆ Install Universal firmware' (U2.1). Nothing was saved."
        for k in r16: kv.pop(k, None)      # khaali rule 17-24: purana board inhe jaanta hi nahi
        return ""
    def plc_cmd(self, target, ip, pw, cmd, port="", baud="115200"):
        """PLC bar / Force: run | stop | force di3 1 | force do2 0 | force di3 x | force clr | m 5 1 | c 2 0   (U2.1+)"""
        cmd = re.sub(r"\s+", " ", str(cmd or "")).strip().lower()
        if not re.match(r"^(run|stop|force clr|force d[io][1-8] [01x]|m \d{1,2} [01]|c [0-7] \d{1,4})$", cmd): return {"ok": False, "err": "invalid PLC command"}
        old = "This board firmware has no PLC RUN/STOP/Force — install Universal U2.1"
        try:
            if target == "usb":
                r = self._usb_ensure(port, baud)
                if r != "OK": return {"ok": False, "err": r}
                g = self._usb_gate(pw)
                if g: return g
                a = self._usb_cmd_wait("PLC " + cmd, "_usb_ack", 2.5)
                if a is None: return {"ok": False, "err": "Board did not reply (see the Terminal tab)"}
                if a.startswith("@@ERR"): return {"ok": False, "err": a[len("@@ERR plc"):].strip() if a.startswith("@@ERR plc") else old}
                return {"ok": True}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": NO_IP_MSG}
            r = requests.post(f"http://{ip}/api/plc", data={"pw": pw, "cmd": cmd}, timeout=5)
            if r.status_code == 404: return {"ok": False, "err": old}
            if r.status_code in (401, 429): return self._auth_err(r)
            try: j = r.json()
            except Exception: return {"ok": False, "err": old}
            return {"ok": bool(j.get("ok")), "err": j.get("err", "")}
        except Exception as e:
            return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
    def mc_write(self, target, ip, pw, kv, port="", baud="115200", old_id=""):
        kv = {str(k): ("" if v is None else str(v)).replace("\r", " ").replace("\n", " ") for k, v in (kv or {}).items()}
        if not kv: return {"ok": False, "err": "Nothing changed"}
        try:
            e = self._rules_fw_check(target, ip, kv, port, baud)
            if e: return {"ok": False, "err": e}
            if not kv: return {"ok": False, "err": "Nothing changed"}
            if target == "usb":
                r = self._usb_ensure(port, baud)
                if r != "OK": return {"ok": False, "err": r}
                g = self._usb_gate(pw)
                if g: return g
                for k, v in kv.items(): self.serial_send(f"CFGSET {k}={v}"); time.sleep(0.04)
                self.serial_send("CFGSAVE"); time.sleep(0.8)
                js = self._usb_cmd_wait("CFGGET", "_usb_cfg", 4)
                reboot = any(k in kv for k in ("id", "name", "board", "wifi", "ethip", "ethgw", "ethmask"))
                c = json.loads(js) if js else None
                ap, lkd, n = 0, [], len(kv)
                if c and int(c.get("cldlink") or 0):            # 3.8: U3.3 board portal se juda — board ne badlav portal approval ko bheja
                    lkd = [k for k in kv if k.lower() in LINK_LOCK]; ap = len([k for k in kv if k.lower() not in LINK_LOCK and k.lower() not in LINK_LOCAL])
                    n = len(kv) - ap - len(lkd); reboot = reboot and any(k in kv for k in ("board", "wifi", "ethip", "ethgw", "ethmask"))
                return {"ok": bool(js), "n": n, "approval": ap, "locked": lkd, "reboot": reboot, "cfg": c, "err": "" if js else "Board did not reply after saving (see the Terminal tab)",
                        "file": self.mc_store(c, "", "usb", old_id) if c else ""}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": NO_IP_MSG}
            try: r = requests.post(f"http://{ip}/api/config", data=dict(kv, pw=pw), timeout=10)
            except requests.exceptions.RequestException: return {"ok": False, "err": self.net_check(ip).get("msg", "board not found")}
            if r.status_code in (401, 429): return self._auth_err(r)
            j = r.json(); j["ok"] = bool(j.get("ok"))
            try: j["cfg"] = requests.get(f"http://{ip}/api/config", timeout=5).json()
            except Exception: pass
            if j["ok"] and isinstance(j.get("cfg"), dict): j["file"] = self.mc_store(j["cfg"], ip, "net", old_id)
            return j
        except Exception as e: return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:160]}"}
    @staticmethod
    def _auth_err(r):
        lock = r.status_code == 429
        return {"ok": False, "auth": 1, "lock": 1 if lock else 0, "err": "5 wrong passwords — board locked for 1 min" if lock else "Wrong board password"}
    def _usb_gate(self, pw=""):
        """U2.9: USB par badlav se pehle board password (AUTH). Board pehle se khula (10 min) ya purana firmware (AUTH? nahi jaanta) = seedha aage.
        None = aage badho; warna error dict (auth:1 -> UI password poochhti hai). Password kabhi log / terminal me nahi."""
        a = self._usb_cmd_wait("AUTH?", "_usb_ack", 2.0)
        if a is None: return {"ok": False, "err": "Board did not reply (see the Terminal tab)"}
        if not a.startswith("@@AUTH "): return None                       # U2.8 ya purana: USB par password nahi
        try: left = int(a.split()[1])
        except (IndexError, ValueError): left = 0
        if left > 3: return None
        pw = str(pw or "").strip()
        if not pw or pw == "-": return {"ok": False, "auth": 1, "usb": 1, "err": "USB changes need the board password"}
        if not re.match(r"^[\x21-\x7e]{6,32}$", pw): return {"ok": False, "auth": 1, "usb": 1, "err": "Wrong board password"}
        a = self._usb_cmd_wait("AUTH " + pw, "_usb_ack", 2.5)
        if a is None: return {"ok": False, "err": "Board did not reply (see the Terminal tab)"}
        if a.startswith("@@OK auth"): return None
        if "locked" in a: return {"ok": False, "auth": 1, "usb": 1, "lock": 1, "err": "5 wrong passwords — board locked for 1 min"}
        return {"ok": False, "auth": 1, "usb": 1, "err": "Wrong board password (or the 6-digit portal code is wrong / old / already used)"}
    def efuse_state(self, port="", baud="115200"):
        """U2.9: USB lock (eFuse) haal — sirf USB. lock: None = purana firmware, 0 khula, 1 band (hamesha), 2 aadha"""
        try:
            r = self._usb_ensure(port, baud)
            if r != "OK": return {"ok": False, "err": r}
            js = self._usb_cmd_wait("JSON", "_usb_data", 2.5)
            if not js: return {"ok": False, "err": "Board did not reply (see the Terminal tab)"}
            d = json.loads(js); c = {}
            cj = self._usb_cmd_wait("CFGGET", "_usb_cfg", 3)
            try: c = json.loads(cj) if cj else {}
            except ValueError: c = {}
            lk = d.get("usblock")
            return {"ok": True, "lock": int(lk) if lk is not None else None, "fw": str(d.get("fw") or "")[:12], "mac": str(d.get("mac") or "")[:17],
                    "machine": str(d.get("machine") or "")[:40], "bpwdef": int(c.get("bpwdef") or 0)}
        except Exception as e:
            return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
    def efuse_lock(self, port, baud, pw, mac6):
        """U2.9: USB flashing HAMESHA KE LIYE band (eFuse DIS_DOWNLOAD_MODE + JTAG). Board khud jalata hai (reset nahi).
        UI: tick + confirm + MAC ke aakhri 6 likhna; board bhi MAC + apna password (default nahi) + AUTH maangta hai."""
        mac6 = re.sub(r"[\s:]", "", str(mac6 or "")).upper()
        if not re.match(r"^[0-9A-F]{6}$", mac6): return {"ok": False, "err": "Confirm code = last 6 characters of the board MAC"}
        s = self.efuse_state(port, baud)
        if not s.get("ok"): return s
        if s["lock"] is None: return {"ok": False, "err": f"Board has {s['fw'] or 'old firmware'} — install Universal U2.9 first", "state": s}
        if s["lock"] == 1: return {"ok": True, "state": s}
        if s["mac"].replace(":", "").upper()[-6:] != mac6: return {"ok": False, "err": "MAC does not match the board on this USB port — nothing burned", "state": s}
        if s["bpwdef"]: return {"ok": False, "err": "Set your own board password first (card 5) — nothing burned", "state": s}
        g = self._usb_gate(pw)
        if g: return g
        a = self._usb_cmd_wait("EFUSE LOCK " + mac6, "_usb_ack", 10)
        s2 = self.efuse_state(port, baud); st = s2 if s2.get("ok") else s
        if a is None: return {"ok": False, "err": "Board did not reply — press ⟳ Check to see the lock state", "state": st}
        if a.startswith("@@OK efuse"): return {"ok": st.get("lock") == 1, "err": "" if st.get("lock") == 1 else "Board said OK but the read-back is not locked — ⟳ Check", "state": st}
        if a.startswith("@@ERR auth"): return {"ok": False, "auth": 1, "usb": 1, "err": "USB changes need the board password"}
        return {"ok": False, "err": (a[len("@@ERR efuse"):].strip() if a.startswith("@@ERR efuse") else a[:120]), "state": st}
    def _usb_pw_board(self):
        """USB dashboard: board U2.9+ hai to badlav par password poochho"""
        try: m = re.match(r"^U(\d+)\.(\d+)", str(json.loads(self._usb_data or "{}").get("fw") or ""))
        except Exception: m = None
        return bool(m and (int(m.group(1)), int(m.group(2))) >= (2, 9))
    def bpw_set(self, target, ip, pw, new, port="", baud="115200"):
        """U2.2: board ka password badlo. U2.9 se USB par bhi purana password (ya BOOT 10 s / portal code) chahiye; U2.8 tak USB = cable hi kaafi."""
        new = str(new or "")
        if not re.match(r"^[\x21-\x7e]{6,32}$", new): return {"ok": False, "err": "Password: 6-32 characters, no spaces"}
        old = "This board firmware cannot change the password — install Universal U2.2"
        try:
            if target == "usb":
                r = self._usb_ensure(port, baud)
                if r != "OK": return {"ok": False, "err": r}
                g = self._usb_gate(pw)
                if g: return g
                a = self._usb_cmd_wait(f"CFGSET bpw={new}", "_usb_ack", 2.5)
                if a is None: return {"ok": False, "err": "Board did not reply (see the Terminal tab)"}
                if not a.startswith("@@OK"): return {"ok": False, "err": old if "unknown" in a else "Board did not accept the password (6-32 characters, no spaces)"}
                a = self._usb_cmd_wait("CFGSAVE", "_usb_ack", 4)
                if a is None or not a.startswith("@@OK"): return {"ok": False, "err": "No reply to save (see the Terminal tab)"}
                ipb = ""
                try: ipb = json.loads(self._usb_data or "{}").get("ip") or ""
                except Exception: pass
                return {"ok": True, "ip": ipb}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": NO_IP_MSG}
            r = requests.post(f"http://{ip}/api/config", data={"pw": pw, "bpw": new}, timeout=8)
            if r.status_code in (401, 429): return self._auth_err(r)
            j = r.json()
            if "bpw" in (j.get("unknown") or []): return {"ok": False, "err": old}
            if "bpw" in (j.get("bad") or []): return {"ok": False, "err": "Board did not accept the password (6-32 characters, no spaces)"}
            return {"ok": bool(j.get("ok")), "ip": ip, "err": j.get("err", "")}
        except Exception as e:
            return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
    def apiq_clr(self, target, ip, pw, port="", baud="115200"):
        """U2.2: board par jama cloud records hatao (ye cloud par kabhi nahi jayenge)"""
        nf = "This board firmware does not support this — install Universal U2.2"
        try:
            if target == "usb":
                r = self._usb_ensure(port, baud)
                if r != "OK": return {"ok": False, "err": r}
                g = self._usb_gate(pw)
                if g: return g
                a = self._usb_cmd_wait("APIQ CLR", "_usb_ack", 2.5)
                if a is None: return {"ok": False, "err": "Board did not reply (see the Terminal tab)"}
                return {"ok": a.startswith("@@OK"), "err": "" if a.startswith("@@OK") else nf}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": NO_IP_MSG}
            r = requests.post(f"http://{ip}/api/apiq", data={"pw": pw, "do": "clr"}, timeout=5)
            if r.status_code in (401, 429): return self._auth_err(r)
            if r.status_code == 404: return {"ok": False, "err": nf}
            return {"ok": r.ok, "err": "" if r.ok else f"HTTP {r.status_code}"}
        except Exception as e:
            return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
    def mc_reboot(self, target, ip, pw=""):
        try:
            if target == "usb":
                g = self._usb_gate(pw)                               # U2.9
                return g if g else {"ok": self.serial_send("REBOOT")}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": NO_IP_MSG}
            r = requests.post(f"http://{ip}/api/reboot", data={"pw": pw or ""}, timeout=4)
            if r.status_code in (401, 429): return self._auth_err(r)
            return {"ok": True}
        except Exception as e: return {"ok": False, "err": str(e)[:120]}
    def mc_live(self, target, ip):
        try:
            if target == "usb":
                if not self._ser_running: return {"ok": False, "err": "USB not connected"}
                self.serial_send("JSON")
                if not (self._usb_data and time.time() - self._usb_data_t < 8): return {"ok": False, "err": "No data coming over USB"}
                d = json.loads(self._usb_data)
            else:
                if self._ota_pause: return {"ok": False, "err": "OTA in progress"}
                if not (ip or "").strip(): return {"ok": False, "err": NO_IP_MSG}
                d = requests.get(f"http://{(ip or '').strip()}/api/data", timeout=2.5).json()
            keep = ("state", "stateWhy", "count", "todayCount", "seq", "seqB", "x", "sen", "st", "powerOk", "estop", "fw", "auto", "machine", "machineId", "time", "di", "relays", "ip", "api", "apiQ", "apiQLost", "apiQon", "hr", "part", "mnt", "alert", "mb", "cld")
            return {"ok": True, "d": {k: d.get(k) for k in keep}}
        except Exception as e: return {"ok": False, "err": str(e)[:120]}
    def live_full(self, target, ip, port="", baud="115200"):
        """Live tab 'Logic live': board ka POORA /api/data — jo bhi code (Universal ya per-machine) bhejta hai, sab"""
        try:
            if target == "usb":
                if not (self._ser_running and self._ser): return {"ok": False, "err": "USB not connected"}
                self._live_quiet_until = time.time() + 3
                js = self._usb_cmd_wait("JSON", "_usb_data", 2.5)
                if not js: return {"ok": False, "err": "Full data not received over USB"}
                d = json.loads(js)
            else:
                ip = (ip or "").strip()
                if not ip: return {"ok": False, "err": NO_IP_MSG}
                if self._ota_pause: return {"ok": False, "err": "OTA in progress"}
                d = requests.get(f"http://{ip}/api/data", timeout=(1.5, 3)).json()
            if not isinstance(d, dict): return {"ok": False, "err": "board data is not a JSON object"}
            return {"ok": True, "d": d}
        except Exception as e: return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
    # ---------- LIVE MONITOR ----------
    @staticmethod
    def _live_from_data(d):
        keep = ("di", "relays", "sen", "seq", "seqB", "x", "state", "stateWhy", "count", "todayCount", "machine", "machineId", "fw", "auto")
        return {k: d.get(k) for k in keep}
    def live_poll(self, target, ip, since=0, port="", baud="115200", start=False):
        """Live tab. Universal U1.1+: /api/live (ya USB LIVE) — har DI change board ke ms ke saath, koi pulse miss nahi.
        Purana firmware (U1.0 / CNC01 / CBR01): /api/data ke 'di' + 'relays' (poll ke beech ka chhota pulse miss ho sakta hai)."""
        try: since = int(since or 0)
        except Exception: since = 0
        key = f"{target}:{port if target == 'usb' else (ip or '').strip()}"
        m = self._live_mode.get(key)
        want_live = not (m and m[0] == "data" and time.time() - m[1] < 30)      # purana fw: 30 s tak seedha /api/data
        try:
            if target == "usb":
                r = self._usb_ensure(port, baud, user=bool(start))
                if r != "OK": return {"ok": False, "err": r, "hold": r.startswith("HOLD")}
                if want_live:
                    js = self._usb_cmd_wait(f"LIVE {since}", "_usb_live", 1.0)
                    if js:
                        self._live_mode[key] = ("live", time.time())
                        return {"ok": True, "mode": "live", "j": json.loads(js)}
                    self._live_mode[key] = ("data", time.time())
                self._live_quiet_until = time.time() + 3
                js = self._usb_cmd_wait("JSON", "_usb_data", 2.5)
                if not js: return {"ok": False, "err": "No data coming over USB — correct Port? (see the Terminal tab)"}
                return {"ok": True, "mode": "data", "d": self._live_from_data(json.loads(js))}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": "Enter the Board IP at the top"}
            if self._ota_pause: return {"ok": False, "err": "OTA in progress"}
            if self._live_sess is None: self._live_sess = requests.Session()
            s = self._live_sess
            if want_live:
                r = s.get(f"http://{ip}/api/live", params={"since": since}, timeout=(1.5, 2.5))
                if r.status_code == 200 and r.text.lstrip().startswith("{"):
                    self._live_mode[key] = ("live", time.time())
                    return {"ok": True, "mode": "live", "j": r.json()}
                self._live_mode[key] = ("data", time.time())
            r = s.get(f"http://{ip}/api/data", timeout=(1.5, 3))
            return {"ok": True, "mode": "data", "d": self._live_from_data(r.json())}
        except Exception as e:
            self._live_sess = None
            return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
    def live_cmd(self, target, ip, what, port="", baud="115200", pw=""):
        """Live tab -> board par.  senclr = har sensor ki ON-ginti (U1.3+),  reset = production Count + aaj ki ginti,
        reject / batch / call / callclr = U2.0 (Reject +1, batch reset, operator call) ; partN (0-10) / mntN (0-3) = U2.3"""
        cmd = {"senclr": ("SENCLR", "/api/senclr", None, "U1.3"), "reset": ("RESET", "/api/reset", None, "U1.3"),
               "reject": ("ACT reject", "/api/act", {"do": "reject"}, "U2.0"), "batch": ("ACT batch", "/api/act", {"do": "batch"}, "U2.0"),
               "call": ("ACT call", "/api/act", {"do": "call"}, "U2.0"), "callclr": ("ACT callclr", "/api/act", {"do": "callclr"}, "U2.0"),
               "alerttest": ("ALERT TEST", "/api/alert", {"do": "test"}, "U2.4")}.get(what)
        m = re.match(r"^(part|mnt)(\d{1,2})$", str(what or ""))
        if m and m.group(1) == "part" and int(m.group(2)) <= 10: cmd = (f"ACT part {int(m.group(2))}", "/api/act", {"do": "part", "n": str(int(m.group(2)))}, "U2.3")
        if m and m.group(1) == "mnt" and int(m.group(2)) <= 3: cmd = (f"MNT RESET {int(m.group(2))}", "/api/mnt", {"do": "reset", "i": str(int(m.group(2)))}, "U2.3")
        if not cmd: return {"ok": False, "err": "unknown"}
        old = f"This board firmware does not have this — install Universal {cmd[3]}"
        try:
            if target == "usb":
                r = self._usb_ensure(port, baud)
                if r != "OK": return {"ok": False, "err": r}
                if cmd[0] == "RESET" or cmd[0].startswith("MNT RESET") or cmd[0] == "ALERT TEST":     # U2.9: badlav = password
                    g = self._usb_gate(pw)
                    if g: return g
                a = self._usb_cmd_wait(cmd[0], "_usb_ack", 2.5)
                if a is None: return {"ok": False, "err": "Board did not reply (see the Terminal tab)"}
                if a.startswith("@@ERR alert"): return {"ok": False, "err": a[len("@@ERR alert"):].strip()}      # U2.4: board ka kaaran
                if a.startswith("@@ERR"): return {"ok": False, "err": old if cmd[3] != "U2.3" else "Board refused: no part / maintenance is saved on the board at this number (first 'Save to board'), or the firmware is older than U2.3"}
                return {"ok": True}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": "Enter the Board IP at the top"}
            r = requests.post(f"http://{ip}{cmd[1]}", data=dict(cmd[2] or {}, pw=pw or ""), timeout=5)   # U2.2: Count 0 = password
            if r.status_code in (401, 429): return self._auth_err(r)
            if r.status_code == 404: return {"ok": False, "err": old}
            if r.status_code == 400 and cmd[3] == "U2.4":
                try: return {"ok": False, "err": r.json().get("err") or old}
                except Exception: return {"ok": False, "err": old}
            if r.status_code == 400 and cmd[3] == "U2.3":
                try: e = r.json().get("err") or ""
                except Exception: e = ""
                return {"ok": False, "err": e if ("part" in e or "maintenance" in e) else old}     # U2.2 ka /api/act part nahi jaanta
            return {"ok": r.ok, "err": "" if r.ok else f"HTTP {r.status_code}"}
        except Exception as e:
            return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
    def tg_chats(self, token):
        """U2.4: 'Chat ID dhoondho' — bot ko aaye messages (getUpdates) se chat id. PC se, token kahin save / log nahi hota."""
        token = re.sub(r"\s+", "", str(token or ""))
        if not re.match(r"^\d{5,}:[A-Za-z0-9_-]{20,}$", token): return {"ok": False, "err": "Token looks wrong — use the full token from BotFather (123456789:AA…)"}
        base = "https://api.telegram.org/bot" + token
        try:
            r = requests.get(base + "/getUpdates", params={"limit": 100, "timeout": 0}, timeout=12)
            if r.status_code in (401, 404): return {"ok": False, "err": "Telegram rejected the token (wrong or old token — copy it again from BotFather)"}
            j = r.json()
            if not j.get("ok"): return {"ok": False, "err": "Telegram: " + str(j.get("description") or r.status_code)[:120]}
            seen, out = set(), []
            for u in j.get("result") or []:
                m = u.get("message") or u.get("channel_post") or u.get("edited_message") or u.get("my_chat_member") or {}
                c = m.get("chat") or {}
                cid = c.get("id")
                if cid is None or cid in seen: continue
                seen.add(cid)
                nm = c.get("title") or " ".join(x for x in (c.get("first_name"), c.get("last_name")) if x) or c.get("username") or ""
                out.append({"id": str(cid), "name": str(nm)[:40], "type": str(c.get("type") or "")})
            bot = ""
            try: bot = (requests.get(base + "/getMe", timeout=8).json().get("result") or {}).get("username") or ""
            except Exception: pass
            return {"ok": True, "chats": out, "bot": bot}
        except requests.exceptions.RequestException as e:
            return {"ok": False, "err": "This PC cannot reach Telegram (internet?) — " + type(e).__name__}      # URL me token hai: message mat dikhao
        except Exception as e:
            return {"ok": False, "err": "Could not understand the Telegram reply — " + type(e).__name__}
    def live_inv(self, target, ip, pw, val, port="", baud="115200"):
        """Live tile ⇅: sensor ulta/seedha SIRF ABHI ke liye (board RAM). Pakka = live_save. Restart par purani setting."""
        val = str(int(val) & 0xFF)
        try:
            if target == "usb":
                r = self._usb_ensure(port, baud)
                if r != "OK": return {"ok": False, "err": r}
                g = self._usb_gate(pw)
                if g: return g
                a = self._usb_cmd_wait(f"CFGSET seninv={val}", "_usb_ack", 2.5)
                if a is None: return {"ok": False, "err": "Board did not reply (see the Terminal tab)"}
                if a.startswith("@@ERR"): return {"ok": False, "err": "This board firmware does not have this setting — install Universal firmware"}
                return {"ok": True, "saved": False}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": "Enter the Board IP at the top"}
            r = requests.post(f"http://{ip}/api/config", data={"seninv": val, "tmp": "1", "pw": pw}, timeout=6)
            if r.status_code in (401, 429): return self._auth_err(r)
            j = r.json()
            if not j.get("ok"): return {"ok": False, "err": j.get("err") or "Board refused"}
            # purana firmware (U1.2 tak) 'tmp' nahi samajhta -> wahi turant pakka save kar deta hai
            return {"ok": True, "saved": bool(j.get("saved", True))}
        except Exception as e:
            return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
    def live_save(self, target, ip, pw, port="", baud="115200"):
        """Live '💾 Board me save': RAM wali setting flash me pakki (restart ke baad bhi)"""
        try:
            if target == "usb":
                r = self._usb_ensure(port, baud)
                if r != "OK": return {"ok": False, "err": r}
                g = self._usb_gate(pw)
                if g: return g
                a = self._usb_cmd_wait("CFGSAVE", "_usb_ack", 4)
                if a is None or not a.startswith("@@OK"): return {"ok": False, "err": "No reply to save (see the Terminal tab)"}
                js = self._usb_cmd_wait("CFGGET", "_usb_cfg", 4)
                c = json.loads(js) if js else None
                return {"ok": True, "file": self.mc_store(c, "", "usb", "") if c else ""}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": "Enter the Board IP at the top"}
            r = requests.post(f"http://{ip}/api/config", data={"pw": pw}, timeout=8)
            if r.status_code in (401, 429): return self._auth_err(r)
            j = r.json()
            if not j.get("ok"): return {"ok": False, "err": j.get("err") or "Board refused"}
            f = ""
            try:
                c = requests.get(f"http://{ip}/api/config", timeout=5).json()
                if isinstance(c, dict): f = self.mc_store(c, ip, "net", "")
            except Exception: pass
            return {"ok": True, "file": f}
        except Exception as e:
            return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:120]}"}
    def mc_test_url(self, url, key, run, idle, stop, board_ip=""):
        """status URL is PC se padho aur wahi logic lagao jo board lagayega"""
        if requests is None: return {"ok": False, "err": "requests is not installed"}
        url = (url or "").strip()
        if not url: return {"ok": False, "err": "URL is empty"}
        if not re.match(r"^https?://", url, re.I): url = "http://" + url
        u = urlparse(url); host = (u.hostname or "").lower(); board_url = url; note = ""
        if host in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
            lan = self._pc_ip_for(board_ip) if board_ip else ""
            if not lan or lan.startswith("127."): lan = (self._pc_ips() or [""])[0]
            if lan:
                board_url = url.replace(u.netloc, lan + (f":{u.port}" if u.port else ""), 1)
                note = (f"For the board, '{host}' means the board itself. The board will be given {board_url} (the LAN IP of this PC). "
                        f"The server must listen on 0.0.0.0 and port {u.port or 80} must be allowed in Windows Firewall.")
        out = {"ok": False, "url": url, "board_url": board_url, "note": note}
        try:
            t0 = time.time(); r = requests.get(url, timeout=6, headers={"Accept": "application/json, text/plain"})
            out.update({"http": r.status_code, "ms": int((time.time() - t0) * 1000)})
            body = r.text; out["body"] = body[:700]
            s = body.strip(); keys = []
            if s.startswith("{") or s.startswith("["):
                out["json"] = True
                try:
                    def walk(o, pre, depth):
                        if depth > 5 or len(keys) >= 80: return
                        if isinstance(o, dict):
                            for k, v in o.items():
                                p = f"{pre}.{k}" if pre else str(k)
                                if isinstance(v, dict): walk(v, p, depth + 1)
                                elif isinstance(v, list): keys.append({"k": p, "v": f"[{len(v)}]"})
                                else: keys.append({"k": p, "v": ("true" if v is True else "false" if v is False else str(v))[:40]})
                        elif isinstance(o, list) and o: walk(o[0], pre, depth + 1)
                    walk(json.loads(s), "", 0)
                except Exception: pass
                val = fw_json_path(s, key) if (key or "").strip() else None
                if not (key or "").strip():
                    guess = next((k["k"] for k in keys if k["k"].split(".")[-1].lower() in ("status", "state", "machine_status", "machinestatus", "mode")), "")
                    out["hint"] = "It is JSON — fill in 'JSON key'" + (f" (probably '{guess}')" if guess else "") + ". Click a key in the list below."
                    out["guess"] = guess
                elif val is None: out["hint"] = f"Key '{key}' not found in the response — choose the right key from the list below."
            else:
                out["json"] = False; val = s
            out["keys"] = keys
            out["value"] = (val or "").strip()[:23] if val is not None else ""
            out["mapped"] = fw_map_status(out["value"], run, idle, stop) if r.status_code // 100 == 2 else None
            if out["value"] and not out["mapped"] and r.status_code // 100 == 2:
                out["hint"] = f"Value '{out['value']}' is not in any list — add it to the Running / Idle / Stopped list (comma separated)."
            out["ok"] = bool(out["mapped"])
        except Exception as e:
            out["err"] = f"Could not open it from the PC either: {str(e)[:160]}"
        return out
    # ---- har machine ki EK file: machines\<ID>.json — har read / save par usi naam par overwrite ----
    @staticmethod
    def _mc_file(mid):
        mid = re.sub(r"[^A-Za-z0-9_-]+", "_", str(mid or "").strip()).strip("_")
        return os.path.join(MC_DIR, mid + ".json") if mid else ""
    def mc_store(self, cfg, ip="", target="net", old_id=""):
        """board ka config machines\\<ID>.json me (ek machine = ek file). ID badla to purani file isi naam par rename."""
        try:
            if not isinstance(cfg, dict) or not cfg.get("id"): return ""
            p = self._mc_file(cfg["id"])
            if not p: return ""
            os.makedirs(MC_DIR, exist_ok=True)
            old = self._mc_file(old_id) if old_id else ""
            if old and os.path.abspath(old).lower() != os.path.abspath(p).lower() and os.path.exists(old):
                try: os.remove(old)
                except Exception: pass
            o = {k: v for k, v in cfg.items() if not str(k).startswith("_") and k not in ("cldser", "cldset")}   # U2.6: serial sirf us board ka — file se doosre board par kabhi nahi
            o["_ip"] = (ip or "").strip() if target != "usb" else (cfg.get("ethip") or "")
            o["_saved"] = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            o["_studio"] = VERSION
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f: json.dump(o, f, indent=2, ensure_ascii=False)
            os.replace(tmp, p)                                  # same naam par atomically replace — dusri file kabhi nahi
            return p
        except Exception: return ""
    def mc_list(self):
        out = []
        for p in sorted(glob.glob(os.path.join(MC_DIR, "*.json"))):
            try:
                with open(p, encoding="utf-8") as f: o = json.load(f)
                out.append({"id": o.get("id", ""), "name": o.get("name", ""), "site": o.get("site", ""), "ip": o.get("_ip", ""),
                            "saved": o.get("_saved", ""), "nsen": bin(int(o.get("sen", 0) or 0)).count("1"), "nstep": o.get("nstep", 0), "file": p})
            except Exception: pass
        return out
    def mc_load(self, mid):
        p = self._mc_file(mid)
        try:
            with open(p, encoding="utf-8") as f: return json.load(f)
        except Exception as e: return {"_err": f"{os.path.basename(p) if p else mid}: {e}"}
    def mc_profile_save(self, data):
        p = self.pick_file("json", save=True, name=re.sub(r"[^A-Za-z0-9_-]+", "_", str((data or {}).get("id") or "machine")) + "_setup.json")
        if not p: return ""
        if not p.lower().endswith(".json"): p += ".json"
        with open(p, "w", encoding="utf-8") as f: json.dump(data, f, indent=2, ensure_ascii=False)
        return p
    def mc_profile_load(self):
        p = self.pick_file("json")
        if not p: return None
        try:
            with open(p, encoding="utf-8") as f: return json.load(f)
        except Exception as e: return {"_err": str(e)}
    def board_fw(self, board):
        """dropdown ka board -> uska firmware (OTA app .bin + USB merged .bin) firmware\\ folder se"""
        try: i = int(board)
        except Exception: i = -1
        if not (0 <= i < len(BOARD_INFO)): return {"ok": False}
        b = BOARD_INFO[i]
        def pick(suffix):
            c = sorted(glob.glob(os.path.join(FW_DIR, b["fw"] + suffix)), key=os.path.getmtime, reverse=True)
            return c[0] if c else ""
        return dict(b, ok=True, app=pick(".ino.bin"), merged=pick(".ino.merged.bin"), name=BOARDS[i][0])
    def factory_fw(self):
        """🏭 Factory firmware (naye board ka pehla) — firmware\\FACTORY_RECTROFIT.ino.* : version + files (Studio 3.1)"""
        app = os.path.join(FW_DIR, "FACTORY_RECTROFIT.ino.bin")
        if not os.path.exists(app):
            return {"ok": False, "err": "firmware\\FACTORY_RECTROFIT.ino.bin not found — compile RECTROFIT_Factory in the Code tab (or add it in the Firmware tab)"}
        base = app[:-len(".ino.bin")]
        full = all(os.path.exists(base + x) for x in (".ino.bootloader.bin", ".ino.partitions.bin"))
        ver = ""
        try:
            with open(app, "rb") as f: m = re.search(rb"RFFW:(F\d{1,2}\.\d{1,2}[A-Za-z0-9._-]{0,8}):RFFW", f.read())
            ver = m.group(1).decode() if m else ""
        except Exception: pass
        if not ver: return {"ok": False, "err": "FACTORY_RECTROFIT.ino.bin has no factory version (RFFW:F…) — this does not look like factory firmware"}
        if not full: return {"ok": False, "err": "FACTORY_RECTROFIT bootloader / partitions .bin missing — compile it again in the Code tab"}
        return {"ok": True, "app": app, "ver": ver, "kb": os.path.getsize(app) // 1024, "signed": os.path.exists(app + ".rfsig"),
                "merged": os.path.exists(base + ".ino.merged.bin"), "t": time.strftime("%d-%m-%Y %H:%M", time.localtime(os.path.getmtime(app)))}
    def factory_flash(self, port, baud, erase=False):
        """1 click: naye board (Board 1) me factory firmware — bootloader + partitions + app (Erase tick = merged poora)"""
        i = self.factory_fw()
        if not i.get("ok"): self._log("flash", i.get("err", "factory firmware not found"), "err"); return False
        fw = i["app"]
        if erase:
            if not i.get("merged"): self._log("flash", "Erase needs FACTORY_RECTROFIT.ino.merged.bin — compile it in the Code tab", "err"); return False
            fw = i["app"][:-len(".ino.bin")] + ".ino.merged.bin"
        self._log("flash", f"🏭 FACTORY firmware {i['ver']} -> {port} (Board 1). After flashing, the board runs a self-test; connect LAN -> approve it in the portal under '🏭 New boards'.", "info")
        return self.flash(port, 0, fw, bool(erase), baud)
    def factory_serial(self, port, cmd="STATUS"):
        """🏭 Factory Test tab: factory firmware se USB par baat — STATUS (self-test) / CHUP (buzzer band) / URL http://...
        port kholo (reset nahi: DTR/RTS low), command bhejo, jawab padho (STATUS: "msg:" line tak, max 6.5 s), port band."""
        if serial is None: return {"ok": False, "err": "pyserial is not installed"}
        if not port: return {"ok": False, "err": "Select the Port at the top (connect the board by USB)"}
        if self._busy: return {"ok": False, "err": "Flash is in progress — let it finish"}
        c = str(cmd or "").strip(); u = c.upper()
        if not (u in ("STATUS", "CHUP") or (u.startswith("URL ") and re.match(r"^https?://[A-Za-z0-9.\-]+(:\d{1,5})?/?$", c[4:].strip()))):
            return {"ok": False, "err": "This command is not allowed (only STATUS / CHUP / URL http://...)"}
        lk = self.__dict__.setdefault("_fac_lock", threading.Lock())
        if not lk.acquire(blocking=False): return {"ok": False, "err": "The previous read is still running"}
        try:
            if self._ser_running:                              # Terminal / Live ne port pakda ho to chhodo
                self._usb_poll = False; self.serial_close(); self._js("uiSerialClosed")
            try:
                s = serial.Serial(); s.port = port; s.baudrate = 115200; s.timeout = 0.15; s.dsrdtr = False; s.rtscts = False
                try: s.dtr = False; s.rts = False
                except Exception: pass
                s.open()
            except Exception as e:
                return {"ok": False, "err": f"Could not open the port: {e}  (close Arduino Serial Monitor / any other program using it)"}
            lines, buf = [], b""
            try:
                try: s.reset_input_buffer()
                except Exception: pass
                s.write(((c if u.startswith("URL ") else u) + "\n").encode()); s.flush()
                end = time.time() + (6.5 if u == "STATUS" else 3.0); done_at = 0    # board portal se baat me ho (10 s tak) to der se sunta hai
                while time.time() < end and len(lines) < 150:
                    d = s.read(512)
                    if d:
                        buf += d
                        while b"\n" in buf:
                            ln, buf = buf.split(b"\n", 1)
                            t = ln.decode("utf-8", "replace").rstrip("\r")[:220]
                            if t.startswith("@@"): continue          # universal ka JSON / live — yahan nahi
                            lines.append(t)
                            if u == "STATUS" and t.strip().startswith("msg:") and not done_at: done_at = time.time(); end = min(end, done_at + 0.2)
                            if u != "STATUS" and len(lines) >= 1: end = min(end, time.time() + 0.3)
            finally:
                try: s.close()
                except Exception: pass
            if buf.strip(): lines.append(buf.decode("utf-8", "replace")[:220])
            return {"ok": True, "lines": lines}
        finally: lk.release()
    def mc_fw_path(self):
        """firmware library me universal firmware (app .bin) — OTA ke liye"""
        c = sorted(glob.glob(os.path.join(FW_DIR, "*UNIVERSAL*.ino.bin")), key=os.path.getmtime, reverse=True)
        return c[0] if c else ""
    def scan(self, subnet):
        if requests is None: return []
        try: net = ipaddress.ip_network(subnet.strip(), strict=False)
        except Exception: return []
        found = []
        def probe(ip):
            try:
                r = requests.get(f"http://{ip}/api/data", timeout=float(self._cfg.get("scan_timeout", 1.2)))
                if r.status_code == 200 and "machine" in r.text:
                    d = r.json(); found.append({"ip": str(ip), "name": d.get("machine", ""), "id": d.get("machineId", ""), "state": str(d.get("state", "")).upper(), "count": d.get("count", ""), "site": d.get("site", "")})
            except Exception: pass
        with ThreadPoolExecutor(max_workers=int(self._cfg.get("scan_workers", 48))) as ex: list(ex.map(probe, net.hosts()))
        found.sort(key=lambda x: x["name"])
        for f in found: self.boards_add(f["ip"], f["name"])
        return found

    # ---------- U2.5: PLC / Modbus (Machine Setup card 10) ----------
    def plc_scan(self, subnet, mbport=502, uid=1):
        """PC se LAN me Modbus TCP device dhoondho (port 502 khula + ek chhota FC3 read). Board ki zaroorat nahi. PLC me kuch nahi likhta."""
        try: net = ipaddress.ip_network((subnet or "").strip(), strict=False)
        except Exception: return {"ok": False, "err": "Invalid subnet (e.g. 192.168.1.0/24)"}
        if net.num_addresses > 1024: return {"ok": False, "err": "Subnet too large — use a /24 (e.g. 192.168.1.0/24)"}
        try: mbport = int(mbport or 502); uid = int(uid if uid not in ("", None) else 1)
        except Exception: mbport, uid = 502, 1
        mine = set(self._pc_ips()); found = []
        def probe(ip):
            ip = str(ip)
            if ip in mine: return
            t0 = time.time()
            try: s = socket.create_connection((ip, mbport), timeout=0.6)
            except Exception: return
            ms = int((time.time() - t0) * 1000); info = {"ip": ip, "ms": ms, "mb": ""}
            try:
                e, d = mb_tcp_read(s, 1, uid, 3, 0, 1, 1.0)
                info["mb"] = "OK (HR 0 = %d)" % ((d[0] << 8) | d[1]) if not e and len(d) >= 2 else (e or "reply too short")
                info["modbus"] = True                   # exception bhi = Modbus device hai
            except Exception as ex: info["mb"] = "port open, no Modbus reply (%s)" % type(ex).__name__; info["modbus"] = False
            finally:
                try: s.close()
                except Exception: pass
            found.append(info)
        with ThreadPoolExecutor(max_workers=64) as ex: list(ex.map(probe, net.hosts()))
        found.sort(key=lambda x: tuple(int(p) for p in x["ip"].split(".")))
        return {"ok": True, "list": found, "port": mbport}
    def plc_read(self, ip, mbport, uid, tags, tmo=1000):
        """'PC se padho': PC seedha PLC se tag table padhta hai (board jaisa decode) — address / type sahi hai, board me daalne se pehle dekho"""
        ip = (ip or "").strip()
        try: ipaddress.ip_address(ip)
        except Exception: return {"ok": False, "err": "Invalid PLC IP"}
        try: mbport = int(mbport or 502); uid = int(uid if uid not in ("", None) else 1); tmo = max(0.2, min(5.0, int(tmo or 1000) / 1000.0))
        except Exception: return {"ok": False, "err": "Invalid port / slave ID"}
        rows = []
        try: s = socket.create_connection((ip, mbport), timeout=max(1.0, tmo))
        except Exception as e: return {"ok": False, "err": f"Cannot connect to PLC {ip}:{mbport} ({type(e).__name__}) — IP / port / cable? Is the Modbus TCP server ON in the PLC?"}
        try:
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            tid = 0; tmoRun = 0
            for i, raw in enumerate(list(tags or [])[:16]):
                t = mb_tag_parse(raw)
                if not t["area"]: continue
                if tmoRun >= 2:                          # firmware jaisa: 2 timeout lagatar = baaki tag chhodo (16 s intezaar nahi)
                    rows.append({"i": i, "n": t["name"], "u": t["unit"], "err": "skipped — PLC is not replying (slave ID / IP?)"}); continue
                tid += 1; qty = 2 if t["area"] >= 3 and t["type"] >= 4 else 1
                t0 = time.time()
                try:
                    e, d = mb_tcp_read(s, tid, uid, t["area"], t["addr"], qty, tmo)
                    v = None if e else mb_decode(t, d); tmoRun = 0
                    if not e and v is None: e = "bad reply (float NaN / too short)"
                except socket.timeout: e, v, d = "no reply (timeout)", None, b""; tmoRun += 1
                except MbFrameError:                     # frame se bhatka: naya connection, agla tag sahi padhe
                    e, v, d = "bad / partial reply", None, b""
                    try: s.close()
                    except Exception: pass
                    try: s = socket.create_connection((ip, mbport), timeout=max(1.0, tmo)); s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    except Exception as ex:
                        rows.append({"i": i, "n": t["name"], "err": f"link lost ({type(ex).__name__})"}); break
                except Exception as ex:
                    rows.append({"i": i, "n": t["name"], "err": f"link lost ({type(ex).__name__})"}); break
                r = {"i": i, "n": t["name"], "u": t["unit"], "ms": int((time.time() - t0) * 1000), "raw": d.hex(" ") if d else ""}
                if e: r["err"] = e
                else:
                    r["v"] = mb_num(v)
                    if t["hi"] is not None and v >= t["hi"]: r["hi"] = 1
                    if t["lo"] is not None and v <= t["lo"]: r["lo"] = 1
                rows.append(r)
        finally:
            try: s.close()
            except Exception: pass
        return {"ok": True, "rows": rows}
    @staticmethod
    def _mac_norm(m):
        h = re.sub(r"[^0-9a-fA-F]", "", m or "").upper()
        return ":".join(h[i:i + 2] for i in range(0, 12, 2)) if len(h) == 12 else ""
    def _pc_ipcheck(self, ip, mbport=0):
        """PC se: ping + 'arp -a' (MAC) + Modbus port. Sirf tab kaam ka jab PC usi LAN me ho."""
        out = {"pcSelf": ip in self._pc_ips(), "pcSame": any(ipaddress.ip_address(ip) in ipaddress.ip_network(x + "/24", strict=False) for x in self._pc_ips())}
        kw = {"capture_output": True, "text": True, "timeout": 4}
        if sys.platform.startswith("win"): kw["creationflags"] = 0x08000000
        try:
            p = subprocess.run(["ping", "-n", "1", "-w", "800", ip] if sys.platform.startswith("win") else ["ping", "-c", "1", "-W", "1", ip], **kw)
            out["ping"] = p.returncode == 0 and "ttl=" in (p.stdout or "").lower()
        except Exception: out["ping"] = None
        mac = ""
        try:
            a = subprocess.run(["arp", "-a", ip] if sys.platform.startswith("win") else ["arp", "-n", ip], **kw).stdout or ""
            for ln in a.splitlines():
                if re.search(r"(^|\s)" + re.escape(ip) + r"(\s|$)", ln):
                    m = re.search(r"([0-9a-fA-F]{2}[-:]){5}[0-9a-fA-F]{2}", ln)
                    if m: mac = self._mac_norm(m.group(0)); break
        except Exception: pass
        if mac in ("FF:FF:FF:FF:FF:FF", "00:00:00:00:00:00"): mac = ""
        out["mac"] = mac
        if mbport:
            t0 = time.time()
            try:
                with socket.create_connection((ip, int(mbport)), timeout=0.8): out["open"] = True
            except Exception: out["open"] = False
            out["ms"] = int((time.time() - t0) * 1000)
        return out
    def _board_ipcheck(self, target, bip, ip, mbport, port, baud):
        """board se (U2.5): board ke LAN me ARP — PC alag network me ho tab bhi sahi"""
        try:
            if target == "usb":
                if not (self._ser_running and self._ser): return {"ok": False, "err": "USB not connected"}
                for _ in range(3):
                    js = self._usb_cmd_wait(f"IPCHECK {ip} {int(mbport or 0)}", "_usb_ipc", 5)
                    if not js: return {"ok": False, "err": "board did not run the IP check (needs U2.5)"}
                    j = json.loads(js)
                    e = j.get("err", "")
                    if "pichhla check" not in e and "previous check" not in e: return j   # U2.7 Hinglish / U2.8 English busy reply
                    time.sleep(2)
                return j
            bip = (bip or "").strip()
            if not bip: return {"ok": False, "err": "No board IP"}
            t0 = time.time()
            while time.time() - t0 < 6:
                r = requests.get(f"http://{bip}/api/ipcheck", params={"ip": ip, "port": int(mbport or 0)}, timeout=3)
                if r.status_code == 404 or not r.text.lstrip().startswith("{"): return {"ok": False, "err": "board has no IP check (install U2.5)"}
                j = r.json()
                if not j.get("busy"): return j
                time.sleep(0.35)
            return {"ok": False, "err": "board IP check timed out"}
        except Exception as e: return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:80]}"}
    def ip_check(self, target, ip, check_ip, role="plc", mbport=502, bmac="", port="", baud="115200"):
        """IP kiske paas hai? role 'plc' = PLC ki IP (jawab aana chahiye, board ka MAC nahi), 'board' = board ki nayi IP (koi aur na ho).
        Board (ARP, U2.5) + PC (ping / arp) dono se dekhta hai. -> {lvl: ok|warn|bad, msg: [..], board: {...}, pc: {...}}"""
        ci = (check_ip or "").strip()
        try: ipaddress.ip_address(ci)
        except Exception: return {"ok": False, "err": "Invalid IP"}
        b = self._board_ipcheck(target, ip, ci, mbport if role == "plc" else 0, port, baud)
        pc = self._pc_ipcheck(ci, mbport if role == "plc" else 0)
        bm = self._mac_norm(bmac) or self._mac_norm(b.get("bmac", "")) if b.get("ok") else self._mac_norm(bmac)
        macs = set(x for x in (self._mac_norm(b.get("mac", "")) if b.get("ok") else "", pc.get("mac", "")) if x)
        someone = (b.get("ok") and b.get("used") == 1) or bool(pc.get("mac")) or bool(pc.get("ping"))
        msg, lvl = [], "ok"
        def bad(m): nonlocal lvl; lvl = "bad"; msg.append("❌ " + m)
        def warn(m):
            nonlocal lvl
            if lvl != "bad": lvl = "warn"
            msg.append("⚠ " + m)
        if pc.get("pcSelf"): bad(f"{ci} is the IP of this PC itself!")
        if b.get("ok"):
            if b.get("isgw"): bad(f"{ci} is the router (gateway) IP — do not use it")
            if not b.get("same"): warn(f"{ci} is outside the board network ({b.get('board')} / {b.get('mask')}) — the board cannot ARP it" + (", traffic will go through the router" if role == "plc" else ""))
        elif b.get("err"): msg.append("ℹ Board check failed: " + b["err"])
        if role == "board":
            other = [m for m in macs if m != bm] if bm else list(macs)
            if b.get("ok") and b.get("self"): msg.append(f"✅ {ci} = current IP of this same board")
            elif other: bad(f"{ci} is already used by another device (MAC {', '.join(other)}) — IP conflict! Choose another IP")
            elif someone and not bm: warn(f"Something replies on {ci} (MAC unknown) — probably another device")
            elif not someone: msg.append(f"✅ {ci} looks free (no one replied)")
        else:
            if bm and bm in macs: bad(f"{ci} = MAC of this BOARD itself ({bm})! Keep the PLC and board IPs different")
            elif b.get("ok") and b.get("self"): bad(f"{ci} is the IP of the board itself! Give the PLC a different IP")
            elif not someone:
                if b.get("ok") and b.get("same") and b.get("used") == 0: bad(f"No device found on {ci} — PLC ON? LAN cable / switch? Correct IP?")
                else: warn(f"{ci} did not reply (ping / ARP) — PLC ON? Some PLCs have ping disabled")
            else:
                mm = ", ".join(sorted(macs)) or "?"
                msg.append(f"✅ Device found on {ci} (MAC {mm})")
                if len(macs) > 1: bad(f"Two different MACs on the same IP ({mm}) — IP conflict!")
            op = b.get("open") if b.get("ok") and "open" in b else pc.get("open")
            if op is True: msg.append(f"✅ Modbus port {mbport} is open")
            elif op is False and someone: bad(f"Device present but Modbus port {mbport} is closed — turn ON the Modbus TCP server in the PLC / correct port?")
        return {"ok": True, "lvl": lvl, "msg": msg, "board": b, "pc": pc, "ip": ci, "role": role}
    # ---------- U2.6: RECTROFIT Cloud (portal) ----------
    def cld_status(self, target, ip, port="", baud="115200", kick=False):
        """board ka cloud link haal (/api/cloud ya USB CLOUD). kick = abhi hello bhejo"""
        try:
            if target == "usb":
                if not (self._ser_running and self._ser): return {"ok": False, "err": "USB not connected"}
                if kick: self.serial_send("CLOUD HELLO"); time.sleep(2.0)
                js = self._usb_cmd_wait("CLOUD", "_usb_cld", 2.5)
                if not js: return {"ok": False, "err": "board did not send cloud status (needs U2.6)"}
                return {"ok": True, "cld": json.loads(js)}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": NO_IP_MSG}
            r = requests.get(f"http://{ip}/api/cloud", params={"cmd": "hello"} if kick else None, timeout=3)
            if r.status_code == 404 or not r.text.lstrip().startswith("{"): return {"ok": False, "err": "board has no cloud link (install U2.6)"}
            if kick: time.sleep(2.5); r = requests.get(f"http://{ip}/api/cloud", timeout=3)
            return {"ok": True, "cld": r.json()}
        except Exception as e: return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:100]}"}
    def board_pw_auto(self, target, ip, port="", baud="115200"):
        """3.6: board ne password maana nahi -> board se uska serial + Ethernet MAC padho (padhna khula) -> portal se is board ka
        APNA password (factory F1.4+ approve par bana) Studio ki saved factory key se. Har board ke liye type nahi karna.
        Password kabhi log / terminal me nahi; UI ise pw_map me yaad rakhti hai (jaise haath se daala password)."""
        if requests is None: return {"ok": False, "err": "requests module is not installed"}
        fkey = self._cfg.get("cld_fkey", "")
        if not fkey: return {"ok": False, "err": "no factory key saved in Studio (card 11 ☁ Cloud — tick 'remember' once)"}
        r = self.mc_read(target, ip, port, baud, False)
        if not r.get("ok"): return {"ok": False, "err": r.get("err") or "board not found"}
        c = r.get("cfg") or {}
        serial = str(c.get("cldser") or "").strip(); mac = str(c.get("emac") or "").strip()
        if not serial: return {"ok": False, "err": "this board is not linked to the portal (no serial)"}
        if not re.match(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$", mac): return {"ok": False, "err": "board Ethernet MAC not found"}
        url = ""
        for u in (self._portal(), c.get("cldurl", "")):       # Studio ka portal, warna jo board ke paas hai
            u = self._cld_url(u)
            if u and not self._cld_local(u): url = u; break
            if u and not url: url = u
        if not url: return {"ok": False, "err": "portal URL not known (card 11 ☁ Cloud)"}
        try:
            rr = requests.post(url + "/api/studio/board_pw", json={"serial": serial, "mac": mac}, headers={"X-Factory-Key": fkey}, timeout=6)
        except requests.exceptions.RequestException as e:
            return {"ok": False, "err": f"portal not reachable ({url}, {type(e).__name__})"}
        try: j = rr.json()
        except ValueError: j = {}
        if rr.status_code == 401: return {"ok": False, "err": "the factory key saved in Studio is wrong / old (card 11 ☁ Cloud)"}
        if rr.status_code == 404 and j.get("err") == "Not found": return {"ok": False, "err": "this portal is older than 0.9.1 (no password service)"}
        pw = str(j.get("pw") or "")
        if not j.get("ok") or not re.match(r"^[A-Za-z0-9]{10,32}$", pw): return {"ok": False, "err": "portal: " + str(j.get("err") or f"HTTP {rr.status_code}")}
        self._log("ota", f"🔑 Board password for {serial} taken from the portal (Studio remembers it)", "ok")
        return {"ok": True, "serial": serial, "pw": pw}
    def cld_saved(self):
        """Studio me yaad rakha portal URL + factory key hai ya nahi (key khud kabhi UI ko nahi)"""
        return {"url": self._portal(), "fkey": bool(self._cfg.get("cld_fkey")), "default": DEFAULT_PORTAL}
    def _portal(self):
        """3.7: Studio ka portal — saved URL, warna (khaali / purana LAN) = cloud portal DEFAULT_PORTAL"""
        u = self._cld_url(self._cfg.get("cld_url", ""))
        return DEFAULT_PORTAL if (not u or u == LEGACY_PORTAL) else u
    @staticmethod
    def _cld_url(u):
        u = re.sub(r"\s+", "", str(u or "")).rstrip("/")
        if u and not re.match(r"^https?://", u, re.I): u = "http://" + u
        u = re.sub(r"^https?://", lambda m: m.group(0).lower(), u, flags=re.I)
        return u if re.match(r"^https?://[A-Za-z0-9.\-]+(:\d{1,5})?(/[A-Za-z0-9._~\-/]*)?$", u) and len(u) <= 120 else ""
    @staticmethod
    def _cld_local(u):
        """127.x / localhost / 0.0.0.0 = board ke liye bekaar (board khud ko hi dhoondhega)"""
        h = re.sub(r"^https?://", "", str(u or ""), flags=re.I).split("/")[0].split(":")[0].lower()
        return h in ("localhost", "0.0.0.0") or h.startswith("127.")
    def cld_register(self, target, ip, pw, url, fkey="", remember=False, port="", baud="115200"):
        """Board ko portal par register: board ka MAC -> portal /api/dev/register (factory key) -> serial + board key -> board par (cldser / cldkey / cldurl / cldon).
        Wahi board dobara = wahi serial, nayi key. Board key sirf board par jaati hai — Studio / UI / file me kabhi nahi."""
        if requests is None: return {"ok": False, "err": "requests module is not installed"}
        url = self._cld_url(url) if str(url or "").strip() else self._portal()       # 3.7: khaali = cloud portal
        if not url: return {"ok": False, "err": "Invalid portal URL — e.g. " + DEFAULT_PORTAL}
        if self._cld_local(url): return {"ok": False, "err": "127.0.0.1 / localhost will not work for the board (the board would look for itself). Enter the LAN IP of the portal PC, e.g. http://192.168.1.33:8800 — start the portal with START_PORTAL_LAN.bat."}
        fkey = re.sub(r"\s+", "", str(fkey or "")) or self._cfg.get("cld_fkey", "")
        if not fkey: return {"ok": False, "err": "Enter the factory key — you get it in the portal as super admin → 'Factory / Serial' tab"}
        r = self.mc_read(target, ip, port, baud, False)
        if not r.get("ok"): return {"ok": False, "err": r.get("err") or "Board not found"}
        c = r.get("cfg") or {}; fw = c.get("fw") or ""
        if not self._fw_ge(fw, 2, 6): return {"ok": False, "err": f"The board has {fw or 'old firmware'} — the cloud needs U2.6. First press '⬆ Install Universal firmware'."}
        if int(c.get("cldlink") or 0):                         # 3.8: U3.3 — link sirf portal se (yahan nayi key = board le nahi sakta = link toot jaata)
            return {"ok": False, "err": f"This board is already linked to the company portal (serial {c.get('cldser') or '?'}) — the link cannot be changed from Studio. "
                                        "If the portal no longer knows this board, it opens again by itself after the portal refuses it 3 times (about 1 min)."}
        mac = c.get("emac") or ""
        if not re.match(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$", mac): return {"ok": False, "err": "Board Ethernet MAC not found"}
        w = self.mc_write(target, ip, pw, {"cldurl": url}, port, baud)      # pehle board ka password / URL — portal nayi key tabhi banaye jab board lene ko taiyaar ho
        if w.get("auth"): return w
        if not w.get("ok"): return {"ok": False, "err": "URL was not saved on the board: " + str(w.get("err") or "?")}
        try:
            rr = requests.post(url + "/api/dev/register", json={"mac": mac, "kind": "uni", "fw": fw}, headers={"X-Factory-Key": fkey}, timeout=10)
        except requests.exceptions.RequestException as e:
            return {"ok": False, "err": f"Portal not reachable ({url}) — does the portal open in the browser of this PC? ({type(e).__name__})"}
        try: j = rr.json()
        except ValueError: j = {}
        if rr.status_code == 401: return {"ok": False, "err": "Wrong factory key — copy the correct key from the 'Factory / Serial' tab of the portal"}
        if not j.get("ok") or not re.match(r"^[A-Z0-9-]{4,24}$", str(j.get("serial") or "")) or not re.match(r"^[0-9a-f]{16,64}$", str(j.get("key") or "")):
            return {"ok": False, "err": "Portal: " + str(j.get("err") or f"HTTP {rr.status_code}")}
        serial, key = j["serial"], j["key"]
        self._cfg["cld_url"] = url
        if remember: self._cfg["cld_fkey"] = fkey
        else: self._cfg.pop("cld_fkey", None)
        save_cfg(self._cfg)
        w = self.mc_write(target, ip, pw, {"cldser": serial, "cldkey": key, "cldon": "1"}, port, baud)
        key = None
        if w.get("auth"): return dict(w, serial=serial)
        nc = w.get("cfg") if isinstance(w.get("cfg"), dict) else (self.mc_read(target, ip, port, baud, False).get("cfg") or {})
        if not w.get("ok") or nc.get("cldser") != serial or not int(nc.get("cldset") or 0):
            why = "the board has a warranty lock — a different serial cannot be set" if "cldser" in (w.get("bad") or []) else (w.get("err") or "the board did not accept the serial / key")
            return {"ok": False, "serial": serial, "err": f"The portal assigned serial {serial}, but it was not saved on the board: {why}. Press '☁ Register on Cloud' again."}
        if target == "usb": self.serial_send("CLOUD HELLO")
        else:
            try: requests.get(f"http://{(ip or '').strip()}/api/cloud", params={"cmd": "hello"}, timeout=3)
            except Exception: pass
        return {"ok": True, "serial": serial, "new": bool(j.get("new")), "cfg": nc, "file": w.get("file", "")}
    def mb_status(self, target, ip, port="", baud="115200", kick=False):
        """board ka PLC link haal (/api/mb ya USB MB). kick = abhi padho"""
        try:
            if target == "usb":
                if not (self._ser_running and self._ser): return {"ok": False, "err": "USB not connected"}
                if kick: self.serial_send("MB POLL"); time.sleep(0.4)
                js = self._usb_cmd_wait("MB", "_usb_mb", 2.5)
                if not js: return {"ok": False, "err": "board did not send PLC status (needs U2.5)"}
                return {"ok": True, "mb": json.loads(js)}
            ip = (ip or "").strip()
            if not ip: return {"ok": False, "err": NO_IP_MSG}
            r = requests.get(f"http://{ip}/api/mb", params={"cmd": "poll"} if kick else None, timeout=3)
            if r.status_code == 404 or not r.text.lstrip().startswith("{"): return {"ok": False, "err": "board has no PLC link (install U2.5)"}
            if kick: time.sleep(0.6); r = requests.get(f"http://{ip}/api/mb", timeout=3)
            return {"ok": True, "mb": r.json()}
        except Exception as e: return {"ok": False, "err": f"{type(e).__name__}: {str(e)[:100]}"}

    # ---------- library ----------
    # ---------- plant of a sketch / firmware ----------
    _ident_cache = {}
    def _sk_ident(self, path):
        """(MACHINE_ID, SITE_NAME) of an .ino — cached by mtime"""
        try: mt = os.path.getmtime(path)
        except Exception: return ("", "")
        c = self._ident_cache.get(path)
        if c and c[0] == mt: return c[1]
        mid = site = ""
        try:
            txt = open(path, encoding="utf-8", errors="replace").read(400000)
            m = re.search(r'^\s*#define\s+MACHINE_ID\s+"([^"]*)"', txt, re.M); mid = m.group(1) if m else ""
            m = re.search(r'^\s*#define\s+SITE_NAME\s+"([^"]*)"', txt, re.M); site = m.group(1) if m else ""
        except Exception: pass
        self._ident_cache[path] = (mt, (mid, site)); return (mid, site)
    def _id_plant_map(self):
        """MACHINE_ID -> plant: compile record (fw_plant) + sketches ka SITE_NAME"""
        mp = {}
        for d in os.listdir(SK_DIR) if os.path.isdir(SK_DIR) else []:
            for f in glob.glob(os.path.join(SK_DIR, d, "*.ino")):
                mid, site = self._sk_ident(f)
                if mid and site: mp[mid.upper()] = site
        mp.update({k.upper(): v for k, v in self._cfg.get("fw_plant", {}).items()})
        return mp
    def fw_list(self):
        out = []; mp = self._id_plant_map()
        for p in sorted(glob.glob(os.path.join(FW_DIR, "*.bin")), key=os.path.getmtime, reverse=True):
            n = os.path.basename(p)
            if n == "boot_app0.bin" or n.endswith(".bootloader.bin") or n.endswith(".partitions.bin"): continue
            mid = n.split("_RECTROFIT")[0].upper() if "_RECTROFIT" in n else ""
            st = os.stat(p); out.append({"name": n, "path": p, "kb": st.st_size // 1024, "date": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y %H:%M"),
                                        "plant": mp.get(mid, ""), "mid": mid,
                                        "type": "merged (USB)" if n.lower().endswith("merged.bin") else ("app (USB / OTA)" if n.lower().endswith(".ino.bin") else "bin")})
        return out
    def fw_set_plant(self, name, plant):
        mid = os.path.basename(name).split("_RECTROFIT")[0]
        fp = self._cfg.get("fw_plant", {}); fp[mid] = plant; self._cfg["fw_plant"] = fp; save_cfg(self._cfg); return True
    def fw_add(self):
        p = self.pick_file("bin")
        if p:
            try: shutil.copy2(p, FW_DIR)
            except Exception as e: return str(e)
        return "OK"
    def fw_delete(self, name):
        p = os.path.join(FW_DIR, os.path.basename(name))
        if os.path.exists(p): os.remove(p)
        return True

    # ---------- code / compile ----------
    def sk_list(self):
        out = []
        for d in sorted(os.listdir(SK_DIR)):
            p = os.path.join(SK_DIR, d)
            if os.path.isdir(p):
                inos = glob.glob(os.path.join(p, "*.ino")); mid, site = self._sk_ident(inos[0]) if inos else ("", "")
                for f in sorted(inos + glob.glob(os.path.join(p, "*.h")) + glob.glob(os.path.join(p, "*.cpp"))):
                    out.append({"sketch": d, "file": os.path.basename(f), "path": f, "mid": mid, "plant": site})
        return out
    def sk_import(self):
        p = self.pick_file("ino")
        if not p: return ""
        name = os.path.splitext(os.path.basename(p))[0]; d = os.path.join(SK_DIR, name); os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, name + ".ino")
        if os.path.abspath(p) != os.path.abspath(dst): shutil.copy2(p, dst)
        open(os.path.join(d, ".source"), "w", encoding="utf-8").write(os.path.abspath(p))
        return name
    def sk_read(self, path):
        if not path.startswith(SK_DIR): return ""
        with open(path, encoding="utf-8", errors="replace") as f: return f.read()
    def sk_write(self, path, text):
        if not path.startswith(SK_DIR): return "bad path"
        if os.path.exists(path):
            b = os.path.join(os.path.dirname(path), ".bak"); os.makedirs(b, exist_ok=True)
            shutil.copy2(path, os.path.join(b, f"{os.path.basename(path)}.{datetime.datetime.now():%Y%m%d_%H%M%S}"))
        with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(text)
        return "OK"
    def sk_delete(self, sketch):
        shutil.rmtree(os.path.join(SK_DIR, os.path.basename(sketch)), ignore_errors=True); return True
    def _compile_sync(self, sketch, fqbn, where="build"):
        """blocking compile; returns dict(ok, merged, app)"""
        cli = find_cli()
        if not cli: self._log(where, "arduino-cli not found. If Arduino IDE 2.x is installed it is found automatically; otherwise put arduino-cli.exe in this folder (see README).", "err"); return {"ok": False}
        sk = os.path.join(SK_DIR, os.path.basename(sketch))
        if not glob.glob(os.path.join(sk, "*.ino")): self._log(where, "sketch not found", "err"); return {"ok": False}
        out = os.path.join(BUILD_DIR, os.path.basename(sketch)); fqbn = (fqbn or "").strip() or DEFAULT_FQBN
        res = {"ok": False}
        try:
            os.makedirs(out, exist_ok=True)
            for old in glob.glob(os.path.join(out, "*.bin")): os.remove(old)
            bp = os.path.join(out, "obj")                      # fixed build path -> incremental (dobara 10-20 s)
            cache = os.path.join(BUILD_DIR, "_core_cache"); os.makedirs(cache, exist_ok=True)   # ESP32 core ek baar bane, sab machines reuse
            cmd = [cli] + cli_args() + ["compile", "--fqbn", fqbn, "--build-path", bp, "--build-cache-path", cache, "--output-dir", out, "--warnings", "none", "--jobs", "0", sk]
            self._log(where, "> " + " ".join(cmd), "info"); self._log(where, "Compiling… (first time 2–4 min, then 30–60 s)", "info")
            kw = {}
            if sys.platform.startswith("win"): kw["creationflags"] = 0x08000000
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, **kw)
            errs = 0
            for line in p.stdout:
                line = line.rstrip()
                if not line: continue
                m = re.match(r'^(.*?\.(?:ino|cpp|h)):(\d+):(?:(\d+):)?\s*(?:fatal )?error:\s*(.*)$', line)
                if m:
                    errs += 1
                    if errs <= 20: self._js("uiBuildErr", {"file": os.path.basename(m.group(1)), "line": int(m.group(2)), "col": int(m.group(3) or 0), "msg": m.group(4)})
                self._log(where, line, "err" if (m or re.search(r"error:|Error", line)) else "")
            p.wait()
            if p.returncode == 0:
                copied = []
                mid = ""
                try:
                    ino0 = glob.glob(os.path.join(sk, "*.ino"))[0]; mid0, site0 = self._sk_ident(ino0)
                    if mid0: mid = re.sub(r"[^A-Za-z0-9_-]+", "_", mid0)
                    elif "universal" in os.path.basename(sk).lower(): mid = "UNIVERSAL"     # -> UNIVERSAL_RECTROFIT.ino.bin (hamesha wahi ek file)
                    if mid and site0: fp = self._cfg.get("fw_plant", {}); fp[mid] = site0; self._cfg["fw_plant"] = fp; save_cfg(self._cfg)
                except Exception: pass
                for src in glob.glob(os.path.join(out, "*.bin")):
                    bn = os.path.basename(src)
                    if ".ino." in bn:                                   # app, merged, bootloader, partitions — same naam, purani overwrite
                        if mid: bn = mid + "_RECTROFIT" + bn[bn.index(".ino."):]       # e.g. CNC01_RECTROFIT.ino.bin — har machine ki apni file
                        dst = os.path.join(FW_DIR, bn)
                        shutil.copy2(src, dst)
                        if bn.endswith(".ino.merged.bin"): res["merged"] = dst; copied.append(os.path.basename(dst))
                        elif bn.endswith(".ino.bin"): res["app"] = dst; copied.append(os.path.basename(dst))
                # source folder me bhi copy (jahan se .ino uthaya tha)
                try:
                    srcf = os.path.join(sk, ".source")
                    if os.path.exists(srcf):
                        sdir = os.path.dirname(open(srcf, encoding="utf-8").read().strip())
                        if os.path.isdir(sdir):
                            for bn in copied: shutil.copy2(os.path.join(FW_DIR, bn), os.path.join(sdir, bn))
                            self._log(where, "copy -> " + sdir, "info")
                except Exception as e: self._log(where, f"source folder copy failed: {e}", "err")
                self._log(where, "BUILD OK ✔  ->  firmware library: " + ", ".join(copied), "ok"); res["ok"] = True
            else: self._log(where, f"BUILD FAILED ✖ (exit {p.returncode}) — see the error lines above", "err")
        except Exception as e: self._log(where, f"ERROR: {e}", "err")
        return res
    # ---- Machine config (pins & logic) — profile block ke #define padho / likho ----
    CFG_KEYS = ["MACHINE_TYPE", "COUNT_MODE_SEQUENCE", "SEQ_IN_PIN", "SEQ_DRILL_PIN", "SEQ_DRILL_PIN2", "SEQ_DRILL_PIN3", "SEQ_OUT_PIN", "SEQ_NO_PROC", "SEQ_PROC_IS_IN", "SEQ_INVERT_DEFAULT",
                "SEQ_MIN_CYCLE_S", "SEQ_STABLE_MS", "PROXIMITY_PIN", "IDLE_SENSE_PIN", "RUN_ACTIVE_WHEN_DI_ON", "RUN_INVERT_DEFAULT", "BLINK_STATUS", "BLINK_WINDOW_S", "BLINK_STOP_S", "BLINK_ZERO_IS_IDLE", "MIN_COUNT_GAP_MS", "SENSOR_STABLE_MS", "PROX_PINS_MASK",
                "POWER_SENSE", "POWER_SENSE_PIN", "PWR_INVERT_DEFAULT", "ESTOP_SENSE", "ESTOP_PIN", "ESTOP_BLINK", "ESTOP_ON_WHEN_24V", "EST_INVERT_DEFAULT",
                "CYCLE_TIMEOUT_S", "IN_ONLY_IDLE_S", "NO_LOAD_IDLE_S", "RUN_OFF_IDLE_S", "PROC_MIN_S", "ALL_OFF_IS_STOPPED", "ALL_OFF_STOP_S", "ALL_OFF_AFTER_OUT_IS_IDLE", "ALL_OFF_OUT_GRACE_S",
                "RUN_ALSO_WHEN_PROCESSING", "RUN_ALSO_WHEN_CYCLE", "SEQ_WAIT_WARN_S", "REASON_DEFAULT_SEC", "DI_MONITOR", "USE_DI2_BUTTON",
                "PRESSURE_SENSOR", "PRESSURE_RANGE_BAR", "PRESSURE_RUN_BAR",
                "SHIFT_COUNT", "OUT_LOCK_CH", "LOCK_RELAY_INVERT", "RELAY_FOLLOWS_STATE", "DASH_NO_START", "STATE_FROM_PC", "PC_JSON_FORMAT", "PC_DATA_URL_DEFAULT",
                "API_PUSH_ENABLE", "CLOUD_CONTROL", "WIFI_ENABLE", "API_PAYLOAD_FORMAT", "SITE_NAME", "API_LABEL",
                "REMOTE_RELAY_MODE", "REMOTE_NO_POWER_RELAY", "OUT_RUN_CH", "OUT_STOP_CH", "START_PULSE_MS", "STOP_PULSE_MS", "REMOTE_STATE_FROM_FEEDBACK", "REMOTE_FEEDBACK_PIN"]
    STR_KEYS = ("MACHINE_TYPE", "PC_DATA_URL_DEFAULT", "SITE_NAME", "API_LABEL")
    @staticmethod
    def _profile_region(txt):
        """active MACHINE_PROFILE ka block (char offsets: body start, body end) — stripped file me ek hi #if block hota hai"""
        m = re.search(r'^#define\s+MACHINE_PROFILE\s+(\d+)', txt, re.M)
        if not m: return None
        n = m.group(1)
        h = re.search(r'^#(?:el)?if\s+MACHINE_PROFILE\s*==\s*' + n + r'\b[^\n]*\n', txt, re.M)
        if not h:
            # stripped file (ek file = ek machine): "// ===== NAME — is machine ka config ... =====" ke baad indented #define lines
            h = re.search(r'^// =====.*is machine ka config.*\n', txt, re.M)
            if not h: return None
            pos = h.end()
            e = re.search(r'^(?![ \t]+(#define|//))', txt[pos:], re.M)   # pehli line jo indented #define / comment nahi
            return (pos, pos + e.start()) if e else (pos, len(txt))
        pos = h.end(); depth = 0
        for lm in re.finditer(r'^[ \t]*#\s*(if|ifdef|ifndef|elif|else|endif)\b[^\n]*\n?', txt[pos:], re.M):
            d = lm.group(1)
            if d in ("if", "ifdef", "ifndef"): depth += 1
            elif d == "endif":
                if depth == 0: return (pos, pos + lm.start())
                depth -= 1
            elif d in ("elif", "else") and depth == 0: return (pos, pos + lm.start())
        return (pos, len(txt))
    _DEF_RE = r'^([ \t]*#define[ \t]+%s[ \t]+)("[^"]*"|[^\s/]+)'
    def ino_meta(self, path):
        """kisi .ino se machine name / id / ip / gw / mask + pins & logic config padh lo (boxes bharne ke liye)"""
        try: return self._ino_meta(path)
        except Exception as e: return {"error": f"{type(e).__name__}: {e}"}
    def _ino_meta(self, path):
        try: txt = open(path, encoding="utf-8", errors="replace").read()
        except Exception as e: return {"error": str(e)}
        out = {}
        for key, k2 in (("MACHINE_NAME", "name"), ("MACHINE_ID", "id"), ("ETH_IP_DEFAULT", "ip"), ("ETH_GW_DEFAULT", "gw"), ("ETH_MASK_DEFAULT", "mask"), ("SHIFT1_START", "sh1"), ("SHIFT2_START", "sh2"), ("SHIFT3_START", "sh3"), ("API_URL", "api"), ("API_KEY", "key")):
            m = re.search(r'^\s*#define\s+' + key + r'\s+"([^"]*)"', txt, re.M)
            out[k2] = m.group(1) if m else ""
        reg = self._profile_region(txt); body = txt[reg[0]:reg[1]] if reg else ""
        cfg = {}
        for key in self.CFG_KEYS:
            m = re.search(self._DEF_RE % key, body, re.M)
            if not m:   # profile me nahi -> #ifndef default
                m = re.search(r'^#ifndef\s+' + key + r'\s*\n' + (self._DEF_RE % key), txt, re.M)
                if m: cfg[key] = m.group(2).strip('"'); continue
                m = re.search(self._DEF_RE % key, txt, re.M)
            cfg[key] = m.group(2).strip('"') if m else ""
        out["cfg"] = cfg; out["hasProfile"] = bool(reg)
        return out
    def apply_overrides(self, sketch, ov):
        """Code me haath lagaye bina: machine name / ID / IP / gateway + pins & logic ke #define badal do (khaali = jaisa hai)"""
        sk = os.path.join(SK_DIR, os.path.basename(sketch)); inos = glob.glob(os.path.join(sk, "*.ino"))
        if not inos or not ov: return []
        path = inos[0]; txt = open(path, encoding="utf-8", errors="replace").read(); changed = []
        def slug(x): return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")
        m = {"MACHINE_NAME": ov.get("name", "").strip(), "MACHINE_ID": ov.get("id", "").strip(), "ETH_IP_DEFAULT": ov.get("ip", "").strip(), "ETH_GW_DEFAULT": ov.get("gw", "").strip(), "ETH_MASK_DEFAULT": ov.get("mask", "").strip(), "SHIFT1_START": ov.get("sh1", "").strip(), "SHIFT2_START": ov.get("sh2", "").strip(), "SHIFT3_START": ov.get("sh3", "").strip(), "API_URL": ov.get("api", "").strip(), "API_KEY": ov.get("key", "").strip()}
        if m["MACHINE_NAME"]: m["AP_SSID"] = m["MACHINE_NAME"]
        if m["MACHINE_ID"]: m["HOSTNAME"] = slug(m["MACHINE_ID"])
        for key, val in m.items():
            if not val: continue
            pat = re.compile(r'^(\s*#define\s+' + key + r'\s+)"[^"]*"', re.M)
            if pat.search(txt): txt = pat.sub(lambda mm: mm.group(1) + '"' + val.replace('"', "") + '"', txt, count=1); changed.append(f"{key}={val}")
            else:   # define nahi mila -> MACHINE_PROFILE line ke baad add
                txt = re.sub(r'^(#define MACHINE_PROFILE\s+\d+\s*\n)', lambda mm: mm.group(1) + f'#define {key} "{val}"\n', txt, count=1, flags=re.M); changed.append(f"{key}={val} (added)")
        # ---- pins & logic (profile block ke andar; nahi mila to add) ----
        cfg = ov.get("cfg") or {}
        if cfg:
            reg = self._profile_region(txt)
            if reg:
                body = txt[reg[0]:reg[1]]; add = []
                for key in self.CFG_KEYS:
                    if key not in cfg or cfg[key] is None or str(cfg[key]) == "": continue
                    val = str(cfg[key]).strip()
                    if key in self.STR_KEYS: val = '"' + val.replace('"', "") + '"'
                    pat = re.compile(self._DEF_RE % key, re.M)
                    mm = pat.search(body)
                    if mm:
                        if mm.group(2) != val: body = pat.sub(lambda x: x.group(1) + val, body, count=1); changed.append(f"{key}={val}")
                    else: add.append(f"  #define {key:<24}{val}"); changed.append(f"{key}={val} (added)")
                if add:
                    if not body.endswith("\n"): body += "\n"
                    body += "  // ---- Studio: pins & logic ----\n" + "\n".join(add) + "\n"
                txt = txt[:reg[0]] + body + txt[reg[1]:]
            else: changed.append("(pins & logic skipped: MACHINE_PROFILE block not found)")
        open(path, "w", encoding="utf-8", newline="\n").write(txt)
        return changed
    def compile(self, sketch, fqbn, ov=None):
        if self._busy: return False
        self._busy = True; self._js("uiBusy", True)
        def work():
            ch = self.apply_overrides(sketch, ov or {})
            if ch: self._log("build", "Machine override: " + ", ".join(ch), "info")
            r = self._compile_sync(sketch, fqbn, "build")
            self._busy = False; self._js("uiBusy", False); self._js("uiBuildDone", bool(r.get("ok")))
        threading.Thread(target=work, daemon=True).start(); return True
    def upload_ino(self, ino, port, board, fqbn, erase, baud, ov=None):
        """Arduino IDE ke 'Upload' jaisa: .ino -> compile -> USB flash (merged.bin), ek click"""
        if not ino or not ino.lower().endswith(".ino") or not os.path.exists(ino): self._log("flash", "Select an .ino file", "err"); return False
        if not port: self._log("flash", "Select a port", "err"); return False
        if self._busy: return False
        name = os.path.splitext(os.path.basename(ino))[0]; d = os.path.join(SK_DIR, name); os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, name + ".ino")
        if os.path.abspath(ino) != os.path.abspath(dst): shutil.copy2(ino, dst)
        open(os.path.join(d, ".source"), "w", encoding="utf-8").write(os.path.abspath(ino))
        self._busy = True; self._js("uiBusy", True)
        self._log("flash", f"===== UPLOAD {name}.ino  (compile + flash)  {datetime.datetime.now():%H:%M:%S} =====", "info")
        def work():
            ch = self.apply_overrides(name, ov or {})
            if ch: self._log("flash", "Machine override: " + ", ".join(ch), "info")
            r = self._compile_sync(name, fqbn, "flash")
            self._busy = False
            if r.get("ok") and r.get("merged"):
                self._js("uiSetFw", r["merged"]); self.flash(port, board, r["merged"], erase, baud)
            else:
                self._js("uiBusy", False)
                if r.get("ok"): self._log("flash", "merged.bin was not created (old core?) — flash the .ino.bin from the Firmware tab", "err")
        threading.Thread(target=work, daemon=True).start(); return True
    def cli_setup(self):
        """arduino-cli + ESP32 core install (laptop par compile ke liye) — background, log build tab me"""
        cli = find_cli()
        if not cli: self._log("build", "arduino-cli.exe is not in this folder — see README (download link).", "err"); return False
        if self._busy: return False
        self._busy = True; self._js("uiBusy", True)
        def work():
            try:
                if os.path.exists(os.path.join(HERE, "arduino-cli.yaml")):      # portable config (Studio folder) — use karo, overwrite mat karo
                    cmds = ([cli] + cli_args() + ["core", "update-index"], [cli] + cli_args() + ["core", "install", "esp32:esp32@3.3.0"])
                else:
                    cmds = ([cli, "config", "init", "--overwrite"],
                            [cli, "config", "add", "board_manager.additional_urls", "https://espressif.github.io/arduino-esp32/package_esp32_index.json"],
                            [cli, "core", "update-index"], [cli, "core", "install", "esp32:esp32@3.3.0"])
                for cmd in cmds:
                    self._log("build", "> " + " ".join(cmd), "info")
                    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
                    for line in p.stdout:
                        if line.strip(): self._log("build", line.rstrip(), "")
                    p.wait()
                self._log("build", "Setup done — Compile will work now", "ok")
            except Exception as e: self._log("build", f"ERROR: {e}", "err")
            self._busy = False; self._js("uiBusy", False)
        threading.Thread(target=work, daemon=True).start(); return True

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--esptool":          # frozen exe: esptool worker mode
        sys.exit(esptool.main(sys.argv[2:]) or 0)
    api = Api()
    ui = os.path.join(RES, "ui.html")
    api._win = webview.create_window(f"{APP} {VERSION} — ITSYBIZZ", ui, js_api=api, width=1240, height=800, min_size=(960, 640), background_color="#0f172a", text_select=True)
    webview.start(http_server=True, debug=("--debug" in sys.argv))