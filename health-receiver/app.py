# health-receiver - receives health data (sleep, steps) pushed hourly by a phone app
# (Life Dashboard Companion, via Android Health Connect) and saves each delivery unread as raw JSON.
# Security: plain HTTP with a long secret token in the URL path. Run it ONLY on a private network
# (I reach it over Tailscale). Before exposing it anywhere else, add HTTPS and a signed request (HMAC).
# Receives Life Dashboard Companion webhook posts and saves each body, unread, under
# /data/inbox/YYYY-MM-DD/. No parsing yet: v2 parses once the real payload is seen.
# The log never writes body contents. Stdlib only.
import os, json, time, hmac, http.server

TOKEN = os.environ.get("HEALTH_TOKEN", "").strip()
INBOX = os.environ.get("HEALTH_DIR", "/data/inbox")
LOGDIR = os.environ.get("HEALTH_LOG_DIR", "/data")
MAXB = int(os.environ.get("HEALTH_MAX_BYTES", "25000000"))
PORT = int(os.environ.get("HEALTH_PORT", "8791"))
NL = chr(10)
LOG = os.path.join(LOGDIR, "receiver.log")
seen_headers = set()


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S") + " " + msg
    print(line, flush=True)
    try:
        with open(LOG, "a") as f:
            f.write(line + NL)
    except OSError as e:
        print("log write failed: " + str(e), flush=True)


class TooBig(Exception):
    pass


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "health-receiver/1"

    def log_message(self, *args):
        pass

    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _path_ok(self):
        parts = self.path.split("?")[0].strip("/").split("/")
        if not TOKEN or len(parts) != 2 or parts[0] != "health":
            return False
        return hmac.compare_digest(parts[1].encode(), TOKEN.encode())

    def _read_body(self):
        te = (self.headers.get("Transfer-Encoding") or "").lower()
        if "chunked" in te:
            out = bytearray()
            while True:
                line = self.rfile.readline(1024).strip()
                size = int(line.split(b";")[0] or b"0", 16)
                if size == 0:
                    self.rfile.readline(1024)
                    break
                out += self.rfile.read(size)
                self.rfile.read(2)
                if len(out) > MAXB:
                    raise TooBig()
            return bytes(out)
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAXB:
            raise TooBig()
        return self.rfile.read(n) if n > 0 else b""

    def do_GET(self):
        if self._path_ok():
            self._send(200, {"ok": True, "service": "health-receiver"})
        else:
            self._send(404, {"ok": False})

    def do_POST(self):
        if not self._path_ok():
            log("reject: bad path from " + self.client_address[0])
            return self._send(404, {"ok": False})
        try:
            body = self._read_body()
        except TooBig:
            log("reject: body over " + str(MAXB) + " bytes")
            return self._send(413, {"ok": False})
        except (ValueError, OSError) as e:
            log("reject: unreadable body (" + type(e).__name__ + ")")
            return self._send(400, {"ok": False})
        if not body:
            log("reject: empty body")
            return self._send(400, {"ok": False})
        names = ",".join(sorted(k.lower() for k in self.headers.keys()))
        if names not in seen_headers:
            seen_headers.add(names)
            log("header names: " + names)
        enc = (self.headers.get("Content-Encoding") or "").lower()
        ext = ".json.gz" if "gzip" in enc else ".json"
        day = time.strftime("%Y-%m-%d")
        folder = os.path.join(INBOX, day)
        os.makedirs(folder, exist_ok=True)
        name = time.strftime("%H%M%S_") + str(time.time_ns() % 1000000).zfill(6) + ext
        tmp = os.path.join(folder, "." + name + ".part")
        with open(tmp, "wb") as f:
            f.write(body)
        os.replace(tmp, os.path.join(folder, name))
        ctype = self.headers.get("Content-Type") or "-"
        log("saved " + day + "/" + name + " bytes=" + str(len(body)) + " type=" + ctype + " enc=" + (enc or "-"))
        self._send(200, {"ok": True})


def main():
    if len(TOKEN) < 20:
        log("HEALTH_TOKEN missing or shorter than 20 characters; refusing to start")
        raise SystemExit(1)
    os.makedirs(INBOX, exist_ok=True)
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    log("health-receiver v1 listening on " + str(PORT))
    srv.serve_forever()


if __name__ == "__main__":
    main()
