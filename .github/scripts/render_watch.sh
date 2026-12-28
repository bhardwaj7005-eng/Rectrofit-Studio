#!/usr/bin/env bash
# RECTROFIT Cloud ko ping karo (Render free plan na soye). 3 baar (1 min gap) jawab na mile to "ok=0".
# Usage: render_watch.sh <url>   -> prints ok=1 / ok=0 (and appends it to $GITHUB_OUTPUT if set)
url="${1:-https://rectrofit-cloud.onrender.com/api/me}"
tries="${TRIES:-3}"; gap="${GAP:-60}"
ok=0
for i in $(seq 1 "$tries"); do
  code=$(curl -s -m 150 -o /dev/null -D /tmp/rf_h.txt -w "%{http_code}" "$url" || true)
  route=$(grep -i '^x-render-routing:' /tmp/rf_h.txt 2>/dev/null | tr -d '\r' | awk '{print $2}')
  echo "try $i: HTTP ${code:-000} routing=${route:-none}"
  if [ "$code" = "200" ]; then ok=1; break; fi
  [ "$i" -lt "$tries" ] && sleep "$gap"
done
echo "ok=$ok"
[ -n "$GITHUB_OUTPUT" ] && echo "ok=$ok" >> "$GITHUB_OUTPUT"
exit 0
