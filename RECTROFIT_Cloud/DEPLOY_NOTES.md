# RECTROFIT Cloud — deploy notes

- Live: https://rectrofit-cloud.onrender.com (Render free plan, auto-deploy on every push to `main` that touches `RECTROFIT_Cloud/`).
- Data: `mongo_persist.py` restores `data/cloud.db` + `data/fw` from MongoDB at start and saves within ~1 s of every change.
- `MONGODB_URI` lives only in the Render dashboard (Environment), never in this repo.
- Office PC: `START_LAN_RELAY.bat` forwards `http://<office-PC>:8800` to Render, so boards on the LAN need no change.
