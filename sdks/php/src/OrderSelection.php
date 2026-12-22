<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class OrderSelection
{
    public function __construct(private Http $http) {}

    /** Preview dose by query. */
    public function getDoseResolution(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/order-selection/dose-resolution', query: $query);
    }

    /** Preview dose by JSON. */
    public function resolveDose(array|object $body): Response
    {
        return $this->http->request('POST', '/api/v1/order-selection/dose-resolution', body: $body);
    }

    /** List fulfillment options by drug. */
    public function listDrugFulfillmentOptions(string $type, string $uuid, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/order-selection/drugs/' . Http::segment($type) . '/' . Http::segment($uuid) . '/fulfillment-options',
            query: $query,
        );
    }

    /** Find orderable drugs. */
    public function searchDrugs(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/order-selection/drugs/search', query: $query);
    }

    /** Browse offering catalogs. */
    public function listOfferingCatalogs(array $query = []): Response
    {
        return $this->http->request('GET', '/api/v1/order-selection/offering-catalogs', query: $query);
    }

    /** Resolve an offering by query. */
    public function getOfferingResolution(string $entry, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/order-selection/offering-entries/' . Http::segment($entry) . '/resolution',
            query: $query,
        );
    }

    /** Resolve an offering by JSON. */
    public function resolveOffering(string $entry, array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/order-selection/offering-entries/' . Http::segment($entry) . '/resolution',
            body: $body,
        );
    }

    /** Read the default routing strategy. */
    public function retrieveOfferingResolutionSettings(array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/order-selection/offering-resolution-settings',
            query: $query,
        );
    }

    /** Change the default routing strategy. */
    public function updateOfferingResolutionSettings(array|object $body): Response
    {
        return $this->http->request(
            'PUT',
            '/api/v1/order-selection/offering-resolution-settings',
            body: $body,
        );
    }

    /** Browse a location catalog. */
    public function listPharmacyLocationCatalog(string $location, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/order-selection/pharmacy-locations/' . Http::segment($location) . '/catalog',
            query: $query,
        );
    }

    /** Find selectable pharmacy locations. */
    public function listPharmacyLocations(array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/order-selection/pharmacy-locations',
            query: $query,
        );
    }
}
