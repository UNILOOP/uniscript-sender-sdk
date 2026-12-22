<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class WebhookDeliveries
{
    public function __construct(private Http $http) {}

    /** Replay a delivery. */
    public function replay(string $delivery, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/webhook-deliveries/' . Http::segment($delivery) . '/replay',
            body: $body,
        );
    }
}
