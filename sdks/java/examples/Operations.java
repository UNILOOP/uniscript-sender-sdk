import com.uniloop.uniscript.*;
import java.util.*;

/** Synthetic examples generated from the shared cases. Supply sandbox data in real applications. */
public final class Operations {

    public static Response oauthRevoke(SenderClient application) {
        // @uniscript oauth.revoke | Disconnect an OAuth installation.
        Response result = application.oauth().revoke(Params.empty()
                .body(Map.of("connection_id", "00000000-0000-4000-8000-000000000001")));
        // @uniscript end
        return result;
    }

    public static Response oauthExchange(SenderClient application) {
        // @uniscript oauth.token | Exchange an authorization code.
        Response result = application.oauth().exchange(Params.empty()
                .body(Map.of("code", "demo-code", "code_verifier", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "redirect_uri", "https://client.example.test/callback", "grant_type", "authorization_code")));
        // @uniscript end
        return result;
    }

    public static Response registrationsCreate(SenderClient publicClient) {
        // @uniscript sender-registrations.store | Register a sender organization.
        Response result = publicClient.registrations().create(Params.empty()
                .body(Map.of("organization_name", "Fixture", "legal_name", "Fixture", "admin_name", "Demo Admin", "admin_email", "admin@example.test", "sender_type", "clinic", "legal_contact_name", "Demo Contact", "legal_contact_email", "legal@example.test", "npi", "1234567893")));
        // @uniscript end
        return result;
    }

    public static Response authTest(SenderClient client) {
        // @uniscript v1.auth.test | Test signed credentials.
        Response result = client.auth().test();
        // @uniscript end
        return result;
    }

    public static Response attestationsCheck(SenderClient client) {
        // @uniscript v1.controlled-substance.attestation-gate.store | Check controlled substance attestation.
        Response result = client.attestations().check(Params.empty()
                .body(Map.of("order_correlation_id", "demo-001", "controlled_substance", true, "no_phi_attestation", true, "no_raw_epcs_signature_attestation", true, "no_identity_factor_secret_attestation", true, "no_raw_pdmp_results_attestation", true)));
        // @uniscript end
        return result;
    }

    public static Response drugsAlternatives(SenderClient client) {
        // @uniscript v1.drugs.alternatives.index | List drug alternatives.
        Response result = client.drugs().alternatives("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response drugsAvailability(SenderClient client) {
        // @uniscript v1.drugs.availability.index | Check drug availability.
        Response result = client.drugs().availability("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response drugsSearch(SenderClient client) {
        // @uniscript v1.drugs.search | Search drugs.
        Response result = client.drugs().search(Params.empty()
                .query(Map.of("q", "example")));
        // @uniscript end
        return result;
    }

    public static Response erxSubmitInbound(SenderClient client) {
        // @uniscript v1.erx.inbound.store | Submit an inbound eRx envelope.
        Response result = client.erx().submitInbound(Params.empty()
                .body(Map.of("version_label", "2017071", "transaction_key", "new_rx", "message_correlation_id", "demo-001", "idempotency_key", "demo-001", "payload_reference_present", true, "no_phi_attestation", true, "no_licensed_content_attestation", true)));
        // @uniscript end
        return result;
    }

    public static Response erxRetrieveMessage(SenderClient client) {
        // @uniscript v1.erx.messages.show | Read eRx message status.
        Response result = client.erx().retrieveMessage("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response erxCreateMessage(SenderClient client) {
        // @uniscript v1.erx.messages.store | Submit an eRx message.
        Response result = client.erx().createMessage(Params.empty()
                .body(Map.of("script_version", "2017071", "transaction_type", "new_rx", "message_correlation_id", "demo-001", "payload_reference", "opaque_demo", "canonical_order", Map.of("external_order_id", "demo-001", "order_kind", "new", "pharmacy", Map.of("identifier_type", "ncpdp", "identifier_value", "1234567"), "medication_lines", List.of(Map.of("line_number", 1, "concept_present", true, "quantity_present", true))))));
        // @uniscript end
        return result;
    }

    public static Response erxCapabilities(SenderClient client) {
        // @uniscript v1.erx.pharmacies.capabilities.show | Read eRx pharmacy capabilities.
        Response result = client.erx().capabilities("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response erxRoutingProfile(SenderClient client) {
        // @uniscript v1.erx.pharmacies.routing-profile.show | Read the eRx routing profile.
        Response result = client.erx().routingProfile("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response erxRetrieveTransaction(SenderClient client) {
        // @uniscript v1.erx.transactions.show | Read transaction status.
        Response result = client.erx().retrieveTransaction("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response fulfillmentRequestsAcceptQuote(SenderClient client) {
        // @uniscript v1.fulfillment-requests.accept-quote | Accept a fulfillment quote.
        Response result = client.fulfillmentRequests().acceptQuote("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("expected_version", 1, "quote_id", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "confirmed", true)));
        // @uniscript end
        return result;
    }

    public static Response fulfillmentRequestsCancel(SenderClient client) {
        // @uniscript v1.fulfillment-requests.cancel | Cancel a fulfillment request.
        Response result = client.fulfillmentRequests().cancel("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("expected_version", 1)));
        // @uniscript end
        return result;
    }

    public static Response fulfillmentRequestsDownloadEvidence(SenderClient client) {
        // @uniscript v1.fulfillment-requests.evidence | Download evidence.
        Response result = client.fulfillmentRequests().downloadEvidence("00000000-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response fulfillmentRequestsList(SenderClient client) {
        // @uniscript v1.fulfillment-requests.index | List fulfillment requests.
        Response result = client.fulfillmentRequests().list();
        // @uniscript end
        return result;
    }

    public static Response fulfillmentRequestsPreview(SenderClient client) {
        // @uniscript v1.fulfillment-requests.preview | Preview fulfillment options.
        Response result = client.fulfillmentRequests().preview(Params.empty()
                .body(Map.of("source_order_uuid", "00000000-0000-4000-8000-000000000001", "type", "refill", "items", List.of(Map.of("order_medication_uuid", "00000000-0000-4000-8000-000000000001", "quantity", "30", "unit", "tablet")))));
        // @uniscript end
        return result;
    }

    public static Response fulfillmentRequestsReroute(SenderClient client) {
        // @uniscript v1.fulfillment-requests.reroute | Reroute a fulfillment request.
        Response result = client.fulfillmentRequests().reroute("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("expected_version", 1, "pharmacy_location_uuid", "00000000-0000-4000-8000-000000000001")));
        // @uniscript end
        return result;
    }

    public static Response fulfillmentRequestsRetrieve(SenderClient client) {
        // @uniscript v1.fulfillment-requests.show | Read a fulfillment request.
        Response result = client.fulfillmentRequests().retrieve("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response fulfillmentRequestsCreate(SenderClient client) {
        // @uniscript v1.fulfillment-requests.store | Create a fulfillment request.
        Response result = client.fulfillmentRequests().create(Params.empty()
                .body(Map.of("source_order_uuid", "00000000-0000-4000-8000-000000000001", "type", "refill", "items", List.of(Map.of("order_medication_uuid", "00000000-0000-4000-8000-000000000001", "quantity", "30", "unit", "tablet")), "external_request_id", "fixture-refill"))
                .idempotencyKey("demo-fulfillment-requests.store"));
        // @uniscript end
        return result;
    }

    public static Response fulfillmentRequestsUpdateEvidence(SenderClient client) {
        // @uniscript v1.fulfillment-requests.update-evidence | Update evidence.
        Response result = client.fulfillmentRequests().updateEvidence("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("expected_version", 1, "remove_uuids", List.of("00000000-0000-4000-8000-000000000002"))));
        // @uniscript end
        return result;
    }

    public static Response integrationsConfigureUniemrWebhook(SenderClient client) {
        // @uniscript v1.integrations.uniemr.webhook.update | Configure the UniEMR webhook.
        Response result = client.integrations().configureUniemrWebhook(Params.empty()
                .body(Map.of("url", "https://receiver.example.test/hooks")));
        // @uniscript end
        return result;
    }

    public static Response draftsList(SenderClient client) {
        // @uniscript v1.order-drafts.index | Find drafts by external order ID.
        Response result = client.drafts().list(Params.empty()
                .query(Map.of("external_order_id", "demo-001")));
        // @uniscript end
        return result;
    }

    public static Response draftsRetrieve(SenderClient client) {
        // @uniscript v1.order-drafts.show | Read draft and patient choice.
        Response result = client.drafts().retrieve("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response selectionGetDose(SenderClient client) {
        // @uniscript v1.order-selection.dose-resolution.show.get | Preview dose by query.
        Response result = client.selection().getDose(Params.empty()
                .query(Map.of("drug_concept_uuid", "00000000-0000-4000-8000-000000000001", "dose_amount", "2.5", "dose_unit", "mg", "frequency", "once_daily", "days_supply", 30)));
        // @uniscript end
        return result;
    }

    public static Response selectionResolveDose(SenderClient client) {
        // @uniscript v1.order-selection.dose-resolution.show.post | Preview dose by JSON.
        Response result = client.selection().resolveDose(Params.empty()
                .body(Map.of("drug_concept_uuid", "00000000-0000-4000-8000-000000000001", "dose_amount", "2.5", "dose_unit", "mg", "frequency", "once_daily", "days_supply", 30)));
        // @uniscript end
        return result;
    }

    public static Response selectionFulfillmentOptions(SenderClient client) {
        // @uniscript v1.order-selection.drugs.fulfillment-options.index | List fulfillment options by drug.
        Response result = client.selection().fulfillmentOptions("concept", "00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response selectionSearchDrugs(SenderClient client) {
        // @uniscript v1.order-selection.drugs.search | Find orderable drugs.
        Response result = client.selection().searchDrugs(Params.empty()
                .query(Map.of("q", "example")));
        // @uniscript end
        return result;
    }

    public static Response selectionListOfferings(SenderClient client) {
        // @uniscript v1.order-selection.offering-catalogs.index | Browse offering catalogs.
        Response result = client.selection().listOfferings();
        // @uniscript end
        return result;
    }

    public static Response selectionGetOfferingResolution(SenderClient client) {
        // @uniscript v1.order-selection.offering-entries.resolution.show.get | Resolve an offering by query.
        Response result = client.selection().getOfferingResolution("00000000-0000-4000-8000-000000000001", Params.empty()
                .query(Map.of("quantity", 30)));
        // @uniscript end
        return result;
    }

    public static Response selectionResolveOffering(SenderClient client) {
        // @uniscript v1.order-selection.offering-entries.resolution.show.post | Resolve an offering by JSON.
        Response result = client.selection().resolveOffering("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("quantity", 30, "unit", "tablet")));
        // @uniscript end
        return result;
    }

    public static Response selectionGetSettings(SenderClient client) {
        // @uniscript v1.order-selection.offering-resolution-settings.show | Read the default routing strategy.
        Response result = client.selection().getSettings();
        // @uniscript end
        return result;
    }

    public static Response selectionUpdateSettings(SenderClient client) {
        // @uniscript v1.order-selection.offering-resolution-settings.update | Change the default routing strategy.
        Response result = client.selection().updateSettings(Params.empty()
                .body(Map.of("default_api_offering_resolution_strategy", "lowest_price")));
        // @uniscript end
        return result;
    }

    public static Response selectionLocationCatalog(SenderClient client) {
        // @uniscript v1.order-selection.pharmacy-locations.catalog.index | Browse a location catalog.
        Response result = client.selection().locationCatalog("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response selectionListLocations(SenderClient client) {
        // @uniscript v1.order-selection.pharmacy-locations.index | Find selectable pharmacy locations.
        Response result = client.selection().listLocations();
        // @uniscript end
        return result;
    }

    public static Response ordersListAmendments(SenderClient client) {
        // @uniscript v1.orders.amendments.index | List amendments.
        Response result = client.orders().listAmendments("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response ordersAmend(SenderClient client) {
        // @uniscript v1.orders.amendments.store | Submit an amendment.
        Response result = client.orders().amend("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("reason_code", "correction")));
        // @uniscript end
        return result;
    }

    public static Response ordersRemoveAttachment(SenderClient client) {
        // @uniscript v1.orders.attachments.destroy | Remove an attachment.
        Response result = client.orders().removeAttachment("00000000-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000001", Params.empty()
                .query(Map.of("reason_code", "correction")));
        // @uniscript end
        return result;
    }

    public static Response ordersExpireAttachment(SenderClient client) {
        // @uniscript v1.orders.attachments.expire-access | Expire attachment access.
        Response result = client.orders().expireAttachment("00000000-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("reason_code", "access_expired")));
        // @uniscript end
        return result;
    }

    public static Response ordersReplaceAttachment(SenderClient client) {
        // @uniscript v1.orders.attachments.replace | Replace an attachment.
        Response result = client.orders().replaceAttachment("00000000-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("type", "clinical_note", "secure_reference", "attachment-upload:demo-001", "reason_code", "correction")));
        // @uniscript end
        return result;
    }

    public static Response ordersAddAttachment(SenderClient client) {
        // @uniscript v1.orders.attachments.store | Add an attachment.
        Response result = client.orders().addAttachment("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("type", "clinical_note", "secure_reference", "attachment-upload:demo-001")));
        // @uniscript end
        return result;
    }

    public static Response ordersCancel(SenderClient client) {
        // @uniscript v1.orders.cancel | Cancel an order.
        Response result = client.orders().cancel("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("reason", "Synthetic cancellation")));
        // @uniscript end
        return result;
    }

    public static Response ordersExpireDocument(SenderClient client) {
        // @uniscript v1.orders.document-references.expire | Expire a document reference.
        Response result = client.orders().expireDocument("00000000-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("reason_code", "access_expired")));
        // @uniscript end
        return result;
    }

    public static Response ordersListDocuments(SenderClient client) {
        // @uniscript v1.orders.document-references.index | List document references.
        Response result = client.orders().listDocuments("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response ordersAddDocument(SenderClient client) {
        // @uniscript v1.orders.document-references.store | Add a document reference.
        Response result = client.orders().addDocument("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("source_system", "sender_mapped", "mapped_document_type", "clinical_note", "document_format", "pdf", "content_fingerprint", "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")));
        // @uniscript end
        return result;
    }

    public static Response ordersFulfillment(SenderClient client) {
        // @uniscript v1.orders.fulfillment | Read fulfillment details.
        Response result = client.orders().fulfillment("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response ordersEligibility(SenderClient client) {
        // @uniscript v1.orders.fulfillment-eligibility | Check fulfillment eligibility.
        Response result = client.orders().eligibility("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response ordersList(SenderClient client) {
        // @uniscript v1.orders.index | List orders.
        Response result = client.orders().list();
        // @uniscript end
        return result;
    }

    public static Response ordersUpdateSchedule(SenderClient client) {
        // @uniscript v1.orders.prescription-schedule.update | Amend a prescription schedule.
        Response result = client.orders().updateSchedule("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("amendment_id", "00000000-0000-4000-8000-000000000001", "expected_revision", 1, "starts_on", "2030-01-01")));
        // @uniscript end
        return result;
    }

    public static Response ordersReroute(SenderClient client) {
        // @uniscript v1.orders.reroute | Reroute an order.
        Response result = client.orders().reroute("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("expected_route_version", 1, "target_pharmacy", Map.of("identifier_type", "uniscript_uuid", "identifier", "00000000-0000-4000-8000-000000000002"))));
        // @uniscript end
        return result;
    }

    public static Response ordersListReroutes(SenderClient client) {
        // @uniscript v1.orders.reroutes.index | List reroutes.
        Response result = client.orders().listReroutes("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response ordersRetrieve(SenderClient client) {
        // @uniscript v1.orders.show | Read an order.
        Response result = client.orders().retrieve("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response ordersCreate(SenderClient client) {
        // @uniscript v1.orders.store | Submit an order.
        Response result = client.orders().create(Params.empty()
                .body(Map.of("external_order_id", "demo-001", "patient", Map.of("external_id", "demo-patient", "given_name", "Example", "family_name", "Fixture", "date_of_birth", "1980-01-01", "address", Map.of("line1", "1 Example Way", "city", "Demo", "state", "CA", "postal_code", "90001")), "prescriber", Map.of("name", "Demo Provider", "npi", "1234567893"), "medications", List.of(Map.of("requested_name", "Example item", "offering_catalog_entry_uuid", "00000000-0000-4000-8000-000000000001", "quantity", 30, "unit", "tablet", "days_supply", 30, "directions", "Synthetic example only", "line_number", 1, "refills", 0)), "order_kind", "new", "clinical_safety", Map.of("allergy_status", "no_known")))
                .idempotencyKey("demo-orders.store"));
        // @uniscript end
        return result;
    }

    public static Response pharmaciesCapabilities(SenderClient client) {
        // @uniscript v1.pharmacies.capabilities.index | List pharmacy capabilities.
        Response result = client.pharmacies().capabilities("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response pharmaciesList(SenderClient client) {
        // @uniscript v1.pharmacies.index | List pharmacies.
        Response result = client.pharmacies().list();
        // @uniscript end
        return result;
    }

    public static Response pharmaciesRetrieve(SenderClient client) {
        // @uniscript v1.pharmacies.show | Look up a pharmacy.
        Response result = client.pharmacies().retrieve("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response catalogSearch(SenderClient client) {
        // @uniscript v1.sender.pharmacy-catalog.search | Search the sender pharmacy catalog.
        Response result = client.catalog().search(Params.empty()
                .query(Map.of("q", "example")));
        // @uniscript end
        return result;
    }

    public static Response deliveriesReplay(SenderClient client) {
        // @uniscript v1.webhook-deliveries.replay | Replay a delivery. Use an active installation.
        Response result = client.deliveries().replay("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("reason", "Fixture replay")));
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsDeliveries(SenderClient client) {
        // @uniscript v1.webhook-endpoints.deliveries | List endpoint deliveries. Use an active installation.
        Response result = client.webhookEndpoints().deliveries("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsDelete(SenderClient client) {
        // @uniscript v1.webhook-endpoints.destroy | Delete an endpoint. Use an active installation.
        Response result = client.webhookEndpoints().delete("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsDisable(SenderClient client) {
        // @uniscript v1.webhook-endpoints.disable | Disable an endpoint. Use an active installation.
        Response result = client.webhookEndpoints().disable("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of()));
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsEnable(SenderClient client) {
        // @uniscript v1.webhook-endpoints.enable | Enable an endpoint. Use an active installation.
        Response result = client.webhookEndpoints().enable("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of()));
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsHealth(SenderClient client) {
        // @uniscript v1.webhook-endpoints.health | Check endpoint health. Use an active installation.
        Response result = client.webhookEndpoints().health("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsList(SenderClient client) {
        // @uniscript v1.webhook-endpoints.index | List webhook endpoints. Use an active installation.
        Response result = client.webhookEndpoints().list();
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsRotateSecret(SenderClient client) {
        // @uniscript v1.webhook-endpoints.rotate-secret | Rotate the signing secret. Use an active installation.
        Response result = client.webhookEndpoints().rotateSecret("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of()));
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsRetrieve(SenderClient client) {
        // @uniscript v1.webhook-endpoints.show | Read a webhook endpoint. Use an active installation.
        Response result = client.webhookEndpoints().retrieve("00000000-0000-4000-8000-000000000001");
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsCreate(SenderClient client) {
        // @uniscript v1.webhook-endpoints.store | Register a webhook endpoint. Use an active installation.
        Response result = client.webhookEndpoints().create(Params.empty()
                .body(Map.of("external_id", "demo", "url", "https://receiver.example.test/hooks", "subscriptions", List.of("order.fulfillment.updated"))));
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsSubscribe(SenderClient client) {
        // @uniscript v1.webhook-endpoints.subscriptions | Replace event subscriptions. Use an active installation.
        Response result = client.webhookEndpoints().subscribe("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("subscriptions", List.of("order.fulfillment.updated"))));
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsTest(SenderClient client) {
        // @uniscript v1.webhook-endpoints.test | Send a test event. Use an active installation.
        Response result = client.webhookEndpoints().test("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of()));
        // @uniscript end
        return result;
    }

    public static Response webhookEndpointsUpdate(SenderClient client) {
        // @uniscript v1.webhook-endpoints.update | Edit a webhook endpoint. Use an active installation.
        Response result = client.webhookEndpoints().update("00000000-0000-4000-8000-000000000001", Params.empty()
                .body(Map.of("name", "Updated fixture")));
        // @uniscript end
        return result;
    }

    public static Response webhookEventsList(SenderClient client) {
        // @uniscript v1.webhook-events.index | List available webhook events. Use an active installation.
        Response result = client.webhookEvents().list();
        // @uniscript end
        return result;
    }
    public static Response run(String id, SenderClient client) {
        return switch (id) {
            case "oauth.revoke" -> oauthRevoke(client);
            case "oauth.token" -> oauthExchange(client);
            case "sender-registrations.store" -> registrationsCreate(client);
            case "v1.auth.test" -> authTest(client);
            case "v1.controlled-substance.attestation-gate.store" -> attestationsCheck(client);
            case "v1.drugs.alternatives.index" -> drugsAlternatives(client);
            case "v1.drugs.availability.index" -> drugsAvailability(client);
            case "v1.drugs.search" -> drugsSearch(client);
            case "v1.erx.inbound.store" -> erxSubmitInbound(client);
            case "v1.erx.messages.show" -> erxRetrieveMessage(client);
            case "v1.erx.messages.store" -> erxCreateMessage(client);
            case "v1.erx.pharmacies.capabilities.show" -> erxCapabilities(client);
            case "v1.erx.pharmacies.routing-profile.show" -> erxRoutingProfile(client);
            case "v1.erx.transactions.show" -> erxRetrieveTransaction(client);
            case "v1.fulfillment-requests.accept-quote" -> fulfillmentRequestsAcceptQuote(client);
            case "v1.fulfillment-requests.cancel" -> fulfillmentRequestsCancel(client);
            case "v1.fulfillment-requests.evidence" -> fulfillmentRequestsDownloadEvidence(client);
            case "v1.fulfillment-requests.index" -> fulfillmentRequestsList(client);
            case "v1.fulfillment-requests.preview" -> fulfillmentRequestsPreview(client);
            case "v1.fulfillment-requests.reroute" -> fulfillmentRequestsReroute(client);
            case "v1.fulfillment-requests.show" -> fulfillmentRequestsRetrieve(client);
            case "v1.fulfillment-requests.store" -> fulfillmentRequestsCreate(client);
            case "v1.fulfillment-requests.update-evidence" -> fulfillmentRequestsUpdateEvidence(client);
            case "v1.integrations.uniemr.webhook.update" -> integrationsConfigureUniemrWebhook(client);
            case "v1.order-drafts.index" -> draftsList(client);
            case "v1.order-drafts.show" -> draftsRetrieve(client);
            case "v1.order-selection.dose-resolution.show.get" -> selectionGetDose(client);
            case "v1.order-selection.dose-resolution.show.post" -> selectionResolveDose(client);
            case "v1.order-selection.drugs.fulfillment-options.index" -> selectionFulfillmentOptions(client);
            case "v1.order-selection.drugs.search" -> selectionSearchDrugs(client);
            case "v1.order-selection.offering-catalogs.index" -> selectionListOfferings(client);
            case "v1.order-selection.offering-entries.resolution.show.get" -> selectionGetOfferingResolution(client);
            case "v1.order-selection.offering-entries.resolution.show.post" -> selectionResolveOffering(client);
            case "v1.order-selection.offering-resolution-settings.show" -> selectionGetSettings(client);
            case "v1.order-selection.offering-resolution-settings.update" -> selectionUpdateSettings(client);
            case "v1.order-selection.pharmacy-locations.catalog.index" -> selectionLocationCatalog(client);
            case "v1.order-selection.pharmacy-locations.index" -> selectionListLocations(client);
            case "v1.orders.amendments.index" -> ordersListAmendments(client);
            case "v1.orders.amendments.store" -> ordersAmend(client);
            case "v1.orders.attachments.destroy" -> ordersRemoveAttachment(client);
            case "v1.orders.attachments.expire-access" -> ordersExpireAttachment(client);
            case "v1.orders.attachments.replace" -> ordersReplaceAttachment(client);
            case "v1.orders.attachments.store" -> ordersAddAttachment(client);
            case "v1.orders.cancel" -> ordersCancel(client);
            case "v1.orders.document-references.expire" -> ordersExpireDocument(client);
            case "v1.orders.document-references.index" -> ordersListDocuments(client);
            case "v1.orders.document-references.store" -> ordersAddDocument(client);
            case "v1.orders.fulfillment" -> ordersFulfillment(client);
            case "v1.orders.fulfillment-eligibility" -> ordersEligibility(client);
            case "v1.orders.index" -> ordersList(client);
            case "v1.orders.prescription-schedule.update" -> ordersUpdateSchedule(client);
            case "v1.orders.reroute" -> ordersReroute(client);
            case "v1.orders.reroutes.index" -> ordersListReroutes(client);
            case "v1.orders.show" -> ordersRetrieve(client);
            case "v1.orders.store" -> ordersCreate(client);
            case "v1.pharmacies.capabilities.index" -> pharmaciesCapabilities(client);
            case "v1.pharmacies.index" -> pharmaciesList(client);
            case "v1.pharmacies.show" -> pharmaciesRetrieve(client);
            case "v1.sender.pharmacy-catalog.search" -> catalogSearch(client);
            case "v1.webhook-deliveries.replay" -> deliveriesReplay(client);
            case "v1.webhook-endpoints.deliveries" -> webhookEndpointsDeliveries(client);
            case "v1.webhook-endpoints.destroy" -> webhookEndpointsDelete(client);
            case "v1.webhook-endpoints.disable" -> webhookEndpointsDisable(client);
            case "v1.webhook-endpoints.enable" -> webhookEndpointsEnable(client);
            case "v1.webhook-endpoints.health" -> webhookEndpointsHealth(client);
            case "v1.webhook-endpoints.index" -> webhookEndpointsList(client);
            case "v1.webhook-endpoints.rotate-secret" -> webhookEndpointsRotateSecret(client);
            case "v1.webhook-endpoints.show" -> webhookEndpointsRetrieve(client);
            case "v1.webhook-endpoints.store" -> webhookEndpointsCreate(client);
            case "v1.webhook-endpoints.subscriptions" -> webhookEndpointsSubscribe(client);
            case "v1.webhook-endpoints.test" -> webhookEndpointsTest(client);
            case "v1.webhook-endpoints.update" -> webhookEndpointsUpdate(client);
            case "v1.webhook-events.index" -> webhookEventsList(client);
            default -> throw new IllegalArgumentException("Unknown example");
        };
    }
}
