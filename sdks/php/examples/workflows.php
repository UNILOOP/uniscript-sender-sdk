<?php

declare(strict_types=1);

use Uniscript\Sender\{ApiException, Client, Pagination, Terms};

require_once __DIR__ . '/guides.php';

// Run each workflow in isolation. Inputs below come from the synthetic example dataset.
return static function (string $workflow, Client $client, string $origin, array $inputs): mixed {
    $uuid = '00000000-0000-4000-8000-000000000001';
    [$order, $key] = sampleOrder($uuid);
    $exchange = $inputs['oauth.token']['body'];
    switch ($workflow) {
        case 'flow.connect-and-revoke':
            // @uniscript flow.connect-and-revoke | Exchange the code once, test the installation and disconnect by connection ID.
            $grant = $client->oauth->token($exchange)->body;
            $installation = new Client($origin, $grant->key_identifier, $grant->secret, $grant->environment);
            $installation->auth->test();
            $disconnected = $client->oauth->disconnect($grant->connection_id)->body->revoked;
            // @uniscript end
            return $disconnected;
        case 'flow.catalog-and-pricing':
            // @uniscript flow.catalog-and-pricing | Load dose availability with the first catalog and compare the server-selected price.
            $selection = $client->orderSelection;
            $catalogs = Pagination::items($selection->listOfferingCatalogs(...), [
                'include_dose_fulfillment' => true, 'per_page' => 1,
            ]);
            $entry = $catalogs->current()->entries[0];
            $settings = $selection->retrieveOfferingResolutionSettings()->data();
            $terms = Terms::quantity(30, 'tablet') + ['offering_resolution_strategy' => 'lowest_price'];
            $resolved = $selection->resolveOffering($entry->uuid, $terms)->data();
            $total = $resolved->selected_option->pricing->total_cents ?? null;
            // @uniscript end
            return $total;
        case 'flow.dose-and-pharmacy-options':
            // @uniscript flow.dose-and-pharmacy-options | Discover available variations and request options for the selected variation.
            $selection = $client->orderSelection;
            $concept = $selection->searchDrugs(['q' => 'example'])->data()[0]->uuid;
            $locations = $selection->listDrugFulfillmentOptions('concept', $concept)->data();
            $terms = Terms::dose($concept, 'once_daily', 30);
            $choices = $selection->resolveDose($terms)->data();
            $variation = $choices->dose_variations[0]->uuid;
            $resolution = $selection->resolveDose($terms + ['dose_variation_uuid' => $variation])->data();
            // @uniscript end
            return $resolution->options;
        case 'flow.submit-and-track':
            // @uniscript flow.submit-and-track | Submit a prepared intake with its persisted key and read fulfillment for a confirmed order.
            $submitted = $client->orders->create($order, $key);
            $current = $client->orders->track($submitted);
            if ($current !== null) {
                $id = $current->data()->order_uuid;
                $shipments = $client->orders->fulfillment($id)->data()->shipments;
            }
            // @uniscript end
            return $shipments ?? null;
        case 'flow.patient-choice':
            // @uniscript flow.patient-choice | Record the invitation and poll the existing draft without sending a second invitation.
            $order['offering_resolution_strategy'] = 'patient_selects';
            $submitted = $client->orders->create($order, $key);
            if ($submitted->status === 202 && $submitted->data()->order_uuid === null) {
                $draftId = $submitted->data()->order_draft->uuid;
                $invitation = $client->orderDrafts->retrieve($draftId)->data()->patient_selection;
            }
            $confirmed = $client->orders->track($submitted);
            // @uniscript end
            return $invitation->status ?? null;
        case 'flow.documents-and-attachments':
            // @uniscript flow.documents-and-attachments | Use secure attachment references and expire a mapped document independently.
            $orders = $client->orders;
            $file = $orders->createAttachment($uuid, [
                'type' => 'clinical_note', 'secure_reference' => 'attachment-upload:demo-001',
            ])->data();
            $reason = ['reason_code' => 'access_expired'];
            $orders->expireAccessToAttachment($uuid, $file->uuid, $reason);
            $document = $orders->createDocumentReference($uuid, [
                'source_system' => 'sender_mapped', 'mapped_document_type' => 'clinical_note',
                'document_format' => 'pdf', 'content_fingerprint' => hash('sha256', 'synthetic document bytes'),
            ])->data();
            $expired = $orders->expireDocumentReference($uuid, $document->uuid, $reason);
            // @uniscript end
            return $expired->data()->status;
        case 'flow.fulfillment-and-evidence':
            $attachmentId = $uuid;
            $previewInput = $inputs['v1.fulfillment-requests.preview']['body'];
            $request = $inputs['v1.fulfillment-requests.store']['body'];
            // @uniscript flow.fulfillment-and-evidence | Preview the request and send the latest expected version when updating evidence.
            $requests = $client->fulfillmentRequests;
            $preview = $requests->preview($previewInput)->data();
            if ($preview->blocker === null) {
                $created = $requests->create($request, $key)->data();
                $updated = $requests->updateEvidence($created->uuid, ['expected_version' => $created->version]);
                $bytes = $requests->evidence($created->uuid, $attachmentId)->body;
            }
            // @uniscript end
            return $bytes ?? null;
        case 'flow.webhook-lifecycle':
            // @uniscript flow.webhook-lifecycle | Use installation credentials to discover events, test delivery, rotate the secret and retire the endpoint.
            $events = $client->webhookEvents->all()->data();
            $hooks = $client->webhookEndpoints;
            $created = $hooks->create([
                'external_id' => 'demo', 'url' => 'https://receiver.example.test/hooks',
                'subscriptions' => ['order.fulfillment.updated'],
            ])->data();
            $endpoint = $created->endpoint->uuid;
            // Securely store each one-time secret before attempting delivery.
            $delivery = $hooks->test($endpoint)->data();
            $rotated = $hooks->rotateSecret($endpoint)->data();
            $hooks->disable($endpoint);
            $removed = $hooks->delete($endpoint);
            // @uniscript end
            return $removed->data()->endpoint->status;
        case 'flow.erx-acceptance':
            // @uniscript flow.erx-acceptance | Check pharmacy capabilities and use correlation identifiers to follow an accepted message.
            $client->erx->retrievePharmacyCapabilities($uuid);
            $client->erx->retrievePharmacyRoutingProfile($uuid);
            $client->controlledSubstance->attest(['order_correlation_id' => 'demo-001']);
            $message = $client->erx->createMessage([
                'script_version' => '2017071', 'transaction_type' => 'new_rx', 'message_correlation_id' => 'demo-001',
            ], $key)->data();
            $transaction = $client->erx->retrieveTransaction($message->transaction_uuid)->data();
            // @uniscript end
            return $transaction->status;
        case 'flow.oauth-code-reuse':
            // @uniscript flow.oauth-code-reuse | Fixture-only negative test. A repeated exchange can invalidate the installation.
            $grant = $client->oauth->token($exchange)->body;
            try {
                $client->oauth->token($exchange);
            } catch (ApiException $error) {
                if ($error->errorCode !== 'invalid_grant') {
                    throw $error;
                }
                $needsNewConsent = true;
            }
            // @uniscript end
            return $needsNewConsent ?? false;
        case 'flow.direct-access':
            $registration = $inputs['sender-registrations.store']['body'];
            // @uniscript flow.direct-access | Register publicly, then test separately provisioned sender credentials.
            $public = new Client($origin);
            $application = $public->senderRegistrations->create($registration);
            $identity = $client->auth->test()->data();
            // @uniscript end
            return $identity->authenticated;
        case 'flow.discovery':
            // @uniscript flow.discovery | Check pharmacy capabilities and availability for a search result.
            $location = $client->pharmacies->all(['fulfillment' => ['shipping', 'pickup']])->data()[0];
            $capabilities = $client->pharmacies->listCapabilities($location->location_uuid);
            $drug = $client->drugs->search(['q' => 'example'])->data()[0];
            $availability = $client->drugs->listAvailability($drug->uuid)->data();
            // @uniscript end
            return $availability[0]->status;
        case 'flow.uniemr':
            // @uniscript flow.uniemr | Provision the receiver with a UniEMR-authorized key and capture the secret for secure storage.
            $receiver = $client->integrations->updateUniEmrWebhook([
                'url' => 'https://receiver.example.test/hooks',
            ])->data();
            $secret = $receiver->one_time_secret;
            // @uniscript end
            return $secret !== '';
    }
    throw new InvalidArgumentException('Unknown workflow.');
};
