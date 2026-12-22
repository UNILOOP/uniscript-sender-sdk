<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final class Webhooks
{
    public static function verify(
        string $raw,
        array $headers,
        #[\SensitiveParameter] string $secret,
        ?int $now = null,
    ): bool {
        $headers = array_change_key_case($headers);
        $event = $headers['uniexchange-event-id'] ?? null;
        $stamp = $headers['uniexchange-timestamp'] ?? null;
        $signature = $headers['uniexchange-signature'] ?? null;
        if ($secret === '' || !is_string($event) || $event === ''
            || !is_string($stamp) || !preg_match('/^\d+$/D', $stamp)
            || abs(($now ?? time()) - (int) $stamp) > 300
            || ($headers['uniexchange-signature-version'] ?? null) !== 'v1'
            || !is_string($signature)) {
            return false;
        }
        return hash_equals('v1=' . hash_hmac('sha256', "$stamp.$event.$raw", $secret), $signature);
    }
}
