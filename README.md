# Uniscript Sender SDKs

Choose a server SDK to connect a sender, preview a prescription, submit an order and handle changes through signed webhooks. Each package exposes the same 73 HTTP operations. Each [GitHub release](https://github.com/UNILOOP/uniscript-sender-sdk/releases) includes installable packages and offline documentation.

**[Browse the developer documentation](https://uniloop.github.io/uniscript-sender-sdk/)** · [OAuth setup](https://uniloop.github.io/uniscript-sender-sdk/#oauth.authorize) · [Order creation](https://uniloop.github.io/uniscript-sender-sdk/#v1.orders.store)

Use the language selector to switch between the HTTP reference and any SDK while keeping your place. The site updates from `main`. For documentation pinned to an SDK version, use that release’s docs ZIP.

## Installation

Choose a language and run its installation block in your application directory. The commands use curl to download a pinned public release. No GitHub login or Uniscript server installation is required. To install a different release, change the `tag` value in the example.

| Installation guide | Runtime | Download |
|---|---|---|
| [Ruby](sdks/ruby/README.md#install-from-github-releases) | Ruby 3.1+ | Gem |
| [Python](sdks/python/README.md#install-from-github-releases) | Python 3.11+ | Wheel |
| [Go](sdks/go/README.md#install-from-github-releases) | Go 1.22+ | Go module tarball |
| [Java](sdks/java/README.md#install-from-github-releases) | Java 17+ | JAR and POM for Maven |
| [Node.js](sdks/node/README.md#install-from-github-releases) | Node 22.6+ | npm tarball |
| [PHP](sdks/php/README.md#install-from-github-releases) | PHP 8.2+ with curl | Composer ZIP |
| [.NET](sdks/dotnet/README.md#install-from-github-releases) | .NET 8+ | NuGet package |

For offline help, extract the full docs ZIP and open `reference/index.html`. Use the language selector to switch SDKs. To verify a downloaded asset on Linux, download `SHA256SUMS` alongside it and run `sha256sum --check --ignore-missing SHA256SUMS`.

## Hosted environments

| Use | Service origin | SDK environment |
|---|---|---|
| Development and testing (default) | https://dev.uniscript.com | `sandbox` |
| Live transactions | https://app.uniscript.com | `production` |

Start with synthetic data and credentials issued in development. Choose the environment when constructing the client. The SDK selects the service URL for API requests and OAuth. Register your own callback URL and store each environment’s keys, grants and webhook secrets separately. Switch to production only when ready to make live requests. Keep secrets in your server application.

## Request OAuth app credentials

If your application connects other sender organizations, ask your Uniscript contact to have a **Uniscript administrator register an OAuth application** and issue a client ID and client secret. Start with the sandbox. For direct access to your own organization, use the sender portal’s Developer credentials instead.

Include the following details in your request.

- Application name, publisher name and a brief description of the integration.
- Requested environments (`sandbox` or `production`) and the minimum permissions you need. For example, request `auth:test` and `pharmacies:read` for the connection test.
- Exact callback URLs for each deployment, including the port and path. Use HTTPS without fragments or embedded credentials. Only `localhost` and `127.0.0.1` may use HTTP. For the SDK test listener, register `http://localhost:8899/callback`.
- Any medication mode requirements (`standard` or `otc_only`), installation ID requirements, multiple installations per sender, and webhook domains. You can also provide HTTPS links for your homepage, logo and privacy policy.

### Example request

> Please register **Example Clinic Connector** by **Example Health** as a sandbox OAuth app. We need to verify connections and list pharmacies using `auth:test` and `pharmacies:read`. Our callback is `https://integrations.example.com/uniscript/callback`. Please enable standard medication mode and send the client ID and one-time client secret through a secure channel.

The administrator sees the full secret only when it is issued. Store it immediately in a server-side secret manager. Configure `UNISCRIPT_CLIENT_ID` and `UNISCRIPT_CLIENT_SECRET` for the examples. If the secret is lost, ask the administrator to rotate it. Never include secrets in the request or browser code.

Use these app credentials for OAuth. After a sender consents, store the returned signing credentials separately for that installation and use them for API requests.

## Develop from source

| SDK | Build and test from this checkout | Sample app after the build |
|---|---|---|
| [Ruby](sdks/ruby/README.md) | `make native SDK=ruby` | `make app SDK=ruby` |
| [Python](sdks/python/README.md) | `make native SDK=python` | `make app SDK=python` |
| [Go](sdks/go/README.md) | `make native SDK=go` | `make app SDK=go` |
| [Java](sdks/java/README.md) | `make native SDK=java` | `make app SDK=java` |
| [Node.js](sdks/node/README.md) | `make native SDK=node` | `make app SDK=node` |
| [PHP](sdks/php/README.md) | `make native SDK=php` | `make app SDK=php` |
| [.NET](sdks/dotnet/README.md) | `make native SDK=dotnet` | `make app SDK=dotnet` |

## Integrate a sender

1. Configure a sandbox key identifier and secret on the server, then test the credentials. For a hosted connection, redirect the user to Uniscript through the OAuth helper. Bind state and the PKCE verifier to the browser session, consume the callback once and store the issued credentials securely.
2. Search the catalog and inspect offering settings. Preview the quantity or dose, review eligible pharmacy options, pricing and blockers, and use the returned identifiers in the order. Uniscript performs the calculations.
3. Submit the patient, prescriber and medications together. Persist the external order ID and reuse the same idempotency key for retries of the same submission. Follow the draft until the order is available.
4. Use the order and fulfillment resources for status, documents, reroutes and cancellation. Webhook management requires an active installation. Verify each delivery against its raw bytes before parsing it, deduplicate events and acknowledge promptly.

The public sender contract includes offering settings and price previews. Standalone patient and provider administration, staff catalog editing, pricing requests, bills and settlements are outside this contract.

## Shared contract

The [OpenAPI 3.1 contract](contract/openapi.json) describes sender integration routes and outbound events. [Operation IDs](contract/operations.json) are shared by the SDK drivers, [case inputs](conformance/cases.json), [workflows](contract/workflows.json) and reference generator. Staff portal routes are excluded.

## Try the sample apps

Each sample app pairs a native SDK driver with the shared local UI. Use Python 3.11 or newer for the UI and test harness. Install the SDK runtime listed in its guide to run a native app. No Uniscript checkout, credentials or external API calls are needed to run the tests.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make test
make parallel-test
make docs
make app
```

Open [Sender lab](http://127.0.0.1:8731/) or [the HTTP reference](http://127.0.0.1:8731/docs). Use `PORT=0` for a free port. Use synthetic data only. The consent page is simulated. Each request, workflow and full run starts with its own local fixture. The fixture scripts illustrative outcomes and selected failure modes. It does not implement clinical calculations, all conditional validations or real sender permissions.

`make conformance` runs the reference driver. Use `make conformance SDK=go` or `make app SDK=go PORT=0` with an installed native driver. Run a single operation with `python -m conformance.runner --sdk go --only v1.auth.test`. Use `--json` for machine-readable results. Reports contain case status, never credentials. `make verify SDK=go` also checks the contract, generates the Go reference and tests the sample app over HTTP. `make verify-all` compares seven prebuilt drivers in parallel with the reference, tests their apps and generates the combined docs. Use `make native-all` to build and run native tests first.

## Test OAuth with hosted development

Use a disposable sandbox installation at https://dev.uniscript.com with synthetic data. Only the callback listener runs on your machine. Register `http://localhost:8899/callback` on a sandbox application that allows standard medication mode, multiple installations, `auth:test` and `pharmacies:read`. Set `UNISCRIPT_CLIENT_ID` and `UNISCRIPT_CLIENT_SECRET` in the test environment. Build the drivers with `make native SDK=<language>`.

Run `python3 -m conformance.local_oauth`, open [the callback app](http://localhost:8899/) and select a language. Sign in to Uniscript and choose a test organization. The harness holds a single pending PKCE request in memory. The selected native driver exchanges the code, signs two requests, revokes the installation and verifies that the old key returns HTTP 401. A denial ends the flow without exchanging a code.

Run `python3 -m conformance.local_oauth --reuse` separately to check code reuse. This deliberately exchanges the same code twice and expects Uniscript to reject the second exchange and invalidate the first grant. Use a new disposable installation for each test. Both modes affect the hosted sandbox and revoke the test installation. Stop the process when finished.

## Build local packages

Run `make packages` with all seven toolchains installed. It runs the native suites, compares the drivers and tests the sample apps before writing the gem, wheel, Go source archive, JAR, npm tarball, Composer ZIP and NuGet package to `build/packages/`. The Java JAR needs Gson on the classpath. For Go, extract the archive into a module directory and use the local replacement described in the Go guide. The packages contain the SDK libraries. Run the sample apps from the repository checkout.

## Driver interface

Place an executable at `sdks/<language>/driver`. Language IDs are `ruby`, `python`, `go`, `java`, `node`, `php` and `dotnet`. Each process starts at the repository root. Read one UTF-8 JSON object per line on stdin, call the public SDK and flush one JSON object per line on stdout. Keep diagnostics on stderr and redact sensitive fields. Driver startup and the first response share a ten-second timeout. Prebuild compiled drivers.

| Input | Meaning |
|---|---|
| `id` | Stable operation ID. Dispatch to the SDK method by ID. |
| `origin` | Loopback origin with assigned port, without /api. Use this per command. |
| `operation` | Matching manifest entry including verb, path, access class and scope. |
| `credentials` | Synthetic key_identifier, secret and environment for signed calls, client_id and client_secret for OAuth, or an empty object for registration. |
| `input` | Path parameters, query values, headers and optional JSON body. Preserve missing versus null. |

Return `{"status":200,"body":{...}}` with the entire decoded response including meta. Preserve HTTP failures in the same shape, even when the SDK raises an exception. For binary downloads use `{"status":200,"body":{"base64":"..."}}`. The runner checks call count, route, signature, normalized input, status and response. Disable retries in this mode. The negative cases intentionally send wrong credentials or invalid fields. The wire driver must allow those cases to reach the fixture. Keep SDK method implementations independent of the fixture.

For `webhooks.verify`, the command has only `id`, `credentials.secret`, `input.raw` and `input.headers`. Verify the exact UTF-8 bytes with a 300-second tolerance. Return `{"valid":true}` or `{"valid":false}`. Deduplication is a separate consumer concern. The runner tests original, modified and expired deliveries for each documented event. [Signing vectors](conformance/vectors.json) use PHP-generated canonical values and synthetic keys.

## Generate user documentation

`make docs` writes a self-contained HTML file and Markdown reference to `build/docs/reference/`. Each SDK contributes executable examples under `sdks/<language>/examples/`. Use the language's source extension (.rb, .py, .go, .java, .ts, .php or .cs). Mark example blocks with line comments. Use # in Ruby and Python or // in the other languages. The following illustrates the annotation format.

```text
// @uniscript v1.auth.test | Check the configured sandbox credentials.
client.auth.test()
// @uniscript end
```

Use actual native calls in independently tested example files. Keep installation and import instructions in the setup example. `python -m docgen --features` lists every required ID. Each language needs one described block for each guide, workflow and HTTP operation. The generator rejects missing, duplicate, unknown, empty and unterminated blocks. It embeds snippets directly from source, plus shared parameter lists, input examples, response schemas and signed event examples. Event pages share the verifier example. Run native tests to check example behavior. The generator checks coverage and extracts text without executing examples.

`make docs SDK=python` builds one native reference. `make docs-all` requires all seven. Use `make docs-archive` to produce `build/sender-docs.zip`. Extract the entire archive and open `reference/index.html` to switch languages while keeping the current operation. CI uploads the combined reference as the sender-docs artifact. Generated output is ignored by Git.

## Refresh the contract

Use the JSON route listing and controller-augmented API document from an isolated copy of the same upstream revision. The raw Scramble export omits webhook definitions. Do not run export commands in the sibling repository. Run `python contract/import.py routes.json document.json REVISION` here, inspect the generated diff and run `make test`. Titles, method-specific corrections and the signed-route filter are maintained alongside the importer.

The contract is based on local source and generated documentation. Some responses use open envelopes because upstream schemas lack field detail. Preserve additional fields. The offline suite tests interoperability with these fixtures. Live sandbox validation is separate.

## Publish a GitHub release

From the tested commit on main, push a new stable tag in `vMAJOR.MINOR.PATCH` format. For example, to release version 1.2.3, run the following once.

```sh
git tag -a v1.2.3 -m "Uniscript Sender SDKs v1.2.3"
git push origin refs/tags/v1.2.3
```

The [release workflow](https://github.com/UNILOOP/uniscript-sender-sdk/actions/workflows/release.yml) stamps a temporary copy with the tag version, validates the contract, runs all seven native suites and cross-language checks, builds the docs, and installs the packages in fresh projects. Only a successful tag build publishes a GitHub release. The workflow leaves registries untouched. Use a new tag for each release.

To rehearse, select **Run workflow** on the release workflow and enter a stable tag. Manual runs only upload a seven-day Actions artifact. Locally, with the build toolchains installed, run `python3 scripts/release.py v1.2.3` followed by `python3 scripts/check_install.py v1.2.3`. Assets land in `build/release/v1.2.3/`.
