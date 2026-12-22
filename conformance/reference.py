"""Reference driver using only the standard library. Runs as a separate process."""

import base64
import datetime
import hashlib
import hmac
import json
import secrets
import sys
from http.client import HTTPConnection
from urllib.parse import quote, urlencode, urlsplit


def call(cmd):
    if cmd["id"] == "webhooks.verify":
        import time

        raw = cmd["input"]["raw"]
        headers = cmd["input"]["headers"]
        stamp = headers["Uniexchange-Timestamp"]
        event = headers["Uniexchange-Event-Id"]
        digest = hmac.new(
            cmd["credentials"]["secret"].encode(),
            f"{stamp}.{event}.{raw}".encode(),
            "sha256",
        ).hexdigest()
        return {
            "valid": headers["Uniexchange-Signature-Version"] == "v1"
            and abs(time.time() - int(stamp)) <= 300
            and hmac.compare_digest("v1=" + digest, headers["Uniexchange-Signature"])
        }
    m = cmd["operation"]
    arg = cmd["input"]
    cred = cmd["credentials"]
    raw = (
        json.dumps(arg["body"], separators=(",", ":"), ensure_ascii=False).encode()
        if "body" in arg
        else b""
    )
    path = m["path"].format(**arg["path"])
    pairs = []
    canonical = []
    for k, v in sorted(arg["query"].items()):
        if isinstance(v, bool):
            v = "1" if v else "0"
        if isinstance(v, list):
            pairs.extend((k + "[]", i) for i in v)
            v = ",".join(sorted(map(str, v)))
        elif isinstance(v, dict):
            pairs.extend((k + "[" + i + "]", x) for i, x in v.items())
            v = ",".join(sorted(map(str, v.values())))
        else:
            pairs.append((k, v))
        canonical.append((k, v))
    query = urlencode(pairs)
    headers = {"Accept": "application/json", **arg["headers"]}
    if raw:
        headers["Content-Type"] = "application/json"
    if m["access"] == "app":
        headers["Authorization"] = (
            "Basic "
            + base64.b64encode(
                (cred["client_id"] + ":" + cred["client_secret"]).encode()
            ).decode()
        )
    elif m["access"] != "public":
        stamp = datetime.datetime.now(datetime.UTC).isoformat(
            timespec="seconds"
        )
        nonce = secrets.token_hex(16)
        text = "\n".join(
            [
                m["method"],
                path,
                urlencode(canonical, quote_via=quote),
                hashlib.sha256(raw).hexdigest(),
                stamp,
                nonce,
                cred["environment"],
            ]
        )
        derived = hashlib.sha256(cred["secret"].encode()).hexdigest()
        sig = hmac.new(derived.encode(), text.encode(), "sha256").hexdigest()
        headers.update(
            {
                "X-Uniscript-Key": cred["key_identifier"],
                "X-Uniscript-Environment": cred["environment"],
                "X-Uniscript-Nonce": nonce,
                "X-Uniscript-Timestamp": stamp,
                "X-Uniscript-Signature": "sha256=" + sig,
            }
        )
    url = urlsplit(cmd["origin"])
    conn = HTTPConnection(url.hostname, url.port, timeout=4)
    conn.request(m["method"], path + ("?" + query if query else ""), raw, headers)
    res = conn.getresponse()
    data = res.read()
    conn.close()
    return {
        "status": res.status,
        "body": json.loads(data)
        if res.getheader("Content-Type") == "application/json"
        else {"base64": base64.b64encode(data).decode()},
    }


if __name__ == "__main__":
    for line in sys.stdin:
        print(json.dumps(call(json.loads(line))), flush=True)
