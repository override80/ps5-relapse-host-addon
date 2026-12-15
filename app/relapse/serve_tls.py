import http.server
import os
import ssl
import threading
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HTTP_PORT = int(os.environ.get("HTTP_PORT", "80"))
HTTPS_PORT = int(os.environ.get("HTTPS_PORT", "443"))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    LOG_FILE = ROOT / "exploit-log.txt"

    def _append_log(self, text):
        try:
            with open(self.LOG_FILE, "a", encoding="utf-8") as f:
                f.write(text)
        except Exception:
            pass

    def do_POST(self):
        # Log beacon from the exploit page (navigator.sendBeacon("/__log", ...))
        if self.path.split("?", 1)[0] == "/__log":
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length).decode("utf-8", "replace") if length else ""
            self._append_log(body)
            self.send_response(204)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        # GET /__log -> full captured log; GET /__log?clear=1 -> truncate it
        if self.path.split("?", 1)[0] == "/__log":
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            if "clear" in query:
                try:
                    self.LOG_FILE.write_text("")
                except Exception:
                    pass
            try:
                data = self.LOG_FILE.read_bytes()
            except Exception:
                data = b""
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()

    def translate_path(self, path):
        # The PS5 User's Guide requests deep paths like /document/en/ps5/...
        # Map any requested path onto the repo: try the full path, then strip
        # leading segments until a real file matches; fall back to index.html.
        path = urllib.parse.unquote(path.split("?", 1)[0].split("#", 1)[0])
        parts = [p for p in path.split("/") if p and p not in (".", "..")]
        for i in range(len(parts)):
            candidate = ROOT.joinpath(*parts[i:])
            if candidate.is_file():
                return str(candidate)
            if candidate.is_dir() and (candidate / "index.html").is_file():
                return str(candidate / "index.html")
        return str(ROOT / "index.html")


def serve(port, use_tls):
    httpd = http.server.ThreadingHTTPServer(("0.0.0.0", port), Handler)
    if use_tls:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(ROOT / "cert.pem", ROOT / "key.pem")
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    print(f"serving {'https' if use_tls else 'http'} on 0.0.0.0:{port}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    threading.Thread(target=serve, args=(HTTP_PORT, False), daemon=True).start()
    serve(HTTPS_PORT, True)
