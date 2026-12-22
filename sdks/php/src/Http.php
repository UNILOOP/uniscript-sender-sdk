<?php

declare(strict_types=1);

namespace Uniscript\Sender;

/** @internal */
final readonly class Http
{
    public string $origin;

    public function __construct(
        string $origin,
        private ?string $keyIdentifier,
        #[\SensitiveParameter] private ?string $secret,
        public string $environment,
        public ?string $clientId,
        #[\SensitiveParameter] private ?string $clientSecret,
        private Transport $transport,
    ) {
        $origin = rtrim($origin, '/');
        if (!preg_match('~^(?:https://[a-z0-9.-]+|http://(?:localhost|127\.0\.0\.1|\[::1\]))(?::[0-9]+)?$~iD', $origin)) {
            throw new \InvalidArgumentException('Use an HTTPS origin or local HTTP loopback origin without /api.');
        }
        $this->origin = $origin;
    }

    public static function segment(string $id): string
    {
        if (in_array($id, ['', '.', '..'], true)) {
            throw new \InvalidArgumentException('Invalid path segment.');
        }
        return rawurlencode($id);
    }

    public function request(
        string $method,
        string $path,
        array $query = [],
        #[\SensitiveParameter] array|object|null $body = null,
        ?string $idempotencyKey = null,
        string $access = 'signed',
    ): Response {
        $query = http_build_query($query, '', '&', PHP_QUERY_RFC3986);
        $raw = $body === null ? null : json_encode((object) $body, JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE);
        $headers = ['Accept' => 'application/json'];
        if ($raw !== null) {
            $headers['Content-Type'] = 'application/json';
        }
        if ($idempotencyKey !== null) {
            $headers['Idempotency-Key'] = $idempotencyKey;
        }
        if ($access === 'app') {
            if (!$this->clientId || !$this->clientSecret) {
                throw new \LogicException('OAuth application credentials required.');
            }
            $headers['Authorization'] = 'Basic ' . base64_encode("$this->clientId:$this->clientSecret");
        } elseif ($access === 'signed') {
            if (!$this->keyIdentifier || !$this->secret) {
                throw new \LogicException('Sender key and secret required.');
            }
            $stamp = gmdate('c');
            $nonce = bin2hex(random_bytes(16));
            $headers += [
                'X-Uniscript-Key' => $this->keyIdentifier,
                'X-Uniscript-Environment' => $this->environment,
                'X-Uniscript-Nonce' => $nonce,
                'X-Uniscript-Timestamp' => $stamp,
                'X-Uniscript-Signature' => Signer::signature(
                    $this->secret, $method, $path, $query, $raw ?? '', $stamp, $nonce, $this->environment,
                ),
            ];
        }
        foreach ($headers as $value) {
            if (preg_match('/[\x00-\x1F\x7F]/', $value)) {
                throw new \InvalidArgumentException('Invalid header value.');
            }
        }
        $url = $this->origin . $path . ($query === '' ? '' : '?' . $query);
        $response = $this->transport->send($method, $url, $headers, $raw);
        if ($response->status < 200 || $response->status >= 300) {
            throw ApiException::fromResponse($response);
        }
        return $response;
    }

    public function __debugInfo(): array
    {
        return ['origin' => $this->origin, 'environment' => $this->environment];
    }
}
