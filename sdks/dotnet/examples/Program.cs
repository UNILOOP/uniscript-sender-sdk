using Uniscript.Sender;
using System.Net;

// Execute all generated method examples against an in-memory transport, never a real endpoint.
using var http = new HttpClient(new Sink());
var client = new SenderClient("https://sender.example.test", new Credentials("demo", "example"),
    new OAuthApplication("app", "app-secret"), http);
var examples = typeof(Examples).GetMethods(System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static);
foreach (var example in examples)
    await (Task<SenderResponse>)example.Invoke(null, [client])!;
if (examples.Length != 73) throw new Exception("Incomplete operation examples");
Console.WriteLine($"Compiled guides and workflows. Ran {examples.Length} .NET operation examples.");

sealed class Sink : HttpMessageHandler
{
    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken ct) =>
        Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK) { Content = new StringContent("{}") });
}
