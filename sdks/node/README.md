# Uniscript Sender for Node.js

A server-side ESM client for Node 22.6+ with TypeScript declarations and no runtime dependencies. It covers all 73 sender operations. The SDK selects the hosted origin automatically.

[Browse the SDK reference and examples](https://uniloop.github.io/uniscript-sender-sdk/node/)

## Install from GitHub Releases

Keep the tarball at the same relative path for future npm installs.

```sh
tag=v1.1.0
v=${tag#v}
base="https://github.com/UNILOOP/uniscript-sender-sdk/releases/download/$tag"
curl -fsSLO "$base/uniscript-sender-$v.tgz"
npm install "./uniscript-sender-$v.tgz"
```

## Hosted environments

Development uses https://dev.uniscript.com (sandbox) by default. Use synthetic data and sandbox credentials. No local Uniscript server is needed.

Production uses https://app.uniscript.com and requires separate live credentials. Set credentials.environment to 'production' for direct keys. For OAuth set environment: 'production' on the app client and omit environment from authorize().

## Request OAuth app credentials

Ask a Uniscript administrator to register your application and issue a client ID and client secret. Include the app and publisher names, exact HTTPS callback URLs, requested environment, minimum scopes and any webhook domains or installation requirements. See the [example request](https://github.com/UNILOOP/uniscript-sender-sdk#request-oauth-app-credentials).

Store the one-time secret on your server. Use `UNISCRIPT_CLIENT_ID` and `UNISCRIPT_CLIENT_SECRET` for the examples. Ask the administrator to rotate a lost secret. After consent, sign API calls with the credentials returned for that sender installation.

## Install locally

From this directory, run `npm ci && npm pack`. In a consuming project install the resulting archive with `npm install /path/to/uniscript-sender-0.1.0.tgz`. The package name is `@uniscript/sender`. Publication is separate.

```ts
import { Uniscript, paginate } from '@uniscript/sender';

const client = new Uniscript({
  credentials: {
    key_identifier: process.env.UNISCRIPT_KEY!,
    secret: process.env.UNISCRIPT_SECRET!,
    environment: 'sandbox',
  },
});

const {body} = await client.auth.test();
for await (const order of paginate(client.orders.list, {per_page: 25})) {
  // Process each order within the originating organization.
}
```

Use a sandbox with synthetic data. Request the minimum scopes for each workflow. Public sender registration works with `new Uniscript({})`. Keep secrets, request bodies and responses out of logs. The SDK signs the same bytes that it sends with a fresh timestamp and nonce per request. Redirects and automatic retries are disabled. The default request timeout is 30 seconds. Configure `timeoutMs` on the client or pass an AbortSignal via request options.

## Resources

Call methods with path identifiers in route order, a query or body object and optional request options. For example, `client.orders.retrieve(orderId)`, `client.orders.attachments.create(orderId, attachment)` and `client.orders.create(order, {idempotencyKey: key})`. Each returns `{status, headers, body}`. JSON envelopes retain data, meta, links and additional fields. Evidence downloads return a Uint8Array in body.

See the [operation calls](examples/operations.ts), [guides](examples/guides.ts) and [workflows](examples/workflows.ts) for runnable examples. Replace synthetic identifiers and store newly returned identifiers in your own application.

- Generate a key once with `idempotencyKey()` and save it with the original submission and external ID. Reuse the key only for identical requests. Fulfillment creation requires a key.
- Use `resolveQuantity(entryId, terms)` or `resolveDose(terms)` for server-provided pricing, options and blockers. Supply a dose variation or a string amount and unit, frequency, concept and days supply. Keep unknown prices distinct from zero. All dosing and fulfillment decisions stay with the service.
- Save the intake response before `client.trackOrder(body.data)`. A null order UUID means the intake is awaiting patient selection. Tracking checks the draft every two seconds by default for up to one minute, then retrieves the selected order when available. Resume with the saved intake after a timeout. Never resubmit to poll.
- `paginate` follows page metadata, next links and fulfillment cursors while preserving filters. It never forwards credentials to response-provided URLs.
- Catch `ApiError` for status, code, requestId, errors, body and retryAfter. Subclasses include `AuthenticationError`, `PermissionError`, `ConflictError`, `ValidationError` and `RateLimitError`. Respect Retry-After for bounded read retries. Network failures raise `TransportError`. Abort and timeout reasons propagate.

## OAuth and events

```ts
const app = new Uniscript({
  app: {
    client_id: process.env.UNISCRIPT_CLIENT_ID!,
    client_secret: process.env.UNISCRIPT_CLIENT_SECRET!,
  },
});
const {url, session} = app.oauth.authorize({
  redirect_uri: 'https://client.example.test/callback',
  scope: 'auth:test',
});
```

Save the 10-minute session server-side, bound to the initiating browser. Redirect to `url`. At callback, atomically retrieve and delete the saved session, then call `app.oauth.callback(callbackUrl.searchParams, session)`. It checks state and expiry before exchanging the code with the original PKCE verifier. Handle `AuthorizationError` for invalid state or denied consent. Start fresh consent on a failed exchange. Store the grant securely by organization, environment and installation. Pass it as `credentials` to a new client. Disconnect with `app.oauth.revoke({connection_id: grant.connection_id})`.

Only permitted installation keys can manage webhook endpoints. Store one-time secrets immediately. Use `constructEvent(rawBytes, headers, endpointSecret)` on the original request bytes before JSON parsing. The verifier enforces a five-minute tolerance and constant-time signature comparison. Persist and deduplicate by installation and event ID before acknowledging. Preserve unknown types and versions for review.

## Develop and run the local lab

```sh
npm ci
npm test
scripts/smoke.sh
npm run generate
cd ../..
python3 -m pip install -r requirements.txt
make verify SDK=node
PORT=8731 sdks/node/app/run
```

The [local app](http://127.0.0.1:8731/) uses the shared Python playground and the native Node JSONL driver. The driver runs TypeScript source directly using Node's type stripping flag. It needs no package build. Generated HTML and Markdown land in `build/docs/node/`. The generator reads the shared OpenAPI, operation metadata and case inputs to update resource types, methods, dispatch metadata and example calls. The published package contains compiled JavaScript, declarations and examples. Offline checks use synthetic fixtures and do not establish live sandbox compatibility.
