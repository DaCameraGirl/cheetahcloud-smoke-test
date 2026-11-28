"""Disposable CheetahCloud smoke test app. Not for production use."""
import json, os, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

VERSION = "broken"
HEALTHY = False
DATA = os.environ.get("DATA_DIR", "/data")


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/plain"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/healthz":
            return self._send(200 if HEALTHY else 500, "ok" if HEALTHY else "broken on purpose")
        if url.path == "/note":
            try:
                return self._send(200, open(os.path.join(DATA, "note.txt")).read())
            except FileNotFoundError:
                return self._send(404, "no note")
        if url.path == "/env":
            return self._send(200, json.dumps({"has_secret": bool(os.environ.get("SMOKE_SECRET")),
                                               "uid": os.getuid()}), "application/json")
        if url.path == "/probe":
            q = parse_qs(url.query)
            results = {}
            for target in q.get("t", []):
                host, port = target.rsplit(":", 1)
                s = socket.socket(); s.settimeout(2)
                try:
                    s.connect((host, int(port))); results[target] = "OPEN"
                except Exception as exc:
                    results[target] = type(exc).__name__
                finally:
                    s.close()
            return self._send(200, json.dumps(results), "application/json")
        return self._send(200, f"CheetahCloud smoke test {VERSION}\n")

    def do_POST(self):
        if urlparse(self.path).path == "/note":
            body = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 4096))
            with open(os.path.join(DATA, "note.txt"), "wb") as fh:
                fh.write(body)
            return self._send(201, "saved")
        return self._send(404, "not found")

    def log_message(self, fmt, *args):
        print("request", fmt % args, flush=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"smoke test {VERSION} listening on {port}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
