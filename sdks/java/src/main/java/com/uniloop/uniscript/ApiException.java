package com.uniloop.uniscript;

/** Server errors retain diagnostics explicitly while keeping exception text free of response data. */
public final class ApiException extends RuntimeException {
    public enum Kind { AUTHENTICATION, PERMISSION, NOT_FOUND, CONFLICT, VALIDATION, RATE_LIMIT, SERVER, OTHER }
    private final Response response;
    private final String retryAfter;
    ApiException(Response response, String retryAfter) {
        super("Uniscript HTTP " + response.status());
        this.response = response;
        this.retryAfter = retryAfter;
    }
    public Response response() { return response; }
    public int status() { return response.status(); }
    public String retryAfter() { return retryAfter; }
    public String code() {
        var obj = response.body();
        return Response.string(obj, obj.has("code") ? "code" : "error");
    }
    public Kind kind() {
        return switch (status()) {
            case 401 -> Kind.AUTHENTICATION;
            case 403 -> Kind.PERMISSION;
            case 404 -> Kind.NOT_FOUND;
            case 409 -> Kind.CONFLICT;
            case 422 -> Kind.VALIDATION;
            case 429 -> Kind.RATE_LIMIT;
            default -> status()>=500 ? Kind.SERVER : Kind.OTHER;
        };
    }
}
