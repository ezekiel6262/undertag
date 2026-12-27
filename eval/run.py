"""Score the matcher on hand-labelled cases, next to a plain keyword lookup.

  recalled  covered by the recall, with label evidence   -> do_not_sell
  partial   may be covered, evidence missing or misread  -> needs_check
  clear     lookalike outside the recall's scope         -> no_recall_found
A miss (recalled/partial answered no_recall_found) is the worst outcome.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from undertag import data
from undertag.match import Item, Matcher
from undertag.text import norm_code, terms

BEST = {"recalled": "do_not_sell", "partial": "needs_check", "clear": "no_recall_found"}


def keyword(M, item, with_model):
    """All brand and product words (and optionally the model) in a recall's title or product names."""
    q = set(terms(item.brand + " " + item.product))
    code = norm_code(item.model)
    for i, r in enumerate(M.recalls):
        if q <= M.head[i] and (not (with_model and code) or code in norm_code(r["title"] + " ".join(r["products"]))):
            return "do_not_sell"
    return "no_recall_found"


def report(name, rows):
    by = {k: Counter(v for t, v in rows if t == k) for k in BEST}
    pos = [v for t, v in rows if t != "clear"]
    neg = [v for t, v in rows if t == "clear"]
    print(f"\n{name}: best answer {sum(BEST[t] == v for t, v in rows)}/{len(rows)} | "
          f"missed recalls {pos.count('no_recall_found')}/{len(pos)} | wrongly blocked {neg.count('do_not_sell')}/{len(neg)}")
    for k, c in by.items():
        print(f"  {k:9}", dict(c))


def main(path):
    cases = json.loads(Path(path).read_text())
    M = Matcher(data.load())
    out, kw, kwm = [], [], []
    for truth, rid, kv in cases:
        item = Item(**kv)
        r = M.check(item)
        out.append((truth, r.verdict))
        kw.append((truth, keyword(M, item, False)))
        kwm.append((truth, keyword(M, item, True)))
        wrong_source = r.verdict == "do_not_sell" and truth == "recalled" and rid not in [f.recall["id"] for f in r.findings if f.state == "match"]
        if r.verdict != BEST[truth] or wrong_source:
            top = next((f for f in r.findings + r.excluded if f.recall["id"] == rid), None)
            print(f"- {truth} -> {r.verdict}{' (other recall)' if wrong_source else ''} #{rid} {kv}\n    "
                  + (f"{top.state} needs={top.needs} {top.reasons}" if top else "target recall not considered")
                  + (f" | first: {r.findings[0].recall['id']} {r.findings[0].needs}" if r.findings else ""))
    report("Undertag", out)
    report("Keyword lookup (brand + product)", kw)
    report("Keyword lookup (brand + product + model)", kwm)


main(sys.argv[1])
