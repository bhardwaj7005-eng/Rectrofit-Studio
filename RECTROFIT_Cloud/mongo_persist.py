#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RECTROFIT Cloud — MongoDB persistence (Render). server.py me koi badlav nahi.

Start (Render startCommand):   python mongo_persist.py
  1) Start se pehle: MongoDB (GridFS, bucket "rf_files") se cloud.db + data/fw files wapas laata hai.
  2) Phir server.py chalata hai (same env: RF_DB, RF_PORT, ...).
  3) Har RF_SNAP_SEC (default 1 s) jaanch: cloud.db / WAL / firmware badle ho to turant consistent snapshot (sqlite backup API) MongoDB me.
     data/fw ki nayi / badli files MongoDB me; local se hati file MongoDB se bhi hatti hai.
  4) SIGTERM (Render deploy / restart / sleep): server band -> aakhri save -> exit.

Env:  MONGODB_URI (secret — sirf Render dashboard me, GitHub me kabhi nahi) · MONGODB_DB (default "rectrofit")
MONGODB_URI na ho = bina MongoDB ke server.py (restart par data mitega).
MongoDB start par na mile = server shuru hi nahi (warna khaali DB purane data ke upar save ho jaata).
"""
import hashlib, os, signal, sqlite3, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("RF_DB") or os.path.join(HERE, "data", "cloud.db")
DATA_DIR = os.path.dirname(DB_PATH)
FW_DIR = os.path.join(DATA_DIR, "fw")
URI = os.environ.get("MONGODB_URI", "").strip()
DB_NAME = os.environ.get("MONGODB_DB", "").strip() or "rectrofit"
SNAP_SEC = max(0.5, float(os.environ.get("RF_SNAP_SEC", "1") or 1))   # har itne second check — DB / firmware badla ho tabhi turant save
FULL_SEC = 60                                                            # kuch na badle to bhi har 60 s ek poori jaanch
DB_KEY = "db/cloud.db"
BUCKET = "rf_files"


def log(*a):
    print("[mongo]", *a, flush=True)


class Store:
    """GridFS: har naam ka sirf naya version rakhta hai (purane hata deta hai)."""
    def __init__(self, db):
        import gridfs
        self.db = db
        self.fs = gridfs.GridFS(db, collection=BUCKET)
        self.files = db[BUCKET + ".files"]

    def latest(self):
        out = {}
        for f in self.files.find({}, {"filename": 1, "uploadDate": 1, "metadata": 1}).sort("uploadDate", 1):
            out[f["filename"]] = (f.get("metadata") or {}).get("sha", "")
        return out

    def get(self, name):
        for f in self.files.find({"filename": name}, {"_id": 1}).sort("uploadDate", -1).limit(1):
            return self.fs.get(f["_id"]).read()
        return None

    def put(self, name, data, sha):
        new = self.fs.put(data, filename=name, metadata={"sha": sha})
        for old in list(self.files.find({"filename": name, "_id": {"$ne": new}}, {"_id": 1})):
            self.fs.delete(old["_id"])

    def delete(self, name):
        for old in list(self.files.find({"filename": name}, {"_id": 1})):
            self.fs.delete(old["_id"])


STATE = {"db": None, "fw": {}}          # fw: rel -> (size, mtime_ns, sha)


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _fw_path(rel):
    parts = [p for p in rel.split("/") if p]
    if not parts or any(p in (".", "..") or ":" in p or "\\" in p for p in parts):
        return None
    return os.path.join(FW_DIR, *parts)


def restore(st):
    os.makedirs(FW_DIR, exist_ok=True)
    data = st.get(DB_KEY)
    if data:
        if data[:16] != b"SQLite format 3\x00":
            raise RuntimeError("database in MongoDB is not a SQLite file — not restored")
        for s in ("", "-wal", "-shm"):
            try:
                os.remove(DB_PATH + s)
            except FileNotFoundError:
                pass
        tmp = DB_PATH + ".restore"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, DB_PATH)
        STATE["db"] = _sha(data)
        log(f"database restored from MongoDB ({len(data)} bytes)")
    else:
        log("no database in MongoDB yet — fresh start")
    n = 0
    for name, sha in st.latest().items():
        if not name.startswith("fw/"):
            continue
        p = _fw_path(name[3:])
        if not p:
            continue
        b = st.get(name)
        if b is None:
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(b)
        s = os.stat(p)
        STATE["fw"][name[3:]] = (s.st_size, s.st_mtime_ns, sha or _sha(b))
        n += 1
    log(f"{n} firmware file(s) restored")


def db_snapshot():
    if not os.path.exists(DB_PATH):
        return None
    fd, tmp = tempfile.mkstemp(prefix=".snap_", suffix=".db", dir=DATA_DIR)
    os.close(fd)
    try:
        src = sqlite3.connect(DB_PATH, timeout=15)
        dst = sqlite3.connect(tmp)
        try:
            src.backup(dst)
        finally:
            dst.close(); src.close()
        with open(tmp, "rb") as f:
            return f.read()
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def sync(st):
    b = db_snapshot()
    if b is not None:
        h = _sha(b)
        if h != STATE["db"]:
            st.put(DB_KEY, b, h)
            STATE["db"] = h
    seen = set()
    for dp, _, fs in os.walk(FW_DIR):
        for fn in fs:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, FW_DIR).replace(os.sep, "/")
            try:
                s = os.stat(p)
            except OSError:
                continue
            seen.add(rel)
            old = STATE["fw"].get(rel)
            if old and old[:2] == (s.st_size, s.st_mtime_ns):
                continue
            try:
                with open(p, "rb") as f:
                    data = f.read()
            except OSError:
                continue
            h = _sha(data)
            if not old or old[2] != h:
                st.put("fw/" + rel, data, h)
            STATE["fw"][rel] = (s.st_size, s.st_mtime_ns, h)
    for rel in list(STATE["fw"]):
        if rel not in seen:
            st.delete("fw/" + rel)
            del STATE["fw"][rel]


def _sig():
    """DB + WAL + firmware folder ka chhota fingerprint (size, mtime) — badla = save chahiye"""
    out = []
    for s in ("", "-wal"):
        try:
            st = os.stat(DB_PATH + s); out.append((s, st.st_size, st.st_mtime_ns))
        except OSError:
            out.append((s, -1, -1))
    for dp, _, fs in os.walk(FW_DIR):
        for fn in fs:
            try:
                st = os.stat(os.path.join(dp, fn)); out.append((os.path.join(dp, fn), st.st_size, st.st_mtime_ns))
            except OSError:
                pass
    return tuple(sorted(out))


def connect():
    from pymongo import MongoClient
    last = None
    for i in range(6):
        try:
            cl = MongoClient(URI, serverSelectionTimeoutMS=15000, appname="rectrofit-cloud")
            cl.admin.command("ping")
            return cl
        except Exception as e:          # Atlas Network Access / password / DNS
            last = e
            log(f"MongoDB not reachable (try {i + 1}/6): {type(e).__name__}: {str(e)[:160]}")
            time.sleep(10)
    raise SystemExit(f"[mongo] MongoDB not reachable — server NOT started (check Atlas Network Access 0.0.0.0/0 and MONGODB_URI): {last}")


def main():
    cmd = [sys.executable, os.path.join(HERE, "server.py")]
    if not URI:
        log("MONGODB_URI not set — running WITHOUT MongoDB (data is lost on restart)")
        sys.exit(subprocess.call(cmd, cwd=HERE))
    os.makedirs(DATA_DIR, exist_ok=True)
    cl = connect()
    st = Store(cl[DB_NAME])
    restore(st)
    log(f"MongoDB connected (db '{DB_NAME}') — saving on every change (checked every {SNAP_SEC:g} s)")
    proc = subprocess.Popen(cmd, cwd=HERE)
    stop = threading.Event()

    def on_stop(sig, frm):
        stop.set()
    signal.signal(signal.SIGTERM, on_stop)
    signal.signal(signal.SIGINT, on_stop)
    last_sig, last_full = None, 0.0
    while not stop.is_set() and proc.poll() is None:
        stop.wait(SNAP_SEC)
        sig = _sig()
        if sig == last_sig and time.time() - last_full < FULL_SEC:
            continue
        try:
            sync(st)
            last_sig, last_full = sig, time.time()
        except Exception as e:
            log(f"save failed (will retry): {type(e).__name__}: {str(e)[:160]}")
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(15)
        except subprocess.TimeoutExpired:
            proc.kill()
    try:
        sync(st)
        log("final save to MongoDB done")
    except Exception as e:
        log(f"final save failed: {type(e).__name__}: {str(e)[:160]}")
    sys.exit(proc.returncode or 0)


if __name__ == "__main__":
    main()
