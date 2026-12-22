<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class OAuth
{
    public function __construct(private Http $http) {}

    /** Disconnect an OAuth installation. */
    public function revoke(array|object $body): Response
    {
        return $this->http->request('POST', '/api/oauth/revoke', body: $body, access: 'app');
    }

    /** Exchange an authorization code. */
    public function token(array|object $body): Response
    {
        return $this->http->request('POST', '/api/oauth/token', body: $body, access: 'app');
    }

    public function authorize(string $redirectUri, array $scopes, array $options = []): Authorization
    {
        if (!$this->http->clientId || !$scopes) {
            throw new \InvalidArgumentException('An application ID and scopes are required.');
        }
        $verifier = bin2hex(random_bytes(32));
        $state = bin2hex(random_bytes(32));
        $params = [
            'response_type' => 'code',
            'client_id' => $this->http->clientId,
            'environment' => $this->http->environment,
            'redirect_uri' => $redirectUri,
            'scope' => implode(' ', $scopes),
            'state' => $state,
            'code_challenge_method' => 'S256',
            'code_challenge' => rtrim(strtr(base64_encode(hash('sha256', $verifier, true)), '+/', '-_'), '='),
        ] + array_intersect_key($options, array_flip(['installation_id', 'medication_mode', 'organization_hint']));
        $url = $this->http->origin . '/oauth/authorize?' . http_build_query($params, '', '&', PHP_QUERY_RFC3986);
        return new Authorization($url, $redirectUri, $state, $verifier, time() + 300);
    }

    /** Returns null when the sender denies consent. Consume the session record before calling. */
    public function callback(#[\SensitiveParameter] Authorization $pending, array $query): ?Response
    {
        $body = $pending->consume($query);
        return $body === null ? null : $this->token($body);
    }

    public function disconnect(string $connectionId): Response
    {
        return $this->revoke(['connection_id' => $connectionId]);
    }
}
