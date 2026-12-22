"""Synthetic guide snippets for server-side integrations."""

import json
import os


# @uniscript setup | Install the local package from the repository root and configure a sandbox origin.
# python3 -m pip install ./sdks/python
from uniscript import (
    APIError, Client, build_order, dose_terms, pages, quantity_terms, sign, verify_webhook,
)
origin = os.environ.get("UNISCRIPT_ORIGIN", "https://sandbox.example.test")
# @uniscript end


def credentials():
    # @uniscript credentials | Read a sender key from server-side environment variables.
    client = Client(origin, key_identifier=os.environ["UNISCRIPT_KEY"],
                    secret=os.environ["UNISCRIPT_SECRET"], environment="sandbox")
    client.auth.test()
    # @uniscript end
    return client


def authorize():
    # @uniscript oauth.authorize | Store pending in the server session and redirect to consent_url.
    app = Client(origin, client_id=os.environ["UNISCRIPT_CLIENT_ID"],
                 client_secret=os.environ["UNISCRIPT_CLIENT_SECRET"])
    pending = app.authorize("https://client.example.test/callback", ["auth:test"])
    consent_url = pending.url
    # @uniscript end
    return app, pending, consent_url


def callback(app, pending, callback_query):
    # @uniscript oauth.callback | Pop pending from the session and pass the callback parameters once.
    grant = app.exchange(pending, callback_query).body
    installation = app.for_grant(grant)
    installation.auth.test()
    # @uniscript end
    return grant


def signing():
    # @uniscript signing | Reproduce a fixed signing vector. Client methods sign each live request automatically.
    signature = sign("fixture-direct", "GET", "/api/v1/orders", "", b"",
                     "2026-01-01T00:00:00+00:00", "fixture-nonce-0001", "sandbox")
    # @uniscript end
    return signature


def pagination(client):
    # @uniscript pagination | Iterate through list responses using the original page size.
    catalogs = []
    for response in pages(client.order_selection.list_offering_catalogs, query={"per_page": 1}):
        catalogs.extend(response.data)
    # @uniscript end
    return catalogs


def errors(client):
    # @uniscript errors | Catch service failures without logging the request or credentials.
    try:
        client.auth.test()
    except APIError as exc:
        return exc.status, exc.code, exc.request_id, exc.retry_after
    # @uniscript end


def order():
    # @uniscript orders.build | Assemble a synthetic submission and retain its stable external ID.
    payload = build_order(
        "demo-001", order_kind="new", clinical_safety={"allergy_status": "no_known"},
        patient={
            "external_id": "demo-patient", "given_name": "Example", "family_name": "Fixture",
            "date_of_birth": "1980-01-01",
            "address": {"line1": "1 Example Way", "city": "Demo",
                        "state": "CA", "postal_code": "90001"},
        },
        prescriber={"name": "Demo Provider", "npi": "1234567893"},
        medications=[{
            "requested_name": "Example item", "line_number": 1, "refills": 0,
            "offering_catalog_entry_uuid": "00000000-0000-4000-8000-000000000001",
            "quantity": 30, "unit": "tablet", "days_supply": 30,
            "directions": "Synthetic example only",
        }],
    )
    # @uniscript end
    return payload


def resolve(client, concept, entry):
    # @uniscript offerings.resolve | Keep exact dose terms, blockers and server-ranked prices.
    terms = dose_terms(concept, "once_daily", 30, dose_amount="2.50", dose_unit="mg")
    dose = client.order_selection.resolve_dose(body=terms).data
    quantity = client.order_selection.resolve_quantity(entry, body=quantity_terms(30, "tablet"))
    totals = [(row.get("pricing") or {}).get("total_cents") for row in quantity.data["candidates"]]
    # @uniscript end
    return dose["blockers"], totals


def track(client, submission):
    # @uniscript orders.track | Follow a submitted order or poll a held draft at most five times.
    try:
        order = client.track_order(submission, max_polls=5, interval=2)
    except TimeoutError:
        return submission.data["order_draft"]["uuid"]
    # @uniscript end
    return order.data


def verify(raw, headers, endpoint_secret):
    # @uniscript webhooks.verify | Authenticate the original bytes before decoding JSON.
    if not verify_webhook(raw, headers, endpoint_secret):
        raise ValueError("Invalid delivery")
    event = json.loads(raw)
    # @uniscript end
    return event


def route(event, handlers, fallback):
    # @uniscript webhooks.unknown | Retain unrecognized payloads and route unknown versions to fallback.
    handler = handlers.get((event.get("event_type"), event.get("contract_version")), fallback)
    handler(event)
    # @uniscript end
