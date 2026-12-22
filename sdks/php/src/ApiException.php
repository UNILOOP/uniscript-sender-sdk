<?php

declare(strict_types=1);

namespace Uniscript\Sender;

class ApiException extends \RuntimeException
{
    public readonly ?string $errorCode;
    public readonly mixed $errors;

    public function __construct(public readonly Response $response)
    {
        $this->errorCode = $response->body->code ?? $response->body->error ?? null;
        $this->errors = $response->body->errors ?? null;
        parent::__construct("Uniscript request failed (HTTP $response->status)", $response->status);
    }

    public static function fromResponse(Response $response): self
    {
        return match ($response->status) {
            401 => new AuthenticationException($response),
            403 => new PermissionException($response),
            404 => new NotFoundException($response),
            409 => new ConflictException($response),
            422 => new ValidationException($response),
            429 => new RateLimitException($response),
            default => new self($response),
        };
    }
}
