<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class Integrations
{
    public function __construct(private Http $http) {}

    /** Configure the UniEMR webhook. */
    public function updateUniEmrWebhook(array|object $body): Response
    {
        return $this->http->request('PUT', '/api/v1/integrations/uniemr/webhook', body: $body);
    }
}
