import base64
import datetime
import hmac
import json
import re
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from jsonschema import ValidationError

from .common import OPS, operation, signature, uid, validate
from .fixture import Failure, Fixture


def parse(query):
    out = {}
    for key, value in parse_qsl(query, keep_blank_values=True):
        if "[" in key:
            base, index = key.split("[", 1)
            index = index.rstrip("]")
            if not index or index.isdigit():
                out.setdefault(base, []).append(value)
            else:
                out.setdefault(base, {})[index] = value
        else:
            out[key] = value
    return out


def match(method, path):
    for key, m in OPS.items():
        if m["method"] != method:
            continue
        result = re.fullmatch(re.sub(r"{(\w+)}", r"(?P<\1>[^/]+)", m["path"]), path)
        if result:
            return key, result.groupdict()
    raise Failure(404, "not_found")


def authorize(state, meta, headers, url, raw, body):
    access = meta["access"]
    if access == "public":
        return
    if access == "app":
        basic = "Basic " + base64.b64encode(b"fixture-app:fixture-secret").decode()
        if headers.get("Authorization") != basic and (
            body.get("client_id"),
            body.get("client_secret"),
        ) != ("fixture-app", "fixture-secret"):
            raise Failure(401, "invalid_client")
        return
    key, stamp, nonce, env, sig = [
        headers.get("X-Uniscript-" + x, "")
        for x in ("Key", "Timestamp", "Nonce", "Environment", "Signature")
    ]
    if key not in state.keys or not nonce or env != "sandbox":
        raise Failure(401, "invalid_credentials")
    try:
        age = (
            time.time()
            - datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
        )
    except ValueError:
        raise Failure(401, "timestamp")
    if abs(age) > 300:
        raise Failure(401, "timestamp")
    expected = signature(
        state.keys[key], meta["method"], url.path, url.query, raw, stamp, nonce, env
    )
    if not hmac.compare_digest(sig.removeprefix("sha256="), expected[7:]):
        raise Failure(401, "invalid_signature")
    if (key, nonce) in state.nonces:
        raise Failure(401, "replayed_nonce")
    state.nonces.add((key, nonce))
    if (
        key == "limited"
        or (access in ["installation", "uniemr"] and key != access)
        or (
            key == "installation"
            and meta["scope"]
            and meta["scope"] not in state.scopes
        )
    ):
        raise Failure(403, "forbidden")


def dispatch(state, method, url, headers, raw):
    key, path = match(method, url.path)
    meta = OPS[key]
    op = operation(key)
    body = (
        parse(raw.decode())
        if headers.get_content_type() == "application/x-www-form-urlencoded"
        else json.loads(raw)
        if raw
        else {}
    )
    if not isinstance(body, dict):
        raise Failure(422, "invalid_body")
    authorize(state, meta, headers, url, raw, body)
    query = parse(url.query)
    for p in op["parameters"]:
        k = p["name"].removesuffix("[]")
        src = {"query": query, "path": path, "header": headers}[p["in"]]
        if k not in src:
            if p.get("required"):
                raise Failure(422, "required_" + k)
            continue
        schema = p["schema"]
        t = schema.get("type", [])
        if p["in"] == "query" and isinstance(src[k], str):
            if "integer" in t:
                src[k] = int(src[k])
            elif "number" in t:
                src[k] = float(src[k])
            elif "boolean" in t:
                if src[k] in ("1", "true", "0", "false"):
                    src[k] = src[k] in ("1", "true")
            elif "array" in t:
                src[k] = src[k].split(",")
        validate(schema, src[k])
    if "requestBody" in op:
        validate(op["requestBody"]["content"]["application/json"]["schema"], body)
    elif raw:
        raise Failure(422, "unexpected_body")
    if any(
        v not in [uid(), uid(2)]
        for k, v in path.items()
        if k not in ("identifier", "type")
    ):
        raise Failure(404, "not_found")
    if "type" in path and path["type"] not in [
        "catalog_item",
        "concept",
        "product",
        "compound",
        "custom",
        "pharmacy_item",
    ]:
        raise Failure(404, "not_found")
    if (
        key == "v1.orders.store"
        and "Idempotency-Key" in headers
        and not re.fullmatch("[A-Za-z0-9._:-]{8,128}", headers["Idempotency-Key"])
    ):
        raise Failure(422, "invalid_key")
    state.last_input = dict(
        path=path,
        query=query,
        body=body,
        headers={"Idempotency-Key": headers["Idempotency-Key"]}
        if "Idempotency-Key" in headers
        else {},
    )
    return state.apply(key, {**query, **body, **path}, headers)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, status, value):
        binary = isinstance(value, bytes)
        raw = value if binary else json.dumps(value).encode()
        self.send_response(status)
        # This HTTP/1.0 fixture handles one request per connection. Pooled clients
        # must not reuse a socket while the handler is still closing it.
        self.send_header("Connection", "close")
        self.send_header(
            "Content-Type", "application/pdf" if binary else "application/json"
        )
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def handle_api(self):
        state = self.server.state
        url = urlsplit(self.path)
        with self.server.lock:
            state.last_input = None
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 <= size <= 2097152:
                    raise Failure(413, "size")
                status, value = dispatch(
                    state, self.command, url, self.headers, self.rfile.read(size)
                )
            except Failure as e:
                status = e.status
                value = (
                    {"error": e.code, "error_description": e.code}
                    if "/oauth/" in url.path
                    else {
                        "code": e.code,
                        "message": e.code,
                        "meta": {"request_id": uid()},
                    }
                )
            except (ValueError, TypeError, ValidationError, AttributeError) as e:
                status = 422
                value = {
                    "code": "validation_error",
                    "message": "Invalid fixture input",
                    "errors": {
                        "request": [
                            str(e.validator)
                            if isinstance(e, ValidationError)
                            else "invalid"
                        ]
                    },
                    "meta": {"request_id": uid()},
                }
            state.calls.append(
                (self.command, url.path, status, value, state.last_input)
            )
        self.send(status, value)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = handle_api


@contextmanager
def serve():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as http:
        http.state = Fixture()
        http.lock = threading.Lock()
        thread = threading.Thread(target=http.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        try:
            yield http, "http://127.0.0.1:" + str(http.server_port)
        finally:
            http.shutdown()
            thread.join()
