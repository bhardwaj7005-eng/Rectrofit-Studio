#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Office PC ka portal data (data\\cloud.db + data\\fw) -> MongoDB Atlas (GridFS "rf_files"), Render portal start par yahi wapas laata hai.

Chalao: UPLOAD_DATA_TO_MONGO.bat (RECTROFIT_Cloud folder me) — MongoDB link khud paste karo (screen par nahi dikhta).
Zaroori kram: PEHLE ye upload, PHIR Render me MONGODB_URI (poora link) save karo -> deploy -> purana data link par.
(Render portal Mongo se juda chal raha ho to wo apna data har 10 s save karta hai — tab upload ke baad Render ko
 "Manual Deploy -> Restart" mat karna; pehle Render se MONGODB_URI hatao, upload, phir wapas daalo.)
Link kabhi file / log me nahi likha jaata.
"""
import getpass, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLOUD = os.path.dirname(HERE)
sys.path.insert(0, CLOUD)
import mongo_persist as mp          # same Store / snapshot / keys as Render


def upload(st, ask=input):
    if not os.path.exists(mp.DB_PATH):
        raise SystemExit("No portal database found: " + mp.DB_PATH)
    old = st.files.find_one({"filename": mp.DB_KEY}, sort=[("uploadDate", -1)])
    if old:
        print(f"MongoDB already has a portal database (saved {old.get('uploadDate')}).")
        if ask("Replace it with THIS PC's data? Type yes: ").strip().lower() != "yes":
            raise SystemExit("Cancelled — nothing changed.")
    b = mp.db_snapshot()
    if not b or b[:16] != b"SQLite format 3\x00":
        raise SystemExit("Could not read the portal database.")
    st.put(mp.DB_KEY, b, mp._sha(b))
    print(f"Database uploaded ({len(b):,} bytes).")
    have = st.latest(); n = skip = 0
    for dp, _, fs in os.walk(mp.FW_DIR):
        for fn in fs:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, mp.FW_DIR).replace(os.sep, "/")
            with open(p, "rb") as f:
                data = f.read()
            h = mp._sha(data)
            if have.get("fw/" + rel) == h:
                skip += 1; continue
            st.put("fw/" + rel, data, h); n += 1
    print(f"Firmware files uploaded: {n} (already there: {skip}).")
    return n


def main():
    uri = os.environ.get("MONGODB_URI", "").strip()
    if not uri:
        print("COPY your full MongoDB link (mongodb+srv://user:password@cluster.../) with Ctrl+C,")
        print("then just press Enter here (or paste it here — nothing is shown while you paste).")
        uri = getpass.getpass("MongoDB link (Enter = take from clipboard): ").strip()
        if not uri:                       # user ne copy kiya hai — clipboard se (screen / log me kabhi nahi)
            import subprocess
            try:
                uri = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"], capture_output=True, text=True, timeout=10).stdout.strip()
            except Exception:
                uri = ""
            print("Link taken from clipboard." if uri.startswith("mongodb") else "Clipboard does not have a MongoDB link — copy it first (Ctrl+C), then run again.")
    if not uri.startswith(("mongodb://", "mongodb+srv://")):
        raise SystemExit("That is not a MongoDB link — it must start with mongodb+srv://")
    from pymongo import MongoClient
    try:
        cl = MongoClient(uri, serverSelectionTimeoutMS=20000, appname="rectrofit-upload")
        cl.admin.command("ping")
    except Exception as e:
        msg = str(e)
        hint = "wrong password in the link" if "auth" in msg.lower() else "check internet / Atlas Network Access 0.0.0.0/0"
        raise SystemExit(f"MongoDB not reachable ({hint}): {type(e).__name__}")
    print(f"Connected to MongoDB (database '{mp.DB_NAME}').")
    upload(mp.Store(cl[mp.DB_NAME]))
    print("\nDONE. Now in Render: Environment -> MONGODB_URI = the same full link -> Save, rebuild, and deploy.")


if __name__ == "__main__":
    main()
