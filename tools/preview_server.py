#!/usr/bin/env python3
"""Static preview server that mirrors Netlify routing and domain injection.

Netlify serves real files first, then /product/* as product pages, then falls
back to index.html. It also rewrites the placeholder domain at request time.
This server does the same so local checks match production.

Usage: python3 tools/preview_server.py [port]
"""
import http.server
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLACEHOLDER_HOST = "example.app"
TEXT_TYPES = {
    "text/html",
    "application/xhtml+xml",
    "application/xml",
    "text/xml",
    "text/plain",
    "application/rss+xml",
}


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def resolve(self, path):
        local = super().translate_path(path)
        if os.path.isdir(local):
            index = os.path.join(local, "index.html")
            if os.path.isfile(index):
                return index
        if os.path.isfile(local):
            return local
        if path.startswith("/product/"):
            page = os.path.join(ROOT, "product", "index.html")
            if os.path.isfile(page):
                return page
        return os.path.join(ROOT, "index.html")

    def request_origin(self):
        host = self.headers.get("Host")
        if not host:
            host = f"{self.server.server_address[0]}:{self.server.server_port}"
        proto = (self.headers.get("X-Forwarded-Proto") or "http").split(",")[0].strip() or "http"
        return proto, host

    def send_file(self, head_only=False):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        local = self.resolve(path)
        ctype = self.guess_type(local) or "application/octet-stream"
        base_type = ctype.split(";", 1)[0].strip().lower()

        with open(local, "rb") as f:
            data = f.read()

        if base_type in TEXT_TYPES:
            proto, host = self.request_origin()
            origin = f"{proto}://{host}"
            text = data.decode("utf-8", errors="replace")
            text = text.replace(f"https://{PLACEHOLDER_HOST}", origin)
            text = text.replace(f"http://{PLACEHOLDER_HOST}", origin)
            text = text.replace(PLACEHOLDER_HOST, host)
            data = text.encode("utf-8")
            content_type = f"{ctype}; charset=utf-8"
            cache_control = "no-store, max-age=0"
            vary = "Host, X-Forwarded-Proto"
        else:
            content_type = ctype
            cache_control = None
            vary = None

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if cache_control:
            self.send_header("Cache-Control", cache_control)
        if vary:
            self.send_header("Vary", vary)
        self.end_headers()
        if not head_only:
            self.wfile.write(data)

    def do_GET(self):
        self.send_file()

    def do_HEAD(self):
        self.send_file(head_only=True)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 12000
    http.server.ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
