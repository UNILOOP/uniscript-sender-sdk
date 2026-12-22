import base64
import hashlib
import hmac
import json
import re
import time
from pathlib import Path
from urllib.parse import parse_qsl, quote

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text())


SPEC = load("contract/openapi.json")
OPS = load("contract/operations.json")


def operation(key):
    m = OPS[key]
    return SPEC["paths"][m["path"]][m["method"].lower()]


def validate(schema, value):
    Draft202012Validator(
        dict(schema, components=SPEC["components"]),
        format_checker=FormatChecker(["uuid", "date", "email"]),
    ).validate(value)


def uid(i=1):
    return f"00000000-0000-4000-8000-{i:012d}"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def challenge(verifier):
    return (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )


def mac(key, raw):
    return hmac.new(key.encode(), raw, "sha256").hexdigest()


def canonical(query):
    groups = {}
    for k, v in parse_qsl(query, keep_blank_values=True):
        if "[" in k:
            groups.setdefault(k.split("[")[0], []).append(v)
        else:
            groups[k] = [v]

    def compare(a, b):
        if all(re.fullmatch(r"[+-]?\d+(\.\d+)?", s) for s in (a, b)):
            from decimal import Decimal

            a, b = Decimal(a), Decimal(b)
        return (a > b) - (a < b)

    from functools import cmp_to_key

    return "&".join(
        quote(k, safe="")
        + "="
        + quote(",".join(sorted(groups[k], key=cmp_to_key(compare))), safe="")
        for k in sorted(groups)
    )


def signature(secret, method, path, query, raw, stamp, nonce, env):
    text = "\n".join([method, path, canonical(query), sha(raw), stamp, nonce, env])
    return "sha256=" + mac(sha(secret.encode()), text.encode())


def webhook_headers(raw, event, secret, stamp):
    return {
        "Uniexchange-Event-Id": event,
        "Uniexchange-Timestamp": str(stamp),
        "Uniexchange-Signature-Version": "v1",
        "Uniexchange-Signature": "v1="
        + mac(secret, f"{stamp}.{event}.".encode() + raw),
    }


def verify_webhook(raw, headers, secret, seen, now=None):
    event = headers.get("Uniexchange-Event-Id", "")
    stamp = headers.get("Uniexchange-Timestamp", "")
    if (
        not event
        or not stamp.isdigit()
        or abs((time.time() if now is None else now) - int(stamp)) > 300
    ):
        return False
    expected = webhook_headers(raw, event, secret, stamp)
    if (
        headers.get("Uniexchange-Signature-Version") != "v1"
        or not hmac.compare_digest(
            expected["Uniexchange-Signature"], headers.get("Uniexchange-Signature", "")
        )
        or event in seen
    ):
        return False
    seen.add(event)
    return True
