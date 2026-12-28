import hashlib
import json
import os
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler
from unittest import mock

from tests.test_matcher import M
from tests.test_web import serve
from undertag import receipts, server


class FakeHippius(BaseHTTPRequestHandler):
    kept, refuse = {}, None

    def go(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        code, out = 200, b""
        if self.refuse:
            code, out = self.refuse
        elif self.command == "PUT":
            self.kept[self.path] = body
        elif self.path in self.kept:
            out = self.kept[self.path]
        else:
            code, out = 404, b"<Error><Code>NoSuchKey</Code></Error>"
        self.send_response(code)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_PUT = go

    def log_message(self, *a):
        pass


class Receipts(unittest.TestCase):
    def setUp(self):
        fake, url = serve(FakeHippius)
        app, self.url = serve(server.Handler)
        for s in (fake, app):
            self.addCleanup(s.server_close)
            self.addCleanup(s.shutdown)
        env = dict(HIPPIUS_ACCESS_KEY="hip_test", HIPPIUS_SECRET_KEY="sekret", HIPPIUS_BUCKET="b", HIPPIUS_ENDPOINT=url)
        for p in (mock.patch.dict(os.environ, env), mock.patch.object(server, "matcher", lambda: M), mock.patch("builtins.print")):
            p.start()
            self.addCleanup(p.stop)
        FakeHippius.kept.clear()
        FakeHippius.refuse = None
        server._uses.clear()

    def call(self, path, body=None):
        try:
            with urllib.request.urlopen(self.url + path, json.dumps(body).encode() if body else None) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read()

    def save(self, **more):
        code, out = self.call("/api/check", {"item": {"brand": "Acme", "product": "crib", "model": "AC-100", "made": "2020-03"}, "save": True, **more})
        return code, json.loads(out)

    def test_saves_the_servers_answer_and_the_link_proves_the_contents(self):
        code, out = self.save(verdict="no_recall_found", receipt={"verdict": "no_recall_found"})   # a visitor's own answer is ignored
        id = out["receipt"]["id"]
        code, raw = self.call("/api/receipt?id=" + id)
        self.assertEqual((code, json.loads(raw)["verdict"], json.loads(raw)["item"]["model"]), (200, "do_not_sell", "AC-100"))
        self.assertTrue(hashlib.sha256(raw).hexdigest().startswith(id))
        self.assertNotEqual(self.save()[1]["receipt"]["id"], id)

    def test_nothing_is_saved_unless_asked(self):
        self.assertNotIn("receipt", json.loads(self.call("/api/check", {"item": {"product": "crib"}})[1]))
        self.assertEqual(FakeHippius.kept, {})

    def test_a_changed_receipt_is_refused(self):
        id = self.save()[1]["receipt"]["id"]
        for k, v in FakeHippius.kept.items():
            FakeHippius.kept[k] = v.replace(b"do_not_sell", b"no_recall_found")
        code, out = self.call("/api/receipt?id=" + id)
        self.assertEqual(code, 502)
        self.assertIn(b"cannot be trusted", out)

    def test_bad_links_and_storage_failures(self):
        for id in ("", "../x", "a" * 39, "A" * 40, "a" * 40):
            self.assertEqual(self.call("/api/receipt?id=" + id)[0], 404, id)
        FakeHippius.refuse = 403, b"<Error><Code>AccessDenied</Code></Error>"
        self.assertEqual(self.save()[0], 502)
        FakeHippius.refuse = 404, b"<Error><Code>NoSuchBucket</Code></Error>"
        self.assertEqual(self.save()[0], 502)

    def test_limit_and_missing_keys(self):
        with mock.patch.object(server, "RECEIPTS_PER_HOUR", 1):
            self.assertEqual([self.save()[0], self.save()[0]], [200, 429])
        with mock.patch.dict(os.environ, HIPPIUS_SECRET_KEY=""):
            self.assertFalse(json.loads(self.call("/api/check", {"item": {"product": "crib"}})[1])["canShare"])
            self.assertEqual(self.call("/api/receipt?id=" + "a" * 40)[0], 503)

    def test_signature_matches_amazons_library(self):
        got = receipts._signed("PUT", "https://s3.hippius.com/b/receipts/x.json", b"{}", "hip_test", "sekret", datetime(2027, 1, 2, 3, 4, 5, tzinfo=timezone.utc))
        self.assertTrue(got["Authorization"].endswith("Signature=322a6a07e01bc0ab817239dc00359d9de3f444f48967b118869caab2df981f6e"), got)
