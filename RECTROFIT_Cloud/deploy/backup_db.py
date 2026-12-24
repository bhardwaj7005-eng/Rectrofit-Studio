#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RECTROFIT Cloud (server) — database backup. Task Scheduler roz 02:30 chalata hai (run_backup.cmd); haath se: 5_BACKUP_NOW.bat
   backups\\cloud_<time>.db  (sqlite online backup — portal chalte hue bhi sahi copy) + backups\\fw\\ (firmware files, sirf nayi)
   Aakhri 30 rakhta hai. Backups ko kabhi-kabhi server se bahar (office PC / pen drive) bhi copy karo."""
import os, sys, time, glob, shutil, sqlite3
ROOT = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("RF_DB") or os.path.join(ROOT, "data", "cloud.db")
OUT = os.environ.get("RF_BACKUP_DIR") or os.path.join(ROOT, "backups")
KEEP = 30

def main():
    if not os.path.isfile(DB):
        print(time.strftime("[%Y-%m-%d %H:%M:%S]"), "no database yet:", DB); return 0
    os.makedirs(OUT, exist_ok=True)
    dst = os.path.join(OUT, time.strftime("cloud_%Y%m%d_%H%M%S.db")); tmp = dst + ".part"
    src = sqlite3.connect(DB, timeout=30); out = sqlite3.connect(tmp)
    try:
        src.backup(out)
        ok = out.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        out.close(); src.close()
    if ok != "ok":
        os.remove(tmp); print("BACKUP FAILED - integrity:", ok); return 1
    os.replace(tmp, dst)
    fw_src = os.path.join(os.path.dirname(DB), "fw"); n = 0
    if os.path.isdir(fw_src):
        for dp, _, fs in os.walk(fw_src):
            for f in fs:
                if f.endswith(".tmp"): continue
                s = os.path.join(dp, f); d = os.path.join(OUT, "fw", os.path.relpath(s, fw_src))
                if not os.path.isfile(d) or os.path.getsize(d) != os.path.getsize(s):
                    os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d); n += 1
    old = sorted(glob.glob(os.path.join(OUT, "cloud_*.db")))[:-KEEP]
    for f in old: os.remove(f)
    print(time.strftime("[%Y-%m-%d %H:%M:%S]"), "backup OK:", os.path.basename(dst), f"({os.path.getsize(dst) // 1024} KB)",
          f"+ {n} new firmware file(s)", f"- removed {len(old)} old" if old else "")
    return 0

if __name__ == "__main__": sys.exit(main())
