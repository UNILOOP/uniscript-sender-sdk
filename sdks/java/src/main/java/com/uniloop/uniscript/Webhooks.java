package com.uniloop.uniscript;

import com.google.gson.*;
import java.time.*;
import java.util.*;
import java.security.MessageDigest;
import static java.nio.charset.StandardCharsets.UTF_8;

/** Verify unmodified bytes before parsing, then deduplicate by event ID in durable application storage. */
public final class Webhooks {
    private Webhooks() {}

    public static boolean verify(byte[] raw, Map<String,String> headers, String secret) {
        return verify(raw, headers, secret, Clock.systemUTC(), Duration.ofMinutes(5));
    }

    public static boolean verify(byte[] raw, Map<String,String> headers, String secret, Clock clock, Duration tolerance) {
        if (secret == null || secret.isBlank() || tolerance.isNegative()) return false;
        var h = new TreeMap<String,String>(String.CASE_INSENSITIVE_ORDER);
        for (var e : headers.entrySet()) {
            if (e.getValue()==null || h.put(e.getKey(),e.getValue())!=null) return false;
        }
        String stamp = h.getOrDefault("Uniexchange-Timestamp","");
        String event = h.getOrDefault("Uniexchange-Event-Id","");
        String signature = h.getOrDefault("Uniexchange-Signature","");
        if (!"v1".equals(h.get("Uniexchange-Signature-Version")) || event.isBlank()
                || !stamp.matches("[0-9]{1,15}") || !signature.matches("v1=[a-f0-9]{64}")) return false;
        if (Math.abs(clock.instant().getEpochSecond()-Long.parseLong(stamp)) > tolerance.toSeconds()) return false;
        String expected = "v1="+Signing.mac(secret,(stamp+"."+event+".").getBytes(UTF_8),raw);
        return MessageDigest.isEqual(expected.getBytes(UTF_8),signature.getBytes(UTF_8));
    }

    public static JsonObject parse(byte[] raw, Map<String,String> headers, String secret) {
        if (!verify(raw, headers, secret)) throw new SecurityException("Invalid webhook signature or timestamp");
        return JsonParser.parseString(new String(raw,UTF_8)).getAsJsonObject();
    }
}
