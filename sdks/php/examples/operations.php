<?php

declare(strict_types=1);

use Uniscript\Sender\Client;
use Uniscript\Sender\Response;

// Call one example with its own appropriately scoped sandbox client.
return static function (string $operation, Client $client): Response {
    switch ($operation) {
        case 'oauth.revoke':
            // @uniscript oauth.revoke | Disconnect an OAuth installation.
            $response = $client->oauth->revoke(['connection_id' => '00000000-0000-4000-8000-000000000001']);
            // @uniscript end
            return $response;
        case 'oauth.token':
            // @uniscript oauth.token | Exchange an authorization code.
            $response = $client->oauth->token(
                [
                    'code' => 'demo-code',
                    'code_verifier' => 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                    'redirect_uri' => 'https://client.example.test/callback',
                    'grant_type' => 'authorization_code',
                ],
            );
            // @uniscript end
            return $response;
        case 'sender-registrations.store':
            // @uniscript sender-registrations.store | Register a sender organization.
            $response = $client->senderRegistrations->create(
                [
                    'organization_name' => 'Fixture',
                    'legal_name' => 'Fixture',
                    'admin_name' => 'Demo Admin',
                    'admin_email' => 'admin@example.test',
                    'sender_type' => 'clinic',
                    'legal_contact_name' => 'Demo Contact',
                    'legal_contact_email' => 'legal@example.test',
                    'npi' => '1234567893'
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.auth.test':
            // @uniscript v1.auth.test | Test signed credentials.
            $response = $client->auth->test();
            // @uniscript end
            return $response;
        case 'v1.controlled-substance.attestation-gate.store':
            // @uniscript v1.controlled-substance.attestation-gate.store | Check controlled substance attestation.
            $response = $client->controlledSubstance->attest([
                    'order_correlation_id' => 'demo-001',
                    'controlled_substance' => true,
                    'no_phi_attestation' => true,
                    'no_raw_epcs_signature_attestation' => true,
                    'no_identity_factor_secret_attestation' => true,
                    'no_raw_pdmp_results_attestation' => true
                ]);
            // @uniscript end
            return $response;
        case 'v1.drugs.alternatives.index':
            // @uniscript v1.drugs.alternatives.index | List drug alternatives.
            $response = $client->drugs->listAlternatives('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.drugs.availability.index':
            // @uniscript v1.drugs.availability.index | Check drug availability.
            $response = $client->drugs->listAvailability('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.drugs.search':
            // @uniscript v1.drugs.search | Search drugs.
            $response = $client->drugs->search(['q' => 'example']);
            // @uniscript end
            return $response;
        case 'v1.erx.inbound.store':
            // @uniscript v1.erx.inbound.store | Submit an inbound eRx envelope.
            $response = $client->erx->receiveInbound(
                [
                    'version_label' => '2017071',
                    'transaction_key' => 'new_rx',
                    'message_correlation_id' => 'demo-001',
                    'idempotency_key' => 'demo-001',
                    'payload_reference_present' => true,
                    'no_phi_attestation' => true,
                    'no_licensed_content_attestation' => true
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.erx.messages.show':
            // @uniscript v1.erx.messages.show | Read eRx message status.
            $response = $client->erx->retrieveMessage('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.erx.messages.store':
            // @uniscript v1.erx.messages.store | Submit an eRx message.
            $response = $client->erx->createMessage(
                [
                    'script_version' => '2017071',
                    'transaction_type' => 'new_rx',
                    'message_correlation_id' => 'demo-001',
                    'payload_reference' => 'opaque_demo',
                    'canonical_order' => [
                        'external_order_id' => 'demo-001',
                        'order_kind' => 'new',
                        'pharmacy' => [
                            'identifier_type' => 'ncpdp',
                            'identifier_value' => '1234567'
                        ],
                        'medication_lines' => [[
                            'line_number' => 1,
                            'concept_present' => true,
                            'quantity_present' => true
                        ]]
                    ]
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.erx.pharmacies.capabilities.show':
            // @uniscript v1.erx.pharmacies.capabilities.show | Read eRx pharmacy capabilities.
            $response = $client->erx->retrievePharmacyCapabilities('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.erx.pharmacies.routing-profile.show':
            // @uniscript v1.erx.pharmacies.routing-profile.show | Read the eRx routing profile.
            $response = $client->erx->retrievePharmacyRoutingProfile('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.erx.transactions.show':
            // @uniscript v1.erx.transactions.show | Read transaction status.
            $response = $client->erx->retrieveTransaction('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.fulfillment-requests.accept-quote':
            // @uniscript v1.fulfillment-requests.accept-quote | Accept a fulfillment quote.
            $response = $client->fulfillmentRequests->acceptQuote(
                '00000000-0000-4000-8000-000000000001',
                [
                    'expected_version' => 1,
                    'quote_id' => 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                    'confirmed' => true
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.fulfillment-requests.cancel':
            // @uniscript v1.fulfillment-requests.cancel | Cancel a fulfillment request.
            $response = $client->fulfillmentRequests->cancel('00000000-0000-4000-8000-000000000001', ['expected_version' => 1]);
            // @uniscript end
            return $response;
        case 'v1.fulfillment-requests.evidence':
            // @uniscript v1.fulfillment-requests.evidence | Download evidence.
            $response = $client->fulfillmentRequests->evidence(
                '00000000-0000-4000-8000-000000000001',
                '00000000-0000-4000-8000-000000000001',
            );
            // @uniscript end
            return $response;
        case 'v1.fulfillment-requests.index':
            // @uniscript v1.fulfillment-requests.index | List fulfillment requests.
            $response = $client->fulfillmentRequests->all();
            // @uniscript end
            return $response;
        case 'v1.fulfillment-requests.preview':
            // @uniscript v1.fulfillment-requests.preview | Preview fulfillment options.
            $response = $client->fulfillmentRequests->preview(
                [
                    'source_order_uuid' => '00000000-0000-4000-8000-000000000001',
                    'type' => 'refill',
                    'items' => [
                        [
                            'order_medication_uuid' => '00000000-0000-4000-8000-000000000001',
                            'quantity' => '30',
                            'unit' => 'tablet',
                        ],
                    ],
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.fulfillment-requests.reroute':
            // @uniscript v1.fulfillment-requests.reroute | Reroute a fulfillment request.
            $response = $client->fulfillmentRequests->reroute(
                '00000000-0000-4000-8000-000000000001',
                [
                    'expected_version' => 1,
                    'pharmacy_location_uuid' => '00000000-0000-4000-8000-000000000001',
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.fulfillment-requests.show':
            // @uniscript v1.fulfillment-requests.show | Read a fulfillment request.
            $response = $client->fulfillmentRequests->retrieve('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.fulfillment-requests.store':
            // @uniscript v1.fulfillment-requests.store | Create a fulfillment request.
            $response = $client->fulfillmentRequests->create(
                [
                    'source_order_uuid' => '00000000-0000-4000-8000-000000000001',
                    'type' => 'refill',
                    'items' => [
                        [
                            'order_medication_uuid' => '00000000-0000-4000-8000-000000000001',
                            'quantity' => '30',
                            'unit' => 'tablet',
                        ],
                    ],
                    'external_request_id' => 'fixture-refill',
                ],
                idempotencyKey: 'demo-fulfillment-requests.store',
            );
            // @uniscript end
            return $response;
        case 'v1.fulfillment-requests.update-evidence':
            // @uniscript v1.fulfillment-requests.update-evidence | Update evidence.
            $response = $client->fulfillmentRequests->updateEvidence('00000000-0000-4000-8000-000000000001', [
                    'expected_version' => 1,
                    'remove_uuids' => ['00000000-0000-4000-8000-000000000002']
                ]);
            // @uniscript end
            return $response;
        case 'v1.integrations.uniemr.webhook.update':
            // @uniscript v1.integrations.uniemr.webhook.update | Configure the UniEMR webhook.
            $response = $client->integrations->updateUniEmrWebhook(['url' => 'https://receiver.example.test/hooks']);
            // @uniscript end
            return $response;
        case 'v1.order-drafts.index':
            // @uniscript v1.order-drafts.index | Find drafts by external order ID.
            $response = $client->orderDrafts->all(['external_order_id' => 'demo-001']);
            // @uniscript end
            return $response;
        case 'v1.order-drafts.show':
            // @uniscript v1.order-drafts.show | Read draft and patient choice.
            $response = $client->orderDrafts->retrieve('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.order-selection.dose-resolution.show.get':
            // @uniscript v1.order-selection.dose-resolution.show.get | Preview dose by query.
            $response = $client->orderSelection->getDoseResolution(
                [
                    'drug_concept_uuid' => '00000000-0000-4000-8000-000000000001',
                    'dose_amount' => '2.5',
                    'dose_unit' => 'mg',
                    'frequency' => 'once_daily',
                    'days_supply' => 30,
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.order-selection.dose-resolution.show.post':
            // @uniscript v1.order-selection.dose-resolution.show.post | Preview dose by JSON.
            $response = $client->orderSelection->resolveDose(
                [
                    'drug_concept_uuid' => '00000000-0000-4000-8000-000000000001',
                    'dose_amount' => '2.5',
                    'dose_unit' => 'mg',
                    'frequency' => 'once_daily',
                    'days_supply' => 30,
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.order-selection.drugs.fulfillment-options.index':
            // @uniscript v1.order-selection.drugs.fulfillment-options.index | List fulfillment options by drug.
            $response = $client->orderSelection->listDrugFulfillmentOptions('concept', '00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.order-selection.drugs.search':
            // @uniscript v1.order-selection.drugs.search | Find orderable drugs.
            $response = $client->orderSelection->searchDrugs(['q' => 'example']);
            // @uniscript end
            return $response;
        case 'v1.order-selection.offering-catalogs.index':
            // @uniscript v1.order-selection.offering-catalogs.index | Browse offering catalogs.
            $response = $client->orderSelection->listOfferingCatalogs();
            // @uniscript end
            return $response;
        case 'v1.order-selection.offering-entries.resolution.show.get':
            // @uniscript v1.order-selection.offering-entries.resolution.show.get | Resolve an offering by query.
            $response = $client->orderSelection->getOfferingResolution('00000000-0000-4000-8000-000000000001', ['quantity' => 30]);
            // @uniscript end
            return $response;
        case 'v1.order-selection.offering-entries.resolution.show.post':
            // @uniscript v1.order-selection.offering-entries.resolution.show.post | Resolve an offering by JSON.
            $response = $client->orderSelection->resolveOffering(
                '00000000-0000-4000-8000-000000000001',
                ['quantity' => 30, 'unit' => 'tablet'],
            );
            // @uniscript end
            return $response;
        case 'v1.order-selection.offering-resolution-settings.show':
            // @uniscript v1.order-selection.offering-resolution-settings.show | Read the default routing strategy.
            $response = $client->orderSelection->retrieveOfferingResolutionSettings();
            // @uniscript end
            return $response;
        case 'v1.order-selection.offering-resolution-settings.update':
            // @uniscript v1.order-selection.offering-resolution-settings.update | Change the default routing strategy.
            $response = $client->orderSelection->updateOfferingResolutionSettings(['default_api_offering_resolution_strategy' => 'lowest_price']);
            // @uniscript end
            return $response;
        case 'v1.order-selection.pharmacy-locations.catalog.index':
            // @uniscript v1.order-selection.pharmacy-locations.catalog.index | Browse a location catalog.
            $response = $client->orderSelection->listPharmacyLocationCatalog('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.order-selection.pharmacy-locations.index':
            // @uniscript v1.order-selection.pharmacy-locations.index | Find selectable pharmacy locations.
            $response = $client->orderSelection->listPharmacyLocations();
            // @uniscript end
            return $response;
        case 'v1.orders.amendments.index':
            // @uniscript v1.orders.amendments.index | List amendments.
            $response = $client->orders->listAmendments('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.orders.amendments.store':
            // @uniscript v1.orders.amendments.store | Submit an amendment.
            $response = $client->orders->createAmendment(
                '00000000-0000-4000-8000-000000000001',
                ['reason_code' => 'correction'],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.attachments.destroy':
            // @uniscript v1.orders.attachments.destroy | Remove an attachment.
            $response = $client->orders->deleteAttachment(
                '00000000-0000-4000-8000-000000000001',
                '00000000-0000-4000-8000-000000000001',
                ["reason_code" => "correction"],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.attachments.expire-access':
            // @uniscript v1.orders.attachments.expire-access | Expire attachment access.
            $response = $client->orders->expireAccessToAttachment(
                '00000000-0000-4000-8000-000000000001',
                '00000000-0000-4000-8000-000000000001',
                ['reason_code' => 'access_expired'],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.attachments.replace':
            // @uniscript v1.orders.attachments.replace | Replace an attachment.
            $response = $client->orders->replaceAttachment(
                '00000000-0000-4000-8000-000000000001',
                '00000000-0000-4000-8000-000000000001',
                [
                    'type' => 'clinical_note',
                    'secure_reference' => 'attachment-upload:demo-001',
                    'reason_code' => 'correction',
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.attachments.store':
            // @uniscript v1.orders.attachments.store | Add an attachment.
            $response = $client->orders->createAttachment(
                '00000000-0000-4000-8000-000000000001',
                [
                    'type' => 'clinical_note',
                    'secure_reference' => 'attachment-upload:demo-001',
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.cancel':
            // @uniscript v1.orders.cancel | Cancel an order.
            $response = $client->orders->cancel(
                '00000000-0000-4000-8000-000000000001',
                ['reason' => 'Synthetic cancellation'],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.document-references.expire':
            // @uniscript v1.orders.document-references.expire | Expire a document reference.
            $response = $client->orders->expireDocumentReference(
                '00000000-0000-4000-8000-000000000001',
                '00000000-0000-4000-8000-000000000001',
                ['reason_code' => 'access_expired'],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.document-references.index':
            // @uniscript v1.orders.document-references.index | List document references.
            $response = $client->orders->listDocumentReferences('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.orders.document-references.store':
            // @uniscript v1.orders.document-references.store | Add a document reference.
            $response = $client->orders->createDocumentReference(
                '00000000-0000-4000-8000-000000000001',
                [
                    'source_system' => 'sender_mapped',
                    'mapped_document_type' => 'clinical_note',
                    'document_format' => 'pdf',
                    'content_fingerprint' => 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.fulfillment':
            // @uniscript v1.orders.fulfillment | Read fulfillment details.
            $response = $client->orders->fulfillment('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.orders.fulfillment-eligibility':
            // @uniscript v1.orders.fulfillment-eligibility | Check fulfillment eligibility.
            $response = $client->orders->fulfillmentEligibility('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.orders.index':
            // @uniscript v1.orders.index | List orders.
            $response = $client->orders->all();
            // @uniscript end
            return $response;
        case 'v1.orders.prescription-schedule.update':
            // @uniscript v1.orders.prescription-schedule.update | Amend a prescription schedule.
            $response = $client->orders->updatePrescriptionSchedule(
                '00000000-0000-4000-8000-000000000001',
                [
                    'amendment_id' => '00000000-0000-4000-8000-000000000001',
                    'expected_revision' => 1,
                    'starts_on' => '2030-01-01',
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.reroute':
            // @uniscript v1.orders.reroute | Reroute an order.
            $response = $client->orders->reroute(
                '00000000-0000-4000-8000-000000000001',
                [
                    'expected_route_version' => 1,
                    'target_pharmacy' => [
                        'identifier_type' => 'uniscript_uuid',
                        'identifier' => '00000000-0000-4000-8000-000000000002',
                    ],
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.orders.reroutes.index':
            // @uniscript v1.orders.reroutes.index | List reroutes.
            $response = $client->orders->listReroutes('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.orders.show':
            // @uniscript v1.orders.show | Read an order.
            $response = $client->orders->retrieve('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.orders.store':
            // @uniscript v1.orders.store | Submit an order.
            $response = $client->orders->create(
                [
                    'external_order_id' => 'demo-001',
                    'patient' => [
                        'external_id' => 'demo-patient',
                        'given_name' => 'Example',
                        'family_name' => 'Fixture',
                        'date_of_birth' => '1980-01-01',
                        'address' => [
                            'line1' => '1 Example Way',
                            'city' => 'Demo',
                            'state' => 'CA',
                            'postal_code' => '90001',
                        ],
                    ],
                    'prescriber' => ['name' => 'Demo Provider', 'npi' => '1234567893'],
                    'medications' => [
                        [
                            'requested_name' => 'Example item',
                            'offering_catalog_entry_uuid' => '00000000-0000-4000-8000-000000000001',
                            'quantity' => 30,
                            'unit' => 'tablet',
                            'days_supply' => 30,
                            'directions' => 'Synthetic example only',
                            'line_number' => 1,
                            'refills' => 0,
                        ],
                    ],
                    'order_kind' => 'new',
                    'clinical_safety' => ['allergy_status' => 'no_known'],
                ],
                idempotencyKey: 'demo-orders.store',
            );
            // @uniscript end
            return $response;
        case 'v1.pharmacies.capabilities.index':
            // @uniscript v1.pharmacies.capabilities.index | List pharmacy capabilities.
            $response = $client->pharmacies->listCapabilities('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.pharmacies.index':
            // @uniscript v1.pharmacies.index | List pharmacies.
            $response = $client->pharmacies->all();
            // @uniscript end
            return $response;
        case 'v1.pharmacies.show':
            // @uniscript v1.pharmacies.show | Look up a pharmacy.
            $response = $client->pharmacies->retrieve('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.sender.pharmacy-catalog.search':
            // @uniscript v1.sender.pharmacy-catalog.search | Search the sender pharmacy catalog.
            $response = $client->sender->searchPharmacyCatalog(['q' => 'example']);
            // @uniscript end
            return $response;
        case 'v1.webhook-deliveries.replay':
            // @uniscript v1.webhook-deliveries.replay | Replay a delivery.
            $response = $client->webhookDeliveries->replay(
                '00000000-0000-4000-8000-000000000001',
                ['reason' => 'Fixture replay'],
            );
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.deliveries':
            // @uniscript v1.webhook-endpoints.deliveries | List endpoint deliveries.
            $response = $client->webhookEndpoints->deliveries('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.destroy':
            // @uniscript v1.webhook-endpoints.destroy | Delete an endpoint.
            $response = $client->webhookEndpoints->delete('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.disable':
            // @uniscript v1.webhook-endpoints.disable | Disable an endpoint.
            $response = $client->webhookEndpoints->disable('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.enable':
            // @uniscript v1.webhook-endpoints.enable | Enable an endpoint.
            $response = $client->webhookEndpoints->enable('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.health':
            // @uniscript v1.webhook-endpoints.health | Check endpoint health.
            $response = $client->webhookEndpoints->health('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.index':
            // @uniscript v1.webhook-endpoints.index | List webhook endpoints.
            $response = $client->webhookEndpoints->all();
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.rotate-secret':
            // @uniscript v1.webhook-endpoints.rotate-secret | Rotate the signing secret.
            $response = $client->webhookEndpoints->rotateSecret('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.show':
            // @uniscript v1.webhook-endpoints.show | Read a webhook endpoint.
            $response = $client->webhookEndpoints->retrieve('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.store':
            // @uniscript v1.webhook-endpoints.store | Register a webhook endpoint.
            $response = $client->webhookEndpoints->create(
                [
                    'external_id' => 'demo',
                    'url' => 'https://receiver.example.test/hooks',
                    'subscriptions' => ['order.fulfillment.updated'],
                ],
            );
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.subscriptions':
            // @uniscript v1.webhook-endpoints.subscriptions | Replace event subscriptions.
            $response = $client->webhookEndpoints->subscriptions(
                '00000000-0000-4000-8000-000000000001',
                ['subscriptions' => ['order.fulfillment.updated']],
            );
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.test':
            // @uniscript v1.webhook-endpoints.test | Send a test event.
            $response = $client->webhookEndpoints->test('00000000-0000-4000-8000-000000000001');
            // @uniscript end
            return $response;
        case 'v1.webhook-endpoints.update':
            // @uniscript v1.webhook-endpoints.update | Edit a webhook endpoint.
            $response = $client->webhookEndpoints->update(
                '00000000-0000-4000-8000-000000000001',
                ['name' => 'Updated fixture'],
            );
            // @uniscript end
            return $response;
        case 'v1.webhook-events.index':
            // @uniscript v1.webhook-events.index | List available webhook events.
            $response = $client->webhookEvents->all();
            // @uniscript end
            return $response;
        default:
            throw new InvalidArgumentException('Unknown operation.');
    }
};
