<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class Drugs
{
    public function __construct(private Http $http) {}

    /** List drug alternatives. */
    public function listAlternatives(string $drug, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/drugs/' . Http::segment($drug) . '/alternatives',
            query: $query,
        );
    }

    /** Check drug availability. */
    public function listAvailability(string $drugUuid, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/drugs/' . Http::segment($drugUuid) . '/availability',
            query: $query,
        );
    }

    /** Search drugs. */
    public function search(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/drugs/search', query: $query);
    }
}
