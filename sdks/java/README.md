# Uniscript Sender for Java

Use the Java 17+ server SDK to connect a sender, resolve a catalog item, submit orders and verify signed events. One client owns one credential and one service origin. The client and immutable request parameters can be reused concurrently.

## Install from GitHub Releases

Sign in with `gh auth login` using an account with repository access. Use the Maven dependency below with the downloaded version. Maven resolves Gson from the supplied POM.

```sh
repo=UNILOOP/uniscript-sender-sdk
tag=$(gh release view -R "$repo" --json tagName --jq .tagName)
v=${tag#v}
gh release download "$tag" -R "$repo" -p "uniscript-sender-$v.jar" -p "uniscript-sender-$v.pom"
mvn install:install-file -Dfile="uniscript-sender-$v.jar" -DpomFile="uniscript-sender-$v.pom"
```

## Maven dependency

Replace `0.1.0` with the value of `$v` for a release. To build from source instead, run `mvn install` from the SDK directory and use the version from pom.xml.

```xml
<dependency>
  <groupId>com.uniloop</groupId>
  <artifactId>uniscript-sender</artifactId>
  <version>0.1.0</version>
</dependency>
```

For a standalone build on Linux, `./build` compiles the JAR, examples, driver and tests with JDK 17+. It downloads Gson 2.13.2 from Maven Central and verifies its checksum. Set `GSON_JAR` to an existing copy to build offline. Put both `target/uniscript-sender-0.1.0.jar` and `target/gson.jar` on the classpath. The SDK has no runtime dependency on the test server, generator or repository.

## Make a signed request

```java
import com.uniloop.uniscript.*;
import java.net.URI;
import java.math.BigDecimal;
import java.util.*;

URI origin = URI.create(System.getenv("UNISCRIPT_ORIGIN"));
SenderClient client = SenderClient.signed(origin, System.getenv("UNISCRIPT_KEY"),
        System.getenv("UNISCRIPT_SECRET"), "sandbox");
Response connection = client.auth().test();
Response catalogs = client.selection().listOfferings(
        Params.empty().query(Map.of("include_dose_fulfillment", true)));
```

Supply an HTTPS origin without a path. Loopback HTTP is supported for local fixtures. The client sends signed requests without following redirects. Store credentials and webhook secrets in a secret manager and keep patient data out of logs.

## Connect with OAuth

```java
SenderClient app = SenderClient.application(origin, clientId, clientSecret, "sandbox");
Authorization pending = app.authorize(redirectUri,
        List.of("auth:test", "pharmacies:read"), Map.of());
URI consent = pending.url();
```

Bind the pending object to the current server session and redirect the browser to consent. Supply the registered installation identifier and medication mode in the options map if required by the application. On callback, remove the object from the session and exchange once.

```java
Response grant = pending.complete(state, code, error);
SenderClient connected = SenderClient.fromGrant(origin, grant.body());
connected.auth().test();
```

Keep the full grant encrypted and scoped to the returned sender, environment and installation. On disconnect call `app.oauth().revoke(Params.empty().withField("connection_id", connectionId))`. A denied, expired or mismatched callback throws `SecurityException`. An ambiguous authorization code exchange requires a fresh consent session.

## Resolve, then submit

```java
Response quote = client.selection().resolveOffering(entryId,
        Params.quantity(new BigDecimal("30"), "tablet"));
Response preview = client.selection().resolveDose(
        Params.dose(conceptId, "once_daily", 30)
            .amount(new BigDecimal("2.5"), "mg")
            .withField("offering_catalog_entry_uuid", entryId));
```

Review the returned options, pricing and blockers. The sender service determines eligibility and pricing. When ready, create `Params.order(externalId, patient, prescriber, medications, savedKey)` with your original intake terms and required clinical fields. Save the external ID and idempotency key before sending.

```java
Response accepted = client.orders().create(submission);
accepted.orderId().ifPresent(id -> client.orders().retrieve(id));
accepted.draftId().ifPresent(id -> client.drafts().retrieve(id));
```

For deferred patient selection, poll draft status with a bounded timeout. Submission is never retried by application-level SDK logic. A transport timeout may mean the server accepted the order. Reconcile before retrying. Use `Response.data()` for Gson JSON, `dataAs(MyType.class)` for your model, `body()` for the complete envelope or `bytes()` for evidence downloads. Inspect `ApiException.kind()`, `code()`, `response().requestId()` and `retryAfter()` for HTTP failures.

## Webhook receiver

Call `Webhooks.parse(rawBytes, headers, endpointSecret)` before processing an event. Read exact bytes, avoid JSON reserialization and use a trusted system clock. Persist event IDs per endpoint for deduplication, durably enqueue work and only then acknowledge delivery. Signature verification is separate from event deduplication.

## Sample app, reference and tests

From this repository root with Python dependencies installed:

```sh
sdks/java/test
sdks/java/app/start
```

Open the printed loopback URL. The Java bridge in `app/Driver.java` runs the native SDK behind the shared playground. Use only synthetic inputs. Browse `build/docs/java/index.html` for every method, workflow and event. `examples/Guide.java` contains the integration cookbook. `examples/Operations.java` provides executable operation examples for synthetic inputs.

Regenerate Java resource methods and operation examples after contract changes with `python3 sdks/java/tools/generate.py`. Review method mappings before accepting generated changes.
