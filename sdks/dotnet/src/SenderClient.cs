using System.Globalization;
using System.Net.Http.Headers;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Uniscript.Sender;

public sealed class Credentials(string keyIdentifier, string secret, string environment = "sandbox")
{
    public string KeyIdentifier { get; } = NonEmpty(keyIdentifier);
    internal string Secret { get; } = NonEmpty(secret);
    public string Environment { get; } = environment is "sandbox" or "production" ? environment :
        throw new ArgumentException("Use sandbox or production.", nameof(environment));

    internal static string NonEmpty(string value) => !string.IsNullOrWhiteSpace(value)
        ? value : throw new ArgumentException("Missing credential.");

    public static Credentials FromGrant(SenderResponse grant) => new(
        grant.Body["key_identifier"]!.GetValue<string>(),
        grant.Body["secret"]!.GetValue<string>(), grant.Body["environment"]!.GetValue<string>());
}

public sealed class OAuthApplication(string clientId, string secret)
{
    public string ClientId { get; } = Credentials.NonEmpty(clientId);
    internal string Secret { get; } = Credentials.NonEmpty(secret);
}

public sealed record RequestOptions(string? IdempotencyKey = null);

public sealed class SenderResponse(int status, JsonNode body, byte[]? bytes = null)
{
    public int Status { get; } = status;
    public JsonNode Body { get; } = body;
    public JsonNode? Data => Body["data"];
    public JsonNode? Meta => Body["meta"];
    public string? RequestId => Meta?["request_id"]?.ToString();
    public byte[]? Bytes { get; } = bytes;
    public T? ReadData<T>() => Data is null ? default : Data.Deserialize<T>(SenderClient.Json);
}

public class SenderException(SenderResponse response) : Exception($"Sender returned HTTP {response.Status}.")
{
    public SenderResponse Response { get; } = response;
    public string? Code => Response.Body["code"]?.ToString() ?? Response.Body["error"]?.ToString();
    public JsonNode? Errors => Response.Body["errors"];
    public string? RequestId => Response.RequestId;
}
public sealed class AuthenticationException(SenderResponse r) : SenderException(r);
public sealed class AccessDeniedException(SenderResponse r) : SenderException(r);
public sealed class ConflictException(SenderResponse r) : SenderException(r);
public sealed class ValidationException(SenderResponse r) : SenderException(r);
public sealed class RateLimitException(SenderResponse r, RetryConditionHeaderValue? retryAfter) : SenderException(r)
{
    public RetryConditionHeaderValue? RetryAfter { get; } = retryAfter;
}
public sealed class OAuthException(SenderResponse r) : SenderException(r);

public sealed partial class SenderClient
{
    private static readonly HttpClient DefaultHttp = new(new SocketsHttpHandler
    {
        AllowAutoRedirect = false, UseCookies = false, PooledConnectionLifetime = TimeSpan.FromMinutes(5)
    }) { Timeout = TimeSpan.FromSeconds(30) };

    internal static readonly JsonSerializerOptions Json = new() { PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower };
    private readonly HttpClient http;
    private readonly Credentials? credentials;
    internal Uri Origin { get; }
    internal OAuthApplication? Application { get; }

    public const string SandboxOrigin = "https://dev.uniscript.com";
    public const string ProductionOrigin = "https://app.uniscript.com";
    internal string? HostedEnvironment => Origin.Host switch
    {
        "dev.uniscript.com" => "sandbox",
        "app.uniscript.com" => "production",
        _ => null
    };

    public SenderClient(string? origin = null, Credentials? credentials = null, OAuthApplication? application = null,
        HttpClient? httpClient = null)
    {
        origin ??= credentials?.Environment == "production" ? ProductionOrigin : SandboxOrigin;
        Origin = new Uri(origin, UriKind.Absolute);
        if (credentials != null && HostedEnvironment != null && credentials.Environment != HostedEnvironment)
            throw new ArgumentException("Uniscript host does not match environment.");
        if ((Origin.Scheme != "https" && !(Origin.Scheme == "http" && Origin.IsLoopback))
            || Origin.PathAndQuery != "/" || Origin.UserInfo != "" || Origin.Fragment != "")
            throw new ArgumentException("Use a trusted HTTPS service origin without a path.", nameof(origin));
        this.credentials = credentials;
        Application = application;
        http = httpClient ?? DefaultHttp;
    }

    internal static string Segment(string value)
    {
        if (string.IsNullOrWhiteSpace(value) || value is "." or ".." || value.Contains('/') || value.Contains('\\'))
            throw new ArgumentException("Invalid path segment.");
        return Uri.EscapeDataString(value);
    }

    internal async Task<SenderResponse> SendAsync(string verb, string path, string access, object? query,
        object? body, RequestOptions? options, CancellationToken cancellationToken)
    {
        var (wire, canonical) = Signing.Query(query);
        var uri = new Uri(Origin, path + (wire.Length == 0 ? "" : "?" + wire));
        using var request = new HttpRequestMessage(new HttpMethod(verb), uri);
        request.Headers.Accept.Add(new MediaTypeWithQualityHeaderValue("application/json"));
        if (options?.IdempotencyKey is { } key) request.Headers.Add("Idempotency-Key", key);
        var bytes = body is null ? Array.Empty<byte>() : JsonSerializer.SerializeToUtf8Bytes(body, Json);
        if (body is not null)
        {
            request.Content = new ByteArrayContent(bytes);
            request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
        }
        if (access == "app")
        {
            var app = Application ?? throw new InvalidOperationException("OAuth application required.");
            var basic = Convert.ToBase64String(Encoding.UTF8.GetBytes(app.ClientId + ":" + app.Secret));
            request.Headers.Authorization = new AuthenticationHeaderValue("Basic", basic);
        }
        else if (access != "public")
        {
            var cred = credentials ?? throw new InvalidOperationException("Sender credentials required.");
            var timestamp = DateTimeOffset.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:sszzz", CultureInfo.InvariantCulture);
            var nonce = Convert.ToHexString(RandomNumberGenerator.GetBytes(16)).ToLowerInvariant();
            request.Headers.Add("X-Uniscript-Key", cred.KeyIdentifier);
            request.Headers.Add("X-Uniscript-Timestamp", timestamp);
            request.Headers.Add("X-Uniscript-Nonce", nonce);
            request.Headers.Add("X-Uniscript-Environment", cred.Environment);
            request.Headers.Add("X-Uniscript-Signature", Signing.Sign(cred, verb, uri.AbsolutePath, canonical, bytes, timestamp, nonce));
        }

        using var response = await http.SendAsync(request, cancellationToken).ConfigureAwait(false);
        var raw = await response.Content.ReadAsByteArrayAsync(cancellationToken).ConfigureAwait(false);
        var status = (int)response.StatusCode;
        if (response.IsSuccessStatusCode && path.Contains("/evidence/", StringComparison.Ordinal))
            return new SenderResponse(status, new JsonObject(), raw);
        JsonNode? node;
        try { node = raw.Length == 0 ? new JsonObject() : JsonNode.Parse(raw); }
        catch (JsonException) when (!response.IsSuccessStatusCode) { node = new JsonObject(); }
        if (node is not JsonObject && response.IsSuccessStatusCode) throw new JsonException("Expected sender response object.");
        var result = new SenderResponse(status, node as JsonObject ?? new JsonObject());
        if (response.IsSuccessStatusCode) return result;
        if (access == "app") throw new OAuthException(result);
        throw status switch
        {
            401 => new AuthenticationException(result),
            403 => new AccessDeniedException(result),
            409 => new ConflictException(result),
            422 => new ValidationException(result),
            429 => new RateLimitException(result, response.Headers.RetryAfter),
            _ => new SenderException(result)
        };
    }

    public static async IAsyncEnumerable<JsonNode> EnumerateAsync(
        Func<JsonObject, CancellationToken, Task<SenderResponse>> list, object? filters = null,
        [EnumeratorCancellation] CancellationToken cancellationToken = default)
    {
        var query = JsonSerializer.SerializeToNode(filters, Json)?.AsObject() ?? new JsonObject();
        var seen = new HashSet<string>();
        while (true)
        {
            cancellationToken.ThrowIfCancellationRequested();
            var page = await list(query, cancellationToken).ConfigureAwait(false);
            foreach (var item in page.Data!.AsArray())
            {
                cancellationToken.ThrowIfCancellationRequested();
                if (item != null) yield return item;
            }
            if (page.Meta?["next_before"] is JsonNode cursor)
                query["before"] = cursor.DeepClone();
            else if (page.Meta?["pagination"] is JsonNode pagination &&
                pagination["current_page"]!.GetValue<int>() < pagination["last_page"]!.GetValue<int>())
                query["page"] = pagination["current_page"]!.GetValue<int>() + 1;
            else yield break;
            if (!seen.Add(query.ToJsonString())) throw new InvalidOperationException("Repeated pagination cursor.");
        }
    }
}
