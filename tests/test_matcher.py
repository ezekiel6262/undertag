import gzip
import json
import unittest

from undertag import data, match
from undertag.extract import conditions, in_range
from undertag.match import Item, Matcher
from undertag.text import ocr_code, within_one_edit


def recall(id, title, product, description, upcs=()):
    return {"id": id, "number": str(id), "date": "2024-01-01", "title": title, "description": description, "url": "",
            "products": [product], "firms": [], "upcs": list(upcs), "hazards": [], "remedies": [], "image": None}


M = Matcher([
    recall(1, "Acme Recalls Cribs", "Acme Dream cribs",
           "This recall involves Acme Dream cribs, model numbers AC-100 and AC-200, manufactured between January 2020 and March 2021. "
           "The model number is printed on a label under the mattress support."),
    recall(2, "Bolt Recalls Toy Trucks", "Bolt Rumbler toy trucks",
           "This recall involves Bolt toy trucks with serial numbers between 050503 and 121103."),
    recall(3, "Coo Recalls Rattles", "Coo rattles",
           "Only rattles with a date code shown on the company website are included.", ["012345678905"]),
])


class Verdicts(unittest.TestCase):
    def check(self, want, **kw):
        r = M.check(Item(**kw))
        self.assertEqual(r.verdict, want, r)
        return r

    def test_all_conditions_met(self):
        self.check("do_not_sell", brand="Acme", product="crib", model="AC100", made="2020-06")

    def test_missing_evidence_is_never_cleared(self):
        r = self.check("needs_check", brand="Acme", product="crib")
        self.assertEqual(r.ask_for, "model")
        self.assertIn("under the mattress support", r.question)
        self.assertEqual(self.check("needs_check", brand="Acme", product="crib", model="AC-100").ask_for, "made")

    def test_lookalikes_are_ruled_out_with_a_reason(self):
        self.assertTrue(self.check("no_recall_found", brand="Acme", product="crib", model="ZZ-900").excluded)
        self.check("no_recall_found", brand="Acme", product="crib", model="AC-100", made="2023")

    def test_year_straddling_the_range_is_not_decided(self):
        self.check("needs_check", brand="Acme", product="crib", model="AC-100", made="2021")

    def test_misread_label_is_not_cleared(self):
        self.check("needs_check", brand="Acme", product="crib", model="AC-1O0", made="2020-06")

    def test_unreadable_scope_is_not_cleared(self):
        self.assertEqual(self.check("needs_check", brand="Coo", product="rattle").ask_for, "lot")

    def test_unfamiliar_product_word_is_not_cleared(self):
        self.check("needs_check", brand="Bolt", product="lorry")

    def test_different_known_type_is_cleared(self):
        self.check("no_recall_found", brand="Acme", product="stroller")

    def test_car_seats_are_not_cleared(self):
        self.assertEqual(self.check("needs_check", brand="Acme", product="infant car seat").ask_for, "scope")

    def test_barcode(self):
        self.check("do_not_sell", upc="0012345678905")

    def test_serial_dates(self):
        self.check("do_not_sell", brand="Bolt", product="toy truck", serial="081403")
        self.check("no_recall_found", brand="Bolt", product="toy truck", serial="080805")

    def test_no_brand_is_not_cleared(self):
        self.assertEqual(self.check("needs_check", product="crib").ask_for, "brand")


class Shipped(unittest.TestCase):
    def test_prepared_index_is_current(self):
        """If this fails, run any check once and commit data/conditions.json.gz."""
        with gzip.open(match.CACHE, "rt") as f:
            self.assertEqual(json.load(f)["stamp"], match._stamp(data.load()))


class Parsing(unittest.TestCase):
    def test_measurements_are_not_models(self):
        c = conditions("The model is 28 inches wide, holds 50 pounds and cost $30 in 2019.")
        self.assertEqual(c["models"], [])

    def test_partial_lists_stay_open(self):
        self.assertFalse(conditions("Model numbers beginning with 12A45 are included.")["models_closed"])

    def test_or_earlier(self):
        self.assertEqual(conditions("Units were manufactured on May 4, 2014 or earlier.")["made"], [("0001-01-01", "2014-05-04")])

    def test_ranges(self):
        self.assertTrue(in_range("004512", "000000", "012893"))
        self.assertIsNone(in_range("45", "000000", "012893"))

    def test_ocr(self):
        self.assertEqual(ocr_code("BB5O1K"), ocr_code("BB501K"))
        self.assertTrue(within_one_edit("AC100", "AC10"))
        self.assertFalse(within_one_edit("AC100", "AC222"))


if __name__ == "__main__":
    unittest.main()
