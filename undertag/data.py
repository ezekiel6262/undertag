"""CPSC recall snapshot: download, check, trim, load."""
import gzip
import json
import re
import urllib.request
from pathlib import Path

URL = "https://www.saferproducts.gov/RestWebServices/Recall?format=json&RecallDateStart=1970-01-01"
ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "data" / "recalls.json.gz"
SHOWN = ((ROOT / "web" / "index.html", r'(?<=<span id="recalls">)[\d,]+'), (ROOT / "README.md", r"[\d,]+(?= US consumer product recalls)"))


def trim(r):
    names = lambda k: [x["Name"] for x in r.get(k) or [] if x.get("Name")]
    return {
        "id": r["RecallID"], "number": r["RecallNumber"], "date": r["RecallDate"][:10],
        "title": r["Title"], "description": r["Description"] or "", "url": r["URL"],
        "products": [p["Name"] for p in r["Products"] if p.get("Name")],
        "firms": names("Manufacturers") + names("Importers") + names("Distributors"),
        "upcs": [u["UPC"] for u in r.get("ProductUPCs") or [] if u.get("UPC")],
        "hazards": names("Hazards"), "remedies": names("Remedies"),
        "image": (r.get("Images") or [{}])[0].get("URL"),
    }


def trouble(rows, old):
    """Why a download should not replace what we have. A partial list would make recalled items look clear."""
    if len(rows) < max(9000, len(old) - 25):
        return f"only {len(rows)} recalls returned, had {len(old)}"
    if len({r["id"] for r in rows}) != len(rows):
        return "duplicate recall ids"
    if old and max(r["date"] for r in rows) < max(r["date"] for r in old):
        return "the newest recall has disappeared"
    blank = sum(not (r["title"] and r["description"]) for r in rows)
    if blank > sum(not (r["title"] and r["description"]) for r in old) + 25:
        return f"{blank} recalls have no text"
    return ""


def refresh(raw_path=None):
    if raw_path:
        raw = json.loads(Path(raw_path).read_text())
    else:
        with urllib.request.urlopen(URL, timeout=300) as f:
            raw = json.load(f)
    rows = [trim(r) for r in raw]
    old = load() if SNAPSHOT.exists() else []
    problem = trouble(rows, old)
    if problem:
        raise RuntimeError(problem + "; keeping the existing snapshot")
    if rows == old:
        return len(rows), 0
    with gzip.GzipFile(SNAPSHOT, "wb", mtime=0) as f:
        f.write(json.dumps(rows, ensure_ascii=False).encode())
    for page, pattern in SHOWN:                 # the count people see always matches the data
        page.write_text(re.sub(pattern, f"{len(rows):,}", page.read_text(encoding="utf-8")), encoding="utf-8")
    known = {r["id"]: r for r in old}
    return len(rows), sum(known.get(r["id"]) != r for r in rows)


def load():
    with gzip.open(SNAPSHOT, "rt", encoding="utf-8") as f:
        return json.load(f)
