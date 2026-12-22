package com.uniloop.uniscript;

import com.google.gson.*;
import java.io.*;
import java.net.URI;
import java.net.http.*;
import java.time.*;
import java.util.*;
import java.util.function.Function;
import static java.nio.charset.StandardCharsets.UTF_8;

/** Reusable client bound to a single sender credential or OAuth application. */
public final class SenderClient extends Resources {
    public static final URI SANDBOX = URI.create("https://dev.uniscript.com");
    public static final URI PRODUCTION = URI.create("https://app.uniscript.com");

    private static URI hosted(String environment) {
        return switch (environment) {
            case "sandbox" -> SANDBOX;
            case "production" -> PRODUCTION;
            default -> throw new IllegalArgumentException("Expected sandbox or production");
        };
    }

    public static SenderClient signed(String key, String secret, String environment) {
        return signed(hosted(environment), key, secret, environment);
    }
    public static SenderClient signed(String key, String secret) { return signed(key, secret, "sandbox"); }
    public static SenderClient application(String id, String secret, String environment) {
        return application(hosted(environment), id, secret, environment);
    }
    public static SenderClient application(String id, String secret) { return application(id, secret, "sandbox"); }
    public static SenderClient publicClient() { return publicClient(SANDBOX); }

    private static final HttpClient HTTP = HttpClient.newBuilder().followRedirects(HttpClient.Redirect.NEVER)
            .connectTimeout(Duration.ofSeconds(10)).version(HttpClient.Version.HTTP_1_1).build();
    private final URI origin;
    private final String key;
    private final String secret;
    private final String environment;
    private final String kind;
    private final Duration timeout;

    private SenderClient(URI origin, String key, String secret, String environment, String kind, Duration timeout) {
        String host = origin.getHost();
        if (host==null || origin.getRawUserInfo()!=null || origin.getRawQuery()!=null || origin.getRawFragment()!=null
                || !Set.of("","/").contains(origin.getPath())
                || !("https".equals(origin.getScheme()) || ("http".equals(origin.getScheme())
                && Set.of("127.0.0.1","localhost","[::1]").contains(host)))) {
            throw new IllegalArgumentException("Use an HTTPS origin or loopback address without path, query or credentials");
        }
        if (key.isBlank() || secret.isBlank() || !Set.of("sandbox","production").contains(environment))
            throw new IllegalArgumentException("Invalid credential configuration");
        if (timeout.isZero() || timeout.isNegative()) throw new IllegalArgumentException("Invalid timeout");
        if ((SANDBOX.getHost().equalsIgnoreCase(host) || PRODUCTION.getHost().equalsIgnoreCase(host))
                && !hosted(environment).getHost().equalsIgnoreCase(host))
            throw new IllegalArgumentException("Uniscript host does not match environment");
        this.origin=origin;
        this.key=key;
        this.secret=secret;
        this.environment=environment;
        this.kind=kind;
        this.timeout=timeout;
    }

    public static SenderClient signed(URI origin, String key, String secret, String environment) {
        return new SenderClient(origin,key,secret,environment,"signed",Duration.ofSeconds(30));
    }
    public static SenderClient application(URI origin, String id, String secret, String environment) {
        return new SenderClient(origin,id,secret,environment,"app",Duration.ofSeconds(30));
    }
    public static SenderClient publicClient(URI origin) {
        return new SenderClient(origin,"unused","unused",PRODUCTION.getHost().equalsIgnoreCase(origin.getHost()) ? "production" : "sandbox","public",Duration.ofSeconds(30));
    }
    public static SenderClient fromGrant(JsonObject grant) {
        return fromGrant(hosted(Response.string(grant,"environment")), grant);
    }
    public static SenderClient fromGrant(URI origin, JsonObject grant) {
        if (!"uniscript_hmac".equals(Response.string(grant,"token_type"))) throw new IllegalArgumentException("Invalid grant type");
        return signed(origin,grant.get("key_identifier").getAsString(),grant.get("secret").getAsString(),grant.get("environment").getAsString());
    }
    public SenderClient withTimeout(Duration value) { return new SenderClient(origin,key,secret,environment,kind,value); }
    public Authorization authorize(URI redirect, Collection<String> scopes, Map<String,String> options) {
        if (!kind.equals("app")) throw new IllegalStateException("Use application credentials to connect");
        return new Authorization(this,origin,key,redirect,scopes,environment,options);
    }

    @Override
    Response send(String method, String path, String access, Params params) {
        Signing.Query query=Signing.query(params.query);
        byte[] raw=params.body == null ? new byte[0] : Params.JSON.toJson(params.body).getBytes(UTF_8);
        var request=HttpRequest.newBuilder(origin.resolve(path+(query.wire().isEmpty() ? "" : "?"+query.wire())))
                .timeout(timeout).method(method,raw.length==0 ? HttpRequest.BodyPublishers.noBody() : HttpRequest.BodyPublishers.ofByteArray(raw))
                .header("Accept","application/json");
        if (params.body!=null) request.header("Content-Type","application/json");
        if (params.key!=null) request.header("Idempotency-Key",params.key);
        if (!"public".equals(access)) {
            if (!access.equals(kind)) throw new IllegalStateException("Incorrect credential type for resource");
            if ("app".equals(access)) {
                request.header("Authorization","Basic "+Base64.getEncoder().encodeToString((key+":"+secret).getBytes(UTF_8)));
            } else {
                String nonce=UUID.randomUUID().toString();
                String time=Instant.now().truncatedTo(java.time.temporal.ChronoUnit.SECONDS).toString();
                request.header("X-Uniscript-Key",key).header("X-Uniscript-Nonce",nonce)
                        .header("X-Uniscript-Timestamp",time).header("X-Uniscript-Environment",environment)
                        .header("X-Uniscript-Signature",Signing.sign(secret,method,path,query.canonical(),raw,time,nonce,environment));
            }
        }
        try {
            var http=HTTP.send(request.build(),HttpResponse.BodyHandlers.ofByteArray());
            int status=http.statusCode();
            String type=http.headers().firstValue("Content-Type").orElse("").toLowerCase(Locale.ROOT).split(";")[0];
            if (status/100==2 && Set.of("application/pdf","image/jpeg","image/png","image/webp","application/octet-stream").contains(type))
                return new Response(status,null,http.body(),type);
            JsonObject json=new JsonObject();
            if (http.body().length>0) {
                try { json=JsonParser.parseString(new String(http.body(),UTF_8)).getAsJsonObject(); }
                catch (JsonParseException | IllegalStateException e) {
                    if (status/100==2) throw new TransportException(TransportException.Kind.MALFORMED_RESPONSE);
                }
            }
            var response=new Response(status,json,null,type);
            if (status/100!=2) throw new ApiException(response,http.headers().firstValue("Retry-After").orElse(null));
            return response;
        } catch (HttpTimeoutException e) { throw new TransportException(TransportException.Kind.TIMEOUT); }
        catch (IOException e) { throw new TransportException(TransportException.Kind.NETWORK); }
        catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new TransportException(TransportException.Kind.INTERRUPTED);
        }
    }

    /** Lazily request numbered pages or fulfillment cursors, preserving filters. */
    public static Iterable<Response> pages(Function<Params,Response> fetch, Params first, int limit) {
        if (limit<1) throw new IllegalArgumentException("Set a positive page bound");
        return () -> new Iterator<>() {
            private Params next=first;
            private int remaining=limit;
            public boolean hasNext() { return next!=null && remaining>0; }
            public Response next() {
                if (!hasNext()) throw new NoSuchElementException();
                Response page=fetch.apply(next);
                remaining--;
                var meta=page.meta();
                next=null;
                if (meta.has("next_before") && !meta.get("next_before").isJsonNull()) {
                    next=first.withQuery("before",meta.get("next_before"));
                } else if (meta.has("pagination") && meta.get("pagination").isJsonObject()) {
                    var p=meta.getAsJsonObject("pagination");
                    if (p.has("current_page") && p.has("last_page") && p.get("current_page").getAsInt()<p.get("last_page").getAsInt())
                        next=first.withQuery("page",p.get("current_page").getAsInt()+1);
                }
                return page;
            }
        };
    }
}
