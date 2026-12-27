"""CPSC recall snapshot: download, trim, load."""
import gzip
import json
import urllib.request
from pathlib import Path

URL = "https://www.saferproducts.gov/RestWebServices/Recall?format=json&RecallDateStart=1970-01-01"
SNAPSHOT = Path(__file__).resolve().parent.parent / "data" / "recalls.json.gz"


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


def refresh(raw_path=None):
    if raw_path:
        raw = json.loads(Path(raw_path).read_text())
    else:
        with urllib.request.urlopen(URL, timeout=300) as f:
            raw = json.load(f)
    rows = [trim(r) for r in raw]
    if len(rows) < 9000:
        raise RuntimeError(f"only {len(rows)} recalls returned; keeping the existing snapshot")
    with gzip.GzipFile(SNAPSHOT, "wb", mtime=0) as f:
        f.write(json.dumps(rows, ensure_ascii=False).encode())
    return len(rows)


def load():
    with gzip.open(SNAPSHOT, "rt", encoding="utf-8") as f:
        return json.load(f)
