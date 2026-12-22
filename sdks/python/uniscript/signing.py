"""Request signing and byte-preserving webhook verification."""

import hashlib
import hmac
import re
import time
from decimal import Decimal
from functools import cmp_to_key
from urllib.parse import parse_qsl, quote, urlencode


def _compare(a, b):
    if all(re.fullmatch(r"[+-]?\d+(\.\d+)?", v) for v in (a, b)):
        a, b = Decimal(a), Decimal(b)
    return (a > b) - (a < b)


def canonical_query(query: str) -> str:
    groups = {}
    for name, value in parse_qsl(query, keep_blank_values=True):
        if "[" in name:
            groups.setdefault(name.partition("[")[0], []).append(value)
        else:
            groups[name] = [value]
    return urlencode([
        (key, ",".join(sorted(values, key=cmp_to_key(_compare))))
        for key, values in sorted(groups.items())
    ], quote_via=quote)


def sign(secret: str, method: str, path: str, query: str, raw: bytes,
         timestamp: str, nonce: str, environment: str) -> str:
    message = "\n".join([
        method.upper(), path, canonical_query(query), hashlib.sha256(raw).hexdigest(),
        timestamp, nonce, environment,
    ])
    key = hashlib.sha256(secret.encode()).hexdigest().encode()
    return "sha256=" + hmac.digest(key, message.encode(), "sha256").hex()


def verify_webhook(raw: bytes, headers, secret: str, *, now=None, tolerance=300) -> bool:
    """Check authenticity before parsing. Deduplicate the event ID separately."""
    fields = {k.lower(): v for k, v in headers.items()}
    event = fields.get("uniexchange-event-id")
    stamp = fields.get("uniexchange-timestamp")
    signature = fields.get("uniexchange-signature")
    if not secret or fields.get("uniexchange-signature-version") != "v1":
        return False
    if not all(isinstance(x, str) and x for x in (event, stamp, signature)):
        return False
    if not re.fullmatch("[0-9]{1,12}", stamp):
        return False
    if abs((time.time() if now is None else now) - int(stamp)) > tolerance:
        return False
    message = f"{stamp}.{event}.".encode() + raw
    expected = "v1=" + hmac.digest(secret.encode(), message, "sha256").hex()
    return hmac.compare_digest(expected.encode(), signature.encode())
