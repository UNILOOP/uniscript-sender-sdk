# Uniscript Sender for Ruby

Use Ruby 3.1 or later. The gem uses Net::HTTP and OpenSSL and includes the resource methods and examples for all 73 operations. It runs independently of the contract files and the Python test lab.

[Browse the SDK reference and examples](https://uniloop.github.io/uniscript-sender-sdk/ruby/)

## Install from GitHub Releases

RubyGems resolves the base64 dependency.

```sh
tag=v1.1.0
v=${tag#v}
base="https://github.com/UNILOOP/uniscript-sender-sdk/releases/download/$tag"
curl -fsSLO "$base/uniscript-sender-$v.gem"
gem install --no-document "./uniscript-sender-$v.gem"
```

## Hosted environments

Development uses https://dev.uniscript.com (sandbox) by default. Use synthetic data and sandbox credentials. No local Uniscript server is needed.

Production uses https://app.uniscript.com and requires separate live credentials. Set environment: "production" on Client for direct keys and OAuth.

## Request OAuth app credentials

Ask a Uniscript administrator to register your application and issue a client ID and client secret. Include the app and publisher names, exact HTTPS callback URLs, requested environment, minimum scopes and any webhook domains or installation requirements. See the [example request](https://github.com/UNILOOP/uniscript-sender-sdk#request-oauth-app-credentials).

Store the one-time secret on your server. Use `UNISCRIPT_CLIENT_ID` and `UNISCRIPT_CLIENT_SECRET` for the examples. Ask the administrator to rotate a lost secret. After consent, sign API calls with the credentials returned for that sender installation.

## Install locally

From `sdks/ruby`, build and install the local package. Install the `base64` gem first if your Ruby distribution omits it.

```sh
gem build uniscript-sender.gemspec
gem install --local uniscript-sender-0.1.0.gem
```

For Bundler, add `gem "uniscript-sender", path: "path/to/sdks/ruby"` to your Gemfile.

## Make your first request

Create sandbox credentials with `auth:test` and the scopes needed for your queries in the sender portal. Set the origin to the service's HTTPS origin without `/api`. HTTP is allowed on loopback for local tests.

```ruby
require "uniscript"

client = Uniscript::Client.new(
  key_identifier: ENV.fetch("UNISCRIPT_KEY"),
  secret: ENV.fetch("UNISCRIPT_SECRET"),
  environment: "sandbox"
)

response = client.auth.test
request_id = response.meta["request_id"]
orders = client.orders.list(query: { status: %w[accepted validated], per_page: 10 })
first_twenty = orders.auto_paging_each.take(20)
```

Resource methods accept positional path IDs and optional `query:`, `body:`, `idempotency_key:` and `headers:` keywords. Passing `body: nil` sends JSON null. Omitting it sends no JSON body. Read `status`, `headers`, `body`, `data` and `meta` from a response. JSON keys are strings. Evidence downloads return bytes in `body`. Pagination retains filters for page and `before` cursors.

## Connect a sender via OAuth

Use the application secret only on your server. Keep the pending authorization in a server-side object store bound to the initiating session. The object includes a mutex and must stay in memory. In distributed applications persist state, expiry, redirect URI and a PKCE verifier in your own store, consume state atomically, then call `app.oauth.exchange(code:, redirect_uri:, code_verifier:)`.

```ruby
app = Uniscript::Client.new(environment: "sandbox",
                             client_id: ENV.fetch("UNISCRIPT_CLIENT_ID"),
                             client_secret: ENV.fetch("UNISCRIPT_CLIENT_SECRET"))
pending = app.oauth.authorize(redirect_uri: "https://client.example.test/callback",
                              scopes: %w[auth:test pharmacies:read])
# Save pending, then redirect the browser to pending.url.
# In the callback, retrieve and delete pending from the session.
grant = app.oauth.callback(pending, state: params["state"], code: params["code"],
                           error: params["error"]).body
installation = app.installation(grant)
installation.auth.test
# On an explicit disconnect, call app.oauth.disconnect(grant.fetch("connection_id")).
```

Authorization supports `installation_id:`, `organization_hint:`, `medication_mode:` and `ttl:` (600 seconds by default). Reject `Uniscript::StateError` and handle `Uniscript::ConsentError` without retrying. Reusing an exchanged code may revoke the grant. Store the grant securely per organization, environment and installation. Use an active installation for webhook management and an eligible UniEMR client for UniEMR provisioning.

## Preview and submit

```ruby
selection = client.order_selection
catalogs = selection.list_offering_catalogs(query: { include_dose_fulfillment: true })
entry = catalogs.data.first.fetch("entries").first
preview = selection.quantity(entry.fetch("uuid"), quantity: 30, unit: "tablet",
                              offering_resolution_strategy: "lowest_price")
price = preview.data.dig("selected_option", "pricing", "total")
dose = selection.dose(drug_concept_uuid: entry.fetch("drug_concept_uuid"),
                      frequency: "once_daily", days_supply: 30,
                      dose_amount: "2.5", dose_unit: "mg")
blockers = dose.data["blockers"]
```

This synthetic example assumes a populated catalog. Check availability and blockers before choosing an item. Supply a variation UUID or an exact amount and unit. Omit both to discover variations. Preserve server ordering and unknown prices. Only the server determines eligibility, plans and prices.

See [the order builder](examples/guides.rb) for a complete synthetic payload. Persist a stable external ID and a unique key with the exact payload before submitting. Reuse that key only for the same submission. Fulfillment creation requires an idempotency key.

```ruby
submission = client.orders.create(body: saved_order, idempotency_key: saved_key)
begin
  order = client.orders.track(submission, timeout: 30, interval: 2)
rescue Uniscript::DraftPending => pending
  # Persist pending.draft_id and resume later with client.orders.wait_for_draft(id).
  invitation = pending.response.data["patient_selection"]
end
```

Tracking retrieves the immediate order or polls the patient selection draft without submitting again. Polling timeout limits the wait between requests. In-flight calls use the client's network timeouts.

## Verify events

```ruby
if Uniscript::Webhooks.verify(raw: raw_request_body, headers: request_headers, secret: endpoint_secret)
  event = JSON.parse(raw_request_body)
  # Deduplicate by installation and signed event ID before durable acceptance.
end
```

Pass the unmodified bytes and original HTTP header names. The verifier checks v1 signatures and a 300-second timestamp tolerance. Preserve unfamiliar event versions and fields. Save endpoint secrets when created or rotated and keep sensitive payloads out of logs.

## Handle errors

Rescue `Uniscript::APIError` for HTTP failures. Its subclasses include `AuthenticationError`, `PermissionError`, `NotFoundError`, `ConflictError`, `ValidationError`, `OAuthError`, `RateLimitError` and `ServerError`. Inspect `status`, `code`, `description`, `request_id`, `errors`, `retry_after` or the full `response`. Transport failures raise `ConnectionError`. Invalid JSON raises `InvalidResponseError`.

Network timeout defaults to 30 seconds per operation. Retries are disabled by default. Set `max_retries: 2` on the client for bounded GET retries on connection failures, 429 or server errors. Each retry is signed again. Retry-After delays over 30 seconds surface the original error to the caller. Mutations never retry automatically.

## Try the sample app and tests

From the repository root, install the Python dependencies in `requirements.txt` for the shared sandbox and documentation generator. The native tests use Minitest.

```sh
ruby -Isdks/ruby/lib sdks/ruby/test/sdk_test.rb
make verify SDK=ruby
PORT=8731 sdks/ruby/app/run
```

Open [Sender lab](http://127.0.0.1:8731/) to send synthetic requests through the Ruby driver and inspect [the Ruby reference](http://127.0.0.1:8731/docs). The local fixture simulates consent and selected results. Use synthetic data only. Browse [operation calls](examples/operations.rb) and [workflows](examples/workflows.rb) or open the generated reference under `build/docs/ruby/`.
