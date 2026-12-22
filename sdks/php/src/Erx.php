<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class Erx
{
    public function __construct(private Http $http) {}

    /** Submit an inbound eRx envelope. */
    public function receiveInbound(array|object $body): Response
    {
        return $this->http->request('POST', '/api/v1/erx/inbound', body: $body);
    }

    /** Read eRx message status. */
    public function retrieveMessage(string $messageUuid, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/erx/messages/' . Http::segment($messageUuid),
            query: $query,
        );
    }

    /** Submit an eRx message. */
    public function createMessage(array|object $body, ?string $idempotencyKey = null): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/erx/messages',
            body: $body,
            idempotencyKey: $idempotencyKey,
        );
    }

    /** Read eRx pharmacy capabilities. */
    public function retrievePharmacyCapabilities(string $identifier, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/erx/pharmacies/' . Http::segment($identifier) . '/capabilities',
            query: $query,
        );
    }

    /** Read the eRx routing profile. */
    public function retrievePharmacyRoutingProfile(string $identifier, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/erx/pharmacies/' . Http::segment($identifier) . '/routing-profile',
            query: $query,
        );
    }

    /** Read transaction status. */
    public function retrieveTransaction(string $transactionUuid, array $query = []): Response
    {
        return $this->http->request(
            'GET',
            '/api/v1/erx/transactions/' . Http::segment($transactionUuid),
            query: $query,
        );
    }
}
