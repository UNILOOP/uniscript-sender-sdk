<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final class CurlTransport implements Transport
{
    public function __construct(private readonly int $timeoutSeconds = 15)
    {
        if ($timeoutSeconds < 1) {
            throw new \InvalidArgumentException('A positive timeout is required.');
        }
    }

    public function send(
        string $method,
        string $url,
        #[\SensitiveParameter] array $headers,
        #[\SensitiveParameter] ?string $body,
    ): Response {
        $curl = curl_init($url);
        $lines = [];
        foreach ($headers as $name => $value) {
            $lines[] = "$name: $value";
        }
        $received = [];
        curl_setopt_array($curl, [
            CURLOPT_CUSTOMREQUEST => $method,
            CURLOPT_HTTPHEADER => $lines,
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_TIMEOUT => $this->timeoutSeconds,
            CURLOPT_CONNECTTIMEOUT => min(5, $this->timeoutSeconds),
            CURLOPT_HEADERFUNCTION => static function ($handle, string $line) use (&$received): int {
                if (str_contains($line, ':')) {
                    [$key, $value] = explode(':', $line, 2);
                    $received[strtolower(trim($key))] = trim($value);
                }
                return strlen($line);
            },
        ]);
        if ($body !== null) {
            curl_setopt($curl, CURLOPT_POSTFIELDS, $body);
        }
        $raw = curl_exec($curl);
        if ($raw === false) {
            throw new TransportException('Uniscript connection failed', curl_errno($curl));
        }
        $status = curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
        if ($raw !== '' && str_contains(strtolower($received['content-type'] ?? ''), 'json')) {
            try {
                $raw = json_decode($raw, flags: JSON_THROW_ON_ERROR | JSON_BIGINT_AS_STRING);
            } catch (\JsonException $e) {
                if ($status < 300) {
                    throw new TransportException('Invalid JSON response', previous: $e);
                }
            }
        }
        return new Response($status, $raw, $received);
    }
}
