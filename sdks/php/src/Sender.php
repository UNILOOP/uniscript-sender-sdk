<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class Sender
{
    public function __construct(private Http $http) {}

    /** Search the sender pharmacy catalog. */
    public function searchPharmacyCatalog(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/sender/pharmacy-catalog/search', query: $query);
    }
}
