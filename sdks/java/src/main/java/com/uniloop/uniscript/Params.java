package com.uniloop.uniscript;

import com.google.gson.*;
import java.util.*;
import java.math.BigDecimal;

/** Immutable parameters. Null values in JSON objects are preserved. */
public final class Params {
    static final Gson JSON = new GsonBuilder().disableHtmlEscaping().serializeNulls().create();
    final JsonObject query;
    final JsonObject body;
    final String key;

    private Params(JsonObject query, JsonObject body, String key) {
        this.query = query;
        this.body = body;
        this.key = key;
    }

    public static Params empty() { return new Params(new JsonObject(), null, null); }

    public Params query(Object filters) {
        return new Params(JSON.toJsonTree(filters).getAsJsonObject(), body, key);
    }

    public Params body(Object value) {
        return new Params(query, JSON.toJsonTree(value).getAsJsonObject(), key);
    }

    public Params idempotencyKey(String value) {
        if (value == null || value.isBlank()) throw new IllegalArgumentException("Empty idempotency key");
        return new Params(query, body, value);
    }

    public Params withQuery(String name, Object value) {
        JsonObject copy = query.deepCopy();
        copy.add(name, JSON.toJsonTree(value));
        return new Params(copy, body, key);
    }

    public Params withField(String name, Object value) {
        JsonObject copy = body == null ? new JsonObject() : body.deepCopy();
        copy.add(name, JSON.toJsonTree(value));
        return new Params(query, copy, key);
    }

    /** A quantity quote for an offering entry. */
    public static Params quantity(BigDecimal quantity, String unit) {
        if (quantity.signum() <= 0) throw new IllegalArgumentException("Expected positive quantity");
        return empty().body(Map.of("quantity", quantity, "unit", unit));
    }

    /** POST dose preview. Leave the dose unspecified to discover available variations. */
    public static Params dose(String concept, String frequency, int daysSupply) {
        if (daysSupply < 1 || daysSupply > 365) throw new IllegalArgumentException("Invalid days supply");
        return empty().body(Map.of("drug_concept_uuid", concept, "frequency", frequency, "days_supply", daysSupply));
    }

    public Params amount(BigDecimal value, String unit) {
        return withField("dose_amount", value.toPlainString()).withField("dose_unit", unit);
    }

    public static Params order(String externalId, Object patient, Object prescriber, List<?> medications, String key) {
        Params request = empty().body(Map.of("external_order_id", externalId, "patient", patient, "medications", medications));
        if (prescriber != null) request = request.withField("prescriber", prescriber);
        return request.idempotencyKey(key);
    }
}
