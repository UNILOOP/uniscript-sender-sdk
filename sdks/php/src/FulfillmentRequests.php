<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class FulfillmentRequests
{
    public function __construct(private Http $http) {}

    /** Accept a fulfillment quote. */
    public function acceptQuote(string $fulfillment, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/fulfillment-requests/' . Http::segment($fulfillment) . '/accept-quote',
            body: $body,
        );
    }

    /** Cancel a fulfillment request. */
    public function cancel(string $fulfillment, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/fulfillment-requests/' . Http::segment($fulfillment) . '/cancel',
            body: $body,
        );
    }

    /** Download evidence. */
    public function evidence(string $fulfillment, string $attachment, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/fulfillment-requests/' . Http::segment($fulfillment) . '/evidence/' . Http::segment($attachment),
            query: $query,
        );
    }

    /** List fulfillment requests. */
    public function all(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/fulfillment-requests', query: $query);
    }

    /** Preview fulfillment options. */
    public function preview(array|object $body): Response
    {
        return $this->http->request('POST', '/api/v1/fulfillment-requests/preview', body: $body);
    }

    /** Reroute a fulfillment request. */
    public function reroute(string $fulfillment, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/fulfillment-requests/' . Http::segment($fulfillment) . '/reroute',
            body: $body,
        );
    }

    /** Read a fulfillment request. */
    public function retrieve(string $fulfillment, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/fulfillment-requests/' . Http::segment($fulfillment),
            query: $query,
        );
    }

    /** Create a fulfillment request. */
    public function create(array|object $body, string $idempotencyKey): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/fulfillment-requests',
            body: $body,
            idempotencyKey: $idempotencyKey,
        );
    }

    /** Update evidence. */
    public function updateEvidence(string $fulfillment, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/fulfillment-requests/' . Http::segment($fulfillment) . '/evidence',
            body: $body,
        );
    }
}
