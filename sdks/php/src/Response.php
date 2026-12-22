<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final readonly class Response
{
    public function __construct(
        public int $status,
        public mixed $body,
        public array $headers = [],
    ) {}

    public function data(): mixed
    {
        return $this->body->data ?? null;
    }

    public function requestId(): ?string
    {
        return $this->body->meta->request_id ?? $this->headers['x-request-id'] ?? null;
    }
}
