package com.uniloop.uniscript;

/** Transport failures can leave mutation outcomes uncertain. */
public final class TransportException extends RuntimeException {
    public enum Kind { INTERRUPTED, TIMEOUT, NETWORK, MALFORMED_RESPONSE }
    private final Kind kind;
    TransportException(Kind kind) {
        super("Uniscript transport failure: " + kind);
        this.kind = kind;
    }
    public Kind kind() { return kind; }
}
