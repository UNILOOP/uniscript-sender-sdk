"""Individual requests using synthetic values. Call one function at a time."""


def oauth_revoke(client):
    # @uniscript oauth.revoke | Disconnect an OAuth installation.
    response = client.oauth.revoke(
        body={'connection_id': '00000000-0000-4000-8000-000000000001'},
    )
    # @uniscript end
    return response


def oauth_token(client):
    # @uniscript oauth.token | Exchange an authorization code.
    response = client.oauth.token(
        body={
            'code': 'demo-code',
            'code_verifier': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
            'redirect_uri': 'https://client.example.test/callback',
            'grant_type': 'authorization_code',
        },
    )
    # @uniscript end
    return response


def sender_registrations_create(client):
    # @uniscript sender-registrations.store | Register a sender organization.
    response = client.sender_registrations.create(
        body={
            'organization_name': 'Fixture',
            'legal_name': 'Fixture',
            'admin_name': 'Demo Admin',
            'admin_email': 'admin@example.test',
            'sender_type': 'clinic',
            'legal_contact_name': 'Demo Contact',
            'legal_contact_email': 'legal@example.test',
            'npi': '1234567893',
        },
    )
    # @uniscript end
    return response


def auth_test(client):
    # @uniscript v1.auth.test | Test signed credentials.
    response = client.auth.test()
    # @uniscript end
    return response


def controlled_substance_create_attestation_gate(client):
    # @uniscript v1.controlled-substance.attestation-gate.store | Check controlled substance attestation.
    response = client.controlled_substance.create_attestation_gate(
        body={
            'order_correlation_id': 'demo-001',
            'controlled_substance': True,
            'no_phi_attestation': True,
            'no_raw_epcs_signature_attestation': True,
            'no_identity_factor_secret_attestation': True,
            'no_raw_pdmp_results_attestation': True,
        },
    )
    # @uniscript end
    return response


def drugs_list_alternatives(client):
    # @uniscript v1.drugs.alternatives.index | List drug alternatives.
    response = client.drugs.list_alternatives(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def drugs_list_availability(client):
    # @uniscript v1.drugs.availability.index | Check drug availability.
    response = client.drugs.list_availability(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def drugs_search(client):
    # @uniscript v1.drugs.search | Search drugs.
    response = client.drugs.search(
        query={'q': 'example'},
    )
    # @uniscript end
    return response


def erx_create_inbound(client):
    # @uniscript v1.erx.inbound.store | Submit an inbound eRx envelope.
    response = client.erx.create_inbound(
        body={
            'version_label': '2017071',
            'transaction_key': 'new_rx',
            'message_correlation_id': 'demo-001',
            'idempotency_key': 'demo-001',
            'payload_reference_present': True,
            'no_phi_attestation': True,
            'no_licensed_content_attestation': True,
        },
    )
    # @uniscript end
    return response


def erx_retrieve_message(client):
    # @uniscript v1.erx.messages.show | Read eRx message status.
    response = client.erx.retrieve_message(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def erx_create_message(client):
    # @uniscript v1.erx.messages.store | Submit an eRx message.
    response = client.erx.create_message(
        body={
            'script_version': '2017071',
            'transaction_type': 'new_rx',
            'message_correlation_id': 'demo-001',
            'payload_reference': 'opaque_demo',
            'canonical_order': {
                'external_order_id': 'demo-001',
                'order_kind': 'new',
                'pharmacy': {'identifier_type': 'ncpdp', 'identifier_value': '1234567'},
                'medication_lines': [
                    {
                        'line_number': 1,
                        'concept_present': True,
                        'quantity_present': True,
                    },
                ],
            },
        },
    )
    # @uniscript end
    return response


def erx_retrieve_pharmacy_capabilities(client):
    # @uniscript v1.erx.pharmacies.capabilities.show | Read eRx pharmacy capabilities.
    response = client.erx.retrieve_pharmacy_capabilities(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def erx_retrieve_pharmacy_routing_profile(client):
    # @uniscript v1.erx.pharmacies.routing-profile.show | Read the eRx routing profile.
    response = client.erx.retrieve_pharmacy_routing_profile(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def erx_retrieve_transaction(client):
    # @uniscript v1.erx.transactions.show | Read transaction status.
    response = client.erx.retrieve_transaction(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def fulfillment_requests_accept_quote(client):
    # @uniscript v1.fulfillment-requests.accept-quote | Accept a fulfillment quote.
    response = client.fulfillment_requests.accept_quote(
        '00000000-0000-4000-8000-000000000001',
        body={
            'expected_version': 1,
            'quote_id': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
            'confirmed': True,
        },
    )
    # @uniscript end
    return response


def fulfillment_requests_cancel(client):
    # @uniscript v1.fulfillment-requests.cancel | Cancel a fulfillment request.
    response = client.fulfillment_requests.cancel(
        '00000000-0000-4000-8000-000000000001',
        body={'expected_version': 1},
    )
    # @uniscript end
    return response


def fulfillment_requests_evidence(client):
    # @uniscript v1.fulfillment-requests.evidence | Download evidence.
    response = client.fulfillment_requests.evidence(
        '00000000-0000-4000-8000-000000000001',
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def fulfillment_requests_list(client):
    # @uniscript v1.fulfillment-requests.index | List fulfillment requests.
    response = client.fulfillment_requests.list()
    # @uniscript end
    return response


def fulfillment_requests_preview(client):
    # @uniscript v1.fulfillment-requests.preview | Preview fulfillment options.
    response = client.fulfillment_requests.preview(
        body={
            'source_order_uuid': '00000000-0000-4000-8000-000000000001',
            'type': 'refill',
            'items': [
                {
                    'order_medication_uuid': '00000000-0000-4000-8000-000000000001',
                    'quantity': '30',
                    'unit': 'tablet',
                },
            ],
        },
    )
    # @uniscript end
    return response


def fulfillment_requests_reroute(client):
    # @uniscript v1.fulfillment-requests.reroute | Reroute a fulfillment request.
    response = client.fulfillment_requests.reroute(
        '00000000-0000-4000-8000-000000000001',
        body={
            'expected_version': 1,
            'pharmacy_location_uuid': '00000000-0000-4000-8000-000000000001',
        },
    )
    # @uniscript end
    return response


def fulfillment_requests_retrieve(client):
    # @uniscript v1.fulfillment-requests.show | Read a fulfillment request.
    response = client.fulfillment_requests.retrieve(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def fulfillment_requests_create(client):
    # @uniscript v1.fulfillment-requests.store | Create a fulfillment request.
    response = client.fulfillment_requests.create(
        body={
            'source_order_uuid': '00000000-0000-4000-8000-000000000001',
            'type': 'refill',
            'items': [
                {
                    'order_medication_uuid': '00000000-0000-4000-8000-000000000001',
                    'quantity': '30',
                    'unit': 'tablet',
                },
            ],
            'external_request_id': 'fixture-refill',
        },
        idempotency_key='demo-fulfillment-requests.store',
    )
    # @uniscript end
    return response


def fulfillment_requests_update_evidence(client):
    # @uniscript v1.fulfillment-requests.update-evidence | Update evidence.
    response = client.fulfillment_requests.update_evidence(
        '00000000-0000-4000-8000-000000000001',
        body={
            'expected_version': 1,
            'remove_uuids': ['00000000-0000-4000-8000-000000000002'],
        },
    )
    # @uniscript end
    return response


def integrations_update_uniemr_webhook(client):
    # @uniscript v1.integrations.uniemr.webhook.update | Configure the UniEMR webhook.
    response = client.integrations.update_uniemr_webhook(
        body={'url': 'https://receiver.example.test/hooks'},
    )
    # @uniscript end
    return response


def order_drafts_list(client):
    # @uniscript v1.order-drafts.index | Find drafts by external order ID.
    response = client.order_drafts.list(
        query={'external_order_id': 'demo-001'},
    )
    # @uniscript end
    return response


def order_drafts_retrieve(client):
    # @uniscript v1.order-drafts.show | Read draft and patient choice.
    response = client.order_drafts.retrieve(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def order_selection_preview_dose(client):
    # @uniscript v1.order-selection.dose-resolution.show.get | Preview dose by query.
    response = client.order_selection.preview_dose(
        query={
            'drug_concept_uuid': '00000000-0000-4000-8000-000000000001',
            'dose_amount': '2.5',
            'dose_unit': 'mg',
            'frequency': 'once_daily',
            'days_supply': 30,
        },
    )
    # @uniscript end
    return response


def order_selection_resolve_dose(client):
    # @uniscript v1.order-selection.dose-resolution.show.post | Preview dose by JSON.
    response = client.order_selection.resolve_dose(
        body={
            'drug_concept_uuid': '00000000-0000-4000-8000-000000000001',
            'dose_amount': '2.5',
            'dose_unit': 'mg',
            'frequency': 'once_daily',
            'days_supply': 30,
        },
    )
    # @uniscript end
    return response


def order_selection_list_drug_fulfillment_options(client):
    # @uniscript v1.order-selection.drugs.fulfillment-options.index | List fulfillment options by drug.
    response = client.order_selection.list_drug_fulfillment_options(
        'concept',
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def order_selection_search_drugs(client):
    # @uniscript v1.order-selection.drugs.search | Find orderable drugs.
    response = client.order_selection.search_drugs(
        query={'q': 'example'},
    )
    # @uniscript end
    return response


def order_selection_list_offering_catalogs(client):
    # @uniscript v1.order-selection.offering-catalogs.index | Browse offering catalogs.
    response = client.order_selection.list_offering_catalogs()
    # @uniscript end
    return response


def order_selection_preview_quantity(client):
    # @uniscript v1.order-selection.offering-entries.resolution.show.get | Resolve an offering by query.
    response = client.order_selection.preview_quantity(
        '00000000-0000-4000-8000-000000000001',
        query={'quantity': 30},
    )
    # @uniscript end
    return response


def order_selection_resolve_quantity(client):
    # @uniscript v1.order-selection.offering-entries.resolution.show.post | Resolve an offering by JSON.
    response = client.order_selection.resolve_quantity(
        '00000000-0000-4000-8000-000000000001',
        body={'quantity': 30, 'unit': 'tablet'},
    )
    # @uniscript end
    return response


def order_selection_retrieve_offering_resolution_settings(client):
    # @uniscript v1.order-selection.offering-resolution-settings.show | Read the default routing strategy.
    response = client.order_selection.retrieve_offering_resolution_settings()
    # @uniscript end
    return response


def order_selection_update_offering_resolution_settings(client):
    # @uniscript v1.order-selection.offering-resolution-settings.update | Change the default routing strategy.
    response = client.order_selection.update_offering_resolution_settings(
        body={
            'default_api_offering_resolution_strategy': 'lowest_price',
        },
    )
    # @uniscript end
    return response


def order_selection_list_location_catalog(client):
    # @uniscript v1.order-selection.pharmacy-locations.catalog.index | Browse a location catalog.
    response = client.order_selection.list_location_catalog(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def order_selection_list_pharmacy_locations(client):
    # @uniscript v1.order-selection.pharmacy-locations.index | Find selectable pharmacy locations.
    response = client.order_selection.list_pharmacy_locations()
    # @uniscript end
    return response


def orders_list_amendments(client):
    # @uniscript v1.orders.amendments.index | List amendments.
    response = client.orders.list_amendments(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def orders_create_amendment(client):
    # @uniscript v1.orders.amendments.store | Submit an amendment.
    response = client.orders.create_amendment(
        '00000000-0000-4000-8000-000000000001',
        body={'reason_code': 'correction'},
    )
    # @uniscript end
    return response


def orders_delete_attachment(client):
    # @uniscript v1.orders.attachments.destroy | Remove an attachment.
    response = client.orders.delete_attachment(
        '00000000-0000-4000-8000-000000000001',
        '00000000-0000-4000-8000-000000000001',
        query={'reason_code': 'correction'},
    )
    # @uniscript end
    return response


def orders_expire_attachment_access(client):
    # @uniscript v1.orders.attachments.expire-access | Expire attachment access.
    response = client.orders.expire_attachment_access(
        '00000000-0000-4000-8000-000000000001',
        '00000000-0000-4000-8000-000000000001',
        body={'reason_code': 'access_expired'},
    )
    # @uniscript end
    return response


def orders_replace_attachment(client):
    # @uniscript v1.orders.attachments.replace | Replace an attachment.
    response = client.orders.replace_attachment(
        '00000000-0000-4000-8000-000000000001',
        '00000000-0000-4000-8000-000000000001',
        body={
            'type': 'clinical_note',
            'secure_reference': 'attachment-upload:demo-001',
            'reason_code': 'correction',
        },
    )
    # @uniscript end
    return response


def orders_create_attachment(client):
    # @uniscript v1.orders.attachments.store | Add an attachment.
    response = client.orders.create_attachment(
        '00000000-0000-4000-8000-000000000001',
        body={
            'type': 'clinical_note',
            'secure_reference': 'attachment-upload:demo-001',
        },
    )
    # @uniscript end
    return response


def orders_cancel(client):
    # @uniscript v1.orders.cancel | Cancel an order.
    response = client.orders.cancel(
        '00000000-0000-4000-8000-000000000001',
        body={'reason': 'Synthetic cancellation'},
    )
    # @uniscript end
    return response


def orders_expire_document_reference(client):
    # @uniscript v1.orders.document-references.expire | Expire a document reference.
    response = client.orders.expire_document_reference(
        '00000000-0000-4000-8000-000000000001',
        '00000000-0000-4000-8000-000000000001',
        body={'reason_code': 'access_expired'},
    )
    # @uniscript end
    return response


def orders_list_document_references(client):
    # @uniscript v1.orders.document-references.index | List document references.
    response = client.orders.list_document_references(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def orders_create_document_reference(client):
    # @uniscript v1.orders.document-references.store | Add a document reference.
    response = client.orders.create_document_reference(
        '00000000-0000-4000-8000-000000000001',
        body={
            'source_system': 'sender_mapped',
            'mapped_document_type': 'clinical_note',
            'document_format': 'pdf',
            'content_fingerprint': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
        },
    )
    # @uniscript end
    return response


def orders_fulfillment(client):
    # @uniscript v1.orders.fulfillment | Read fulfillment details.
    response = client.orders.fulfillment(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def orders_fulfillment_eligibility(client):
    # @uniscript v1.orders.fulfillment-eligibility | Check fulfillment eligibility.
    response = client.orders.fulfillment_eligibility(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def orders_list(client):
    # @uniscript v1.orders.index | List orders.
    response = client.orders.list()
    # @uniscript end
    return response


def orders_update_prescription_schedule(client):
    # @uniscript v1.orders.prescription-schedule.update | Amend a prescription schedule.
    response = client.orders.update_prescription_schedule(
        '00000000-0000-4000-8000-000000000001',
        body={
            'amendment_id': '00000000-0000-4000-8000-000000000001',
            'expected_revision': 1,
            'starts_on': '2030-01-01',
        },
    )
    # @uniscript end
    return response


def orders_reroute(client):
    # @uniscript v1.orders.reroute | Reroute an order.
    response = client.orders.reroute(
        '00000000-0000-4000-8000-000000000001',
        body={
            'expected_route_version': 1,
            'target_pharmacy': {
                'identifier_type': 'uniscript_uuid',
                'identifier': '00000000-0000-4000-8000-000000000002',
            },
        },
    )
    # @uniscript end
    return response


def orders_list_reroutes(client):
    # @uniscript v1.orders.reroutes.index | List reroutes.
    response = client.orders.list_reroutes(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def orders_retrieve(client):
    # @uniscript v1.orders.show | Read an order.
    response = client.orders.retrieve(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def orders_create(client):
    # @uniscript v1.orders.store | Submit an order.
    response = client.orders.create(
        body={
            'external_order_id': 'demo-001',
            'patient': {
                'external_id': 'demo-patient',
                'given_name': 'Example',
                'family_name': 'Fixture',
                'date_of_birth': '1980-01-01',
                'address': {
                    'line1': '1 Example Way',
                    'city': 'Demo',
                    'state': 'CA',
                    'postal_code': '90001',
                },
            },
            'prescriber': {'name': 'Demo Provider', 'npi': '1234567893'},
            'medications': [
                {
                    'requested_name': 'Example item',
                    'offering_catalog_entry_uuid': '00000000-0000-4000-8000-000000000001',
                    'quantity': 30,
                    'unit': 'tablet',
                    'days_supply': 30,
                    'directions': 'Synthetic example only',
                    'line_number': 1,
                    'refills': 0,
                },
            ],
            'order_kind': 'new',
            'clinical_safety': {'allergy_status': 'no_known'},
        },
        idempotency_key='demo-orders.store',
    )
    # @uniscript end
    return response


def pharmacies_list_capabilities(client):
    # @uniscript v1.pharmacies.capabilities.index | List pharmacy capabilities.
    response = client.pharmacies.list_capabilities(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def pharmacies_list(client):
    # @uniscript v1.pharmacies.index | List pharmacies.
    response = client.pharmacies.list()
    # @uniscript end
    return response


def pharmacies_retrieve(client):
    # @uniscript v1.pharmacies.show | Look up a pharmacy.
    response = client.pharmacies.retrieve(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def sender_search_pharmacy_catalog(client):
    # @uniscript v1.sender.pharmacy-catalog.search | Search the sender pharmacy catalog.
    response = client.sender.search_pharmacy_catalog(
        query={'q': 'example'},
    )
    # @uniscript end
    return response


def webhook_deliveries_replay(client):
    # @uniscript v1.webhook-deliveries.replay | Replay a delivery.
    response = client.webhook_deliveries.replay(
        '00000000-0000-4000-8000-000000000001',
        body={'reason': 'Fixture replay'},
    )
    # @uniscript end
    return response


def webhook_endpoints_deliveries(client):
    # @uniscript v1.webhook-endpoints.deliveries | List endpoint deliveries.
    response = client.webhook_endpoints.deliveries(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def webhook_endpoints_delete(client):
    # @uniscript v1.webhook-endpoints.destroy | Delete an endpoint.
    response = client.webhook_endpoints.delete(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def webhook_endpoints_disable(client):
    # @uniscript v1.webhook-endpoints.disable | Disable an endpoint.
    response = client.webhook_endpoints.disable(
        '00000000-0000-4000-8000-000000000001',
        body={},
    )
    # @uniscript end
    return response


def webhook_endpoints_enable(client):
    # @uniscript v1.webhook-endpoints.enable | Enable an endpoint.
    response = client.webhook_endpoints.enable(
        '00000000-0000-4000-8000-000000000001',
        body={},
    )
    # @uniscript end
    return response


def webhook_endpoints_health(client):
    # @uniscript v1.webhook-endpoints.health | Check endpoint health.
    response = client.webhook_endpoints.health(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def webhook_endpoints_list(client):
    # @uniscript v1.webhook-endpoints.index | List webhook endpoints.
    response = client.webhook_endpoints.list()
    # @uniscript end
    return response


def webhook_endpoints_rotate_secret(client):
    # @uniscript v1.webhook-endpoints.rotate-secret | Rotate the signing secret.
    response = client.webhook_endpoints.rotate_secret(
        '00000000-0000-4000-8000-000000000001',
        body={},
    )
    # @uniscript end
    return response


def webhook_endpoints_retrieve(client):
    # @uniscript v1.webhook-endpoints.show | Read a webhook endpoint.
    response = client.webhook_endpoints.retrieve(
        '00000000-0000-4000-8000-000000000001',
    )
    # @uniscript end
    return response


def webhook_endpoints_create(client):
    # @uniscript v1.webhook-endpoints.store | Register a webhook endpoint.
    response = client.webhook_endpoints.create(
        body={
            'external_id': 'demo',
            'url': 'https://receiver.example.test/hooks',
            'subscriptions': ['order.fulfillment.updated'],
        },
    )
    # @uniscript end
    return response


def webhook_endpoints_subscriptions(client):
    # @uniscript v1.webhook-endpoints.subscriptions | Replace event subscriptions.
    response = client.webhook_endpoints.subscriptions(
        '00000000-0000-4000-8000-000000000001',
        body={'subscriptions': ['order.fulfillment.updated']},
    )
    # @uniscript end
    return response


def webhook_endpoints_test(client):
    # @uniscript v1.webhook-endpoints.test | Send a test event.
    response = client.webhook_endpoints.test(
        '00000000-0000-4000-8000-000000000001',
        body={},
    )
    # @uniscript end
    return response


def webhook_endpoints_update(client):
    # @uniscript v1.webhook-endpoints.update | Edit a webhook endpoint.
    response = client.webhook_endpoints.update(
        '00000000-0000-4000-8000-000000000001',
        body={'name': 'Updated fixture'},
    )
    # @uniscript end
    return response


def webhook_events_list(client):
    # @uniscript v1.webhook-events.index | List available webhook events.
    response = client.webhook_events.list()
    # @uniscript end
    return response
