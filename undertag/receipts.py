"""Dated receipts kept on Hippius (Bittensor subnet 75) through its S3-compatible API.

A receipt's id is the start of the SHA-256 of its exact bytes, so a link always proves its own contents:
    curl -s 'https://undertag.vercel.app/api/receipt?id=<id>' | sha256sum
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import urllib.error
import urllib.request
from datetime import datetime, timezone

ID = re.compile(r"[0-9a-f]{40}\Z")
REGION = "decentralized"


class ReceiptError(Exception):
    def __init__(self, message, code=502):
        super().__init__(message)
        self.code = code


def _settings():
    return [os.environ.get("HIPPIUS_" + k, "").strip() for k in ("ACCESS_KEY", "SECRET_KEY", "BUCKET")]


def ready():
    return all(_settings())


def _signed(method, url, body, access, secret, now):
    """AWS Signature V4 headers, which is what Hippius expects."""
    host, path = re.match(r"https?://([^/]+)(/.*)", url).groups()
    stamp, day, digest = now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y%m%d"), hashlib.sha256(body).hexdigest()
    signed = "host;x-amz-content-sha256;x-amz-date"
    request = f"{method}\n{path}\n\nhost:{host}\nx-amz-content-sha256:{digest}\nx-amz-date:{stamp}\n\n{signed}\n{digest}"
    scope = f"{day}/{REGION}/s3/aws4_request"
    text = f"AWS4-HMAC-SHA256\n{stamp}\n{scope}\n{hashlib.sha256(request.encode()).hexdigest()}"
    key = ("AWS4" + secret).encode()
    for part in (day, REGION, "s3", "aws4_request", text):
        key = hmac.new(key, part.encode(), hashlib.sha256).digest()
    return {"x-amz-content-sha256": digest, "x-amz-date": stamp,
            "Authorization": f"AWS4-HMAC-SHA256 Credential={access}/{scope}, SignedHeaders={signed}, Signature={key.hex()}"}


def _call(method, id, body=b""):
    access, secret, bucket = _settings()
    if not (access and secret and bucket):
        raise ReceiptError("Shareable receipts are not set up here.", 503)
    url = f"{os.environ.get('HIPPIUS_ENDPOINT', 'https://s3.hippius.com').rstrip('/')}/{bucket}/receipts/{id}.json"
    headers = _signed(method, url, body, access, secret, datetime.now(timezone.utc))
    headers["User-Agent"] = "undertag"
    if body:
        headers["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body or None, headers, method=method), timeout=12) as r:
            return r.read(100_000)
    except urllib.error.HTTPError as e:
        code = re.search(rb"<Code>(\w+)</Code>", e.read(2000))
        reason = code.group(1).decode() if code else ""
        e.close()
        if e.code == 404 and reason != "NoSuchBucket":
            raise ReceiptError("That receipt was not found.", 404) from None
        print("Hippius refused a receipt:", e.code, reason, flush=True)      # no item details
        raise ReceiptError("Receipt storage is not available right now. Try again later.") from None
    except OSError:
        raise ReceiptError("Receipt storage did not respond. Try again.") from None


def build(item, result, now=None):
    """What is saved. `result` comes from the server's own check, never from the visitor."""
    clear = result["verdict"] == "no_recall_found"
    found = next((f for f in result["findings"] if f["state"] == "match"), None) or next(iter(result["findings"]), None)
    shown = None if clear else found
    reasons = (result["excluded"][0]["reasons"][-1:] if result["excluded"] else []) if clear else (found or {}).get("reasons", [])
    return {"v": 1, "at": (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"), "item": {k: v for k, v in item.items() if v},
            "verdict": result["verdict"], "reasons": reasons, "title": shown["title"] if shown else "", "url": shown["url"] if shown else "",
            "recalls": result["recalls"], "latest": result["latest"], "code": os.environ.get("VERCEL_GIT_COMMIT_SHA", "")[:12],
            "nonce": secrets.token_hex(16)}           # makes the link impossible to guess from the item


def save(item, result):
    receipt = build(item, result)
    body = json.dumps(receipt, ensure_ascii=False, indent=1).encode()
    id = hashlib.sha256(body).hexdigest()[:40]
    _call("PUT", id, body)
    return {**receipt, "id": id}


def fetch(id):
    if not ID.match(id):
        raise ReceiptError("That receipt was not found.", 404)
    body = _call("GET", id)
    if hashlib.sha256(body).hexdigest()[:40] != id:
        raise ReceiptError("This receipt does not match its link, so it cannot be trusted.")
    return body
