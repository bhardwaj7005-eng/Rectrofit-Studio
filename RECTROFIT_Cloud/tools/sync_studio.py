#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Studio ka ui.html portal me copy (Portal -> machine -> 🖥 Studio view). Studio badla ho to ye chalao, phir portal me F5.
   python tools/sync_studio.py            (RECTROFIT_Studio2\\ui.html -> web\\studio\\ui.html)
VPS par: ye file (web\\studio\\ui.html) bhi saath bhejo. Code editor (cm\\*) portal me nahi chahiye."""
import os, sys, shutil, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); CLOUD = os.path.dirname(HERE)
SRC = os.environ.get("RF_STUDIO_UI") or os.path.join(os.path.dirname(CLOUD), "RECTROFIT_Studio2", "ui.html")
DST = os.path.join(CLOUD, "web", "studio", "ui.html")
if not os.path.isfile(SRC): sys.exit("Studio ui.html nahi mila: " + SRC)
os.makedirs(os.path.dirname(DST), exist_ok=True)
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.isfile(p) else ""
if h(SRC) == h(DST): print("Pehle se same:", DST); sys.exit(0)
shutil.copyfile(SRC, DST + ".tmp"); os.replace(DST + ".tmp", DST)
print("✔ Studio UI copy:", DST, f"({os.path.getsize(DST) // 1024} KB) — portal me F5")
