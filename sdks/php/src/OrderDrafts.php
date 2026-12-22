<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class OrderDrafts
{
    public function __construct(private Http $http) {}

    /** Find drafts by external order ID. */
    public function all(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/order-drafts', query: $query);
    }

    /** Read draft and patient choice. */
    public function retrieve(string $draft, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/order-drafts/' . Http::segment($draft),
            query: $query,
        );
    }
}
