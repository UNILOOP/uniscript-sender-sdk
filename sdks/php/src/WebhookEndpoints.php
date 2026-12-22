<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class WebhookEndpoints
{
    public function __construct(private Http $http) {}

    /** List endpoint deliveries. */
    public function deliveries(string $endpoint, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/webhook-endpoints/' . Http::segment($endpoint) . '/deliveries',
            query: $query,
        );
    }

    /** Delete an endpoint. */
    public function delete(string $endpoint): Response
    {
        return $this->http->request('DELETE', '/api/v1/webhook-endpoints/' . Http::segment($endpoint));
    }

    /** Disable an endpoint. */
    public function disable(string $endpoint, array|object $body = []): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/webhook-endpoints/' . Http::segment($endpoint) . '/disable',
            body: $body,
        );
    }

    /** Enable an endpoint. */
    public function enable(string $endpoint, array|object $body = []): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/webhook-endpoints/' . Http::segment($endpoint) . '/enable',
            body: $body,
        );
    }

    /** Check endpoint health. */
    public function health(string $endpoint, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/webhook-endpoints/' . Http::segment($endpoint) . '/health',
            query: $query,
        );
    }

    /** List webhook endpoints. */
    public function all(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/webhook-endpoints', query: $query);
    }

    /** Rotate the signing secret. */
    public function rotateSecret(string $endpoint, array|object $body = []): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/webhook-endpoints/' . Http::segment($endpoint) . '/rotate-secret',
            body: $body,
        );
    }

    /** Read a webhook endpoint. */
    public function retrieve(string $endpoint, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/webhook-endpoints/' . Http::segment($endpoint),
            query: $query,
        );
    }

    /** Register a webhook endpoint. */
    public function create(array|object $body): Response
    {
        return $this->http->request('POST', '/api/v1/webhook-endpoints', body: $body);
    }

    /** Replace event subscriptions. */
    public function subscriptions(string $endpoint, array|object $body): Response
    {
        return $this->http->request(
            'PUT',
            '/api/v1/webhook-endpoints/' . Http::segment($endpoint) . '/subscriptions',
            body: $body,
        );
    }

    /** Send a test event. */
    public function test(string $endpoint, array|object $body = []): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/webhook-endpoints/' . Http::segment($endpoint) . '/test',
            body: $body,
        );
    }

    /** Edit a webhook endpoint. */
    public function update(string $endpoint, array|object $body): Response
    {
        return $this->http->request(
            'PATCH',
            '/api/v1/webhook-endpoints/' . Http::segment($endpoint),
            body: $body,
        );
    }
}
