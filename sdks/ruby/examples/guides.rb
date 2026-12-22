# @uniscript setup | Build and install from sdks/ruby, then configure the service origin.
# gem build uniscript-sender.gemspec
# gem install --local uniscript-sender-0.1.0.gem
require "uniscript"
# @uniscript end

module Guides
  module_function

  def credentials(env = ENV)
    # @uniscript credentials | Read a sandbox signing key from server-side configuration.
    Uniscript::Client.new(origin: env.fetch("UNISCRIPT_ORIGIN"),
                          key_identifier: env.fetch("UNISCRIPT_KEY"),
                          secret: env.fetch("UNISCRIPT_SECRET"), environment: "sandbox")
    # @uniscript end
  end

  def authorize(env = ENV)
    # @uniscript oauth.authorize | Save pending in the initiating server session and redirect to pending.url.
    app = Uniscript::Client.new(origin: env.fetch("UNISCRIPT_ORIGIN"),
                                client_id: env.fetch("UNISCRIPT_CLIENT_ID"),
                                client_secret: env.fetch("UNISCRIPT_CLIENT_SECRET"))
    pending = app.oauth.authorize(redirect_uri: "https://client.example.test/callback",
                                  scopes: %w[auth:test pharmacies:read])
    # @uniscript end
    [app, pending]
  end

  def callback(app, pending, params)
    # @uniscript oauth.callback | Retrieve and delete the pending session entry before this one-time exchange.
    begin
      grant = app.oauth.callback(pending, state: params["state"], code: params["code"],
                                 error: params["error"]).body
      # Persist grant securely with its organization and installation identifiers.
      app.installation(grant)
    rescue Uniscript::ConsentError
      nil
    end
    # @uniscript end
  end

  def signing(client)
    # @uniscript signing | The client signs the final request bytes and creates a fresh nonce for each call.
    client.auth.test.meta["request_id"]
    # @uniscript end
  end

  def pagination(client)
    # @uniscript pagination | Fetch additional pages lazily while retaining filters.
    client.order_selection.list_offering_catalogs(
      query: { per_page: 10, include_dose_fulfillment: true }
    ).auto_paging_each.take(25)
    # @uniscript end
  end

  def errors(client, id)
    # @uniscript errors | Return safe diagnostic fields for a failed lookup.
    begin
      client.orders.retrieve(id).data
    rescue Uniscript::APIError => e
      { status: e.status, request_id: e.request_id, code: e.code, retry_after: e.retry_after }
    end
    # @uniscript end
  end

  def build(client, entry)
    # @uniscript orders.build | Prepare a synthetic order and persist its payload and key together before submission.
    order = client.orders.build(
      external_order_id: "demo-001", order_kind: "new",
      patient: { external_id: "demo-patient", given_name: "Example", family_name: "Fixture",
                 date_of_birth: "1980-01-01", address: { line1: "1 Example Way", city: "Demo",
                                                       state: "CA", postal_code: "90001" } },
      prescriber: { name: "Demo Provider", npi: "1234567893" },
      medications: [{ requested_name: "Example item", offering_catalog_entry_uuid: entry,
                      quantity: 30, unit: "tablet", days_supply: 30, refills: 0,
                      line_number: 1, directions: "Synthetic example only" }],
      clinical_safety: { allergy_status: "no_known" }
    )
    key = SecureRandom.uuid
    # @uniscript end
    [order, key]
  end

  def resolve(client, entry, concept)
    # @uniscript offerings.resolve | Compare server-ranked candidates and dose blockers without recalculating prices.
    selection = client.order_selection
    by_quantity = selection.quantity(entry, quantity: 30, unit: "tablet").data
    by_dose = selection.dose(drug_concept_uuid: concept, frequency: "once_daily",
                             days_supply: 30, dose_amount: "2.5", dose_unit: "mg").data
    [by_quantity["candidates"], by_dose["options"], by_dose["blockers"]]
    # @uniscript end
  end

  def track(client, submission)
    # @uniscript orders.track | Keep the draft ID for a later wait_for_draft call if polling times out.
    begin
      client.orders.track(submission, timeout: 20, interval: 2).data
    rescue Uniscript::DraftPending => e
      { pending: e.draft_id, invitation: e.response.data["patient_selection"] }
    end
    # @uniscript end
  end

  def verify(raw, headers, secret)
    # @uniscript webhooks.verify | Verify original request bytes before decoding and deduplicate before processing.
    return nil unless Uniscript::Webhooks.verify(raw: raw, headers: headers, secret: secret)

    JSON.parse(raw)
    # @uniscript end
  end

  def route(event)
    # @uniscript webhooks.unknown | Keep the complete verified envelope when dispatching unfamiliar deliveries.
    case [event["contract_version"], event["event_type"]]
    when ["2026-06-27", "order.fulfillment.updated"] then [:fulfillment, event]
    else [:unrecognized, event]
    end
    # @uniscript end
  end
end
