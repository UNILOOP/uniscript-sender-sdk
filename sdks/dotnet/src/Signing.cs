using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;

namespace Uniscript.Sender;

public static class Signing
{
    private static string Hex(byte[] bytes) => Convert.ToHexString(bytes).ToLowerInvariant();

    public static string Sign(Credentials credentials, string method, string path, string canonicalQuery,
        ReadOnlySpan<byte> body, string timestamp, string nonce)
    {
        var text = string.Join("\n", method.ToUpperInvariant(), path, canonicalQuery, Hex(SHA256.HashData(body)),
            timestamp, nonce, credentials.Environment);
        var derived = Hex(SHA256.HashData(Encoding.UTF8.GetBytes(credentials.Secret)));
        return "sha256=" + Hex(HMACSHA256.HashData(Encoding.UTF8.GetBytes(derived), Encoding.UTF8.GetBytes(text)));
    }

    public static (string Wire, string Canonical) Query(object? query)
    {
        if (query == null) return ("", "");
        var wire = new List<string>();
        var canonical = new List<string>();
        var root = JsonSerializer.SerializeToNode(query, SenderClient.Json)!.AsObject();
        foreach (var (name, node) in root.OrderBy(k => k.Key, StringComparer.Ordinal))
        {
            var values = new List<string>();
            void Append(string key, JsonNode? field)
            {
                if (field is JsonObject obj)
                    foreach (var (k, item) in obj) Append(key + "[" + k + "]", item);
                else if (field is JsonArray arr)
                    foreach (var item in arr) Append(key + "[]", item);
                else if (field is not null)
                {
                    var value = field.GetValueKind() switch
                    {
                        JsonValueKind.True => "1", JsonValueKind.False => "0", _ => field.ToString()
                    };
                    wire.Add(Pair(key, value));
                    values.Add(value);
                }
            }
            Append(name, node);
            if (values.Count > 0)
                canonical.Add(Pair(name, string.Join(",", values.OrderBy(s => s, Comparer<string>.Create(Compare)))));
        }
        return (string.Join("&", wire), string.Join("&", canonical));
    }

    private static string Pair(string key, string value) => Uri.EscapeDataString(key) + "=" + Uri.EscapeDataString(value);
    private static int Compare(string a, string b) =>
        decimal.TryParse(a, NumberStyles.Float, CultureInfo.InvariantCulture, out var x) &&
        decimal.TryParse(b, NumberStyles.Float, CultureInfo.InvariantCulture, out var y)
            ? x.CompareTo(y) : string.CompareOrdinal(a, b);
}

public static class Webhooks
{
    public static bool Verify(ReadOnlySpan<byte> raw, IEnumerable<KeyValuePair<string, string>> headers, string secret,
        DateTimeOffset? now = null, int toleranceSeconds = 300)
    {
        if (string.IsNullOrWhiteSpace(secret) || toleranceSeconds < 0) return false;
        var map = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var pair in headers)
            if (!map.TryAdd(pair.Key, pair.Value)) return false;
        if (!map.TryGetValue("Uniexchange-Timestamp", out var stamp) ||
            !long.TryParse(stamp, NumberStyles.None, CultureInfo.InvariantCulture, out var timestamp) ||
            Math.Abs((now ?? DateTimeOffset.UtcNow).ToUnixTimeSeconds() - (decimal)timestamp) > toleranceSeconds ||
            !map.TryGetValue("Uniexchange-Event-Id", out var id) || string.IsNullOrWhiteSpace(id) ||
            map.GetValueOrDefault("Uniexchange-Signature-Version") != "v1" ||
            !map.TryGetValue("Uniexchange-Signature", out var sig) || sig?.Length != 67 ||
            !sig.StartsWith("v1=", StringComparison.Ordinal)) return false;
        using var mac = IncrementalHash.CreateHMAC(HashAlgorithmName.SHA256, Encoding.UTF8.GetBytes(secret));
        mac.AppendData(Encoding.UTF8.GetBytes(stamp + "." + id + "."));
        mac.AppendData(raw);
        var expected = Convert.ToHexString(mac.GetHashAndReset()).ToLowerInvariant();
        return CryptographicOperations.FixedTimeEquals(Encoding.ASCII.GetBytes(expected), Encoding.ASCII.GetBytes(sig[3..]));
    }
}
