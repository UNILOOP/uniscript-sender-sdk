<?php

declare(strict_types=1);

namespace Uniscript\Sender;

final class Pagination
{
    /** @param callable(array): Response $fetch */
    public static function items(callable $fetch, array $filters = []): \Generator
    {
        $seen = [];
        do {
            $cursor = $filters['before'] ?? null;
            $page = (int) ($filters['page'] ?? 1);
            $position = $cursor === null ? "page:$page" : "before:$cursor";
            if (isset($seen[$position])) {
                throw new \UnexpectedValueException('Repeated pagination position.');
            }
            $seen[$position] = true;
            $body = $fetch($filters)->body;
            foreach ($body->data as $row) {
                yield $row;
            }

            $pagination = $body->meta->pagination ?? null;
            if (isset($body->meta->next_before) && $body->meta->next_before !== '') {
                $filters['before'] = $body->meta->next_before;
            } elseif ($page < ($pagination->last_page ?? 0)) {
                $filters['page'] = $page + 1;
            } elseif ($link = $body->links->next ?? $pagination->links->next ?? null) {
                // Only accept a page number. Never send credentials to a supplied URL.
                parse_str((string) parse_url($link, PHP_URL_QUERY), $next);
                if (!isset($next['page']) || (int) $next['page'] <= $page) {
                    return;
                }
                $filters['page'] = (int) $next['page'];
            } else {
                return;
            }
        } while (true);
    }
}
