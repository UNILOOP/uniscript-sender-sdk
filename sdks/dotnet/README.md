# Uniscript Sender for .NET

Use .NET 8 or later. The NuGet package uses the .NET runtime libraries and has no third-party runtime dependencies.

[Browse the SDK reference and examples](https://uniloop.github.io/uniscript-sender-sdk/dotnet/)

## Install from GitHub Releases

Run in your project directory. Keep the package in a local NuGet source for future restores.

```sh
tag=v1.1.0
v=${tag#v}
base="https://github.com/UNILOOP/uniscript-sender-sdk/releases/download/$tag"
curl -fsSLO "$base/Uniscript.Sender.$v.nupkg"
dotnet add package Uniscript.Sender --version "$v" --source "$PWD"
```

## Hosted environments

Development uses https://dev.uniscript.com (sandbox) by default. Use synthetic data and sandbox credentials. No local Uniscript server is needed.

Production uses https://app.uniscript.com and requires separate live credentials. Pass "production" as the third Credentials argument. For OAuth pass SenderClient.ProductionOrigin as the first SenderClient argument.

## Request OAuth app credentials

Ask a Uniscript administrator to register your application and issue a client ID and client secret. Include the app and publisher names, exact HTTPS callback URLs, requested environment, minimum scopes and any webhook domains or installation requirements. See the [example request](https://github.com/UNILOOP/uniscript-sender-sdk#request-oauth-app-credentials).

Store the one-time secret on your server. Use `UNISCRIPT_CLIENT_ID` and `UNISCRIPT_CLIENT_SECRET` for the examples. Ask the administrator to rotate a lost secret. After consent, sign API calls with the credentials returned for that sender installation.

## Install and authenticate

Build a local package from the repository root with `sdks/dotnet/build`. Install into a consumer with `dotnet add package Uniscript.Sender --version 0.1.0 --source /absolute/path/to/sdks/dotnet/artifacts`. No public registry is required.

```csharp
using Uniscript.Sender;

var client = new SenderClient(credentials: new Credentials(keyIdentifier, secret));
var test = await client.Auth.TestAsync();
Console.WriteLine(test.RequestId);
```

Use the trusted HTTPS origin without a path. Credentials default to sandbox. Pass `"production"` as the third argument to Credentials only for live keys. Keep credentials and grants in a server-side secret store. The default HTTP transport disables redirects, shares connections and uses a 30-second timeout. If you supply your own HttpClient, disable automatic redirects and automatic retries to avoid leaking credentials or duplicating writes.

## Connect via OAuth

```csharp
var app = new SenderClient(application: new OAuthApplication(clientId, clientSecret));
var request = app.OAuth.Begin(callbackUri, ["auth:test", "pharmacies:read"]);
```

Keep the PendingAuthorization object in the user's server-side session for up to five minutes. Redirect the browser to request.Url. Remove the matching request atomically before handling the callback. For distributed deployments use session affinity or manage distributed state, verifier and expiry yourself and call ExchangeCodeAsync directly. Never retry an authorization code exchange. The service may revoke a connection if the same code is submitted again.

```csharp
var grant = await app.OAuth.CompleteAsync(request, returnedState, code, error);
var connected = new SenderClient(credentials: Credentials.FromGrant(grant));
await connected.Auth.TestAsync();
```

Retain connection_id, organization, environment, scope and installation details from grant.Body for disconnect and credential rotation. Use `app.OAuth.RevokeAsync(new { connectionId })` on disconnect. Webhook management requires an active OAuth installation.

## Preview and submit

```csharp
var preview = await client.OrderSelection.ResolveQuantityAsync(entryId, 30m, "tablet", "lowest_price");
var doses = await client.OrderSelection.ResolveDoseAsync(conceptId, "once_daily", 30);
var receipt = await client.Orders.SubmitAsync(reviewedOrder, persistedKey);
var result = await client.Orders.TrackAsync(receipt, cancellationToken: cancellationToken);
```

Resource methods accept named path arguments and anonymous objects, dictionaries or JsonNode trees for request fields. Object properties serialize as snake case. Dictionary keys are preserved. Explicit nulls are retained in request bodies. Read Data, Meta, RequestId and Status or deserialize the data through `ReadData<T>()`. Evidence downloads use Bytes. For custom or package-specific terms call `OfferingEntriesResolutionAsync` or `DoseResolutionAsync` with the complete payload. Keep server eligibility, pricing and routing decisions authoritative.

Persist the idempotency key before submitting a new order. Reuse it only for the same logical request and unchanged body. A held order can remain pending beyond the bounded polling window. Resume from the saved receipt on TimeoutException. Read terminal draft states before treating a result as a submitted order.

Catch SenderException for non-success HTTP responses, including ValidationException, ConflictException and RateLimitException. Inspect Code, RequestId and Response.Status without logging raw bodies. Transport errors use HttpRequestException and cancellation uses OperationCanceledException. Never automatically replay writes.

For signed webhooks call `Webhooks.Verify(rawBytes, headers, endpointSecret)` before parsing JSON. Verify unmodified bytes, then deduplicate by installation and event ID in durable storage. The default timestamp tolerance is 300 seconds.

## Development

From the repository root run `sdks/dotnet/build`, then `make verify SDK=dotnet`. Launch the local sample with `sdks/dotnet/app/run --port 0`. This runs the shared offline browser interface through the compiled .NET SDK. The launcher needs Python and the repository requirements. It uses synthetic credentials only.

Regenerate the resource methods, app dispatch and example calls with `python3 sdks/dotnet/generate.py`. Run `make docs SDK=dotnet` to create the full HTML and Markdown references under build/docs/dotnet. The examples project compiles guides and exercises all generated requests against an in-memory transport.
