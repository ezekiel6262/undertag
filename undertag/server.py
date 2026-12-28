"""Small web server: the page, POST /api/read (photo), POST /api/check (details) and GET /api/receipt."""
import json
import os
import re
import time
from collections import defaultdict, deque
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from . import data, reader, receipts
from .match import Item, Matcher

WEB = Path(__file__).resolve().parent.parent / "web"
TYPES = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml", ".json": "application/json",
         ".woff2": "font/woff2", ".txt": "text/plain"}
MAX_BODY = 4_000_000
READS_PER_HOUR = int(os.environ.get("READS_PER_HOUR", "40"))
RECEIPTS_PER_HOUR = int(os.environ.get("RECEIPTS_PER_HOUR", "60"))
_uses = defaultdict(deque)


@lru_cache(1)
def matcher():
    return Matcher(data.load())


def _finding(f):
    r = f.recall
    return {"id": r["id"], "title": r["title"], "date": r["date"], "url": r["url"], "image": r["image"], "state": f.state,
            "reasons": f.reasons, "needs": f.needs, "description": r["description"][:600],
            "hazard": (r["hazards"] or [""])[0][:400], "remedy": (r["remedies"] or [""])[0][:500]}


def check(body):
    item = {f: v.strip()[:80] for f in reader.FIELDS if isinstance(v := (body.get("item") or {}).get(f, ""), str)}
    ids = lambda k: {i for i in body.get(k) or [] if isinstance(i, int)}
    r = matcher().check(Item(**item), confirmed=ids("confirmed"), dismissed=ids("dismissed"))
    out = {"verdict": r.verdict, "question": r.question, "askFor": r.ask_for,
            "findings": [_finding(f) for f in r.findings[:5]], "more": max(0, len(r.findings) - 5),
            "excluded": [_finding(f) for f in r.excluded[:3]], "excludedCount": len(r.excluded),
            "recalls": len(matcher().recalls), "latest": max(x["date"] for x in matcher().recalls), "canShare": receipts.ready()}
    if body.get("save") is True:
        out["receipt"] = receipts.save(item, out)
    return out


def allow(who, limit, now=None):
    """Photo reads and stored receipts cost money, so cap them per address."""
    now = now or time.time()
    q = _uses[who]
    while q and q[0] < now - 3600:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True


class Handler(BaseHTTPRequestHandler):
    def _visitor(self):
        # Only Vercel's own proxy is trusted to say who the visitor is.
        return (os.environ.get("VERCEL") and self.headers.get("x-real-ip")) or self.client_address[0]

    def _send(self, code, body, kind="application/json"):
        out = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind if kind.startswith("font/") else kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(out)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(out)

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/api/receipt":
            try:
                return self._send(200, receipts.fetch(parse_qs(query).get("id", [""])[0]))
            except receipts.ReceiptError as e:
                return self._send(e.code, {"error": str(e)})
        file = (WEB / (path.lstrip("/") or "index.html")).resolve()
        if file.is_relative_to(WEB) and file.is_file() and file.suffix in TYPES:   # nothing outside web/ is ever served
            return self._send(200, file.read_bytes(), TYPES[file.suffix])
        self._send(404, {"error": "Not found"})

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = 0
        if not 0 < size <= MAX_BODY:
            self.close_connection = True
            return self._send(413, {"error": "That photo is too large."})
        try:
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or not isinstance(body.get("item") or {}, dict):
                raise ValueError
        except ValueError:
            return self._send(400, {"error": "That request could not be read."})
        if self.path == "/api/check":
            if body.get("save") is True and not allow(("receipt", self._visitor()), RECEIPTS_PER_HOUR):
                return self._send(429, {"error": "Too many receipts this hour. Try again later."})
            try:
                return self._send(200, check(body))
            except receipts.ReceiptError as e:
                return self._send(e.code, {"error": str(e)})
        if self.path == "/api/read":
            image = body.get("image")
            if not isinstance(image, str) or not re.match(r"data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+\Z", image):
                return self._send(400, {"error": "Use a JPEG, PNG or WebP photo."})
            if not allow(("read", self._visitor()), READS_PER_HOUR):
                return self._send(429, {"error": "Too many photos this hour. Type the details in instead."})
            try:
                return self._send(200, reader.read(image))
            except reader.ReadError as e:
                return self._send(502, {"error": str(e)})
        self._send(404, {"error": "Not found"})

    def log_message(self, fmt, *args):
        pass                      # no addresses or item details in logs


def main():
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "127.0.0.1")
    print("Loading recalls...")
    matcher()
    print(f"Undertag is at http://{host}:{port}", flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main()
