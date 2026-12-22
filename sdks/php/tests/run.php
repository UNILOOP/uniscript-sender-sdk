<?php

declare(strict_types=1);

use Uniscript\Sender\{Authorization, Client, Pagination, Response, Signer, Terms, Transport, ValidationException, Webhooks};

require __DIR__ . '/../examples/guides.php';

function check(bool $ok): void
{
    if (!$ok) {
        throw new RuntimeException('Check failed on line ' . debug_backtrace(DEBUG_BACKTRACE_IGNORE_ARGS)[0]['line']);
    }
}

function raises(string $expected, callable $call): void
{
    try {
        $call();
    } catch (Throwable $e) {
        check($e instanceof $expected);
        return;
    }
    throw new RuntimeException("Expected $expected");
}

final class Fake implements Transport
{
    public array $requests = [];
    public array $responses = [];

    public function send(string $method, string $url, array $headers, ?string $body): Response
    {
        $this->requests[] = compact('method', 'url', 'headers', 'body');
        return array_shift($this->responses) ?? new Response(200, (object) ['token_type' => 'uniscript_hmac']);
    }
}

foreach (json_decode(file_get_contents(__DIR__ . '/../../../conformance/vectors.json')) as $v) {
    check(Signer::canonicalQuery($v->query) === $v->canonical);
    check(Signer::signature(
        $v->secret, $v->method, $v->path, $v->query, $v->body, $v->stamp, $v->nonce, $v->env,
    ) === $v->signature);
}
check(str_starts_with(sign('test'), 'sha256='));
$origin = 'https://example.test';
$fake = new Fake();
$app = new Client($origin, clientId: 'app', clientSecret: 'secret', transport: $fake);
$session = [];
$url = startConsent($origin, 'app', 'secret', $session);
parse_str(parse_url($url, PHP_URL_QUERY), $params);
check(!str_contains($url, 'secret') && $params['code_challenge_method'] === 'S256');
$pending = $session['consent'];
raises(UnexpectedValueException::class, fn () => $app->oauth->callback($pending, ['state' => 'wrong']));
$callback = ['state' => $params['state'], 'code' => 'consent'];
check(finishConsent($app, $session, $callback)->token_type === 'uniscript_hmac' && !$session);
$exchange = json_decode($fake->requests[0]['body']);
check($params['code_challenge'] === rtrim(strtr(base64_encode(hash('sha256', $exchange->code_verifier, true)), '+/', '-_'), '='));
check($exchange->redirect_uri === $params['redirect_uri']);
raises(UnexpectedValueException::class, fn () => $app->oauth->callback($pending, $callback));
$expired = new Authorization('', '', 's', 'verifier', time() - 1);
raises(UnexpectedValueException::class, fn () => $app->oauth->callback($expired, ['state' => 's']));
$cancel = $app->oauth->authorize('https://example.test/callback', ['auth:test']);
parse_str(parse_url($cancel->url, PHP_URL_QUERY), $params);
check($app->oauth->callback($cancel, ['state' => $params['state'], 'error' => 'access_denied']) === null);
check(count($fake->requests) === 1);

$raw = '{"event_id":"e","extra":42}';
$stamp = time();
$headers = [
    'uniexchange-event-id' => 'e',
    'uniexchange-timestamp' => (string) $stamp,
    'uniexchange-signature-version' => 'v1',
    'uniexchange-signature' => 'v1=' . hash_hmac('sha256', "$stamp.e.$raw", 'hook'),
];
check(Webhooks::verify($raw, $headers, 'hook', $stamp + 300));
check(!Webhooks::verify($raw, $headers, 'hook', $stamp - 301));
check(!Webhooks::verify($raw . ' ', $headers, 'hook'));
$received = [];
receive($raw, $headers, 'hook', function ($id, $body) use (&$received) {
    $received[$id] = $body;
});
routeEvent(json_decode($received['e']), fn () => check(false), fn ($event) => check($event->extra === 42));

check(Terms::dose('concept', 'daily', 1, amount: '1/2', unit: 'mg')['dose_amount'] === '1/2');
raises(InvalidArgumentException::class, fn () => Terms::dose('concept', 'daily', 1, variation: 'v', amount: '1', unit: 'mg'));
raises(InvalidArgumentException::class, fn () => new Client('http://remote.example'));
$client = new Client($origin, 'key', 'secret', transport: $fake);
raises(InvalidArgumentException::class, fn () => $client->orders->create([], "key\ninvalid"));
$client->orders->create(['field' => null], 'persisted-key');
$client->orders->create(['field' => null], 'persisted-key');
check($fake->requests[1]['body'] === '{"field":null}');
check($fake->requests[1]['headers']['Idempotency-Key'] === 'persisted-key');
check($fake->requests[1]['headers']['X-Uniscript-Nonce'] !== $fake->requests[2]['headers']['X-Uniscript-Nonce']);
$fake->responses[] = new Response(422, json_decode('{"code":"invalid","errors":{"field":["bad"]}}'));
raises(ValidationException::class, fn () => $client->orders->create([]));

$fake->responses = [
    new Response(200, json_decode('{"data":[1],"meta":{"next_before":"next"}}')),
    new Response(200, json_decode('{"data":[2],"meta":{}}')),
];
check(iterator_to_array(Pagination::items($client->fulfillmentRequests->all(...), ['limit' => 1])) === [1, 2]);
check(str_ends_with(end($fake->requests)['url'], '?limit=1&before=next'));
$draft = new Response(202, json_decode('{"data":{"order_draft":{"uuid":"draft"},"order":null}}'));
$fake->responses = [
    $draft, new Response(200, json_decode('{"data":{"order":{"uuid":"confirmed"}}}')),
    new Response(200, json_decode('{"data":{"status":"submitted"}}')),
];
check($client->orders->track($draft, 2, 0)->data()->status === 'submitted');
check(str_ends_with(end($fake->requests)['url'], '/orders/confirmed'));

foreach (['sandbox' => 'dev.uniscript.com', 'production' => 'app.uniscript.com'] as $env => $host) {
    $app = $env === 'sandbox' ? new Client(clientId: 'test') : new Client(environment: $env, clientId: 'test');
    $url = $app->oauth->authorize('https://client.example.test/callback', ['auth:test'])->url;
    check(str_starts_with($url, "https://$host/oauth/authorize?"));
    parse_str(parse_url($url, PHP_URL_QUERY), $query);
    check($query['environment'] === $env);
}
raises(InvalidArgumentException::class, fn () => new Client('https://app.uniscript.com', environment: 'sandbox'));
echo "PHP unit tests passed.\n";
