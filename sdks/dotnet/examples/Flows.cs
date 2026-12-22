using System.Text.Json.Nodes;
using Uniscript.Sender;

public static class Flows
{
    public static async Task Connect(SenderClient app, string origin, PendingAuthorization pending, string state, string code)
    {
        // @uniscript flow.connect-and-revoke | Test the granted identity and revoke only the corresponding connection when disconnecting.
        var grant = await app.OAuth.CompleteAsync(pending, state, code);
        var sender = new SenderClient(origin, Credentials.FromGrant(grant));
        await sender.Auth.TestAsync();
        await app.OAuth.RevokeAsync(new { connectionId = grant.Body["connection_id"]!.ToString() });
        // @uniscript end
    }

    public static async Task Catalog(SenderClient client)
    {
        // @uniscript flow.catalog-and-pricing | Resolve an entry with a per-request price strategy without changing the sender default.
        var page = await client.OrderSelection.OfferingCatalogsListAsync(new { includeDoseFulfillment = true });
        var entry = page.Data?.AsArray().FirstOrDefault()?["entries"]?.AsArray().FirstOrDefault()?["uuid"];
        if (entry != null)
        {
            var preview = await client.OrderSelection.ResolveQuantityAsync(entry.ToString(), 30m, "tablet", "lowest_price");
            var selected = preview.Data?["selected_option"];
        }
        // @uniscript end
    }

    public static async Task Dose(SenderClient client, string conceptId)
    {
        // @uniscript flow.dose-and-pharmacy-options | Discover fulfillment options, then request a server dose preview.
        var pharmacies = await client.OrderSelection.DrugsFulfillmentOptionsListAsync("concept", conceptId);
        var menu = await client.OrderSelection.ResolveDoseAsync(conceptId, "once_daily", 30);
        var choice = menu.Data?["dose_variations"]?.AsArray().FirstOrDefault()?["uuid"];
        if (choice != null)
            await client.OrderSelection.ResolveDoseAsync(conceptId, "once_daily", 30, variationId: choice.ToString());
        // @uniscript end
    }

    public static async Task<SenderResponse> Track(SenderClient client, object order, string savedKey)
    {
        // @uniscript flow.submit-and-track | Keep the acceptance receipt for recovery. Track it without resubmitting.
        var receipt = await client.Orders.SubmitAsync(order, savedKey);
        return await client.Orders.TrackAsync(receipt);
        // @uniscript end
    }

    public static async Task<SenderResponse> Choice(SenderClient client, JsonObject order, string savedKey)
    {
        // @uniscript flow.patient-choice | Enable patient selection on this order only and inspect the pending draft.
        var request = order.DeepClone().AsObject();
        request["offering_resolution_strategy"] = "patient_selects";
        var receipt = await client.Orders.SubmitAsync(request, savedKey);
        if (receipt.Data?["order_draft"]?["uuid"] is JsonNode draft)
            return await client.OrderDrafts.GetAsync(draft.ToString());
        return receipt;
        // @uniscript end
    }

    public static async Task Documents(SenderClient client, string orderId, string reference)
    {
        // @uniscript flow.documents-and-attachments | Supply a secure upload reference and list the order's document references.
        await client.Orders.AttachmentsCreateAsync(orderId, new { type = "clinical_note", secureReference = reference });
        await client.Orders.DocumentReferencesListAsync(orderId);
        // @uniscript end
    }

    public static async Task<byte[]?> Evidence(SenderClient client, string fulfillmentId, string attachmentId)
    {
        // @uniscript flow.fulfillment-and-evidence | Inspect the fulfillment before retrieving evidence with the dedicated scope.
        await client.FulfillmentRequests.GetAsync(fulfillmentId);
        var attachment = await client.FulfillmentRequests.EvidenceAsync(fulfillmentId, attachmentId);
        return attachment.Bytes;
        // @uniscript end
    }

    public static async Task Webhook(SenderClient client, string endpointId)
    {
        // @uniscript flow.webhook-lifecycle | Send an installation test and inspect delivery history and endpoint health.
        await client.WebhookEndpoints.TestAsync(endpointId, new {});
        await client.WebhookEndpoints.DeliveriesAsync(endpointId);
        await client.WebhookEndpoints.HealthAsync(endpointId);
        // @uniscript end
    }

    public static async Task ERx(SenderClient client, string identifier, object message)
    {
        // @uniscript flow.erx-acceptance | Inspect routing before submitting an approved synthetic message and reading its status.
        await client.ERx.PharmaciesRoutingProfileGetAsync(identifier);
        var accepted = await client.ERx.MessagesCreateAsync(message);
        if (accepted.Data?["message_uuid"] is JsonNode id) await client.ERx.MessagesGetAsync(id.ToString());
        // @uniscript end
    }

    public static async Task AuthorizeOnce(SenderClient app, Dictionary<string,PendingAuthorization> session,
        string state, string code)
    {
        // @uniscript flow.oauth-code-reuse | Consume the pending request once. In distributed deployments use atomic session storage.
        if (!session.Remove(state, out var pending)) throw new InvalidOperationException("Restart consent.");
        var grant = await app.OAuth.CompleteAsync(pending, state, code);
        // @uniscript end
    }

    public static async Task Direct(SenderClient sender)
    {
        // @uniscript flow.direct-access | Use a provisioned sandbox key and check scope before listing pharmacies.
        var auth = await sender.Auth.TestAsync();
        if (auth.Data?["scopes"]?.AsArray().Any(x => x?.ToString() == "pharmacies:read") == true)
            await sender.Pharmacies.ListAsync();
        // @uniscript end
    }

    public static async Task Discovery(SenderClient client, string locationId)
    {
        // @uniscript flow.discovery | Inspect selectable locations and filter the chosen location’s catalog.
        var locations = await client.OrderSelection.PharmacyLocationsListAsync(new { state = "CA" });
        var catalog = await client.OrderSelection.PharmacyLocationsCatalogListAsync(locationId, new { q = "example" });
        // @uniscript end
    }

    public static async Task UniEmr(SenderClient eligibleClient, string url)
    {
        // @uniscript flow.uniemr | Use only a provisioned UniEMR key and store any one-time secret securely.
        await eligibleClient.Auth.TestAsync();
        var provisioned = await eligibleClient.Integrations.UniemrWebhookUpdateAsync(new { url });
        // @uniscript end
    }
}
