package com.uniloop.uniscript;

import java.net.URI;
import java.security.*;
import java.time.*;
import java.util.*;
import static java.nio.charset.StandardCharsets.UTF_8;

/** Store this pending authorization in the initiating user's server-side session. */
public final class Authorization {
    private static final SecureRandom RANDOM = new SecureRandom();
    private final SenderClient app;
    private final URI url;
    private final URI redirect;
    private final String state = random();
    private final String verifier = random();
    private final Instant expires;
    private boolean consumed;

    private static String random() {
        byte[] bytes = new byte[48];
        RANDOM.nextBytes(bytes);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
    }

    static String challenge(String verifier) {
        return Base64.getUrlEncoder().withoutPadding().encodeToString(Signing.digest(verifier.getBytes(UTF_8)));
    }

    Authorization(SenderClient app, URI origin, String id, URI redirect, Collection<String> scopes,
                  String environment, Map<String,String> options) {
        if (scopes.isEmpty() || scopes.stream().anyMatch(String::isBlank)) throw new IllegalArgumentException("Missing scopes");
        if (!Set.of("installation_id","organization_hint","medication_mode").containsAll(options.keySet())) {
            throw new IllegalArgumentException("Invalid OAuth options");
        }
        if (!redirect.isAbsolute() || redirect.getFragment()!=null) throw new IllegalArgumentException("Invalid callback URI");
        this.app = app;
        this.redirect = redirect;
        this.expires = Instant.now().plusSeconds(300);
        var fields = new TreeMap<>(options);
        fields.put("response_type","code");
        fields.put("client_id",id);
        fields.put("redirect_uri",redirect.toString());
        fields.put("state",state);
        fields.put("environment",environment);
        fields.put("scope",String.join(" ",scopes));
        fields.put("code_challenge",challenge(verifier));
        fields.put("code_challenge_method","S256");
        this.url = origin.resolve("/oauth/authorize?"+Signing.query(Params.empty().query(fields).query).wire());
    }

    public URI url() { return url; }

    /** Check callback state, consume it once and exchange the code without retries. */
    public synchronized Response complete(String returnedState, String code, String error) {
        if (consumed || !Instant.now().isBefore(expires) || returnedState == null
                || !MessageDigest.isEqual(state.getBytes(UTF_8),returnedState.getBytes(UTF_8))) {
            throw new SecurityException("Expired, reused or mismatched OAuth state");
        }
        consumed = true;
        if (error != null || code == null || code.isBlank()) throw new SecurityException("OAuth authorization declined");
        return app.oauth().exchange(Params.empty().body(Map.of("code",code,"code_verifier",verifier,
                "grant_type","authorization_code","redirect_uri",redirect.toString())));
    }
}
