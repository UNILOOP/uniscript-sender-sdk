require "uniscript"

# Pass a configured client to one of these methods to run its synthetic example.
module Operations
  module_function

  def oauth_revoke(client)
    # @uniscript oauth.revoke | Disconnect an OAuth installation using synthetic inputs.
    client.oauth.revoke(body: { connection_id: "00000000-0000-4000-8000-000000000001" })
    # @uniscript end
  end

  def oauth_token(client)
    # @uniscript oauth.token | Exchange an authorization code using synthetic inputs.
    client.oauth.token(
      body: {
        code: "demo-code",
        code_verifier: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        redirect_uri: "https://client.example.test/callback",
        grant_type: "authorization_code"
      }
    )
    # @uniscript end
  end

  def sender_registrations_store(client)
    # @uniscript sender-registrations.store | Register a sender organization using synthetic inputs.
    client.sender_registrations.create(
      body: {
        organization_name: "Fixture",
        legal_name: "Fixture",
        admin_name: "Demo Admin",
        admin_email: "admin@example.test",
        sender_type: "clinic",
        legal_contact_name: "Demo Contact",
        legal_contact_email: "legal@example.test",
        npi: "1234567893"
      }
    )
    # @uniscript end
  end

  def v1_auth_test(client)
    # @uniscript v1.auth.test | Test signed credentials using synthetic inputs.
    client.auth.test
    # @uniscript end
  end

  def v1_controlled_substance_attestation_gate_store(client)
    # @uniscript v1.controlled-substance.attestation-gate.store | Check controlled substance attestation using synthetic inputs.
    client.controlled_substance.attest(body: {
        order_correlation_id: "demo-001",
        controlled_substance: true,
        no_phi_attestation: true,
        no_raw_epcs_signature_attestation: true,
        no_identity_factor_secret_attestation: true,
        no_raw_pdmp_results_attestation: true
      })
    # @uniscript end
  end

  def v1_drugs_alternatives_index(client)
    # @uniscript v1.drugs.alternatives.index | List drug alternatives using synthetic inputs.
    client.drugs.list_alternatives("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_drugs_availability_index(client)
    # @uniscript v1.drugs.availability.index | Check drug availability using synthetic inputs.
    client.drugs.list_availability("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_drugs_search(client)
    # @uniscript v1.drugs.search | Search drugs using synthetic inputs.
    client.drugs.search(query: { q: "example" })
    # @uniscript end
  end

  def v1_erx_inbound_store(client)
    # @uniscript v1.erx.inbound.store | Submit an inbound eRx envelope using synthetic inputs.
    client.erx.create_inbound(
      body: {
        version_label: "2017071",
        transaction_key: "new_rx",
        message_correlation_id: "demo-001",
        idempotency_key: "demo-001",
        payload_reference_present: true,
        no_phi_attestation: true,
        no_licensed_content_attestation: true
      }
    )
    # @uniscript end
  end

  def v1_erx_messages_show(client)
    # @uniscript v1.erx.messages.show | Read eRx message status using synthetic inputs.
    client.erx.retrieve_message("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_erx_messages_store(client)
    # @uniscript v1.erx.messages.store | Submit an eRx message using synthetic inputs.
    client.erx.create_message(
      body: {
        script_version: "2017071",
        transaction_type: "new_rx",
        message_correlation_id: "demo-001",
        payload_reference: "opaque_demo",
        canonical_order: {
          external_order_id: "demo-001",
          order_kind: "new",
          pharmacy: {
            identifier_type: "ncpdp",
            identifier_value: "1234567"
          },
          medication_lines: [{
            line_number: 1,
            concept_present: true,
            quantity_present: true
          }]
        }
      }
    )
    # @uniscript end
  end

  def v1_erx_pharmacies_capabilities_show(client)
    # @uniscript v1.erx.pharmacies.capabilities.show | Read eRx pharmacy capabilities using synthetic inputs.
    client.erx.pharmacy_capabilities("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_erx_pharmacies_routing_profile_show(client)
    # @uniscript v1.erx.pharmacies.routing-profile.show | Read the eRx routing profile using synthetic inputs.
    client.erx.pharmacy_routing_profile("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_erx_transactions_show(client)
    # @uniscript v1.erx.transactions.show | Read transaction status using synthetic inputs.
    client.erx.retrieve_transaction("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_fulfillment_requests_accept_quote(client)
    # @uniscript v1.fulfillment-requests.accept-quote | Accept a fulfillment quote using synthetic inputs.
    client.fulfillment_requests.accept_quote(
      "00000000-0000-4000-8000-000000000001",
      body: {
        expected_version: 1,
        quote_id: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        confirmed: true
      }
    )
    # @uniscript end
  end

  def v1_fulfillment_requests_cancel(client)
    # @uniscript v1.fulfillment-requests.cancel | Cancel a fulfillment request using synthetic inputs.
    client.fulfillment_requests.cancel(
      "00000000-0000-4000-8000-000000000001",
      body: { expected_version: 1 }
    )
    # @uniscript end
  end

  def v1_fulfillment_requests_evidence(client)
    # @uniscript v1.fulfillment-requests.evidence | Download evidence using synthetic inputs.
    client.fulfillment_requests.evidence(
      "00000000-0000-4000-8000-000000000001",
      "00000000-0000-4000-8000-000000000001"
    )
    # @uniscript end
  end

  def v1_fulfillment_requests_index(client)
    # @uniscript v1.fulfillment-requests.index | List fulfillment requests using synthetic inputs.
    client.fulfillment_requests.list
    # @uniscript end
  end

  def v1_fulfillment_requests_preview(client)
    # @uniscript v1.fulfillment-requests.preview | Preview fulfillment options using synthetic inputs.
    client.fulfillment_requests.preview(
      body: {
        source_order_uuid: "00000000-0000-4000-8000-000000000001",
        type: "refill",
        items: [{
          order_medication_uuid: "00000000-0000-4000-8000-000000000001",
          quantity: "30",
          unit: "tablet"
        }]
      }
    )
    # @uniscript end
  end

  def v1_fulfillment_requests_reroute(client)
    # @uniscript v1.fulfillment-requests.reroute | Reroute a fulfillment request using synthetic inputs.
    client.fulfillment_requests.reroute(
      "00000000-0000-4000-8000-000000000001",
      body: {
        expected_version: 1,
        pharmacy_location_uuid: "00000000-0000-4000-8000-000000000001"
      }
    )
    # @uniscript end
  end

  def v1_fulfillment_requests_show(client)
    # @uniscript v1.fulfillment-requests.show | Read a fulfillment request using synthetic inputs.
    client.fulfillment_requests.retrieve("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_fulfillment_requests_store(client)
    # @uniscript v1.fulfillment-requests.store | Create a fulfillment request using synthetic inputs.
    client.fulfillment_requests.create(
      body: {
        source_order_uuid: "00000000-0000-4000-8000-000000000001",
        type: "refill",
        items: [{
          order_medication_uuid: "00000000-0000-4000-8000-000000000001",
          quantity: "30",
          unit: "tablet"
        }],
        external_request_id: "fixture-refill"
      },
      idempotency_key: "demo-fulfillment-requests.store"
    )
    # @uniscript end
  end

  def v1_fulfillment_requests_update_evidence(client)
    # @uniscript v1.fulfillment-requests.update-evidence | Update evidence using synthetic inputs.
    client.fulfillment_requests.update_evidence(
      "00000000-0000-4000-8000-000000000001",
      body: {
        expected_version: 1,
        remove_uuids: ["00000000-0000-4000-8000-000000000002"]
      }
    )
    # @uniscript end
  end

  def v1_integrations_uniemr_webhook_update(client)
    # @uniscript v1.integrations.uniemr.webhook.update | Configure the UniEMR webhook using synthetic inputs.
    client.integrations.update_uniemr_webhook(
      body: { url: "https://receiver.example.test/hooks" }
    )
    # @uniscript end
  end

  def v1_order_drafts_index(client)
    # @uniscript v1.order-drafts.index | Find drafts by external order ID using synthetic inputs.
    client.order_drafts.list(query: { external_order_id: "demo-001" })
    # @uniscript end
  end

  def v1_order_drafts_show(client)
    # @uniscript v1.order-drafts.show | Read draft and patient choice using synthetic inputs.
    client.order_drafts.retrieve("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_order_selection_dose_resolution_show_get(client)
    # @uniscript v1.order-selection.dose-resolution.show.get | Preview dose by query using synthetic inputs.
    client.order_selection.preview_dose(
      query: {
        drug_concept_uuid: "00000000-0000-4000-8000-000000000001",
        dose_amount: "2.5",
        dose_unit: "mg",
        frequency: "once_daily",
        days_supply: 30
      }
    )
    # @uniscript end
  end

  def v1_order_selection_dose_resolution_show_post(client)
    # @uniscript v1.order-selection.dose-resolution.show.post | Preview dose by JSON using synthetic inputs.
    client.order_selection.resolve_dose(
      body: {
        drug_concept_uuid: "00000000-0000-4000-8000-000000000001",
        dose_amount: "2.5",
        dose_unit: "mg",
        frequency: "once_daily",
        days_supply: 30
      }
    )
    # @uniscript end
  end

  def v1_order_selection_drugs_fulfillment_options_index(client)
    # @uniscript v1.order-selection.drugs.fulfillment-options.index | List fulfillment options by drug using synthetic inputs.
    client.order_selection.fulfillment_options("concept", "00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_order_selection_drugs_search(client)
    # @uniscript v1.order-selection.drugs.search | Find orderable drugs using synthetic inputs.
    client.order_selection.search_drugs(query: { q: "example" })
    # @uniscript end
  end

  def v1_order_selection_offering_catalogs_index(client)
    # @uniscript v1.order-selection.offering-catalogs.index | Browse offering catalogs using synthetic inputs.
    client.order_selection.list_offering_catalogs
    # @uniscript end
  end

  def v1_order_selection_offering_entries_resolution_show_get(client)
    # @uniscript v1.order-selection.offering-entries.resolution.show.get | Resolve an offering by query using synthetic inputs.
    client.order_selection.preview_offering(
      "00000000-0000-4000-8000-000000000001",
      query: { quantity: 30 }
    )
    # @uniscript end
  end

  def v1_order_selection_offering_entries_resolution_show_post(client)
    # @uniscript v1.order-selection.offering-entries.resolution.show.post | Resolve an offering by JSON using synthetic inputs.
    client.order_selection.resolve_offering(
      "00000000-0000-4000-8000-000000000001",
      body: { quantity: 30, unit: "tablet" }
    )
    # @uniscript end
  end

  def v1_order_selection_offering_resolution_settings_show(client)
    # @uniscript v1.order-selection.offering-resolution-settings.show | Read the default routing strategy using synthetic inputs.
    client.order_selection.offering_resolution_settings
    # @uniscript end
  end

  def v1_order_selection_offering_resolution_settings_update(client)
    # @uniscript v1.order-selection.offering-resolution-settings.update | Change the default routing strategy using synthetic inputs.
    client.order_selection.update_offering_resolution_settings(
      body: { default_api_offering_resolution_strategy: "lowest_price" }
    )
    # @uniscript end
  end

  def v1_order_selection_pharmacy_locations_catalog_index(client)
    # @uniscript v1.order-selection.pharmacy-locations.catalog.index | Browse a location catalog using synthetic inputs.
    client.order_selection.location_catalog("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_order_selection_pharmacy_locations_index(client)
    # @uniscript v1.order-selection.pharmacy-locations.index | Find selectable pharmacy locations using synthetic inputs.
    client.order_selection.list_pharmacy_locations
    # @uniscript end
  end

  def v1_orders_amendments_index(client)
    # @uniscript v1.orders.amendments.index | List amendments using synthetic inputs.
    client.orders.list_amendments("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_orders_amendments_store(client)
    # @uniscript v1.orders.amendments.store | Submit an amendment using synthetic inputs.
    client.orders.create_amendment(
      "00000000-0000-4000-8000-000000000001",
      body: { reason_code: "correction" }
    )
    # @uniscript end
  end

  def v1_orders_attachments_destroy(client)
    # @uniscript v1.orders.attachments.destroy | Remove an attachment using synthetic inputs.
    client.orders.delete_attachment(
      "00000000-0000-4000-8000-000000000001",
      "00000000-0000-4000-8000-000000000001",
      query: { reason_code: "correction" }
    )
    # @uniscript end
  end

  def v1_orders_attachments_expire_access(client)
    # @uniscript v1.orders.attachments.expire-access | Expire attachment access using synthetic inputs.
    client.orders.expire_attachment_access(
      "00000000-0000-4000-8000-000000000001",
      "00000000-0000-4000-8000-000000000001",
      body: { reason_code: "access_expired" }
    )
    # @uniscript end
  end

  def v1_orders_attachments_replace(client)
    # @uniscript v1.orders.attachments.replace | Replace an attachment using synthetic inputs.
    client.orders.replace_attachment(
      "00000000-0000-4000-8000-000000000001",
      "00000000-0000-4000-8000-000000000001",
      body: {
        type: "clinical_note",
        secure_reference: "attachment-upload:demo-001",
        reason_code: "correction"
      }
    )
    # @uniscript end
  end

  def v1_orders_attachments_store(client)
    # @uniscript v1.orders.attachments.store | Add an attachment using synthetic inputs.
    client.orders.create_attachment(
      "00000000-0000-4000-8000-000000000001",
      body: { type: "clinical_note", secure_reference: "attachment-upload:demo-001" }
    )
    # @uniscript end
  end

  def v1_orders_cancel(client)
    # @uniscript v1.orders.cancel | Cancel an order using synthetic inputs.
    client.orders.cancel(
      "00000000-0000-4000-8000-000000000001",
      body: { reason: "Synthetic cancellation" }
    )
    # @uniscript end
  end

  def v1_orders_document_references_expire(client)
    # @uniscript v1.orders.document-references.expire | Expire a document reference using synthetic inputs.
    client.orders.expire_document_reference(
      "00000000-0000-4000-8000-000000000001",
      "00000000-0000-4000-8000-000000000001",
      body: { reason_code: "access_expired" }
    )
    # @uniscript end
  end

  def v1_orders_document_references_index(client)
    # @uniscript v1.orders.document-references.index | List document references using synthetic inputs.
    client.orders.list_document_references("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_orders_document_references_store(client)
    # @uniscript v1.orders.document-references.store | Add a document reference using synthetic inputs.
    client.orders.create_document_reference(
      "00000000-0000-4000-8000-000000000001",
      body: {
        source_system: "sender_mapped",
        mapped_document_type: "clinical_note",
        document_format: "pdf",
        content_fingerprint: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
      }
    )
    # @uniscript end
  end

  def v1_orders_fulfillment(client)
    # @uniscript v1.orders.fulfillment | Read fulfillment details using synthetic inputs.
    client.orders.fulfillment("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_orders_fulfillment_eligibility(client)
    # @uniscript v1.orders.fulfillment-eligibility | Check fulfillment eligibility using synthetic inputs.
    client.orders.fulfillment_eligibility("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_orders_index(client)
    # @uniscript v1.orders.index | List orders using synthetic inputs.
    client.orders.list
    # @uniscript end
  end

  def v1_orders_prescription_schedule_update(client)
    # @uniscript v1.orders.prescription-schedule.update | Amend a prescription schedule using synthetic inputs.
    client.orders.update_prescription_schedule(
      "00000000-0000-4000-8000-000000000001",
      body: {
        amendment_id: "00000000-0000-4000-8000-000000000001",
        expected_revision: 1,
        starts_on: "2030-01-01"
      }
    )
    # @uniscript end
  end

  def v1_orders_reroute(client)
    # @uniscript v1.orders.reroute | Reroute an order using synthetic inputs.
    client.orders.reroute(
      "00000000-0000-4000-8000-000000000001",
      body: {
        expected_route_version: 1,
        target_pharmacy: {
          identifier_type: "uniscript_uuid",
          identifier: "00000000-0000-4000-8000-000000000002"
        }
      }
    )
    # @uniscript end
  end

  def v1_orders_reroutes_index(client)
    # @uniscript v1.orders.reroutes.index | List reroutes using synthetic inputs.
    client.orders.list_reroutes("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_orders_show(client)
    # @uniscript v1.orders.show | Read an order using synthetic inputs.
    client.orders.retrieve("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_orders_store(client)
    # @uniscript v1.orders.store | Submit an order using synthetic inputs.
    client.orders.create(
      body: {
        external_order_id: "demo-001",
        patient: {
          external_id: "demo-patient",
          given_name: "Example",
          family_name: "Fixture",
          date_of_birth: "1980-01-01",
          address: { line1: "1 Example Way", city: "Demo", state: "CA", postal_code: "90001" }
        },
        prescriber: { name: "Demo Provider", npi: "1234567893" },
        medications: [{
          requested_name: "Example item",
          offering_catalog_entry_uuid: "00000000-0000-4000-8000-000000000001",
          quantity: 30,
          unit: "tablet",
          days_supply: 30,
          directions: "Synthetic example only",
          line_number: 1,
          refills: 0
        }],
        order_kind: "new",
        clinical_safety: { allergy_status: "no_known" }
      },
      idempotency_key: "demo-orders.store"
    )
    # @uniscript end
  end

  def v1_pharmacies_capabilities_index(client)
    # @uniscript v1.pharmacies.capabilities.index | List pharmacy capabilities using synthetic inputs.
    client.pharmacies.list_capabilities("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_pharmacies_index(client)
    # @uniscript v1.pharmacies.index | List pharmacies using synthetic inputs.
    client.pharmacies.list
    # @uniscript end
  end

  def v1_pharmacies_show(client)
    # @uniscript v1.pharmacies.show | Look up a pharmacy using synthetic inputs.
    client.pharmacies.retrieve("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_sender_pharmacy_catalog_search(client)
    # @uniscript v1.sender.pharmacy-catalog.search | Search the sender pharmacy catalog using synthetic inputs.
    client.sender.search_pharmacy_catalog(query: { q: "example" })
    # @uniscript end
  end

  def v1_webhook_deliveries_replay(client)
    # @uniscript v1.webhook-deliveries.replay | Replay a delivery using synthetic inputs.
    client.webhook_deliveries.replay(
      "00000000-0000-4000-8000-000000000001",
      body: { reason: "Fixture replay" }
    )
    # @uniscript end
  end

  def v1_webhook_endpoints_deliveries(client)
    # @uniscript v1.webhook-endpoints.deliveries | List endpoint deliveries using synthetic inputs.
    client.webhook_endpoints.deliveries("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_webhook_endpoints_destroy(client)
    # @uniscript v1.webhook-endpoints.destroy | Delete an endpoint using synthetic inputs.
    client.webhook_endpoints.delete("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_webhook_endpoints_disable(client)
    # @uniscript v1.webhook-endpoints.disable | Disable an endpoint using synthetic inputs.
    client.webhook_endpoints.disable("00000000-0000-4000-8000-000000000001", body: {})
    # @uniscript end
  end

  def v1_webhook_endpoints_enable(client)
    # @uniscript v1.webhook-endpoints.enable | Enable an endpoint using synthetic inputs.
    client.webhook_endpoints.enable("00000000-0000-4000-8000-000000000001", body: {})
    # @uniscript end
  end

  def v1_webhook_endpoints_health(client)
    # @uniscript v1.webhook-endpoints.health | Check endpoint health using synthetic inputs.
    client.webhook_endpoints.health("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_webhook_endpoints_index(client)
    # @uniscript v1.webhook-endpoints.index | List webhook endpoints using synthetic inputs.
    client.webhook_endpoints.list
    # @uniscript end
  end

  def v1_webhook_endpoints_rotate_secret(client)
    # @uniscript v1.webhook-endpoints.rotate-secret | Rotate the signing secret using synthetic inputs.
    client.webhook_endpoints.rotate_secret("00000000-0000-4000-8000-000000000001", body: {})
    # @uniscript end
  end

  def v1_webhook_endpoints_show(client)
    # @uniscript v1.webhook-endpoints.show | Read a webhook endpoint using synthetic inputs.
    client.webhook_endpoints.retrieve("00000000-0000-4000-8000-000000000001")
    # @uniscript end
  end

  def v1_webhook_endpoints_store(client)
    # @uniscript v1.webhook-endpoints.store | Register a webhook endpoint using synthetic inputs.
    client.webhook_endpoints.create(
      body: {
        external_id: "demo",
        url: "https://receiver.example.test/hooks",
        subscriptions: ["order.fulfillment.updated"]
      }
    )
    # @uniscript end
  end

  def v1_webhook_endpoints_subscriptions(client)
    # @uniscript v1.webhook-endpoints.subscriptions | Replace event subscriptions using synthetic inputs.
    client.webhook_endpoints.subscriptions(
      "00000000-0000-4000-8000-000000000001",
      body: { subscriptions: ["order.fulfillment.updated"] }
    )
    # @uniscript end
  end

  def v1_webhook_endpoints_test(client)
    # @uniscript v1.webhook-endpoints.test | Send a test event using synthetic inputs.
    client.webhook_endpoints.test("00000000-0000-4000-8000-000000000001", body: {})
    # @uniscript end
  end

  def v1_webhook_endpoints_update(client)
    # @uniscript v1.webhook-endpoints.update | Edit a webhook endpoint using synthetic inputs.
    client.webhook_endpoints.update(
      "00000000-0000-4000-8000-000000000001",
      body: { name: "Updated fixture" }
    )
    # @uniscript end
  end

  def v1_webhook_events_index(client)
    # @uniscript v1.webhook-events.index | List available webhook events using synthetic inputs.
    client.webhook_events.list
    # @uniscript end
  end
end
