using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Uniscript.Sender;

while (Console.ReadLine() is { } line)
{
    try
    {
        var cmd = JsonNode.Parse(line)!;
        var input = cmd["input"]!;
        var credentials = cmd["credentials"]!;
        var key = cmd["id"]!.ToString();
        if (key == "webhooks.verify")
        {
            var valid = Webhooks.Verify(Encoding.UTF8.GetBytes(input["raw"]!.ToString()),
                input["headers"]!.Deserialize<Dictionary<string,string>>()!, credentials["secret"]!.ToString());
            Console.WriteLine(JsonSerializer.Serialize(new { valid }));
            continue;
        }

        var client = new SenderClient(cmd["origin"]!.ToString(),
            credentials["key_identifier"] is null ? null : new Credentials(credentials["key_identifier"]!.ToString(),
                credentials["secret"]!.ToString(), credentials["environment"]!.ToString()),
            credentials["client_id"] is null ? null : new OAuthApplication(credentials["client_id"]!.ToString(),
                credentials["client_secret"]!.ToString()));
        SenderResponse response;
        try
        {
            response = await Dispatch.InvokeAsync(client, key, input["path"]!, input["query"]!, input["body"],
                new RequestOptions(input["headers"]?["Idempotency-Key"]?.ToString()));
        }
        catch (SenderException ex) { response = ex.Response; }
        object body = response.Bytes is byte[] bytes ? new { base64 = Convert.ToBase64String(bytes) } : response.Body;
        Console.WriteLine(JsonSerializer.Serialize(new { status = response.Status, body }));
    }
    catch (Exception e)
    {
        Console.WriteLine(JsonSerializer.Serialize(new { status = 0, body = new { error = e.GetType().Name } }));
    }
}
