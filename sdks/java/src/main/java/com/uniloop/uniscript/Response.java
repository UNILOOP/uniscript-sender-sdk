package com.uniloop.uniscript;

import com.google.gson.*;
import java.util.*;

/** JSON responses preserve the entire envelope, including fields added after SDK release. */
public final class Response {
    private final int status;
    private final JsonObject body;
    private final byte[] bytes;
    private final String contentType;

    Response(int status, JsonObject body, byte[] bytes, String contentType) {
        this.status = status;
        this.body = body;
        this.bytes = bytes;
        this.contentType = contentType;
    }

    public int status() { return status; }
    public boolean binary() { return bytes != null; }
    public String contentType() { return contentType; }
    public byte[] bytes() {
        if (!binary()) throw new IllegalStateException("Expected binary evidence");
        return bytes.clone();
    }
    public JsonObject body() {
        if (binary()) throw new IllegalStateException("Expected JSON");
        return body.deepCopy();
    }
    public JsonObject meta() {
        return body != null && body.has("meta") && body.get("meta").isJsonObject()
                ? body.getAsJsonObject("meta").deepCopy() : new JsonObject();
    }
    public JsonElement data() {
        JsonObject envelope = body();
        return envelope.has("data") ? envelope.get("data") : envelope;
    }
    public <T> T dataAs(Class<T> type) { return Params.JSON.fromJson(data(), type); }
    public String requestId() { return string(meta(), "request_id"); }
    public Optional<String> draftId() {
        JsonElement item = data();
        if (item.isJsonObject() && item.getAsJsonObject().has("order_draft")
                && item.getAsJsonObject().get("order_draft").isJsonObject()) {
            return Optional.ofNullable(string(item.getAsJsonObject().getAsJsonObject("order_draft"), "uuid"));
        }
        return Optional.empty();
    }
    public Optional<String> orderId() {
        JsonElement item = data();
        if (!item.isJsonObject()) return Optional.empty();
        JsonObject obj = item.getAsJsonObject();
        if (obj.has("order") && obj.get("order").isJsonObject()) {
            return Optional.ofNullable(string(obj.getAsJsonObject("order"), "uuid"));
        }
        return Optional.ofNullable(string(obj, "order_uuid"));
    }
    static String string(JsonObject obj, String key) {
        return obj.has(key) && obj.get(key).isJsonPrimitive() ? obj.get(key).getAsString() : null;
    }
}
