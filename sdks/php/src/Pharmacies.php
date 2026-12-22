<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class Pharmacies
{
    public function __construct(private Http $http) {}

    /** List pharmacy capabilities. */
    public function listCapabilities(string $identifier, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/pharmacies/' . Http::segment($identifier) . '/capabilities',
            query: $query,
        );
    }

    /** List pharmacies. */
    public function all(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/pharmacies', query: $query);
    }

    /** Look up a pharmacy. */
    public function retrieve(string $identifier, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/pharmacies/' . Http::segment($identifier),
            query: $query,
        );
    }
}
