<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class SenderRegistrations
{
    public function __construct(private Http $http) {}

    /** Register a sender organization. */
    public function create(array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/sender-registrations',
            body: $body,
            access: 'public',
        );
    }
}
