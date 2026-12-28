#!/usr/bin/env bash
# Render jawab nahi de raha -> RECTROFIT_Cloud/.redeploy me ek line commit = Render auto-deploy (naya instance, data MongoDB se).
# Guard: pichhla auto-redeploy 30 min se kam pehle hua ho to dobara nahi (deploy loop nahi banega).
set -e
f="RECTROFIT_Cloud/.redeploy"
last=$(git log -1 --format=%ct -- "$f" 2>/dev/null || true); last=${last:-0}
now=$(date +%s)
if [ $((now - last)) -lt "${MIN_GAP:-1800}" ]; then echo "auto-redeploy was $(( (now-last)/60 )) min ago - waiting"; exit 0; fi
date -u +"%Y-%m-%dT%H:%M:%SZ auto-redeploy (Render was not answering)" > "$f"
git add "$f"
git -c user.name="rectrofit-keepalive" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -q -m "auto: redeploy RECTROFIT Cloud (Render was not answering)"
[ -n "$NO_PUSH" ] && { echo "redeploy commit made (NO_PUSH test)"; exit 0; }
git pull -q --rebase && git push -q && echo "redeploy commit pushed - Render auto-deploy will start"
