<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class WebhookEvents
{
    public function __construct(private Http $http) {}

    /** List available webhook events. */
    public function all(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/webhook-events', query: $query);
    }
}
