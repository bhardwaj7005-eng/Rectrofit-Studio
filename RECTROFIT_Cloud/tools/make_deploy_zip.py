#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Internet server (Windows VPS + HTTPS) ka deploy zip:  portal code + deploy\\ scripts  ->  Desktop\\RECTROFIT_Cloud_Server_<ver>.zip
   python tools/make_deploy_zip.py [--out <folder>]
   Zip me KABHI nahi: data\\ (database), .bak, test / naqli board files, _FW_SIGN_KEY (gupt signing key), purane START_*.bat.
   Data alag se: EXPORT_DATA_FOR_SERVER.bat (deploy ke din)."""
import os, sys, re, zipfile, argparse, hashlib, secrets
HERE = os.path.dirname(os.path.abspath(__file__)); CLOUD = os.path.dirname(HERE)
TOP = "RECTROFIT_Cloud_Server"
PORTAL_FILES = ["server.py", "rfsig.py", "qr.py", "fw_pubkey.txt", "README.txt"]
DEPLOY_FILES = ["DEPLOY_GUIDE.txt", "1_SETUP_SERVER.bat", "2_START.bat", "2_STOP.bat", "3_STATUS.bat", "4_IMPORT_DATA.bat", "5_BACKUP_NOW.bat",
                "SETUP_SERVER.ps1", "START.ps1", "STOP.ps1", "STATUS.ps1", "IMPORT_DATA.ps1", "BACKUP_NOW.ps1", "backup_db.py"]
TOOLS = ["export_data.py"]
# Studio UI ki portal copy me purana default board / code password — internet par na jaaye:
# input ka value khaali, JS ke default ('...') ki jagah har build ka random (koi match nahi kar sakta)
DEF_PW = "CHANGE_ME"
STRIP = [(re.compile(r'(<input id="pw" value=")' + DEF_PW + '(")'), r"\1\2"),
         (re.compile("'" + DEF_PW + "'"), lambda m: "'" + secrets.token_hex(16) + "'")]
NEVER = re.compile(r"(?i)fw_sign_private|_FW_SIGN_KEY[\\/]|\.key$|cloud\.db|sim_boards|fake_board|test_cloud")

def version():
    m = re.search(r'^VERSION = "([^"]+)"', open(os.path.join(CLOUD, "server.py"), encoding="utf-8").read(), re.M)
    return m.group(1).replace("-demo", "") if m else "x"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=os.path.join(os.path.expanduser("~"), "Desktop")); a = ap.parse_args()
    items = [(os.path.join(CLOUD, f), f"portal/{f}") for f in PORTAL_FILES]
    web = os.path.join(CLOUD, "web")
    for dp, dns, fs in os.walk(web):
        dns[:] = [d for d in dns if d not in ("__pycache__", ".bak")]
        items += [(os.path.join(dp, f), "portal/web/" + os.path.relpath(os.path.join(dp, f), web).replace(os.sep, "/")) for f in fs if not f.endswith((".bak", ".tmp"))]
    items += [(os.path.join(CLOUD, "deploy", f), f) for f in DEPLOY_FILES]
    items += [(os.path.join(CLOUD, "tools", f), f"tools/{f}") for f in TOOLS]
    miss = [s for s, _ in items if not os.path.isfile(s)]
    if miss: sys.exit("Missing: " + ", ".join(miss))
    bad = [n for _, n in items if NEVER.search(n)]
    if bad: sys.exit("REFUSED (secret / test file in the list): " + ", ".join(bad))
    zp = os.path.join(a.out, f"{TOP}_{version()}.zip"); os.makedirs(a.out, exist_ok=True)
    with zipfile.ZipFile(zp + ".part", "w", zipfile.ZIP_DEFLATED) as z:
        for src, name in items:
            b = open(src, "rb").read()
            if name.endswith("studio/ui.html"):
                t = b.decode("utf-8")
                for rx, rep in STRIP: t = rx.sub(rep, t)
                b = t.encode("utf-8")
            if name.endswith((".py", ".ps1", ".bat", ".txt", ".html", ".js", ".css")) and DEF_PW.encode() in b:
                sys.exit("REFUSED: default board password text found in " + name)
            z.writestr(f"{TOP}/{name}", b)
        for d in ("data", "logs", "backups", "caddy"):
            z.writestr(f"{TOP}/{d}/", b"")
    os.replace(zp + ".part", zp)
    h = hashlib.sha256(open(zp, "rb").read()).hexdigest()[:12]
    print(f"✔ {zp}  ({os.path.getsize(zp) // 1024} KB, {len(items)} files, sha {h})")

if __name__ == "__main__": main()
