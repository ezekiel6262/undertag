import argparse
import sys

from . import data
from .match import Item, Matcher


def main():
    p = argparse.ArgumentParser(prog="undertag", description="Check a secondhand item against US product recalls.")
    p.add_argument("--refresh", action="store_true", help="download the latest CPSC recalls first")
    for f in ("brand", "product", "model", "lot", "serial", "made", "upc"):
        p.add_argument("--" + f, default="")
    a = vars(p.parse_args())
    if a.pop("refresh"):
        total, changed = data.refresh()
        print(f"{total:,} recalls, {changed} new or changed", file=sys.stderr)
        Matcher(data.load())      # prepares the index that ships with the data
        if not any(a.values()):
            return
    res = Matcher(data.load()).check(Item(**a))
    print({"do_not_sell": "DO NOT SELL", "needs_check": "NEEDS A CHECK",
           "no_recall_found": "NO RECALL FOUND (this does not mean the item is safe)"}[res.verdict])
    if res.question:
        print("Next:", res.question)
    for f in res.findings[:5]:
        print(f"\n[{f.state}] {f.recall['date']} {f.recall['title']}\n  {f.recall['url']}")
        for r in f.reasons:
            print("  -", r)
        if f.needs:
            print("  still needed:", ", ".join(f.needs))
    if res.excluded:
        print(f"\nRuled out: {len(res.excluded)}")
        for f in res.excluded[:3]:
            print(f"  {f.recall['title'][:90]}: {f.reasons[-1]}")


main()
