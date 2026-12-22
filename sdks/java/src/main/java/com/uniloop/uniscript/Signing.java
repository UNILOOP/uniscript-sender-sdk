package com.uniloop.uniscript;

import com.google.gson.*;
import java.math.BigDecimal;
import java.net.URLEncoder;
import java.security.*;
import java.util.*;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Signing {
    static final HexFormat HEX = HexFormat.of();

    static String encode(String value) {
        return URLEncoder.encode(value, UTF_8).replace("+", "%20").replace("%7E","~").replace("*","%2A");
    }

    static String segment(String id) {
        if (id.isBlank() || id.equals(".") || id.equals("..") || id.contains("/") || id.contains("\\")) {
            throw new IllegalArgumentException("Invalid path segment");
        }
        return encode(id);
    }

    private static int compare(String a, String b) {
        try { return new BigDecimal(a).compareTo(new BigDecimal(b)); }
        catch (NumberFormatException e) { return Arrays.compareUnsigned(a.getBytes(UTF_8), b.getBytes(UTF_8)); }
    }

    record Query(String wire, String canonical) {}

    static Query query(JsonObject params) {
        var wire = new StringJoiner("&");
        var canonical = new StringJoiner("&");
        for (String name : new TreeSet<>(params.keySet())) {
            if (!name.matches("[A-Za-z_][A-Za-z0-9_]*")) throw new IllegalArgumentException("Invalid query field");
            var values = new ArrayList<String>();
            collect(name, params.get(name), values, wire);
            if (!values.isEmpty()) {
                values.sort(Signing::compare);
                canonical.add(encode(name) + "=" + encode(String.join(",", values)));
            }
        }
        return new Query(wire.toString(), canonical.toString());
    }

    private static void collect(String key, JsonElement value, List<String> values, StringJoiner wire) {
        if (value.isJsonNull()) return;
        if (value.isJsonArray()) {
            int i = 0;
            for (var item : value.getAsJsonArray()) collect(item.isJsonPrimitive() ? key+"[]" : key+"["+(i++)+"]",item,values,wire);
        } else if (value.isJsonObject()) {
            for (var entry : value.getAsJsonObject().entrySet()) {
                collect(key+"["+entry.getKey()+"]",entry.getValue(),values,wire);
            }
        } else {
            String str = value.getAsJsonPrimitive().isBoolean() ? (value.getAsBoolean() ? "1" : "0") : value.getAsString();
            values.add(str);
            wire.add(encode(key)+"="+encode(str));
        }
    }

    static byte[] digest(byte[] input) {
        try { return MessageDigest.getInstance("SHA-256").digest(input); }
        catch (NoSuchAlgorithmException e) { throw new IllegalStateException(e); }
    }

    static String mac(String key, byte[]... parts) {
        try {
            Mac hmac = Mac.getInstance("HmacSHA256");
            hmac.init(new SecretKeySpec(key.getBytes(UTF_8), "HmacSHA256"));
            for (byte[] part : parts) hmac.update(part);
            return HEX.formatHex(hmac.doFinal());
        } catch (GeneralSecurityException e) { throw new IllegalStateException(e); }
    }

    static String sign(String secret, String method, String path, String query, byte[] body, String time, String nonce, String environment) {
        String text = String.join("\n",method,path,query,HEX.formatHex(digest(body)),time,nonce,environment);
        return "sha256=" + mac(HEX.formatHex(digest(secret.getBytes(UTF_8))), text.getBytes(UTF_8));
    }
}
