using System.Net;
using System.Text;
using System.Text.Json.Nodes;
using System.Security.Cryptography;
using Uniscript.Sender;

static void Check(bool test, string name)
{
    if (!test) throw new Exception("Failed: " + name);
}
static async Task Throws<T>(Func<Task> action) where T : Exception
{
    try { await action(); }
    catch (T) { return; }
    throw new Exception("Expected " + typeof(T).Name);
}

foreach (var mode in new[] { "sandbox", "production" })
{
    var oauthApp = new OAuthApplication("test", "test");
    var hosted = mode == "sandbox" ? new SenderClient(application: oauthApp)
        : new SenderClient(SenderClient.ProductionOrigin, application: oauthApp);
    var uri = hosted.OAuth.Begin("https://client.example.test/callback", ["auth:test"]).Url;
    Check(uri.Host == (mode == "sandbox" ? "dev.uniscript.com" : "app.uniscript.com"), "hosted origin");
    Check(uri.Query.Contains("environment=" + mode), "hosted environment");
}
await Throws<ArgumentException>(() => Task.FromResult(new SenderClient(SenderClient.ProductionOrigin, new Credentials("id", "test"))));

var vectors = JsonNode.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,"vectors.json")))!.AsArray();
foreach (var entry in vectors)
{
    string Field(string name) => entry![name]!.ToString();
    var credentials = new Credentials("demo", Field("secret"), Field("env"));
    var actual = Signing.Sign(credentials, Field("method"), Field("path"), Field("canonical"),
        Encoding.UTF8.GetBytes(Field("body")), Field("stamp"), Field("nonce"));
    Check(actual == Field("signature"), "PHP vector");
}
var query = Signing.Query(new { z = 2, a = 1, q = "tea & coffee+✓" });
Check(query.Canonical == vectors[1]!["canonical"]!.ToString(), "Unicode");
var nested = Signing.Query(new { ids = new[] { 10,2 }, x = new { one="b", two="a" } });
Check(nested.Canonical == vectors[2]!["canonical"]!.ToString(), "numeric query sort");
Check(nested.Wire.Contains("ids%5B%5D=10") && nested.Wire.Contains("x%5Bone%5D=b"), "bracket encoding");

var secret = "demo";
var signature = HMACSHA256.HashData("demo"u8, "100.event-1.{}"u8);
var headers = new Dictionary<string,string>
{
    ["uniexchange-signature-version"] = "v1",
    ["Uniexchange-Signature"] = "v1=" + Convert.ToHexString(signature).ToLowerInvariant(),
    ["Uniexchange-Timestamp"] = "100", ["Uniexchange-Event-Id"] = "event-1"
};
bool Verify(string body, long seconds) => Webhooks.Verify(Encoding.UTF8.GetBytes(body), headers, secret,
    DateTimeOffset.FromUnixTimeSeconds(seconds));
Check(Verify("{}",100) && !Verify("{} ",100) && !Verify("{}",401), "webhook");
headers["uniexchange-signature-version"] = "v2";
Check(!Verify("{}",100), "unknown version");

var sink = new Transport();
using var http = new HttpClient(sink);
var client = new SenderClient("https://api.example.test", new Credentials("demo","secret"),
    new OAuthApplication("client","app-secret"), http);
await Throws<ArgumentException>(() => Task.FromResult(new SenderClient("http://example.org")));
await Throws<ArgumentException>(() => client.Orders.GetAsync("../other"));
await Throws<ArgumentException>(() => client.OrderSelection.ResolveDoseAsync("id","once_daily",30,1m));
await Throws<ArgumentOutOfRangeException>(() => client.OrderSelection.ResolveQuantityAsync("entry",0m,"tablet"));
await client.OrderSelection.ResolveDoseAsync("id","once_daily",30,2.50m,"mg");
Check(sink.Body?["dose_amount"]?.GetValue<string>() == "2.50", "decimal precision");
await client.Orders.SubmitAsync(new { externalOrderId = "synthetic" }, "stable-key");
Check(sink.Headers?["Idempotency-Key"] == "stable-key", "stable key");
Check(sink.Body?["external_order_id"]?.ToString() == "synthetic", "snake case");

var pending = client.OAuth.Begin("https://app.example.test/return",["orders:read"]);
Check(!pending.Url.Query.Contains("app-secret") && pending.Url.Query.Contains("code_challenge_method=S256"),"consent URL");
await Throws<InvalidOperationException>(() => client.OAuth.CompleteAsync(pending,"wrong","code"));
await client.OAuth.CompleteAsync(pending,pending.State,"code");
var verifier = sink.Body!["code_verifier"]!.ToString();
var expected = Convert.ToBase64String(SHA256.HashData(Encoding.ASCII.GetBytes(verifier))).TrimEnd('=').Replace('+','-').Replace('/','_');
Check(pending.Url.Query.Contains("code_challenge="+expected),"PKCE");
await Throws<InvalidOperationException>(() => client.OAuth.CompleteAsync(pending,pending.State,"code"));
var denied = client.OAuth.Begin("https://app.example.test/return",["orders:read"]);
await Throws<InvalidOperationException>(() => client.OAuth.CompleteAsync(denied,denied.State,null,"access_denied"));
await Throws<InvalidOperationException>(() => client.OAuth.CompleteAsync(denied,denied.State,"code"));

var count = 0;
await foreach (var row in SenderClient.EnumerateAsync((q,ct) =>
{
    var page = q["page"]?.GetValue<int>() ?? 1;
    Check(q["state"]?.ToString()=="CA", "retained filter");
    return Task.FromResult(new SenderResponse(200,new JsonObject
    {
        ["data"] = new JsonArray(page),
        ["meta"] = new JsonObject { ["pagination"] = new JsonObject { ["current_page"]=page, ["last_page"]=2 } }
    }));
}, new { state="CA" })) Check(row.GetValue<int>() == ++count, "page order");
Check(count==2, "pagination");
sink.Status=422;
await Throws<ValidationException>(() => client.Orders.CreateAsync(new {}));
sink.Status=409;
await Throws<ConflictException>(() => client.Orders.CancelAsync("order"));
sink.Status=200;
var held = new SenderResponse(202,JsonNode.Parse("""{"data":{"order_draft":{"uuid":"held"}}}""")!);
await Throws<TimeoutException>(() => client.Orders.TrackAsync(held,1));
sink.Reply = """{"data":{"order":{"uuid":"submitted"}}}""";
await client.Orders.TrackAsync(held);
Check(sink.Path=="/api/v1/orders/submitted","draft tracking");
Console.WriteLine("Passed .NET signing, webhook, request, PKCE, pagination, error and draft tests.");

sealed class Transport : HttpMessageHandler
{
    public int Status = 200;
    public string Reply = """{"data":{}}""";
    public JsonNode? Body;
    public string? Path;
    public Dictionary<string,string>? Headers;
    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct)
    {
        Body = request.Content == null ? null : JsonNode.Parse(await request.Content.ReadAsByteArrayAsync(ct));
        Path = request.RequestUri!.AbsolutePath;
        Headers = request.Headers.ToDictionary(p=>p.Key,p=>p.Value.Single());
        return new HttpResponseMessage((HttpStatusCode)Status) { Content = new StringContent(Reply) };
    }
}
