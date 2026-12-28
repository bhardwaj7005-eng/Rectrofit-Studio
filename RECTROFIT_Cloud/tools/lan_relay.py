"""RECTROFIT LAN -> Render relay.

Office PC par port 8800 (purane local portal ki jagah) chalta hai. Boards / browser jo bhi
http://<office-PC>:8800 par bhejte hain, wo seedha Render portal (MongoDB wala) par jaata hai aur
jawab wapas. Isliye boards me koi setting nahi badalni padti, aur sara data Render par hi save hota hai.

Sirf Python stdlib. Env (optional):
  RELAY_PORT   (default 8800)
  RELAY_TARGET (default https://rectrofit-cloud.onrender.com)
"""
import os
import sys
import json
import time
import threading
import http.client
from urllib.parse import urlsplit
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORT = int(os.environ.get("RELAY_PORT", "8800"))
TARGET = os.environ.get("RELAY_TARGET", "https://rectrofit-cloud.onrender.com").rstrip("/")
T = urlsplit(TARGET)
TIMEOUT = 90                       # Render free plan so gaya ho to jaagne me ~50 s
HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers",
       "transfer-encoding", "upgrade", "host", "content-length", "accept-encoding"}
STATS = {"ok": 0, "fail": 0}
LOCK = threading.Lock()


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def _conn():
    if T.scheme == "https":
        return http.client.HTTPSConnection(T.hostname, T.port or 443, timeout=TIMEOUT)
    return http.client.HTTPConnection(T.hostname, T.port or 80, timeout=TIMEOUT)


class Relay(BaseHTTPRequestHandler):
    server_version = "RECTROFIT-relay"

    def log_message(self, fmt, *args):       # har request ki line nahi — sirf galti aur minute ka hisaab
        pass

    def _relay(self, method):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n > 0 else None
        hdrs = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        hdrs["Host"] = T.netloc
        xf = self.headers.get("X-Forwarded-For")
        hdrs["X-Forwarded-For"] = (xf + ", " if xf else "") + self.client_address[0]
        last = None
        for attempt in range(2):                     # ek baar dobara (Render restart / connection reset)
            c = _conn()
            try:
                c.request(method, self.path, body=body, headers=hdrs)
                r = c.getresponse()
                data = r.read()
                self.send_response(r.status, r.reason)
                for k, v in r.getheaders():
                    kl = k.lower()
                    if kl in HOP:
                        continue
                    if kl == "set-cookie":          # browser http://LAN par hai — "Secure" cookie wahan save nahi hoti
                        v = "; ".join(p for p in v.split("; ") if p.strip().lower() != "secure")
                    if kl == "location" and v.startswith(TARGET):
                        v = v[len(TARGET):] or "/"
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Connection", "close")
                self.end_headers()
                if method != "HEAD":
                    self.wfile.write(data)
                with LOCK:
                    STATS["ok"] += 1
                return
            except Exception as e:
                last = e
                time.sleep(1)
            finally:
                c.close()
        with LOCK:
            STATS["fail"] += 1
        log(f"Render not reachable for {method} {self.path.split('?')[0]}: {type(last).__name__}: {str(last)[:120]}")
        out = json.dumps({"ok": False, "err": "Render portal not reachable (relay)"}).encode()
        try:
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(out)
        except Exception:
            pass

    def do_GET(self):
        self._relay("GET")

    def do_POST(self):
        self._relay("POST")

    def do_HEAD(self):
        self._relay("HEAD")


def _ticker():
    while True:
        time.sleep(60)
        with LOCK:
            ok, fail = STATS["ok"], STATS["fail"]
            STATS["ok"] = STATS["fail"] = 0
        if ok or fail:
            log(f"last minute: {ok} request(s) sent to Render" + (f", {fail} failed" if fail else ""))


def _keepalive():
    """Render free plan 15 min bina request ke so jaata hai — har 5 min ek chhota GET, taaki jaagta rahe."""
    while True:
        c = _conn()
        try:
            c.request("GET", "/api/me", headers={"Host": T.netloc, "User-Agent": "RECTROFIT-relay-keepalive"})
            r = c.getresponse()
            r.read()
            if r.status >= 500:
                log(f"keep-alive: Render answered {r.status}")
        except Exception as e:
            log(f"keep-alive: Render not reachable: {type(e).__name__}: {str(e)[:100]}")
        finally:
            c.close()
        time.sleep(300)


def main():
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Relay)
    srv.daemon_threads = True
    threading.Thread(target=_ticker, daemon=True).start()
    threading.Thread(target=_keepalive, daemon=True).start()
    log(f"RECTROFIT LAN relay: http://0.0.0.0:{PORT}  ->  {TARGET}   (window band = relay band)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    sys.exit(main())
