package com.uniloop.uniscript;

import com.google.gson.JsonParser;
import com.sun.net.httpserver.HttpServer;
import java.net.*;
import java.util.*;
import static java.nio.charset.StandardCharsets.UTF_8;

/** Exercise a successful PKCE exchange and the signed call that follows it. */
final class OAuthSmoke {
    public static void main(String[] args) throws Exception {
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        String[] challenge = new String[1];
        server.createContext("/api/oauth/token", exchange -> {
            var input = JsonParser.parseString(new String(exchange.getRequestBody().readAllBytes(), UTF_8)).getAsJsonObject();
            String expected = "Basic " + Base64.getEncoder().encodeToString("app:secret".getBytes(UTF_8));
            boolean ok = expected.equals(exchange.getRequestHeaders().getFirst("Authorization"))
                    && input.get("code").getAsString().equals("once")
                    && Authorization.challenge(input.get("code_verifier").getAsString()).equals(challenge[0]);
            byte[] raw = """
                {"token_type":"uniscript_hmac","key_identifier":"sender","secret":"one-time","environment":"sandbox"}
                """.getBytes(UTF_8);
            exchange.sendResponseHeaders(ok ? 200 : 400,raw.length);
            exchange.getResponseBody().write(raw);
            exchange.close();
        });
        server.createContext("/api/v1/auth/test", exchange -> {
            var headers = exchange.getRequestHeaders();
            String signature = Signing.sign("one-time","POST","/api/v1/auth/test","",new byte[0],
                    headers.getFirst("X-Uniscript-Timestamp"), headers.getFirst("X-Uniscript-Nonce"),"sandbox");
            boolean ok = "sender".equals(headers.getFirst("X-Uniscript-Key"))
                    && signature.equals(headers.getFirst("X-Uniscript-Signature"));
            byte[] raw = "{\"data\":{\"authenticated\":true}}".getBytes(UTF_8);
            exchange.sendResponseHeaders(ok ? 200 : 401,raw.length);
            exchange.getResponseBody().write(raw);
            exchange.close();
        });
        server.start();
        try {
            URI origin = URI.create("http://127.0.0.1:"+server.getAddress().getPort());
            SenderClient app = SenderClient.application(origin, "app","secret","sandbox");
            var pending = app.authorize(URI.create("https://client.example.test/callback"),List.of("auth:test"),Map.of());
            var params = new HashMap<String,String>();
            for (String pair : pending.url().getRawQuery().split("&")) {
                String[] parts = pair.split("=",2);
                params.put(parts[0],URLDecoder.decode(parts[1],UTF_8));
            }
            challenge[0] = params.get("code_challenge");
            var grant = pending.complete(params.get("state"),"once",null);
            var client = SenderClient.fromGrant(origin,grant.body());
            assert client.auth().test().data().getAsJsonObject().get("authenticated").getAsBoolean();
            SdkTest.fails(SecurityException.class,()->pending.complete(params.get("state"),"once",null));
            System.out.println("OAuth integration passed");
        } finally {
            server.stop(0);
        }
    }
}
