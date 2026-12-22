<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final class Signer
{
    public static function canonicalQuery(string $query): string
    {
        parse_str($query, $params);
        ksort($params, SORT_STRING);
        foreach ($params as &$value) {
            if (is_array($value)) {
                sort($value);
                $value = implode(',', $value);
            }
        }
        return http_build_query($params, '', '&', PHP_QUERY_RFC3986);
    }

    public static function signature(
        #[\SensitiveParameter] string $secret,
        string $method,
        string $path,
        string $query,
        string $body,
        string $timestamp,
        string $nonce,
        string $environment,
    ): string {
        $payload = implode("\n", [
            strtoupper($method), $path, self::canonicalQuery($query),
            hash('sha256', $body), $timestamp, $nonce, $environment,
        ]);
        return 'sha256=' . hash_hmac('sha256', $payload, hash('sha256', $secret));
    }
}
