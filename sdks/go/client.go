// Package uniscript provides the server-side Uniscript sender client.
// Construct a client per credential and environment. Clients can be reused
// across goroutines. No package-level API credentials are stored.
package uniscript

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/url"
	"strconv"
	"strings"
	"time"
)

// Config supports direct machine keys, OAuth app credentials, or both.
// Leave Origin empty to use the hosted service for Environment (default sandbox).
type Config struct {
	Origin           string
	KeyIdentifier    string
	Secret           string
	Environment      string
	ClientID         string
	ClientSecret     string
	HTTPClient       *http.Client
	MaxResponseBytes int64
}

func (c Config) String() string   { return "uniscript.Config{credentials redacted}" }
func (c Config) GoString() string { return c.String() }

type Fields map[string]any

// Params leaves optional and extension fields intact. A nil Body sends no bytes.
// Use json.Number for decimal JSON numbers, and strings for exact dose amounts.
type Params struct {
	Query          Fields
	Body           any
	IdempotencyKey string
}

// Response preserves the complete payload for forwards-compatible decoding.
// Raw can contain sensitive data. Never log it.
type Response struct {
	StatusCode int
	Header     http.Header
	Raw        []byte
	Data       json.RawMessage
	Meta       struct {
		RequestID  string `json:"request_id"`
		Pagination *struct {
			Current int `json:"current_page"`
			Last    int `json:"last_page"`
		} `json:"pagination"`
		NextBefore *int64 `json:"next_before"`
	}
}

func (r *Response) DecodeData(dst any) error {
	decoder := json.NewDecoder(bytes.NewReader(r.Data))
	decoder.UseNumber()
	return decoder.Decode(dst)
}

// Next builds the next list request, preserving the original filters.
// No hyperlinks in responses are followed.
func (r *Response) Next(previous Params) (Params, bool) {
	q := make(Fields, len(previous.Query)+1)
	for k, v := range previous.Query {
		q[k] = v
	}
	if next := r.Meta.NextBefore; next != nil && *next > 0 {
		if fmt.Sprint(q["before"]) == strconv.FormatInt(*next, 10) {
			return Params{}, false
		}
		q["before"] = *next
	} else if p := r.Meta.Pagination; p != nil && p.Current > 0 && p.Current < p.Last {
		q["page"] = p.Current + 1
	} else {
		return Params{}, false
	}
	previous.Query = q
	return previous, true
}

// APIError exposes structured server fields without embedding a request or
// response body in Error(). Response remains available for diagnostics.
type APIError struct {
	StatusCode int
	Code       string
	RequestID  string
	RetryAfter string
	Errors     json.RawMessage
	Response   *Response
}

func (e *APIError) Error() string {
	return fmt.Sprintf("uniscript: HTTP %d (%s)", e.StatusCode, e.Code)
}

type transport struct {
	config Config
	http   http.Client
}
type service struct{ t *transport }

func NewClient(cfg Config) (*Client, error) {
	const dev, prod = "dev.uniscript.com", "app.uniscript.com"
	hosted := dev
	if cfg.Environment == "production" {
		hosted = prod
	}
	if cfg.Origin == "" {
		cfg.Origin = "https://" + hosted
	}
	u, err := url.Parse(cfg.Origin)
	if err != nil || u.Hostname() == "" || u.User != nil || u.RawQuery != "" || u.ForceQuery || u.Fragment != "" || (u.Path != "" && u.Path != "/") || (u.Scheme != "https" && !(u.Scheme == "http" && (u.Hostname() == "localhost" || net.ParseIP(u.Hostname()).IsLoopback()))) {
		return nil, errors.New("uniscript: supply an HTTPS origin without a path")
	}
	cfg.Origin = u.Scheme + "://" + u.Host
	if host := strings.ToLower(u.Hostname()); (host == dev || host == prod) && host != hosted {
		return nil, errors.New("uniscript: host does not match environment")
	}
	if cfg.Environment == "" {
		cfg.Environment = "sandbox"
	}
	if cfg.Environment != "sandbox" && cfg.Environment != "production" {
		return nil, errors.New("uniscript: invalid environment")
	}
	if cfg.MaxResponseBytes == 0 {
		cfg.MaxResponseBytes = 32 << 20
	}
	if cfg.MaxResponseBytes < 1 || cfg.MaxResponseBytes >= 1<<62 {
		return nil, errors.New("uniscript: invalid response size limit")
	}
	h := http.Client{Timeout: 30 * time.Second}
	if cfg.HTTPClient != nil {
		h = *cfg.HTTPClient
	}
	h.CheckRedirect = func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
	h.Jar = nil
	return newServices(&transport{config: cfg, http: h}), nil
}

func (s service) request(ctx context.Context, method, path, access string, ids []string, p Params) (*Response, error) {
	for _, id := range ids {
		if id == "" || id == "." || id == ".." || strings.ContainsAny(id, "/\\") {
			return nil, errors.New("uniscript: invalid path identifier")
		}
		start := strings.Index(path, "{")
		end := strings.Index(path, "}")
		path = path[:start] + url.PathEscape(id) + path[end+1:]
	}
	var raw []byte
	var err error
	if p.Body != nil {
		if method == http.MethodGet {
			return nil, errors.New("uniscript: use Query for GET")
		}
		raw, err = json.Marshal(p.Body)
		if err != nil {
			return nil, err
		}
	}
	query, err := encodeQuery(p.Query)
	if err != nil {
		return nil, err
	}
	c := s.t.config
	req, err := http.NewRequestWithContext(ctx, method, c.Origin+path, bytes.NewReader(raw))
	if err != nil {
		return nil, err
	}
	req.URL.RawQuery = query.Encode()
	req.Header.Set("Accept", "application/json")
	if strings.Contains(path, "/evidence/") {
		req.Header.Set("Accept", "application/pdf,image/jpeg,image/png,image/webp,application/json")
	}
	req.Header.Set("User-Agent", "uniscript-go/0.1.0")
	if raw != nil {
		req.Header.Set("Content-Type", "application/json")
	}
	if p.IdempotencyKey != "" {
		req.Header.Set("Idempotency-Key", p.IdempotencyKey)
	}
	switch access {
	case "public":
	case "app":
		if c.ClientID == "" || c.ClientSecret == "" {
			return nil, errors.New("uniscript: missing OAuth app credentials")
		}
		req.SetBasicAuth(c.ClientID, c.ClientSecret)
	default:
		if c.KeyIdentifier == "" || c.Secret == "" {
			return nil, errors.New("uniscript: missing signing credentials")
		}
		nonce, err := randomToken()
		if err != nil {
			return nil, err
		}
		stamp := time.Now().UTC().Format(time.RFC3339)
		req.Header.Set("X-Uniscript-Key", c.KeyIdentifier)
		req.Header.Set("X-Uniscript-Environment", c.Environment)
		req.Header.Set("X-Uniscript-Nonce", nonce)
		req.Header.Set("X-Uniscript-Timestamp", stamp)
		req.Header.Set("X-Uniscript-Signature", signature(c.Secret, method, path, query, raw, stamp, nonce, c.Environment))
	}
	// A previously signed request must never be transparently replayed.
	req.GetBody = nil
	res, err := s.t.http.Do(req)
	if err != nil {
		var ue *url.Error
		if errors.As(err, &ue) {
			return nil, fmt.Errorf("uniscript transport: %w", ue.Err)
		}
		return nil, err
	}
	defer res.Body.Close()
	data, err := io.ReadAll(io.LimitReader(res.Body, c.MaxResponseBytes+1))
	if err != nil {
		return nil, err
	}
	if int64(len(data)) > c.MaxResponseBytes {
		return nil, errors.New("uniscript: response size limit exceeded")
	}
	r := &Response{StatusCode: res.StatusCode, Header: res.Header, Raw: data}
	var envelope struct {
		Data   json.RawMessage
		Meta   json.RawMessage
		Code   string
		Error  string
		Errors json.RawMessage
	}
	isJSON := strings.Contains(res.Header.Get("Content-Type"), "json")
	if isJSON && len(data) > 0 {
		err = json.Unmarshal(data, &envelope)
		if len(envelope.Meta) > 0 && err == nil {
			err = json.Unmarshal(envelope.Meta, &r.Meta)
		}
		r.Data = envelope.Data
	}
	if r.Meta.RequestID == "" {
		r.Meta.RequestID = res.Header.Get("X-Request-Id")
	}
	if res.StatusCode < 200 || res.StatusCode >= 300 {
		code := envelope.Code
		if code == "" {
			code = envelope.Error
		}
		return r, &APIError{StatusCode: r.StatusCode, Code: code, RequestID: r.Meta.RequestID, RetryAfter: res.Header.Get("Retry-After"), Errors: envelope.Errors, Response: r}
	}
	if err != nil {
		return r, errors.New("uniscript: malformed JSON response")
	}
	if !isJSON && len(data) > 0 && !strings.Contains(path, "/evidence/") {
		return r, errors.New("uniscript: expected a JSON response")
	}
	return r, nil
}
