"""Local http server for the book folder (scenes.html must not be opened as file://).
Picks a free port, keeps a long connection queue, writes .server_port and .server_pid into the book folder.

  python engine/serve.py [first_port]        preview in a browser: http://127.0.0.1:<port>/engine/scenes.html
"""
import http.server
import os
import socket
import socketserver
import sys

from common import ROOT


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json",
                      ".html": "text/html", ".png": "image/png"}

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    request_queue_size = 1024  # three renderers load at once
    daemon_threads = True
    allow_reuse_address = False


def port_free(p):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", p))
            return True
        except OSError:
            return False


def main():
    os.chdir(ROOT)
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 8931
    port = next(p for p in range(start, start + 200) if port_free(p))
    srv = Server(("127.0.0.1", port), lambda *a, **k: Handler(*a, directory=str(ROOT), **k))
    (ROOT / ".server_port").write_text(str(port))
    (ROOT / ".server_pid").write_text(str(os.getpid()))
    print(f"serving {ROOT} on http://127.0.0.1:{port}/engine/scenes.html pid {os.getpid()}", flush=True)
    try:
        srv.serve_forever()
    finally:
        for n in (".server_port", ".server_pid"):
            try:
                (ROOT / n).unlink()
            except OSError:
                pass


if __name__ == "__main__":
    main()
