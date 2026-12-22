# Uniscript Sender for PHP

Use PHP 8.2 or newer with ext-curl and Composer. The library has no runtime package dependencies. It covers 73 operations through typed resources on a single client.

## Install from GitHub Releases

Sign in with `gh auth login` using an account with repository access. Run alongside composer.json. Keep the extracted directory available for future installs.

```sh
repo=UNILOOP/uniscript-sender-sdk
tag=$(gh release view -R "$repo" --json tagName --jq .tagName)
v=${tag#v}
gh release download "$tag" -R "$repo" -p "uniscript-sender-php-$v.zip"
dir="third_party/uniscript-$v"
mkdir -p "$dir"
unzip -q "uniscript-sender-php-$v.zip" -d "$dir"
composer config repositories.uniscript path "$dir"
composer require "uniscript/sender:$v"
```

## Install and make a request

For a local application, register this checkout as a Composer path repository in the consuming project. Replace the path with the absolute path to this directory.

~~~sh
composer config repositories.uniscript path /absolute/path/to/sdks/php
composer require 'uniscript/sender:@dev'
~~~

Use the HTTPS origin without /api, a sandbox key identifier and the corresponding one-time secret from your server-side secret store. Allow the auth:test scope.

~~~php
<?php
require __DIR__ . '/vendor/autoload.php';

use Uniscript\Sender\{Client, Pagination, Terms};

$client = new Client(
    origin: getenv('UNISCRIPT_ORIGIN'),
    keyIdentifier: getenv('UNISCRIPT_KEY'),
    secret: getenv('UNISCRIPT_SECRET'),
    environment: 'sandbox',
);
$identity = $client->auth->test()->data();

$catalogs = Pagination::items(
    $client->orderSelection->listOfferingCatalogs(...),
    ['include_dose_fulfillment' => true, 'per_page' => 20],
);
foreach ($catalogs as $catalog) {
    foreach ($catalog->entries as $entry) {
        $terms = Terms::quantity(30, 'tablet');
        $quote = $client->orderSelection->resolveOffering($entry->uuid, $terms)->data();
        $price = $quote->selected_option->pricing->total ?? null;
        break 2;
    }
}
~~~

Each method returns a Response with HTTP status, lower-case headers and the complete body. JSON objects remain objects and lists remain arrays. Use data() for a sender envelope, body for OAuth grants and raw body bytes for evidence downloads. Pass associative arrays for request fields. Omit absent keys, specify null explicitly and use an empty object for nested empty maps.

## Integration notes

- Direct sender keys and installation grants sign each request with fresh timestamps and nonces. For Connect, construct a client with clientId and clientSecret. Use oauth->authorize() with a registered callback and minimal scopes. Keep the resulting Authorization in a locked server-side session, redirect to its url, then remove it before calling oauth->callback() with the callback query. State expires after five minutes. A null result indicates denial. Store the grant securely per organization, environment and installation. Use its key_identifier, secret and environment for a new client. Disconnect with oauth->disconnect($connectionId).
- Pagination::items() lazily follows page numbers or fulfillment cursors and preserves filters. Terms::dose() accepts an exact string amount and unit or a variation UUID. Leave both out to discover variations. Keep the returned blockers and price information. Only the API determines eligibility.
- Build an order with Orders::build(). Store the exact intake and Client::idempotencyKey() together. Reuse that pair only for the same submission. Save a pending order_draft.uuid and resume with orderDrafts->retrieve(). orders->track() accepts a submission or draft response, polls up to the requested attempts and returns null while pending. It never resubmits.
- Catch ApiException for HTTP failures. Inspect errorCode, errors, response->status and response->requestId(). Specialized subclasses cover authentication, permissions, missing resources, conflicts, validation and rate limits. TransportException covers network and JSON decoding failures. The client makes one attempt. Bound any read retries and honor Retry-After. Inject a custom Transport or CurlTransport(timeoutSeconds: 5) to change the default 15-second timeout.
- Call Webhooks::verify() with untouched body bytes, a flat header map and the endpoint secret. It enforces a five-minute tolerance. Deduplicate verified event IDs per installation in durable storage before acknowledging. Preserve unknown events. Never log credentials, payloads, grants or one-time secrets.

## Local lab and verification

From the repository root, install the Python dependencies in requirements.txt for the shared lab. The driver uses PHP directly and can run without a Composer install. Only synthetic data belongs in the lab.

~~~sh
composer --working-dir=sdks/php install
composer --working-dir=sdks/php test
python3 -m sdks.php.tests.examples
make verify SDK=php
sdks/php/app/run
~~~

Open [the local lab](http://127.0.0.1:8731/) or [the PHP reference](http://127.0.0.1:8731/docs). Set PORT=0 for an available port. The shared UI launches the native PHP driver. The service and consent screen are simulated. The example tests run the [operation](examples/operations.php), [workflow](examples/workflows.php) and [guide](examples/guides.php) snippets using isolated fixtures and a recording transport. The reference is generated under build/docs/php. These tests do not establish live sandbox access.

Create a standalone archive from this directory with the following command.

~~~sh
composer archive --format=zip --dir=/tmp --file=uniscript-sender
~~~
