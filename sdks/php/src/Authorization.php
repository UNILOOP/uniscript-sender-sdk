<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final class Authorization
{
    private bool $consumed = false;

    public function __construct(
        public readonly string $url,
        private readonly string $redirectUri,
        private readonly string $state,
        #[\SensitiveParameter] private readonly string $verifier,
        private readonly int $expiresAt,
    ) {}

    public function consume(array $query): ?array
    {
        if ($this->consumed || time() >= $this->expiresAt || $this->state === ''
            || !is_string($query['state'] ?? null) || !hash_equals($this->state, $query['state'])) {
            throw new \UnexpectedValueException('Invalid, expired or consumed authorization.');
        }
        $this->consumed = true;
        if (($query['error'] ?? null) === 'access_denied') {
            return null;
        }
        if (isset($query['error']) || !is_string($query['code'] ?? null) || $query['code'] === '') {
            throw new \UnexpectedValueException('Authorization failed.');
        }
        return [
            'grant_type' => 'authorization_code',
            'redirect_uri' => $this->redirectUri,
            'code' => $query['code'],
            'code_verifier' => $this->verifier,
        ];
    }

    public function __debugInfo(): array
    {
        return ['expiresAt' => $this->expiresAt, 'consumed' => $this->consumed];
    }
}
