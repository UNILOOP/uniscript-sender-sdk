<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class Auth
{
    public function __construct(private Http $http) {}

    /** Test signed credentials. */
    public function test(): Response
    {
        return $this->http->request('POST', '/api/v1/auth/test');
    }
}
