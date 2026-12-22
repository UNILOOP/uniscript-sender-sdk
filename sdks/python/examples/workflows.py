"""Short end-to-end examples. Use only synthetic inputs on the local fixture."""

from uniscript import AuthenticationError, OAuthError, dose_terms, pages, quantity_terms


def connect(app, pending, callback_query):
    # @uniscript flow.connect-and-revoke | Test the installed credentials and disconnect using the connection ID.
    grant = app.exchange(pending, callback_query).body
    sender = app.for_grant(grant)
    sender.auth.test()
    app.oauth.revoke(body={"connection_id": grant["connection_id"]})
    # @uniscript end
    return sender


def catalog(client, entry):
    # @uniscript flow.catalog-and-pricing | Browse catalogs and inspect the price of a server-selected option.
    selection = client.order_selection
    catalogs = pages(selection.list_offering_catalogs, query={"include_dose_fulfillment": True})
    first_page = next(catalogs)
    terms = quantity_terms(30, "tablet", offering_resolution_strategy="lowest_price")
    option = selection.resolve_quantity(entry, body=terms).data.get("selected_option")
    price = (option or {}).get("pricing")
    # @uniscript end
    return first_page, price


def dose(client, concept):
    # @uniscript flow.dose-and-pharmacy-options | Request fulfillment options and check dose blockers.
    selection = client.order_selection
    locations = selection.list_drug_fulfillment_options("concept", concept)
    terms = dose_terms(concept, "once_daily", 30, dose_amount="2.5", dose_unit="mg")
    preview = selection.resolve_dose(body=terms).data
    options = preview["options"] if not preview["blockers"] else []
    # @uniscript end
    return locations, options


def submit(client, payload, saved_key):
    # @uniscript flow.submit-and-track | Submit the built order using its saved key and retrieve the resulting order.
    submission = client.orders.create(body=payload, idempotency_key=saved_key)
    order = client.track_order(submission)
    # @uniscript end
    return order


def patient_choice(client, payload, saved_key):
    # @uniscript flow.patient-choice | Read the pending invitation without submitting a second order.
    payload = dict(payload, offering_resolution_strategy="patient_selects")
    submission = client.orders.create(body=payload, idempotency_key=saved_key)
    if submission.data.get("status") == "awaiting_patient_selection":
        draft_id = submission.data["order_draft"]["uuid"]
        invitation = client.order_drafts.retrieve(draft_id).data["patient_selection"]
        return invitation
    # @uniscript end


def documents(client, order):
    # @uniscript flow.documents-and-attachments | Attach a secure upload reference and expire its access.
    attachment = client.orders.create_attachment(order, body={
        "type": "clinical_note", "secure_reference": "attachment-upload:demo-001",
    })
    client.orders.expire_attachment_access(
        order, attachment.data["uuid"], body={"reason_code": "access_expired"},
    )
    references = client.orders.list_document_references(order)
    # @uniscript end
    return references


def fulfillment(client, order, medication, attachment, reshipment):
    # @uniscript flow.fulfillment-and-evidence | Download evidence from an existing reshipment after previewing a separate refill.
    requests = client.fulfillment_requests
    body = {"source_order_uuid": order, "type": "refill", "external_request_id": "demo-refill",
            "items": [{"order_medication_uuid": medication, "quantity": "30", "unit": "tablet"}]}
    preview = requests.preview(body=body)
    if not preview.data.get("blocker"):
        requests.create(body=body, idempotency_key="demo-refill-key")
        evidence = requests.evidence(reshipment, attachment).body
        return evidence
    # @uniscript end


def webhooks(client, save_secret):
    # @uniscript flow.webhook-lifecycle | Discover installation events and store the endpoint secret before testing.
    allowed = {row["event_type"] for row in client.webhook_events.list().data}
    if "order.fulfillment.updated" in allowed:
        endpoints = client.webhook_endpoints
        result = endpoints.create(body={
            "external_id": "demo", "url": "https://receiver.example.test/hooks",
            "subscriptions": ["order.fulfillment.updated"],
        }).data
        endpoint = result["endpoint"]["uuid"]
        if "one_time_secret" in result:
            save_secret(endpoint, result["one_time_secret"])
        endpoints.test(endpoint, body={})
        return endpoints.deliveries(endpoint)
    # @uniscript end


def erx(client):
    # @uniscript flow.erx-acceptance | Submit an eRx envelope and check its processing status.
    message = client.erx.create_message(body={
        "script_version": "2017071", "transaction_type": "new_rx",
        "message_correlation_id": "demo-001",
        "canonical_order": {
            "external_order_id": "demo-001", "order_kind": "new",
            "pharmacy": {"identifier_type": "ncpdp", "identifier_value": "1234567"},
            "medication_lines": [{"line_number": 1, "concept_present": True, "quantity_present": True}],
        },
    })
    status = client.erx.retrieve_message(message.data["message_uuid"])
    # @uniscript end
    return status


def reuse(app, used_payload, installed):
    # @uniscript flow.oauth-code-reuse | Local negative test only. A replayed code can revoke the grant.
    try:
        app.oauth.token(body=used_payload)
    except OAuthError as error:
        if error.code != "invalid_grant":
            raise
        try:
            installed.auth.test()
        except AuthenticationError:
            return "Reconnect with fresh consent"
    # @uniscript end


def direct(client, registration):
    # @uniscript flow.direct-access | Register an organization and test independently provisioned sender credentials.
    client.sender_registrations.create(body=registration)
    result = client.auth.test()
    # @uniscript end
    return result


def discovery(client):
    # @uniscript flow.discovery | Explore shipping and pickup locations and look up an item.
    pharmacies = client.pharmacies.list(query={"fulfillment": ["shipping", "pickup"]})
    capabilities = client.pharmacies.list_capabilities(pharmacies.data[0]["location_uuid"])
    matches = client.drugs.search(query={"q": "example"})
    # @uniscript end
    return capabilities, matches


def provision(client, save_secret):
    # @uniscript flow.uniemr | Save the one-time UniEMR webhook secret for this installation.
    configuration = client.integrations.update_uniemr_webhook(
        body={"url": "https://receiver.example.test/hooks"},
    ).data
    secret = configuration.get("one_time_secret")
    if secret:
        save_secret(configuration["endpoint"]["uuid"], secret["plaintext_once"])
    # @uniscript end
