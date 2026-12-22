import com.google.gson.*;
import com.uniloop.uniscript.*;
import java.math.BigDecimal;
import java.net.URI;
import java.util.*;

/** Independent cookbook snippets. Method arguments are supplied by the host application. */
public final class Guide {
    public SenderClient setup() {
        // @uniscript setup | Install com.uniloop:uniscript-sender:0.1.0 with Maven and import com.uniloop.uniscript.* on Java 17+.
        URI origin = URI.create(System.getenv("UNISCRIPT_ORIGIN"));
        SenderClient registration = SenderClient.publicClient(origin);
        // @uniscript end
        return registration;
    }

    public SenderClient connect(URI origin) {
        // @uniscript credentials | Read a direct sandbox credential from your server environment.
        SenderClient client = SenderClient.signed(origin, System.getenv("UNISCRIPT_KEY"),
                System.getenv("UNISCRIPT_SECRET"), "sandbox");
        // @uniscript end
        return client;
    }

    public Authorization begin(URI origin, URI redirect) {
        // @uniscript oauth.authorize | Store pending in the initiating session before redirecting the browser to consent.
        SenderClient application = SenderClient.application(origin,
                System.getenv("UNISCRIPT_CLIENT_ID"), System.getenv("UNISCRIPT_CLIENT_SECRET"), "sandbox");
        Authorization pending = application.authorize(redirect,
                List.of("auth:test", "pharmacies:read"), Map.of());
        URI consent = pending.url();
        // @uniscript end
        return pending;
    }

    public SenderClient finish(Authorization pending, URI origin, String state, String code, String error) {
        // @uniscript oauth.callback | Remove pending from the session and pass the callback values once. Store the grant securely.
        Response grant = pending.complete(state, code, error);
        SenderClient client = SenderClient.fromGrant(origin, grant.body());
        // @uniscript end
        return client;
    }

    public boolean auth(SenderClient client) {
        // @uniscript signing | The client signs serialized bytes automatically and supplies a fresh timestamp and nonce.
        Response test = client.auth().test();
        boolean authenticated = test.data().getAsJsonObject().get("authenticated").getAsBoolean();
        // @uniscript end
        return authenticated;
    }

    public List<JsonElement> list(SenderClient client) {
        // @uniscript pagination | Accumulate rows across at most five pages while preserving filters.
        var rows = new ArrayList<JsonElement>();
        Params filters = Params.empty().query(Map.of("per_page", 20));
        for (Response page : SenderClient.pages(client.orders()::list, filters, 5)) {
            page.data().getAsJsonArray().forEach(rows::add);
        }
        // @uniscript end
        return rows;
    }

    public String errors(SenderClient client) {
        // @uniscript errors | Surface a safe failure category. Keep full error bodies out of logs.
        try {
            return client.auth().test().requestId();
        } catch (ApiException e) {
            return e.kind().name() + " " + e.response().requestId();
        } catch (TransportException e) {
            return e.kind().name();
        }
        // @uniscript end
    }

    public Params order(String externalId, Object patient, String provider, String entry, String savedKey) {
        // @uniscript orders.build | Supply current patient demographics and persist a unique key for this submission.
        var line = Map.of("requested_name", "Example item", "offering_catalog_entry_uuid", entry,
                "quantity", 30, "unit", "tablet", "directions", "Synthetic example only");
        Params request = Params.order(externalId, patient, Map.of("profile_uuid", provider), List.of(line), savedKey)
                .withField("order_kind", "new").withField("clinical_safety", Map.of("allergy_status", "no_known"));
        // @uniscript end
        return request;
    }

    public Response resolve(SenderClient client, String entry) {
        // @uniscript offerings.resolve | Compare eligible candidates and prices for a quantity without changing the sender default.
        Params quote = Params.quantity(new BigDecimal("30"), "tablet")
                .withField("offering_resolution_strategy", "lowest_price");
        Response preview = client.selection().resolveOffering(entry, quote);
        // @uniscript end
        return preview;
    }

    public Optional<String> track(SenderClient client, Response accepted) {
        // @uniscript orders.track | Check once per scheduled refresh. Stop after the configured deadline or any terminal state.
        if (accepted.orderId().isPresent()) return accepted.orderId();
        String draft = accepted.draftId().orElseThrow();
        Response current = client.drafts().retrieve(draft);
        return current.orderId();
        // @uniscript end
    }

    public JsonObject verify(byte[] raw, Map<String,String> headers, String endpointSecret) {
        // @uniscript webhooks.verify | Verify bytes before parsing and persist the event ID for deduplication.
        JsonObject event = Webhooks.parse(raw, headers, endpointSecret);
        String eventId = event.get("event_id").getAsString();
        // @uniscript end
        return event;
    }

    public String route(JsonObject event) {
        // @uniscript webhooks.unknown | Route verified events by type and retain new types for later processing.
        return switch (event.get("event_type").getAsString()) {
            case "webhook.test" -> "test";
            case "order.accepted" -> "orders";
            default -> "unrecognized";
        };
        // @uniscript end
    }

    public void disconnect(URI origin, SenderClient application, Response grant) {
        // @uniscript flow.connect-and-revoke | Test the delegated connection, then revoke it only on explicit disconnect.
        SenderClient delegated = SenderClient.fromGrant(origin, grant.body());
        delegated.auth().test();
        String connection = grant.body().get("connection_id").getAsString();
        application.oauth().revoke(Params.empty().body(Map.of("connection_id", connection)));
        // @uniscript end
    }

    public Response pricing(SenderClient client) {
        // @uniscript flow.catalog-and-pricing | Use a catalog entry returned by the sender API and inspect the chosen option.
        Response catalogs = client.selection().listOfferings();
        JsonObject first = catalogs.data().getAsJsonArray().get(0).getAsJsonObject();
        String entryId = first.getAsJsonArray("entries").get(0).getAsJsonObject().get("uuid").getAsString();
        return client.selection().resolveOffering(entryId, Params.quantity(new BigDecimal("30"), "tablet"));
        // @uniscript end
    }

    public Response dose(SenderClient client, String concept) {
        // @uniscript flow.dose-and-pharmacy-options | Request available variations, then preview a prescribed amount and inspect any blockers.
        Params terms = Params.dose(concept, "once_daily", 30);
        Response menu = client.selection().resolveDose(terms);
        Response result = client.selection().resolveDose(terms.amount(new BigDecimal("2.5"), "mg"));
        // @uniscript end
        return result;
    }

    public Response submit(SenderClient client, Params order) {
        // @uniscript flow.submit-and-track | Follow the returned identifier without repeating intake.
        Response accepted = client.orders().create(order);
        if (accepted.orderId().isPresent()) return client.orders().retrieve(accepted.orderId().get());
        return client.drafts().retrieve(accepted.draftId().orElseThrow());
        // @uniscript end
    }

    public Response patientChoice(SenderClient client, Params order) {
        // @uniscript flow.patient-choice | Hold the order for patient selection and check invitation status.
        Response held = client.orders().create(order.withField("offering_resolution_strategy", "patient_selects"));
        String draftId = held.draftId().orElseThrow();
        return client.drafts().retrieve(draftId);
        // @uniscript end
    }

    public Response documents(SenderClient client, String order, String secureReference) {
        // @uniscript flow.documents-and-attachments | Attach a preauthorized reference, then list the order's documents.
        Params attachment = Params.empty().body(Map.of("type", "clinical_note", "secure_reference", secureReference));
        client.orders().addAttachment(order, attachment);
        return client.orders().listDocuments(order);
        // @uniscript end
    }

    public Response fulfillment(SenderClient client, String order, Params terms, String externalId, String key) {
        // @uniscript flow.fulfillment-and-evidence | Preview a refill, then submit the reviewed request with a persistent key.
        Response preview = client.fulfillmentRequests().preview(terms.withField("source_order_uuid", order));
        if (preview.data().getAsJsonObject().getAsJsonArray("options").isEmpty()) return preview;
        Params submission = terms.withField("source_order_uuid", order)
                .withField("external_request_id", externalId).idempotencyKey(key);
        return client.fulfillmentRequests().create(submission);
        // @uniscript end
    }

    public Response webhooks(SenderClient installation, String endpoint) {
        // @uniscript flow.webhook-lifecycle | Discover subscriptions and test an endpoint owned by the active installation.
        Response events = installation.webhookEvents().list();
        installation.webhookEndpoints().test(endpoint);
        return installation.webhookEndpoints().deliveries(endpoint);
        // @uniscript end
    }

    public Response erx(SenderClient client, Params message) {
        // @uniscript flow.erx-acceptance | Query the submitted eRx message by its returned UUID.
        Response accepted = client.erx().createMessage(message);
        String id = accepted.data().getAsJsonObject().get("message_uuid").getAsString();
        return client.erx().retrieveMessage(id);
        // @uniscript end
    }

    public Response callback(Authorization pending, String state, String code) {
        // @uniscript flow.oauth-code-reuse | Treat ambiguous exchanges and reused callbacks as terminal. Start a fresh consent instead of retrying.
        try {
            return pending.complete(state, code, null);
        } catch (SecurityException | TransportException e) {
            throw new IllegalStateException("Start a new consent flow");
        }
        // @uniscript end
    }

    public Response access(SenderClient client) {
        // @uniscript flow.direct-access | Check credentials, then confirm access to the pharmacy directory.
        client.auth().test();
        return client.pharmacies().list();
        // @uniscript end
    }

    public Response discovery(SenderClient client, String query) {
        // @uniscript flow.discovery | Find a location, then search its catalog for a sender-visible item.
        Response locations = client.selection().listLocations();
        String id = locations.data().getAsJsonArray().get(0).getAsJsonObject().get("uuid").getAsString();
        return client.selection().locationCatalog(id, Params.empty().query(Map.of("q", query)));
        // @uniscript end
    }

    public Response uniemr(SenderClient partner, URI destination) {
        // @uniscript flow.uniemr | For an eligible non-installation UniEMR integration, configure the partner endpoint.
        Params target = Params.empty().body(Map.of("url", destination.toString()));
        return partner.integrations().configureUniemrWebhook(target);
        // @uniscript end
    }
}
