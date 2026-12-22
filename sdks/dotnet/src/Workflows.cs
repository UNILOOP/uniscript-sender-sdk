using System.Text;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Globalization;

namespace Uniscript.Sender;

public sealed class PendingAuthorization
{
    public Uri Url { get; }
    public string State { get; }
    public DateTimeOffset ExpiresAt { get; }
    internal string Verifier { get; }
    internal string RedirectUri { get; }
    internal OAuthApplication App { get; }
    internal Uri Origin { get; }
    private int consumed;

    internal PendingAuthorization(Uri origin, OAuthApplication app, string redirectUri, IEnumerable<string> scopes,
        string environment, Guid? installationId, string? mode, string? organizationHint)
    {
        if (!Uri.TryCreate(redirectUri, UriKind.Absolute, out var callback)
            || !(callback.Scheme == "https" || callback.Scheme == "http" && callback.IsLoopback)
            || callback.Fragment.Length != 0 || callback.UserInfo.Length != 0)
            throw new ArgumentException("Invalid callback URI.", nameof(redirectUri));
        if (environment is not ("sandbox" or "production")) throw new ArgumentException("Unknown environment.");
        if (mode is not (null or "standard" or "otc_only")) throw new ArgumentException("Unknown medication mode.");
        var scope = string.Join(" ", scopes.Distinct());
        if (string.IsNullOrWhiteSpace(scope)) throw new ArgumentException("Select at least one scope.");
        Origin = origin;
        App = app;
        RedirectUri = redirectUri;
        State = Base64Url(RandomNumberGenerator.GetBytes(32));
        Verifier = Base64Url(RandomNumberGenerator.GetBytes(48));
        ExpiresAt = DateTimeOffset.UtcNow.AddMinutes(5);
        var query = Signing.Query(new
        {
            app.ClientId, RedirectUri, State, scope, environment, installationId, medicationMode = mode,
            organizationHint, responseType = "code", codeChallengeMethod = "S256",
            codeChallenge = Base64Url(SHA256.HashData(Encoding.ASCII.GetBytes(Verifier)))
        });
        Url = new Uri(origin, "/oauth/authorize?" + query.Wire);
    }

    private static string Base64Url(byte[] bytes) => Convert.ToBase64String(bytes).TrimEnd('=').Replace('+','-').Replace('/','_');

    internal void Consume(string state)
    {
        if (string.IsNullOrEmpty(state) || DateTimeOffset.UtcNow >= ExpiresAt ||
            !CryptographicOperations.FixedTimeEquals(Encoding.UTF8.GetBytes(State), Encoding.UTF8.GetBytes(state))
            || Interlocked.Exchange(ref consumed, 1) != 0)
            throw new InvalidOperationException("Invalid, expired or consumed authorization state.");
    }
}

public sealed partial class OAuthService
{
    public PendingAuthorization Begin(string redirectUri, IEnumerable<string> scopes, string? environment = null,
        Guid? installationId = null, string? medicationMode = null, string? organizationHint = null)
    {
        environment ??= client.HostedEnvironment ?? "sandbox";
        if (client.HostedEnvironment != null && environment != client.HostedEnvironment)
            throw new ArgumentException("Uniscript host does not match environment.");
        return new(client.Origin, client.Application ?? throw new InvalidOperationException("OAuth application required."),
            redirectUri, scopes, environment, installationId, medicationMode, organizationHint);
    }

    public Task<SenderResponse> CompleteAsync(PendingAuthorization pending, string state, string? code, string? error = null,
        CancellationToken cancellationToken = default)
    {
        if (pending.Origin != client.Origin || pending.App.ClientId != client.Application?.ClientId)
            throw new InvalidOperationException("Authorization client mismatch.");
        pending.Consume(state);
        if (error != null || string.IsNullOrWhiteSpace(code)) throw new InvalidOperationException("Authorization declined or missing code.");
        return ExchangeCodeAsync(new
        {
            grantType = "authorization_code", code, pending.RedirectUri, codeVerifier = pending.Verifier
        }, cancellationToken: cancellationToken);
    }
}

public sealed partial class OrderSelectionService
{
    public Task<SenderResponse> ResolveQuantityAsync(string entry, decimal quantity, string unit,
        string? strategy = null, CancellationToken cancellationToken = default)
    {
        if (quantity <= 0) throw new ArgumentOutOfRangeException(nameof(quantity));
        var request = new JsonObject { ["quantity"] = quantity, ["unit"] = unit };
        if (strategy != null) request["offering_resolution_strategy"] = strategy;
        return OfferingEntriesResolutionAsync(entry, request, cancellationToken: cancellationToken);
    }

    public Task<SenderResponse> ResolveDoseAsync(string conceptId, string frequency, int daysSupply,
        decimal? amount = null, string? unit = null, string? variationId = null, string? entry = null,
        CancellationToken cancellationToken = default)
    {
        if (daysSupply is < 1 or > 365) throw new ArgumentOutOfRangeException(nameof(daysSupply));
        if ((amount != null) != (unit != null) || (amount != null && variationId != null) || amount <= 0)
            throw new ArgumentException("Provide a variation or a positive amount with its unit.");
        var request = new JsonObject
        {
            ["drug_concept_uuid"] = conceptId, ["frequency"] = frequency, ["days_supply"] = daysSupply
        };
        if (variationId != null) request["dose_variation_uuid"] = variationId;
        if (amount != null)
        {
            request["dose_amount"] = amount.Value.ToString(CultureInfo.InvariantCulture);
            request["dose_unit"] = unit;
        }
        if (entry != null) request["offering_catalog_entry_uuid"] = entry;
        return DoseResolutionAsync(request, cancellationToken: cancellationToken);
    }
}

public sealed partial class OrdersService
{
    public Task<SenderResponse> SubmitAsync(object order, string idempotencyKey, CancellationToken cancellationToken = default)
    {
        if (string.IsNullOrWhiteSpace(idempotencyKey)) throw new ArgumentException("Supply a stable idempotency key.");
        return CreateAsync(order, new(idempotencyKey), cancellationToken);
    }

    public async Task<SenderResponse> TrackAsync(SenderResponse accepted, int maxPolls = 10,
        TimeSpan? interval = null, CancellationToken cancellationToken = default)
    {
        if (maxPolls < 1 || interval < TimeSpan.Zero) throw new ArgumentOutOfRangeException();
        string? order = accepted.Data?["order_uuid"]?.ToString();
        if (order == null && accepted.Data?["order_draft"]?["uuid"]?.ToString() is string draft)
        {
            for (var i = 0; i < maxPolls; ++i)
            {
                if (i != 0) await Task.Delay(interval ?? TimeSpan.FromSeconds(5), cancellationToken).ConfigureAwait(false);
                var response = await client.OrderDrafts.GetAsync(draft, cancellationToken: cancellationToken).ConfigureAwait(false);
                order = response.Data?["order"]?["uuid"]?.ToString();
                if (order != null) break;
                if (response.Data?["patient_selection"]?["status"]?.ToString() is "expired" or "cancelled"
                    || response.Data?["order_draft"]?["status"]?.ToString() is "cancelled" or "expired")
                    return response;
            }
            if (order == null) throw new TimeoutException("Patient selection pending. Resume tracking the saved draft.");
        }
        return await GetAsync(order ?? throw new ArgumentException("Missing order or draft UUID."), cancellationToken: cancellationToken).ConfigureAwait(false);
    }
}
