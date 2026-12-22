# Uniscript sender contract and test lab

The [OpenAPI 3.1 contract](contract/openapi.json) describes sender integration routes and outbound events. [Operation IDs](contract/operations.json) are shared by the SDK drivers, [case inputs](conformance/cases.json), [workflows](contract/workflows.json) and reference generator. Staff portal routes are excluded.

## Run locally

Use Python 3.11 or newer. No Uniscript checkout, credentials or external API calls are needed to run the tests.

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

`make conformance` runs the reference driver. Use `make conformance SDK=go` or `make app SDK=go PORT=0` with an installed native driver. Run a single operation with `python -m conformance.runner --sdk go --only v1.auth.test`. Use `--json` for machine-readable results. Reports contain case status, never credentials. `make verify SDK=go` also checks the contract and generates the Go reference. `make verify-all` requires every language driver and every documentation example.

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

`make docs SDK=python` builds one native reference. `make docs-all` requires all seven. CI generates downloadable references for each SDK folder present. Generated output is ignored by Git.

## Refresh the contract

Use the JSON route listing and controller-augmented API document from an isolated copy of the same upstream revision. The raw Scramble export omits webhook definitions. Do not run export commands in the sibling repository. Run `python contract/import.py routes.json document.json REVISION` here, inspect the generated diff and run `make test`. Titles, method-specific corrections and the signed-route filter are maintained alongside the importer.

The contract is based on local source and generated documentation. Some responses use open envelopes because upstream schemas lack field detail. Preserve additional fields. The offline suite tests interoperability with these fixtures. Live sandbox validation is separate.
