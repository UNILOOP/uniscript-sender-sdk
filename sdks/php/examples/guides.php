<?php

declare(strict_types=1);

// @uniscript setup | Install with Composer from your configured package repository and load its autoloader.
// composer require uniscript/sender
require_once __DIR__ . '/../vendor/autoload.php';

use Uniscript\Sender\{ApiException, Client, Orders, Pagination, Signer, Terms, Webhooks};
// @uniscript end

function sender(string $origin, string $key, string $secret): Client
{
    // @uniscript credentials | Load the key identifier and one-time secret from server-side configuration.
    $client = new Client($origin, $key, $secret, environment: 'sandbox');
    $identity = $client->auth->test()->data();
    // @uniscript end
    return $client;
}

function startConsent(string $origin, string $appId, string $appSecret, array &$session): string
{
    // @uniscript oauth.authorize | Store the verifier and state in the sender’s server-side session before redirecting.
    $app = new Client($origin, clientId: $appId, clientSecret: $appSecret);
    $pending = $app->oauth->authorize('https://client.example.test/callback', ['auth:test']);
    $session['consent'] = $pending;
    $redirectTo = $pending->url;
    // @uniscript end
    return $redirectTo;
}

function finishConsent(Client $app, array &$session, array $query): ?object
{
    // @uniscript oauth.callback | Consume the authorization once under a session lock and handle denied consent.
    $pending = $session['consent'] ?? throw new UnexpectedValueException('Missing authorization.');
    unset($session['consent']);
    $result = $app->oauth->callback($pending, $query);
    if ($result === null) {
        return null;
    }
    $grant = $result->body; // Persist securely with its organization and installation.
    // @uniscript end
    return $grant;
}

function sign(string $secret): string
{
    // @uniscript signing | Inspect the signature format offline. Resource methods already sign every request.
    $signature = Signer::signature(
        $secret, 'GET', '/api/v1/orders', 'page=1', '', gmdate('c'), bin2hex(random_bytes(16)), 'sandbox',
    );
    // @uniscript end
    return $signature;
}

function catalogs(Client $client): array
{
    // @uniscript pagination | Use a first-class callable to fetch the next page only when needed.
    $ids = [];
    foreach (Pagination::items($client->orderSelection->listOfferingCatalogs(...), ['per_page' => 1]) as $catalog) {
        $ids[] = $catalog->uuid;
    }
    // @uniscript end
    return $ids;
}

function readOrder(Client $client, string $uuid): ?string
{
    // @uniscript errors | Use safe diagnostics for correlation and keep validation details private.
    try {
        $response = $client->orders->retrieve($uuid);
    } catch (ApiException $failure) {
        $requestId = $failure->response->requestId();
        $fields = $failure->errors;
        $retryAfter = $failure->response->headers['retry-after'] ?? null;
        return $failure->errorCode;
    }
    // @uniscript end
    return null;
}

function sampleOrder(string $entry): array
{
    // @uniscript orders.build | Prepare a synthetic intake and persist it with its key before the first submission.
    $order = Orders::build(
        'demo-001',
        patient: [
            'external_id' => 'demo-patient', 'given_name' => 'Example', 'family_name' => 'Fixture',
            'date_of_birth' => '1980-01-01',
            'address' => ['line1' => '1 Example Way', 'city' => 'Demo', 'state' => 'CA', 'postal_code' => '90001'],
        ],
        prescriber: ['name' => 'Demo Provider', 'npi' => '1234567893'],
        medications: [[
            'requested_name' => 'Example item', 'offering_catalog_entry_uuid' => $entry,
            'days_supply' => 30, 'directions' => 'Synthetic example only', 'line_number' => 1, 'refills' => 0,
        ] + Terms::quantity(30, 'tablet')],
        clinicalSafety: ['allergy_status' => 'no_known'],
    );
    $key = Client::idempotencyKey();
    // @uniscript end
    return [$order, $key];
}

function compare(Client $client, string $entry, string $concept): array
{
    // @uniscript offerings.resolve | Compare the selected price with dose candidates and retain unresolved blockers.
    $quantity = Terms::quantity(30, 'tablet');
    $offer = $client->orderSelection->resolveOffering($entry, $quantity)->data();
    $price = $offer->selected_option->pricing->total_cents ?? null;
    $terms = Terms::dose($concept, 'once_daily', 30, amount: '2.50', unit: 'mg');
    $dose = $client->orderSelection->resolveDose($terms)->data();
    $candidates = $dose->options;
    $blockers = $dose->blockers;
    // @uniscript end
    return [$price, $candidates, $blockers];
}

function track(Client $client, array $order, string $key): ?object
{
    // @uniscript orders.track | Save the draft identifier for resuming after a bounded poll.
    $submission = $client->orders->create($order, $key);
    $draftId = $submission->data()->order_draft->uuid ?? null;
    $current = $client->orders->track($submission, attempts: 2, intervalSeconds: 1);
    // @uniscript end
    return $current?->data();
}

function receive(string $raw, array $headers, string $endpointSecret, callable $acceptOnce): void
{
    // @uniscript webhooks.verify | Pass the exact request bytes, then atomically persist each verified event once per installation.
    if (!Webhooks::verify($raw, $headers, $endpointSecret)) {
        throw new UnexpectedValueException('Invalid delivery.');
    }
    $event = json_decode($raw, flags: JSON_THROW_ON_ERROR);
    $id = array_change_key_case($headers)['uniexchange-event-id'];
    if (($event->event_id ?? null) !== $id) {
        throw new UnexpectedValueException('Event ID mismatch.');
    }
    $acceptOnce($id, $raw);
    // @uniscript end
}

function routeEvent(object $event, callable $update, callable $archive): void
{
    // @uniscript webhooks.unknown | Archive the complete verified event when its type or version is unfamiliar.
    if (($event->contract_version ?? null) === '2026-06-27' && ($event->event_type ?? null) === 'order.fulfillment.updated') {
        $update($event);
    } else {
        $archive($event);
    }
    // @uniscript end
}
