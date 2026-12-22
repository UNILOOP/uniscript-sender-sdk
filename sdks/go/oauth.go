package uniscript

import (
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"net/url"
	"strings"
	"sync"
	"time"
)

// ConnectOptions describes one browser consent request.
type ConnectOptions struct {
	RedirectURI      string
	Scopes           []string
	InstallationID   string
	MedicationMode   string
	OrganizationHint string
}

// Authorization holds a one-time PKCE verifier. Keep it server-side, bound to
// the browser session that starts consent. Only URL should reach the browser.
type Authorization struct {
	URL                          string
	state, verifier, redirectURI string
	expires                      time.Time
	service                      OAuthService
	mu                           sync.Mutex
	consumed                     bool
}

type Grant struct {
	TokenType        string `json:"token_type"`
	KeyIdentifier    string `json:"key_identifier"`
	Secret           string `json:"secret"`
	Environment      string `json:"environment"`
	ConnectionID     string `json:"connection_id"`
	InstallationID   string `json:"installation_id"`
	InstallationUUID string `json:"installation_uuid"`
	MedicationMode   string `json:"medication_mode"`
	Scope            string `json:"scope"`
	Organization     struct {
		ID   string
		Name string
	} `json:"organization"`
}

func (g Grant) String() string            { return "uniscript.Grant{credentials redacted}" }
func (g Grant) GoString() string          { return g.String() }
func (a *Authorization) String() string   { return "uniscript.Authorization{redacted}" }
func (a *Authorization) GoString() string { return a.String() }

func (s OAuthService) Begin(o ConnectOptions) (*Authorization, error) {
	cfg := s.t.config
	u, err := url.Parse(o.RedirectURI)
	if err != nil || u.Scheme == "" || u.Host == "" || u.Fragment != "" || cfg.ClientID == "" || cfg.ClientSecret == "" || strings.TrimSpace(strings.Join(o.Scopes, " ")) == "" {
		return nil, errors.New("uniscript: missing app credentials, callback or scopes")
	}
	verifier, err := randomToken()
	if err != nil {
		return nil, err
	}
	state, err := randomToken()
	if err != nil {
		return nil, err
	}
	sum := sha256.Sum256([]byte(verifier))
	q := url.Values{
		"response_type": {"code"}, "client_id": {cfg.ClientID}, "redirect_uri": {o.RedirectURI},
		"scope": {strings.Join(o.Scopes, " ")}, "state": {state}, "code_challenge_method": {"S256"},
		"code_challenge": {base64.RawURLEncoding.EncodeToString(sum[:])}, "environment": {cfg.Environment}}
	for k, v := range map[string]string{"organization_hint": o.OrganizationHint, "medication_mode": o.MedicationMode, "installation_id": o.InstallationID} {
		if v != "" {
			q.Set(k, v)
		}
	}
	return &Authorization{URL: cfg.Origin + "/oauth/authorize?" + q.Encode(), state: state, verifier: verifier, redirectURI: o.RedirectURI, service: s, expires: time.Now().Add(5 * time.Minute)}, nil
}

var ErrInvalidState = errors.New("uniscript: state invalid, consumed or expired")
var ErrConsentDenied = errors.New("uniscript: consent denied or incomplete")

// Complete consumes a valid state once, including on denied consent or a
// transport error. Restart consent after an ambiguous exchange result.
func (a *Authorization) Complete(ctx context.Context, q url.Values) (*Grant, error) {
	a.mu.Lock()
	if a.consumed || !time.Now().Before(a.expires) || len(q["state"]) != 1 || !hmac.Equal([]byte(a.state), []byte(q.Get("state"))) {
		a.mu.Unlock()
		return nil, ErrInvalidState
	}
	a.consumed = true
	a.mu.Unlock()
	if q.Has("error") || len(q["code"]) != 1 || q.Get("code") == "" {
		return nil, ErrConsentDenied
	}
	r, err := a.service.Token(ctx, Params{Body: Fields{"grant_type": "authorization_code", "redirect_uri": a.redirectURI, "code_verifier": a.verifier, "code": q.Get("code")}})
	if err != nil {
		return nil, err
	}
	var grant Grant
	if json.Unmarshal(r.Raw, &grant) != nil || grant.TokenType != "uniscript_hmac" || grant.ConnectionID == "" || grant.KeyIdentifier == "" || grant.Secret == "" || grant.Environment != a.service.t.config.Environment {
		return nil, errors.New("uniscript: malformed or mismatched OAuth grant")
	}
	return &grant, nil
}

// WithGrant returns a separate signed client and leaves the application
// client's credentials unchanged.
func (c *Client) WithGrant(grant Grant) (*Client, error) {
	cfg := c.OAuth.t.config
	if grant.TokenType != "uniscript_hmac" || grant.Environment != cfg.Environment || grant.KeyIdentifier == "" || grant.Secret == "" {
		return nil, errors.New("uniscript: invalid OAuth grant")
	}
	cfg.KeyIdentifier, cfg.Secret = grant.KeyIdentifier, grant.Secret
	return NewClient(cfg)
}
