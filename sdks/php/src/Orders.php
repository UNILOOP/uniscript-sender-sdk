<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class Orders
{
    public function __construct(private Http $http) {}

    /** List amendments. */
    public function listAmendments(string $order, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/orders/' . Http::segment($order) . '/amendments',
            query: $query,
        );
    }

    /** Submit an amendment. */
    public function createAmendment(string $order, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/orders/' . Http::segment($order) . '/amendments',
            body: $body,
        );
    }

    /** Remove an attachment. */
    public function deleteAttachment(string $order, string $attachment, array $query = []): Response
    {
        return $this->http->request(
            'DELETE',
            '/api/v1/orders/' . Http::segment($order) . '/attachments/' . Http::segment($attachment),
            query: $query,
        );
    }

    /** Expire attachment access. */
    public function expireAccessToAttachment(string $order, string $attachment, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/orders/' . Http::segment($order) . '/attachments/' . Http::segment($attachment) . '/expire-access',
            body: $body,
        );
    }

    /** Replace an attachment. */
    public function replaceAttachment(string $order, string $attachment, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/orders/' . Http::segment($order) . '/attachments/' . Http::segment($attachment) . '/replace',
            body: $body,
        );
    }

    /** Add an attachment. */
    public function createAttachment(string $order, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/orders/' . Http::segment($order) . '/attachments',
            body: $body,
        );
    }

    /** Cancel an order. */
    public function cancel(string $order, array|object $body, ?string $idempotencyKey = null): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/orders/' . Http::segment($order) . '/cancel',
            body: $body,
            idempotencyKey: $idempotencyKey,
        );
    }

    /** Expire a document reference. */
    public function expireDocumentReference(string $order, string $documentReference, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/orders/' . Http::segment($order) . '/document-references/' . Http::segment($documentReference) . '/expire',
            body: $body,
        );
    }

    /** List document references. */
    public function listDocumentReferences(string $order, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/orders/' . Http::segment($order) . '/document-references',
            query: $query,
        );
    }

    /** Add a document reference. */
    public function createDocumentReference(string $order, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/orders/' . Http::segment($order) . '/document-references',
            body: $body,
        );
    }

    /** Read fulfillment details. */
    public function fulfillment(string $order, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/orders/' . Http::segment($order) . '/fulfillment',
            query: $query,
        );
    }

    /** Check fulfillment eligibility. */
    public function fulfillmentEligibility(string $order, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/orders/' . Http::segment($order) . '/fulfillment-eligibility',
            query: $query,
        );
    }

    /** List orders. */
    public function all(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/orders', query: $query);
    }

    /** Amend a prescription schedule. */
    public function updatePrescriptionSchedule(string $order, array|object $body): Response
    {
        return $this->http->request(
            'PATCH',
            '/api/v1/orders/' . Http::segment($order) . '/prescription-schedule',
            body: $body,
        );
    }

    /** Reroute an order. */
    public function reroute(string $order, array|object $body, ?string $idempotencyKey = null): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/orders/' . Http::segment($order) . '/reroute',
            body: $body,
            idempotencyKey: $idempotencyKey,
        );
    }

    /** List reroutes. */
    public function listReroutes(string $order, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/orders/' . Http::segment($order) . '/reroutes',
            query: $query,
        );
    }

    /** Read an order. */
    public function retrieve(string $order, array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/orders/' . Http::segment($order), query: $query);
    }

    /** Submit an order. */
    public function create(array|object $body, ?string $idempotencyKey = null): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/orders',
            body: $body,
            idempotencyKey: $idempotencyKey,
        );
    }

    public static function build(
        string $externalId,
        array $patient,
        array $prescriber,
        array $medications,
        array $clinicalSafety,
        string $kind = 'new',
    ): array {
        return [
            'external_order_id' => $externalId,
            'patient' => $patient,
            'prescriber' => $prescriber,
            'medications' => array_values($medications),
            'order_kind' => $kind,
            'clinical_safety' => $clinicalSafety,
        ];
    }

    /** Follow a submission or saved draft. A null result means selection is still pending. */
    public function track(Response $submission, int $attempts = 1, int $intervalSeconds = 2): ?Response
    {
        if ($attempts < 1 || $intervalSeconds < 0) {
            throw new \InvalidArgumentException('Invalid polling parameters.');
        }
        $data = $submission->data();
        $id = $data->order_uuid ?? $data->order->uuid ?? null;
        if ($id !== null) {
            return $this->retrieve($id);
        }
        $draft = $data->order_draft->uuid ?? throw new \UnexpectedValueException('Missing order or draft UUID.');
        $drafts = new OrderDrafts($this->http);
        for ($i = 0; $i < $attempts; $i++) {
            if ($i > 0) {
                sleep($intervalSeconds);
            }
            $id = $drafts->retrieve($draft)->data()->order->uuid ?? null;
            if ($id !== null) {
                return $this->retrieve($id);
            }
        }
        return null;
    }
}
