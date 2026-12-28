import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from undertag import data


def raw(n, start=0, text="x"):
    return [{"RecallID": i, "RecallNumber": str(i), "RecallDate": f"2020-01-{i % 28 + 1:02}T00:00:00", "Title": "t", "Description": text,
             "URL": "", "Products": []} for i in range(start, start + n)]


class Refresh(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        self.page = self.dir / "index.html"
        self.page.write_text('<span id="recalls">1</span>')
        for name, value in (("SNAPSHOT", self.dir / "s.gz"), ("SHOWN", ((self.page, data.SHOWN[0][1]),))):
            p = mock.patch.object(data, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.assertEqual(self.go(raw(9500)), (9500, 9500))

    def go(self, rows):
        f = self.dir / "raw.json"
        f.write_text(json.dumps(rows))
        return data.refresh(f)

    def test_new_and_edited_recalls_are_saved_and_the_count_follows(self):
        rows = raw(9501)
        rows[5]["Description"] = "expanded"
        self.assertEqual(self.go(rows), (9501, 2))
        self.assertIn(">9,501<", self.page.read_text())
        self.assertEqual(self.go(rows), (9501, 0))

    def test_bad_downloads_change_nothing(self):
        before = data.SNAPSHOT.read_bytes()
        newest_gone = raw(9500)
        for r in newest_gone:
            r["RecallDate"] = "2019-01-01T00:00:00"
        for rows in (raw(9400), [], raw(9499) + raw(1), raw(9500, text=""), newest_gone):
            with self.assertRaises(RuntimeError):
                self.go(rows)
        self.assertEqual(data.SNAPSHOT.read_bytes(), before)


class Shipped(unittest.TestCase):
    def test_shown_counts_match_the_data(self):
        n = f"{len(data.load()):,}"
        for page, pattern in data.SHOWN:
            self.assertEqual(re.findall(pattern, page.read_text(encoding="utf-8")), [n], page)
