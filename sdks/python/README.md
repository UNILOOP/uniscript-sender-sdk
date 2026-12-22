# Uniscript Sender for Python

This synchronous server-side client supports Python 3.11+ with no runtime dependencies. From the repository root, install with `python3 -m pip install ./sdks/python`. Supply the service origin without `/api`. HTTPS is required outside loopback.

[Browse the SDK reference and examples](https://uniloop.github.io/uniscript-sender-sdk/python/)

## Install from GitHub Releases

Activate your application’s virtual environment first.

```sh
tag=v1.1.0
v=${tag#v}
base="https://github.com/UNILOOP/uniscript-sender-sdk/releases/download/$tag"
curl -fsSLO "$base/uniscript_sender-$v-py3-none-any.whl"
python3 -m pip install "./uniscript_sender-$v-py3-none-any.whl"
```

## Hosted environments

Development uses https://dev.uniscript.com (sandbox) by default. Use synthetic data and sandbox credentials. No local Uniscript server is needed.

Production uses https://app.uniscript.com and requires separate live credentials. Set environment="production" on Client for direct keys and OAuth.

## Request OAuth app credentials

Ask a Uniscript administrator to register your application and issue a client ID and client secret. Include the app and publisher names, exact HTTPS callback URLs, requested environment, minimum scopes and any webhook domains or installation requirements. See the [example request](https://github.com/UNILOOP/uniscript-sender-sdk#request-oauth-app-credentials).

Store the one-time secret on your server. Use `UNISCRIPT_CLIENT_ID` and `UNISCRIPT_CLIENT_SECRET` for the examples. Ask the administrator to rotate a lost secret. After consent, sign API calls with the credentials returned for that sender installation.

## First request

```python
import os
from uniscript import Client, APIError, pages

client = Client(
    key_identifier=os.environ["UNISCRIPT_KEY"],
    secret=os.environ["UNISCRIPT_SECRET"],
    environment="sandbox",
)
try:
    response = client.auth.test()
    request_id = response.meta.get("request_id")
except APIError as error:
    # Report a request ID to support. Keep request bodies and secrets private.
    request_id = error.request_id
    raise

for page in pages(client.orders.list, query={"per_page": 20}):
    for order in page.data:
        order_id = order["uuid"]
```

Use one client per organization, environment and installation. Calls take positional path identifiers and keyword arguments for `query`, `body` and supported `idempotency_key` headers. Complete examples for all 73 operations live in `examples/operations.py`. Run `make docs SDK=python` at the repository root for the indexed reference.

Responses expose `status`, lowercase `headers`, full `body`, `data` and `meta`. Evidence downloads return raw bytes in `body`. JSON decimals are read as `decimal.Decimal`. Omit a body to send no bytes, or pass `None` to send JSON null. Use `pages` for page numbers and fulfillment cursors. A missing price stays unknown.

## Connect with Uniscript

```python
app = Client(environment="sandbox", client_id=os.environ["UNISCRIPT_CLIENT_ID"],
             client_secret=os.environ["UNISCRIPT_CLIENT_SECRET"])
# Optional keyword arguments include installation_id, organization_hint and medication_mode.
pending = app.authorize("https://client.example.test/callback", ["auth:test"])
# Store pending server-side and redirect the browser to pending.url.
# In the callback, atomically remove pending from that user's session.
grant = app.exchange(pending, callback_query).body
sender = app.for_grant(grant)
sender.auth.test()
# When the user disconnects
app.oauth.revoke(body={"connection_id": grant["connection_id"]})
```

The authorization object holds the verifier, state and expiry. The default lifetime is five minutes. A `ConsentError` stops invalid, denied, expired or consumed consent before token exchange. Never retry a used code. Store the returned grant securely with the sender's organization, environment and installation.

## Orders and delivery

Use `quantity_terms` with a numeric quantity and unit, or `dose_terms` with a variation UUID or an amount and unit. Send them through `client.order_selection.resolve_quantity` or `resolve_dose`. Uniscript determines eligibility, blockers and pricing. See `examples/guides.py` for building an order and `examples/workflows.py` for complete synthetic calls.

Save a stable external order ID and idempotency key before submission. Reuse that key only with an identical body. Call `client.orders.create(body=payload, idempotency_key=key)` once. Pass its response to `client.track_order`. A held draft is polled up to five times by default. On `TimeoutError`, retain the draft UUID and resume later with `client.order_drafts.retrieve`.

`APIError` exposes `response`, `status`, `code`, `description`, `errors`, `request_id` and `retry_after`. Catch `ValidationError`, `ConflictError`, `RateLimitError`, `AuthenticationError`, `AuthorizationError`, `NotFoundError` or `OAuthError` for specific failures. Transport failures raise `TransportError`. Requests time out after 15 seconds of socket inactivity by default. Set `read_retries` from 0 (default) to 5 for GET responses with status 429, 502, 503 or 504. Each retry is freshly signed. Retry delays over 30 seconds surface the error to the caller. Mutations are never retried automatically.

Call `verify_webhook(raw_bytes, headers, endpoint_secret)` before parsing. It checks the v1 signature and a five-minute timestamp window. Deduplicate verified event IDs per installation in durable storage and acknowledge after acceptance. Preserve unknown event types, versions and fields.

## Local development

From the repository root with the root test requirements installed, use synthetic data only.

```sh
make verify SDK=python
PYTHONPATH=sdks/python python3 -m unittest discover -s sdks/python/tests -v
python3 -m pip wheel --no-deps ./sdks/python -w build/wheels
PORT=8731 sdks/python/app/run
```

The launcher runs the shared local playground through the Python JSONL driver. It simulates consent and uses no real credentials. The native tests exercise the guide, workflow and operation examples against the offline fixture. Live sandbox behavior needs separate validation. After contract updates, rerun `python3 sdks/python/generate.py` and review generated methods, dispatch and examples.
