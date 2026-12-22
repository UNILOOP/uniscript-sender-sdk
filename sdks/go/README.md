# Uniscript for Go

Go 1.22+ · standard library only · server-side use

[Browse the SDK reference and examples](https://uniloop.github.io/uniscript-sender-sdk/go/)

## Install from GitHub Releases

Run inside your Go module. Keep the extracted directory alongside go.mod.

```sh
tag=v1.1.0
v=${tag#v}
base="https://github.com/UNILOOP/uniscript-sender-sdk/releases/download/$tag"
curl -fsSLO "$base/uniscript-sender-go-$v.tar.gz"
dir="./third_party/uniscript-$v"
mkdir -p "$dir"
tar -xzf "uniscript-sender-go-$v.tar.gz" -C "$dir"
module=github.com/uniloop/uniscript-sender-sdk/sdks/go
go mod edit -replace="$module=$dir"
go mod edit -require="$module@v0.0.0"
```

## Hosted environments

Development uses https://dev.uniscript.com (sandbox) by default. Use synthetic data and sandbox credentials. No local Uniscript server is needed.

Production uses https://app.uniscript.com and requires separate live credentials. Set Config.Environment to "production" for direct keys and OAuth.

## Request OAuth app credentials

Ask a Uniscript administrator to register your application and issue a client ID and client secret. Include the app and publisher names, exact HTTPS callback URLs, requested environment, minimum scopes and any webhook domains or installation requirements. See the [example request](https://github.com/UNILOOP/uniscript-sender-sdk#request-oauth-app-credentials).

Store the one-time secret on your server. Use `UNISCRIPT_CLIENT_ID` and `UNISCRIPT_CLIENT_SECRET` for the examples. Ask the administrator to rotate a lost secret. After consent, sign API calls with the credentials returned for that sender installation.

## Install from source

From the SDK checkout run `go test ./...`. In a separate application use a local module replacement until the module is published.

```sh
go mod edit -replace github.com/uniloop/uniscript-sender-sdk/sdks/go=/absolute/path/to/sdks/go
go get github.com/uniloop/uniscript-sender-sdk/sdks/go
```

## First request

```go
package main

import (
    "context"
    "fmt"
    "log"
    "os"

    uniscript "github.com/uniloop/uniscript-sender-sdk/sdks/go"
)

func main() {
    client, err := uniscript.NewClient(uniscript.Config{
        KeyIdentifier: os.Getenv("UNISCRIPT_KEY"),
        Secret: os.Getenv("UNISCRIPT_SECRET"),
        Environment: "sandbox",
    })
    if err != nil { log.Fatal(err) }
    response, err := client.Auth.Test(context.Background(), uniscript.Params{})
    if err != nil { log.Fatal(err) }
    fmt.Println(response.StatusCode, response.Meta.RequestID)
}
```

Supply an HTTPS origin without the API prefix. HTTP is limited to loopback. A client can be reused concurrently. Use a separate client per tenant and credential set. Set a context deadline on each call. The default HTTP timeout is 30 seconds and responses are capped at 32 MiB. Configure `HTTPClient` and `MaxResponseBytes` to override those defaults.

## Integration patterns

- Start consent with `client.OAuth.Begin` on an application client configured with ClientID and ClientSecret. Keep the returned authorization in a server-side session. Redirect only to its URL. Complete it once within five minutes with the callback query. Persist the grant securely and construct a signed client using `client.WithGrant`. For distributed session stores use the lower-level Token method with your own single-use state and verifier store.
- Use `client.Offerings.List`, `client.Preview` and `client.Orders.Submit` to select an offering and place an order. Preserve the reviewed quantity or dose inputs and the original idempotency key. Check both submitted order and held draft outcomes. `OrderDrafts.WaitForOrder` requires a bounded context.
- Use `Params.Query` for GET filters. Supply lists and nested maps without brackets in the root key. Use `Params.Body` for structs, Fields or json.RawMessage. Preserve exact values using json.Number. Resource methods accept open fields for operation-specific extensions. The SDK leaves final eligibility and validation decisions to the service.
- `Response.DecodeData` decodes the data envelope, `Response.Next` supplies the next filtered page, and `Response.Raw` preserves JSON or binary evidence. Never log credentials or raw bodies. API failures return a response and an error compatible with `errors.As` and `*uniscript.APIError`. No automatic application-level retries.
- Verify original bytes using `ParseEvent`, deduplicate IDs per installation, and acknowledge after durable storage. Unknown event types retain their original JSON bytes. Webhook management requires an active installation.

## Examples and local app

See [guides](examples/guides.go) and [resource examples](examples/resources.go). From the repository root run `make docs SDK=go` for HTML and Markdown. Run `sdks/go/app/run` to launch the shared local UI using the native Go driver. Set PORT to select another port. Only synthetic data is supported. See [sample app](app/README.md).

Run `go build -buildvcs=false -o .bin/driver ./cmd/driver` in this folder before `make verify SDK=go` at the repository root on a cold toolchain. Refresh generated resources with `python3 internal/generate.py` after contract changes. The consumer package imports no generator, runner or playground code.
