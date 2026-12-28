import base64
import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from undertag import reader, server
from undertag.match import Item
from tests.test_matcher import M

PHOTO = "data:image/jpeg;base64," + base64.b64encode(b"x" * 30).decode()
LABEL = dict(brand="Acme", product="crib", model="AC-100", lot="", serial="N/A", made="03/04/2020", upc="", unsure=["model", "lot"])


class FakeChutes(BaseHTTPRequestHandler):
    replies, seen = [], []

    def do_POST(self):
        self.seen.append((json.loads(self.rfile.read(int(self.headers["Content-Length"]))), self.headers["Authorization"]))
        code, content = self.replies.pop(0)
        out = json.dumps({"choices": [{"finish_reason": "stop", "message": {"content": content}}]}).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def serve(handler):
    s = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=s.serve_forever, args=(0.02,), daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}"


class Web(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fake, fake = serve(FakeChutes)
        cls.app, cls.url = serve(server.Handler)
        cls.patches = [mock.patch.dict(os.environ, CHUTES_API_KEY="test", CHUTES_BASE_URL=fake),
                       mock.patch.object(server, "matcher", lambda: M), mock.patch("builtins.print")]
        for p in cls.patches:
            p.start()

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches:
            p.stop()
        for s in (cls.fake, cls.app):
            s.shutdown()
            s.server_close()

    def setUp(self):
        FakeChutes.replies.clear()
        FakeChutes.seen.clear()
        server._uses.clear()

    def post(self, path, body):
        req = urllib.request.Request(self.url + path, json.dumps(body).encode())
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.load(e)

    def read(self, *answers):
        FakeChutes.replies += [a if isinstance(a, tuple) else (200, json.dumps(a)) for a in answers]
        return self.post("/api/read", {"image": PHOTO})

    def test_reads_photo_and_drops_ambiguous_values(self):
        code, r = self.read(LABEL, LABEL)
        self.assertEqual((code, r["item"]["model"], r["item"]["made"], r["item"]["serial"]), (200, "AC-100", "", ""))
        self.assertEqual((r["unsure"], r["readers"]), (["model"], 2))
        self.assertEqual(FakeChutes.seen[0][0]["messages"][1]["content"][1]["image_url"]["url"], PHOTO)

    def test_one_reader_down_means_check_everything(self):
        r = self.read((503, ""), LABEL)[1]
        self.assertEqual((r["readers"], r["unsure"]), (1, ["brand", "product", "model"]))

    def test_no_credit_does_not_leak(self):
        code, r = self.read((402, "secret detail"), (402, "secret detail"))
        self.assertEqual(code, 502)
        self.assertNotIn("secret", r["error"])

    def test_garbage_answer_is_an_error_not_an_empty_item(self):
        self.assertEqual(self.read((200, "sorry"), (200, "[]"))[0], 502)

    def test_disagreement_is_flagged(self):
        a = reader.clean({**LABEL, "brand": "HARPPA INC", "unsure": []})
        b = reader.clean({**LABEL, "brand": "Harppa", "model": "AC-700", "lot": "77", "unsure": []})
        r = reader.combine(a, b)
        self.assertEqual((r["unsure"], r["other"], r["item"]["lot"]), (["model", "lot"], {"model": "AC-700"}, "77"))

    def test_short_barcode_is_an_item_number(self):
        r = reader.clean({**LABEL, "model": "", "upc": "328040665"})["item"]
        self.assertEqual((r["model"], r["upc"]), ("328040665", ""))

    def test_rejects_remote_images(self):
        self.assertEqual(self.post("/api/read", {"image": "https://example.com/a.jpg"})[0], 400)
        self.assertEqual(FakeChutes.seen, [])

    def test_rate_limit(self):
        self.assertTrue(all(server.allow("a", server.READS_PER_HOUR, 1000) for _ in range(server.READS_PER_HOUR)))
        self.assertFalse(server.allow("a", server.READS_PER_HOUR, 1000))
        self.assertTrue(server.allow("a", server.READS_PER_HOUR, 5000))

    def test_serves_the_page_and_nothing_outside_web(self):
        for path, kind in (("/", "text/html"), ("/app.js", "text/javascript"), ("/app.css", "text/css")):
            with urllib.request.urlopen(self.url + path) as r:
                self.assertEqual((r.status, r.headers.get_content_type()), (200, kind))
        for path in ("/../README.md", "/../undertag/server.py", "/missing.js"):
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(self.url + path)
            e.exception.close()
            self.assertEqual(e.exception.code, 404)

    def test_check(self):
        code, r = self.post("/api/check", {"item": {"brand": "Acme", "product": "crib", "model": "AC-100", "made": "2020-06"}})
        self.assertEqual((code, r["verdict"], r["findings"][0]["id"]), (200, "do_not_sell", 1))
        self.assertEqual(self.post("/api/check", {"item": [1]})[0], 400)


class Comparing(unittest.TestCase):
    def test_by_eye(self):
        item = Item(brand="Bolt", product="lorry")
        self.assertEqual(M.check(item, dismissed={2}).verdict, "no_recall_found")
        # Saying "same product" does not replace the serial number the recall depends on.
        self.assertEqual(M.check(item, confirmed={2}).ask_for, "serial")


if __name__ == "__main__":
    unittest.main()
