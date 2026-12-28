"""Decide whether an observed item is covered by a recall.

Verdicts
  do_not_sell      identity matches and every condition the recall states is met
  needs_check      a recall may apply; `question` asks for the deciding evidence
  no_recall_found  no candidate survives. This is not a statement of safety.
"""
import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import extract, text
from .extract import conditions, in_range, where_hint
from .text import TYPE_GROUPS, norm_code, ocr_code, squash, stem, terms, within_one_edit

GENERIC = {g.split()[0] for g in TYPE_GROUPS} | {
    stem(w) for w in """toy set portable folding convertible wooden wood plastic electric video digital sports light play
    activity ring drop side travel system double single furniture 3 1 2 4 in up mini full size bath tub step tower bar""".split()}


@dataclass
class Item:
    brand: str = ""
    product: str = ""            # what it is, in plain words: "folding stroller"
    model: str = ""
    lot: str = ""                # lot, batch or date code
    serial: str = ""
    made: str = ""               # YYYY, YYYY-MM or YYYY-MM-DD
    upc: str = ""


@dataclass
class Finding:
    recall: dict
    state: str                   # match | possible | excluded
    score: float
    reasons: list = field(default_factory=list)
    needs: list = field(default_factory=list)


@dataclass
class Result:
    verdict: str
    findings: list
    question: str = ""
    ask_for: str = ""
    excluded: list = field(default_factory=list)


def _span(s):
    """A label may only carry a year or month, so an observed date is a range."""
    try:
        p = [int(x) for x in s.split("-")]
        if len(p) == 1:
            return date(p[0], 1, 1), date(p[0], 12, 31)
        if len(p) == 2:
            import calendar
            return date(p[0], p[1], 1), date(p[0], p[1], calendar.monthrange(p[0], p[1])[1])
        return date(*p), date(*p)
    except (ValueError, TypeError):
        return None


ASK = {
    "brand": "Which brand is it? Photograph the logo, or any sewn-in or printed label.",
    "product": "What kind of product is it?",
    "model": "Photograph the label that shows the model number.",
    "made": "Photograph the label that shows when it was made.",
    "lot": "Photograph the lot, batch or date code.",
    "serial": "Photograph the serial number.",
    "scope": "Child car seats are recalled by a different agency. Check nhtsa.gov/recalls.",
    "look": "Compare the item with the recall notice's picture and description.",
}


CACHE = Path(__file__).resolve().parent.parent / "data" / "conditions.json.gz"


def _stamp(recalls):
    """Changes whenever the data or the parsing code does, so a stale cache is never used."""
    h = hashlib.sha256(json.dumps(recalls, sort_keys=True).encode())
    for source in (extract.__file__, text.__file__):
        h.update(Path(source).read_bytes())
    return h.hexdigest()


def _conditions(recalls):
    big = len(recalls) > 1000
    if big and CACHE.exists():
        with gzip.open(CACHE, "rt", encoding="utf-8") as f:
            saved = json.load(f)
        if saved["stamp"] == _stamp(recalls):
            return saved["conditions"]
    out = [conditions(r["title"] + ". " + "; ".join(r["products"]) + ". " + r["description"]) for r in recalls]
    if big:
        try:
            with gzip.GzipFile(CACHE, "wb", mtime=0) as f:
                f.write(json.dumps({"stamp": _stamp(recalls), "conditions": out}).encode())
        except OSError:
            pass                  # read-only deployment: just slower
    return out


class Matcher:
    def __init__(self, recalls):
        self.recalls = recalls
        self.cond, self.head, self.body, self.sq = [], [], [], []
        self.post, self.codes, self.upcs = defaultdict(list), defaultdict(set), defaultdict(set)
        conds = _conditions(recalls)
        for i, r in enumerate(recalls):
            words = r["title"] + ". " + "; ".join(r["products"]) + ". " + r["description"]
            c = conds[i]
            self.cond.append(c)
            self.head.append(set(terms(r["title"] + " " + " ".join(r["products"]))))
            body = Counter(terms(words + " " + " ".join(r["firms"])))
            self.body.append(body)
            self.sq.append(squash(words + " " + " ".join(r["firms"])))
            for t, n in body.items():
                self.post[t].append((i, n))
            for k in c["codes"]:
                self.codes[k].add(i)
                self.codes[ocr_code(k)].add(i)
            for u in c["upcs"] + r["upcs"]:
                self.upcs[norm_code(u).lstrip("0")].add(i)
        self.len = [sum(b.values()) for b in self.body]
        self.avg = sum(self.len) / max(1, len(recalls))

    def _idf(self, t):
        n = len(self.post.get(t, ()))
        return math.log(1 + (len(self.recalls) - n + .5) / (n + .5))

    def search(self, query, k=60):
        s = Counter()
        for t in set(terms(query)):
            w = self._idf(t)
            for i, n in self.post.get(t, ()):
                s[i] += w * n * 2.2 / (n + 1.2 * (.25 + .75 * self.len[i] / self.avg))
                if t in self.head[i]:
                    s[i] += 1.5 * w
        return s.most_common(k)

    def _has_brand(self, i, brand):
        bt = terms(brand)
        if bt and all(t in self.body[i] for t in bt):
            return True
        q = squash(brand)
        return len(q) >= 5 and q in self.sq[i]

    def _owns(self, i, brand):
        """The brand is in the title, names or opening lines, not just mentioned in passing."""
        r = self.recalls[i]
        text = " ".join([r["title"], *r["products"], *r["firms"], r["description"][:250]])
        bt = terms(brand)
        return bool(bt) and set(bt) <= set(terms(text)) or len(squash(brand)) >= 5 and squash(brand) in squash(text)

    def _candidates(self, item):
        ids = dict(self.search(f"{item.brand} {item.product} {item.model}"))
        if item.brand:
            bt = terms(item.brand)
            if bt:
                rare = min(bt, key=lambda t: len(self.post.get(t, ())))
                for i, _ in self.post.get(rare, ()):
                    ids.setdefault(i, 0.0)
        for code in (item.model, item.lot):
            for key in {norm_code(code), ocr_code(code)}:
                if len(key) >= 3:
                    for i in self.codes.get(key, ()):
                        ids.setdefault(i, 0.0)
        return ids

    def _judge(self, i, item, score, loose=False):
        r, c = self.recalls[i], self.cond[i]
        f = Finding(r, "possible", score)
        if item.upc and i in self.upcs.get(norm_code(item.upc).lstrip("0"), ()):
            f.state = "match"
            f.reasons.append(f"Barcode {item.upc} is listed in the recall")
            return f
        want = set(terms(item.product))
        types = want & {g.split()[0] for g in TYPE_GROUPS}
        same_type = bool(types & set(self.body[i])) if types else bool(want & set(self.body[i]))
        head_type = bool((types or want) & self.head[i])
        brand = self._has_brand(i, item.brand) if item.brand else None
        code = norm_code(item.model)
        code_hit = len(code) >= 2 and code in c["codes"]
        parts = terms(item.model)     # "MADIX 125": a name plus a listed number
        if not code_hit and len(parts) > 1 and all(p in self.body[i] for p in parts):
            code_hit = any(p.upper() in c["codes"] for p in parts)

        lot = norm_code(item.lot)
        lot_hit = len(lot) >= 4 and lot in {norm_code(x) for x in c["lots"]} and same_type and head_type

        if brand is False and not lot_hit and not (code_hit and len(code) >= 5 and same_type):
            return None
        if brand is None and not lot_hit and not (code_hit and len(code) >= 4):
            return None
        if item.product and not (same_type and head_type) and not (code_hit and (same_type or len(code) >= 5)):
            # Shops and recall notices name things differently ("hoodie" / "sweatshirt"). Unless both
            # name a known and different kind of item, keep the recall as something to look at.
            known = {g.split()[0] for g in TYPE_GROUPS}
            owner = brand and self._owns(i, item.brand)
            if not loose or not owner or (types and self.head[i] & known):
                return None
            f.needs.append("look")
        if lot_hit and not brand and not code_hit:
            f.needs.append("look")    # batch codes repeat between makers
        if brand:
            f.reasons.append(f"Brand {item.brand} appears in the recall")

        settled = False
        if c["models"]:
            listed = {norm_code(m) for m in c["models"]}
            if not code:
                f.needs.append("model")
            elif code in listed or code_hit:
                f.reasons.append(f"Model {item.model} is listed")
                settled = True
            elif self._near(code, listed):
                f.needs.append("model")
                f.reasons.append(f"Model {item.model} is close to a listed model; the label may be misread")
            elif c["models_closed"]:
                f.state = "excluded"
                f.reasons.append(f"Model {item.model} is not among the listed models: {', '.join(c['models'][:8])}")
                return f
            else:
                f.needs.append("model")
                f.reasons.append(f"Model {item.model} was not found, but the recall's list may be incomplete")
        elif code_hit:
            f.reasons.append(f"Code {item.model} appears in the recall")
            settled = True

        if c["made"]:
            seen = _span(item.made)
            if not seen:
                f.needs.append("made")
            else:
                spans = [(date.fromisoformat(a), date.fromisoformat(b)) for a, b in c["made"]]
                if any(a <= seen[0] and seen[1] <= b for a, b in spans):
                    # A date alone cannot settle it: the recall may cover only some product lines.
                    f.reasons.append(f"Made {item.made}, inside the recalled period")
                elif any(a <= seen[1] and seen[0] <= b for a, b in spans):
                    f.needs.append("made")
                    f.reasons.append(f"Made {item.made} only partly overlaps the recalled period")
                else:
                    f.state = "excluded"
                    f.reasons.append(f"Made {item.made}, outside the recalled period")
                    return f

        if c["lot_scoped"]:
            lot = norm_code(item.lot)
            state = "yes" if lot and lot in {norm_code(x) for x in c["lots"]} else self._ranged(lot, c["lot_ranges"])
            if state == "yes":
                f.reasons.append(f"Code {item.lot} is covered")
                settled = True
            elif state == "no":
                f.state = "excluded"
                f.reasons.append(f"Code {item.lot} is outside the recalled range")
                return f
            else:                 # an unlisted code never excludes: lists are often partial
                f.needs.append("lot")
        if c["serial"]:
            state = self._ranged(norm_code(item.serial), c["serial_ranges"])
            if state == "yes":
                f.reasons.append(f"Serial {item.serial} is in a recalled range")
                settled = True
            elif state == "no":
                f.state = "excluded"
                f.reasons.append(f"Serial {item.serial} is outside the recalled ranges")
                return f
            else:
                f.needs.append("serial")

        if not f.needs and not settled:
            # No code or date to check, so only a distinctive name can settle it.
            name = set(terms(item.product)) - GENERIC - set(terms(item.brand))
            if brand and name and name <= self.head[i]:
                f.reasons.append("Product name matches the recall")
            else:
                f.needs.append("look")
        if not f.needs:
            f.state = "match"
        return f

    @staticmethod
    def _ranged(code, ranges):
        got = [in_range(code, a, b) for a, b in ranges] if code else []
        if True in got:
            return "yes"
        return "no" if got and None not in got else "unknown"

    @staticmethod
    def _near(code, listed):
        for m in listed:
            if ocr_code(m) == ocr_code(code):
                return True
            if min(len(m), len(code)) >= 4 and (m.startswith(code) or code.startswith(m) or within_one_edit(m, code)
                                                or m in code or code in m):
                return True
        return False

    def check(self, item, confirmed=(), dismissed=()):
        """`confirmed` / `dismissed`: recall ids the person compared by eye with the recall notice."""
        if not item.product and not item.upc:
            return Result("needs_check", [], ASK["product"], "product")
        ids = self._candidates(item)
        found = [f for i, s in ids.items() if (f := self._judge(i, item, s))]
        if not found and item.brand:
            found = [f for i, s in ids.items() if (f := self._judge(i, item, s, loose=True))]
        if item.upc:
            seen = {f.recall["id"] for f in found}
            for i in self.upcs.get(norm_code(item.upc).lstrip("0"), ()):
                if self.recalls[i]["id"] not in seen:
                    found.append(self._judge(i, item, 0))
        for f in found:
            if f.state != "possible":
                continue
            if f.recall["id"] in dismissed:
                f.state = "excluded"
                f.reasons.append("You compared it with the recall notice and it is a different product")
            elif f.recall["id"] in confirmed and "look" in f.needs:
                f.needs.remove("look")
                f.reasons.append("You compared it with the recall notice and it is the same product")
                if not f.needs:
                    f.state = "match"
        rank = lambda f: (f.state != "match", -f.score)
        live = sorted((f for f in found if f.state != "excluded"), key=rank)
        out = sorted((f for f in found if f.state == "excluded"), key=lambda f: -f.score)
        if live and live[0].state == "match":
            return Result("do_not_sell", live, excluded=out)
        if not item.brand and not any("look" in f.needs for f in live):
            return Result("needs_check", live, ASK["brand"], "brand", out)
        if not live and "carseat" in terms(item.product):
            return Result("needs_check", [], ASK["scope"], "scope", out)
        if not live:
            return Result("no_recall_found", [], excluded=out)
        # Settle the most likely recall first, with the evidence it still lacks.
        ask = next(n for n in ("model", "made", "lot", "serial", "look") if n in live[0].needs)
        hint = next((h for f in live if ask in f.needs and ask in ("model", "made", "lot", "serial")
                     and (h := where_hint(f.recall["description"], ask))), "")
        q = ASK[ask] + (f" The recall says: \u201c{hint}\u201d" if hint else "")
        return Result("needs_check", live, q, ask, out)
