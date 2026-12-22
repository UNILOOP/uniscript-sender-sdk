import com.google.gson.*;
import com.uniloop.uniscript.*;
import java.io.*;
import java.net.URI;
import java.util.*;
import static java.nio.charset.StandardCharsets.UTF_8;

/** JSON Lines bridge. No fixture behavior lives here. */
public final class Driver {
    private static final Gson JSON = new GsonBuilder().serializeNulls().create();

    private static Map<String,String> strings(JsonObject input) {
        var out = new HashMap<String,String>();
        input.entrySet().forEach(e -> out.put(e.getKey(), e.getValue().getAsString()));
        return out;
    }

    static Object handle(JsonObject cmd, boolean examples) {
        String id = cmd.get("id").getAsString();
        var input = cmd.getAsJsonObject("input");
        var c = cmd.getAsJsonObject("credentials");
        if (id.equals("webhooks.verify")) {
            return Map.of("valid", Webhooks.verify(input.get("raw").getAsString().getBytes(UTF_8),
                    strings(input.getAsJsonObject("headers")), c.get("secret").getAsString()));
        }
        URI origin = URI.create(cmd.get("origin").getAsString());
        var client = c.has("client_id")
                ? SenderClient.application(origin, c.get("client_id").getAsString(), c.get("client_secret").getAsString(), "sandbox")
                : c.has("key_identifier")
                    ? SenderClient.signed(origin,c.get("key_identifier").getAsString(),c.get("secret").getAsString(),c.get("environment").getAsString())
                    : SenderClient.publicClient(origin);
        var params = Params.empty().query(input.get("query"));
        if (input.has("body")) params = params.body(input.get("body"));
        var headers = input.getAsJsonObject("headers");
        if (headers.has("Idempotency-Key")) params = params.idempotencyKey(headers.get("Idempotency-Key").getAsString());
        Response response;
        try {
            response = examples ? Operations.run(id,client) : client.request(id,strings(input.getAsJsonObject("path")),params);
        } catch (ApiException error) {
            response = error.response();
        }
        Object body = response.binary() ? Map.of("base64",Base64.getEncoder().encodeToString(response.bytes())) : response.body();
        return Map.of("status",response.status(),"body",body);
    }

    public static void main(String[] args) throws IOException {
        var reader = new BufferedReader(new InputStreamReader(System.in,UTF_8));
        for (String line; (line=reader.readLine())!=null;) {
            Object result;
            try {
                result=handle(JsonParser.parseString(line).getAsJsonObject(), args.length>0 && args[0].equals("--examples"));
            } catch (RuntimeException error) {
                result=Map.of("status",0,"body",Map.of("error",error.getClass().getSimpleName()));
            }
            System.out.println(JSON.toJson(result));
        }
    }
}
