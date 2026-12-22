<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class ControlledSubstance
{
    public function __construct(private Http $http) {}

    /** Check controlled substance attestation. */
    public function attest(array|object $body): Response
    {
        return $this->http->request(
            'POST',
            '/api/v1/controlled-substance/attestation-gate',
            body: $body,
        );
    }
}
