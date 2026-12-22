import base64
import datetime
import http.client
import json
import secrets
import time
from dataclasses import dataclass
from decimal import Decimal
from email.utils import parsedate_to_datetime
from urllib.parse import quote, urlencode, urlsplit

from .signing import sign

MISSING = object()


@dataclass(repr=False)
class Response:
    status: int
    body: object
    headers: dict

    @property
    def data(self):
        return self.body.get("data", self.body) if isinstance(self.body, dict) else self.body

    @property
    def meta(self):
        return self.body.get("meta") or {} if isinstance(self.body, dict) else {}


class UniscriptError(Exception):
    pass


class TransportError(UniscriptError):
    pass


class APIError(UniscriptError):
    def __init__(self, response):
        super().__init__(f"Uniscript HTTP {response.status}")
        self.response = response
        self.status = response.status
        fields = response.body if isinstance(response.body, dict) else {}
        self.code = fields.get("code") or fields.get("error")
        self.description = fields.get("error_description") or fields.get("message")
        self.errors = fields.get("errors", {})
        self.request_id = response.meta.get("request_id")
        self.retry_after = response.headers.get("retry-after")


class AuthenticationError(APIError):
    pass


class AuthorizationError(APIError):
    pass


class ConflictError(APIError):
    pass


class ValidationError(APIError):
    pass


class RateLimitError(APIError):
    pass


class NotFoundError(APIError):
    pass


class OAuthError(APIError):
    pass


ERRORS = {
    401: AuthenticationError, 403: AuthorizationError, 404: NotFoundError,
    409: ConflictError, 422: ValidationError, 429: RateLimitError,
}


def _query(params):
    def scalar(value):
        return int(value) if isinstance(value, bool) else value

    pairs = []
    for key, value in (params or {}).items():
        if isinstance(value, dict):
            pairs.extend((f"{key}[{k}]", scalar(v)) for k, v in value.items())
        elif isinstance(value, (tuple, list)):
            pairs.extend((key + "[]", scalar(v)) for v in value)
        elif value is not None:
            pairs.append((key, scalar(value)))
    return urlencode(pairs)


def segment(value):
    if value is None or str(value) in ("", ".", ".."):
        raise ValueError("Missing or invalid path parameter")
    return quote(str(value), safe="")


def _json(value):
    """Render Decimal as a JSON number without rounding through a float."""
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("Expected finite Decimal")
        return str(value)
    if isinstance(value, dict):
        if not all(isinstance(key, str) for key in value):
            raise TypeError("JSON keys must be strings")
        return "{" + ",".join(_json(k) + ":" + _json(v) for k, v in value.items()) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_json(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


def _delay(response, attempt):
    value = response.headers.get("retry-after")
    if not value:
        return 0.25 * 2**attempt
    try:
        return int(value) if value.isdigit() else parsedate_to_datetime(value).timestamp() - time.time()
    except (ValueError, OverflowError, TypeError):
        return None


class Transport:
    def __init__(self, origin, *, key_identifier=None, secret=None, environment="sandbox",
                 client_id=None, client_secret=None, timeout=15, read_retries=0):
        hosts = {"sandbox": "dev.uniscript.com", "production": "app.uniscript.com"}
        if environment not in hosts:
            raise ValueError("Expected sandbox or production")
        if origin is None:
            origin = "https://" + hosts[environment]
        url = urlsplit(origin)
        if url.hostname in hosts.values() and url.hostname != hosts[environment]:
            raise ValueError("Uniscript host does not match environment")
        local = url.scheme == "http" and url.hostname in ("127.0.0.1", "localhost", "::1")
        if (not url.hostname or url.username is not None or url.query or url.fragment
                or url.path.strip("/") or (url.scheme != "https" and not local)):
            raise ValueError("Use an HTTPS service origin without /api, or local HTTP")
        if not 0 <= read_retries <= 5 or timeout <= 0:
            raise ValueError("Use 0–5 read retries and a positive timeout")
        self.origin = origin.rstrip("/")
        self.url = url
        self.key_identifier, self.secret, self.environment = key_identifier, secret, environment
        self.client_id, self.client_secret = client_id, client_secret
        self.timeout, self.read_retries = timeout, read_retries

    def request(self, method, path, access, *, query=None, body=MISSING, idempotency_key=None):
        encoded = _query(query)
        target = path + ("?" + encoded if encoded else "")
        headers = {"Accept": "application/json"}
        raw = b""
        if body is not MISSING:
            raw = _json(body).encode()
            headers["Content-Type"] = "application/json"
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        if access == "app":
            if not self.client_id or not self.client_secret:
                raise ValueError("OAuth application credentials required")
            basic = base64.b64encode(f"{self.client_id}:{self.client_secret}".encode())
            headers["Authorization"] = "Basic " + basic.decode()
        retries = self.read_retries if method == "GET" else 0
        for attempt in range(retries + 1):
            if access not in ("app", "public"):
                if not self.key_identifier or not self.secret or not self.environment:
                    raise ValueError("Sender credentials required")
                stamp = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
                nonce = secrets.token_hex(16)
                headers.update({
                    "X-Uniscript-Key": self.key_identifier,
                    "X-Uniscript-Environment": self.environment,
                    "X-Uniscript-Nonce": nonce,
                    "X-Uniscript-Timestamp": stamp,
                    "X-Uniscript-Signature": sign(self.secret, method, path, encoded,
                                                  raw, stamp, nonce, self.environment),
                })
            response = self._send(method, target, raw, headers)
            if 200 <= response.status < 300:
                return response
            if attempt < retries and response.status in (429, 502, 503, 504):
                delay = _delay(response, attempt)
                if delay is not None and 0 <= delay <= 30:
                    time.sleep(delay)
                    continue
            error = OAuthError if access == "app" else ERRORS.get(response.status, APIError)
            raise error(response)

    def _send(self, method, target, raw, headers):
        connection = (http.client.HTTPSConnection if self.url.scheme == "https"
                      else http.client.HTTPConnection)
        conn = connection(self.url.hostname, self.url.port, timeout=self.timeout)
        try:
            conn.request(method, target, raw, headers)
            reply = conn.getresponse()
            content = reply.read()
            mime = reply.headers.get_content_type()
            if content and (mime == "application/json" or mime.endswith("+json")):
                content = json.loads(content, parse_float=Decimal)
            return Response(reply.status, content, {k.lower(): v for k, v in reply.getheaders()})
        except (OSError, http.client.HTTPException, ValueError):
            raise TransportError("Uniscript request or response decoding failed") from None
        finally:
            conn.close()
