package com.uniloop.uniscript;

import com.google.gson.*;
import java.math.BigDecimal;
import java.net.*;
import java.time.*;
import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
import static java.nio.charset.StandardCharsets.UTF_8;

/** Standalone assertions against the packaged JAR. Run with ./build. */
public final class SdkTest {
    static void fails(Class<? extends RuntimeException> type,Runnable task) {
        try { task.run(); throw new AssertionError("Expected failure"); }
        catch (RuntimeException e) { if (!type.isInstance(e)) throw e; }
    }

    public static void main(String[] args) {
        if (!SdkTest.class.desiredAssertionStatus()) throw new AssertionError("Enable -ea");
        for (String env : List.of("sandbox", "production")) {
            boolean dev = env.equals("sandbox");
            var appClient = dev ? SenderClient.application("test", "test") : SenderClient.application("test", "test", env);
            var consent = appClient.authorize(URI.create("https://client.example.test/callback"), List.of("auth:test"), Map.of()).url();
            assert consent.getHost().equals(dev ? "dev.uniscript.com" : "app.uniscript.com");
            assert consent.getQuery().contains("environment=" + env);
        }
        fails(IllegalArgumentException.class, () -> SenderClient.signed(SenderClient.PRODUCTION, "test", "test", "sandbox"));
        var query=Signing.query(Params.empty().query(Map.of("ids",List.of(10,2),"x",Map.of("one","b","two","a"))).query);
        assert query.canonical().equals("ids=2%2C10&x=a%2Cb");
        assert query.wire().contains("ids%5B%5D=10&ids%5B%5D=2");
        assert Signing.query(Params.empty().query(Map.of("z",2,"a",1,"q","tea & coffee+✓")).query)
                .canonical().equals("a=1&q=tea%20%26%20coffee%2B%E2%9C%93&z=2");
        assert Signing.sign("fixture-direct","POST","/api/v1/orders",query.canonical(),
                "{\"text\":\"café\"}".getBytes(UTF_8),"2026-01-01T00:00:00+00:00","fixture-nonce-0001","sandbox")
                .equals("sha256=802670f6e44b9649301196c09df4b46c782020f27e653cb86f1dd6582c4eeefd");
        assert Authorization.challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")
                .equals("E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM");
        var app=SenderClient.application(URI.create("https://example.test"),"fixture","secret","sandbox");
        var auth=app.authorize(URI.create("https://app.example.test/callback"),List.of("auth:test"),Map.of());
        String url=auth.url().toString();
        assert url.contains("code_challenge_method=S256") && !url.contains("secret") && !url.contains("verifier");
        String state=url.split("state=")[1].split("&")[0];
        fails(SecurityException.class,()->auth.complete("bad","code",null));
        fails(SecurityException.class,()->auth.complete(state,null,"access_denied"));
        fails(SecurityException.class,()->auth.complete(state,"code",null));
        fails(IllegalArgumentException.class,()->SenderClient.publicClient(URI.create("http://example.test")));
        fails(IllegalArgumentException.class,()->app.orders().retrieve(".."));
        fails(IllegalStateException.class,()->app.auth().test());
        fails(IllegalArgumentException.class,()->Params.dose("concept","daily",0));
        assert Params.dose("concept","daily",30).amount(new BigDecimal("2.500"),"mg").body.get("dose_amount").getAsString().equals("2.500");
        assert Params.empty().withField("nullable",null).body.get("nullable").isJsonNull();
        var resp=new Response(202,JsonParser.parseString("{\"data\":{\"order_uuid\":null,\"order_draft\":{\"uuid\":\"abc\"}}}").getAsJsonObject(),null,"application/json");
        assert resp.orderId().isEmpty() && resp.draftId().orElseThrow().equals("abc");
        AtomicInteger count=new AtomicInteger();
        for (Response page:SenderClient.pages(params-> {
            int index=count.incrementAndGet();
            assert params.query.get("page").getAsInt()==index;
            assert params.query.get("q").getAsString().equals("example");
            var body=Params.JSON.toJsonTree(Map.of("meta",Map.of("pagination",Map.of("current_page",index,"last_page",3)))).getAsJsonObject();
            return new Response(200,body,null,"application/json");
        },Params.empty().query(Map.of("q","example","page",1)),4)) assert page.status()==200;
        assert count.get()==3;
        byte[] raw="{}".getBytes(UTF_8);
        var headers=Map.of("uniexchange-event-id","event","uniexchange-signature-version","v1",
                "uniexchange-timestamp","600","uniexchange-signature","v1="+Signing.mac("demo","600.event.{}".getBytes(UTF_8)));
        var clock=Clock.fixed(Instant.ofEpochSecond(600),ZoneOffset.UTC);
        assert Webhooks.verify(raw,headers,"demo",clock,Duration.ZERO);
        assert !Webhooks.verify(raw,headers,"wrong",clock,Duration.ZERO);
        assert !Webhooks.verify(raw,headers,"demo");
        assert !Webhooks.verify(raw,Map.of(),"demo");
        System.out.println("Java SDK assertions passed");
    }
}
