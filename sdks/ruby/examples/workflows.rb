require_relative "guides"

module Workflows
  module_function

  def connect(app, pending, state, code)
    # @uniscript flow.connect-and-revoke | Sign a request using an installation grant, then disconnect the demo connection.
    grant = app.oauth.callback(pending, state: state, code: code).body
    installation = app.installation(grant)
    installation.auth.test
    app.oauth.disconnect(grant.fetch("connection_id"))
    # @uniscript end
  end

  def pricing(client)
    # @uniscript flow.catalog-and-pricing | Request the lowest price for this preview without changing the sender default.
    selection = client.order_selection
    catalogs = selection.list_offering_catalogs(query: { include_dose_fulfillment: true })
    entry = catalogs.data.first.fetch("entries").first.fetch("uuid")
    preview = selection.quantity(entry, quantity: 30, unit: "tablet",
                                 offering_resolution_strategy: "lowest_price")
    preview.data.dig("selected_option", "pricing", "total")
    # @uniscript end
  end

  def dose(client, concept)
    # @uniscript flow.dose-and-pharmacy-options | Discover variations before checking one selected variation.
    selection = client.order_selection
    selection.fulfillment_options("concept", concept)
    terms = { drug_concept_uuid: concept, frequency: "once_daily", days_supply: 30 }
    preview = selection.dose(**terms)
    variation = preview.data.fetch("dose_variations").first
    selection.dose(**terms, dose_variation_uuid: variation.fetch("uuid")) if variation
    # @uniscript end
  end

  def submit(client, order, key)
    # @uniscript flow.submit-and-track | Submit the saved payload once and retrieve the resulting order.
    submission = client.orders.create(body: order, idempotency_key: key)
    client.orders.track(submission)
    # @uniscript end
  end

  def patient(client, order, key)
    # @uniscript flow.patient-choice | Use a fresh key for this draft and keep the returned draft ID for resumption.
    draft = order.merge(offering_resolution_strategy: "patient_selects")
    submission = client.orders.create(body: draft, idempotency_key: key)
    draft_id = submission.data.dig("order_draft", "uuid")
    client.orders.wait_for_draft(draft_id, timeout: 15) if draft_id
    # @uniscript end
  end

  def documents(client, order_id, fingerprint)
    # @uniscript flow.documents-and-attachments | Attach a secure upload reference and list mapped documents.
    client.orders.create_attachment(order_id, body: { type: "clinical_note",
                                                     secure_reference: "attachment-upload:demo-001" })
    client.orders.create_document_reference(order_id, body: {
      source_system: "sender_mapped", mapped_document_type: "clinical_note",
      document_format: "pdf", content_fingerprint: fingerprint
    })
    client.orders.list_document_references(order_id)
    # @uniscript end
  end

  def fulfillment(client, order_id, medication_id, key, attachment_id, reshipment_id)
    # @uniscript flow.fulfillment-and-evidence | Preview a refill, submit it with a saved key and download evidence from a separate reshipment.
    requests = client.fulfillment_requests
    refill = { source_order_uuid: order_id, type: "refill", items: [
      { order_medication_uuid: medication_id, quantity: "30", unit: "tablet" }
    ] }
    preview = requests.preview(body: refill)
    return if preview.data["blocker"]

    requests.create(body: refill.merge(external_request_id: "fixture-refill"),
                              idempotency_key: key)
    requests.evidence(reshipment_id, attachment_id).body
    # @uniscript end
  end

  def webhooks(installation)
    # @uniscript flow.webhook-lifecycle | Register a test endpoint, save its one-time secret and check delivery health.
    installation.webhook_events.list
    endpoints = installation.webhook_endpoints
    created = endpoints.create(body: { external_id: "demo", url: "https://receiver.example.test/hooks",
                                       subscriptions: ["order.fulfillment.updated"] })
    yield created.data.fetch("one_time_secret")
    id = created.data.fetch("endpoint").fetch("uuid")
    endpoints.test(id, body: {})
    endpoints.health(id)
    # @uniscript end
  end

  def erx(client, pharmacy_id)
    # @uniscript flow.erx-acceptance | Check pharmacy capabilities before submitting a synthetic message and reading its transaction.
    client.erx.pharmacy_capabilities(pharmacy_id)
    client.erx.pharmacy_routing_profile(pharmacy_id)
    accepted = client.erx.create_message(body: { script_version: "2017071", transaction_type: "new_rx",
                                                 message_correlation_id: "demo-001",
                                                 canonical_order: {
                                                   external_order_id: "demo-001", order_kind: "new",
                                                   pharmacy: { identifier_type: "ncpdp", identifier_value: "1234567" },
                                                   medication_lines: [{ line_number: 1, concept_present: true, quantity_present: true }]
                                                 } })
    client.erx.retrieve_transaction(accepted.data.fetch("references").fetch("transaction_uuid"))
    # @uniscript end
  end

  def reuse(app, pending, state, code)
    # @uniscript flow.oauth-code-reuse | Reject a duplicate callback locally before it can revoke the first grant.
    app.oauth.callback(pending, state: state, code: code)
    begin
      app.oauth.callback(pending, state: state, code: code)
    rescue Uniscript::StateError
      :duplicate_rejected
    end
    # @uniscript end
  end

  def direct(client, registration)
    # @uniscript flow.direct-access | Register once, then use separately provisioned portal credentials for signed calls.
    client.sender_registrations.create(body: registration)
    client.auth.test
    client.pharmacies.list
    # @uniscript end
  end

  def discovery(client, term)
    # @uniscript flow.discovery | Search drugs across supported fulfillment options.
    locations = client.pharmacies.list(query: { fulfillment: %w[shipping pickup] })
    items = client.order_selection.search_drugs(query: { q: term })
    [locations.data, items.data]
    # @uniscript end
  end

  def uniemr(client)
    # @uniscript flow.uniemr | Use an eligible UniEMR credential and store the one-time secret on the server.
    configured = client.integrations.update_uniemr_webhook(body: { url: "https://receiver.example.test/hooks" })
    secret = configured.data.dig("one_time_secret", "plaintext_once")
    yield secret if secret
    # @uniscript end
  end
end
