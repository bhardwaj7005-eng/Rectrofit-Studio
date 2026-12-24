#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OFFICE PC (purana portal) — server par le jaane ke liye saara data ek zip me: RECTROFIT_DATA_<time>.zip
   (database ki sahi copy — portal chalte hue bhi — + data\\fw ki firmware files). Server par: 4_IMPORT_DATA.bat par drag.
   python tools/export_data.py [--db data\\cloud.db] [--out <folder>]      (default out = Desktop)
   ⚠ Is zip me SAB gupt data hai (password hash, factory key, board key hash) — sirf apne server par le jao, import ke baad delete."""
import os, sys, time, sqlite3, zipfile, argparse, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); CLOUD = os.path.dirname(HERE)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.environ.get("RF_DB") or os.path.join(CLOUD, "data", "cloud.db"))
    ap.add_argument("--out", default=os.path.join(os.path.expanduser("~"), "Desktop"))
    a = ap.parse_args()
    if not os.path.isfile(a.db): sys.exit("Database not found: " + a.db)
    os.makedirs(a.out, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S"); zp = os.path.join(a.out, f"RECTROFIT_DATA_{ts}.zip")
    fd, snap = tempfile.mkstemp(suffix=".db"); os.close(fd)
    try:
        src = sqlite3.connect(a.db, timeout=30); dst = sqlite3.connect(snap)
        try: src.backup(dst)
        finally: src.close()
        ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
        cnt = {t: dst.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("boards", "users", "firmware", "ota", "log")}
        dst.close()
        if ok != "ok": sys.exit("Database check failed: " + ok)
        fw = os.path.join(os.path.dirname(a.db), "fw"); files = []
        for dp, _, fs in os.walk(fw):
            files += [os.path.join(dp, f) for f in fs if not f.endswith(".tmp")]
        man = ["RECTROFIT Cloud data export", "made: " + time.strftime("%d-%m-%Y %H:%M:%S"), "from: " + os.path.abspath(a.db)] + \
              [f"{k}: {v}" for k, v in cnt.items()] + [f"firmware files: {len(files)}",
              "SECRET DATA - only for your own server. Delete this zip after 4_IMPORT_DATA."]
        with zipfile.ZipFile(zp + ".part", "w", zipfile.ZIP_DEFLATED) as z:
            z.write(snap, "cloud.db")
            for f in files: z.write(f, "fw/" + os.path.relpath(f, fw).replace(os.sep, "/"))
            z.writestr("MANIFEST.txt", "\n".join(man) + "\n")
        os.replace(zp + ".part", zp)
    finally:
        try: os.remove(snap)
        except OSError: pass
    print("\n".join(man[3:-1]))
    print(f"\n✔ {zp}  ({os.path.getsize(zp) // 1024} KB)")
    print("Copy it to the server (RDP), drag it onto 4_IMPORT_DATA.bat, then DELETE the zip. Close this PC's portal after that.")

if __name__ == "__main__": main()
