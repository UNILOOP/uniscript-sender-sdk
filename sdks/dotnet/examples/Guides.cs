using System.Text;
using System.Text.Json.Nodes;
// @uniscript setup | Install with dotnet add package Uniscript.Sender --version 0.1.0 and import the client namespace.
using Uniscript.Sender;
// @uniscript end

public static class Guides
{
    public static SenderClient Connect(string origin, string keyId, string secret)
    {
        // @uniscript credentials | Read keyId and secret from your server’s secret store. Sandbox is the default.
        var sender = new SenderClient(origin, new Credentials(keyId, secret));
        return sender;
        // @uniscript end
    }

    public static PendingAuthorization Begin(string origin, string clientId, string clientSecret)
    {
        // @uniscript oauth.authorize | Save the pending request in the user's server session and redirect to pending.Url.
        var app = new SenderClient(origin, application: new OAuthApplication(clientId, clientSecret));
        var pending = app.OAuth.Begin("https://client.example.test/callback",
            ["auth:test", "pharmacies:read", "orders:create", "orders:read"]);
        return pending;
        // @uniscript end
    }

    public static async Task<Credentials> Callback(SenderClient app, PendingAuthorization pending,
        string state, string? code, string? error)
    {
        // @uniscript oauth.callback | Remove the pending request from the session and save grant metadata alongside the returned credentials.
        var grant = await app.OAuth.CompleteAsync(pending, state, code, error);
        return Credentials.FromGrant(grant);
        // @uniscript end
    }

    public static async Task<bool> Signed(SenderClient client)
    {
        // @uniscript signing | Resource methods automatically sign each request with a fresh timestamp and nonce.
        var result = await client.Auth.TestAsync();
        return result.Data?["authenticated"]?.GetValue<bool>() == true;
        // @uniscript end
    }

    public static async Task Scan(SenderClient client, CancellationToken token)
    {
        // @uniscript pagination | Stream catalog pages with cancellation and keep the requested page size.
        await foreach (var catalog in SenderClient.EnumerateAsync(
            (query, ct) => client.OrderSelection.OfferingCatalogsListAsync(query, cancellationToken: ct),
            new { perPage = 20 }, token))
        {
            Console.WriteLine(catalog["uuid"]);
        }
        // @uniscript end
    }

    public static async Task Diagnose(SenderClient client)
    {
        // @uniscript errors | Report safe identifiers rather than request or response bodies.
        try { await client.Auth.TestAsync(); }
        catch (SenderException error)
        {
            Console.Error.WriteLine($"HTTP {error.Response.Status} / {error.Code} / {error.RequestId}");
            throw;
        }
        // @uniscript end
    }

    public static async Task<SenderResponse> Submit(SenderClient client, string entryId,
        object patient, object prescriber, string externalId, string savedKey)
    {
        // @uniscript orders.build | Persist a stable key with the logical submission before sending.
        var order = new
        {
            externalOrderId = externalId, patient, prescriber, orderKind = "new",
            medications = new[] { new { requestedName = "Example item",
                offeringCatalogEntryUuid = entryId, quantity = 30, unit = "tablet",
                daysSupply = 30, directions = "Synthetic example only" } }
        };
        return await client.Orders.SubmitAsync(order, savedKey);
        // @uniscript end
    }

    public static async Task Resolve(SenderClient client, string conceptId, string entryId)
    {
        // @uniscript offerings.resolve | Compare server previews. Only accept options returned by Uniscript.
        var quantity = await client.OrderSelection.ResolveQuantityAsync(entryId, 30m, "tablet");
        var dose = await client.OrderSelection.ResolveDoseAsync(conceptId, "once_daily", 30,
            amount: 2.5m, unit: "mg", entry: entryId);
        // @uniscript end
    }

    public static async Task<SenderResponse> Track(SenderClient client, SenderResponse accepted, CancellationToken token)
    {
        // @uniscript orders.track | Retrieve an accepted order or follow the held draft with bounded polling.
        return await client.Orders.TrackAsync(accepted, maxPolls: 6, interval: TimeSpan.FromSeconds(10),
            cancellationToken: token);
        // @uniscript end
    }

    public static JsonNode Receive(byte[] rawBytes, Dictionary<string,string> headers, string endpointSecret)
    {
        // @uniscript webhooks.verify | Verify the unmodified body before parsing. Acknowledge only after durable storage.
        if (!Webhooks.Verify(rawBytes, headers, endpointSecret))
            throw new InvalidOperationException("Invalid event signature.");
        return JsonNode.Parse(rawBytes)!;
        // @uniscript end
    }

    public static void Route(JsonNode verified, Action<JsonNode> process, Action<JsonNode> fallback)
    {
        // @uniscript webhooks.unknown | Send unknown verified events to a durable fallback without logging the payload.
        if (verified["event_type"]?.ToString() == "order.fulfillment.updated") process(verified);
        else fallback(verified);
        // @uniscript end
    }
}
