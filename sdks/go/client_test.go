package uniscript

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"strings"
	"testing"
	"time"
)

type fake func(*http.Request) (*http.Response, error)

func (f fake) RoundTrip(r *http.Request) (*http.Response, error) { return f(r) }
func reply(status int, raw string) (*http.Response, error) {
	return &http.Response{Header: http.Header{"Content-Type": {"application/json"}}, StatusCode: status, Body: io.NopCloser(strings.NewReader(raw))}, nil
}
func setup(t *testing.T, f fake) *Client {
	t.Helper()
	c, err := NewClient(Config{Origin: "https://fixture.example.test", KeyIdentifier: "key", Secret: "secret", ClientID: "app", ClientSecret: "private", HTTPClient: &http.Client{Transport: f}})
	if err != nil {
		t.Fatal(err)
	}
	return c
}
func TestSigning(t *testing.T) {
	var vectors []struct{ Method, Path, Query, Body, Stamp, Nonce, Env, Secret, Signature, Canonical string }
	raw, err := os.ReadFile("../../conformance/vectors.json")
	if err != nil {
		t.Fatal(err)
	}
	if err = json.Unmarshal(raw, &vectors); err != nil {
		t.Fatal(err)
	}
	for _, v := range vectors {
		q, err := url.ParseQuery(v.Query)
		if err != nil {
			t.Fatal(err)
		}
		if canonical(q) != v.Canonical || signature(v.Secret, v.Method, v.Path, q, []byte(v.Body), v.Stamp, v.Nonce, v.Env) != v.Signature {
			t.Errorf("vector mismatch for %s", v.Query)
		}
	}
	q, err := encodeQuery(Fields{"ids": []int{10, 2}, "package_pack_choices": map[string]string{"sku-one": "café", "sku-two": "a"}, "q": "lime + tea", "active": true})
	if err != nil || canonical(q) != "active=1&ids=2%2C10&package_pack_choices=a%2Ccaf%C3%A9&q=lime%20%2B%20tea" || q.Get("package_pack_choices[sku-one]") != "café" {
		t.Fatalf("%v %v", q, err)
	}
}
func TestOAuth(t *testing.T) {
	var expected string
	exchanges := 0
	client := setup(t, func(r *http.Request) (*http.Response, error) {
		if r.URL.Path == "/api/v1/auth/test" {
			if r.Header.Get("X-Uniscript-Key") != "new" || r.Header.Get("Authorization") != "" {
				t.Fatal("unexpected signed client")
			}
			return reply(200, `{"data":{"authenticated":true}}`)
		}
		exchanges++
		id, secret, ok := r.BasicAuth()
		if !ok || id != "app" || secret != "private" {
			t.Fatal("basic auth")
		}
		var body map[string]string
		if json.NewDecoder(r.Body).Decode(&body) != nil {
			t.Fatal("token body")
		}
		digest := sha256.Sum256([]byte(body["code_verifier"]))
		if base64.RawURLEncoding.EncodeToString(digest[:]) != expected {
			t.Fatal("challenge mismatch")
		}
		return reply(200, `{"token_type":"uniscript_hmac","connection_id":"connection","secret":"private","key_identifier":"new","environment":"sandbox"}`)
	})
	opts := ConnectOptions{RedirectURI: "https://client.example.test/callback", Scopes: []string{"auth:test"}}
	a, err := client.OAuth.Begin(opts)
	if err != nil {
		t.Fatal(err)
	}
	u, _ := url.Parse(a.URL)
	expected = u.Query().Get("code_challenge")
	ctx := context.Background()
	if _, err := a.Complete(ctx, url.Values{}); !errors.Is(err, ErrInvalidState) {
		t.Fatal(err)
	}
	q := url.Values{"state": {u.Query().Get("state")}, "code": {"once"}}
	g, err := a.Complete(ctx, q)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = a.Complete(ctx, q); !errors.Is(err, ErrInvalidState) {
		t.Fatal("accepted duplicate")
	}
	c, err := client.WithGrant(*g)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = c.Auth.Test(ctx, Params{}); err != nil {
		t.Fatal(err)
	}
	a, _ = client.OAuth.Begin(opts)
	u, _ = url.Parse(a.URL)
	if _, err := a.Complete(ctx, url.Values{"state": {u.Query().Get("state")}, "error": {"access_denied"}}); !errors.Is(err, ErrConsentDenied) {
		t.Fatal(err)
	}
	if exchanges != 1 {
		t.Fatal(exchanges)
	}
}
func TestWebhooks(t *testing.T) {
	raw := []byte(`{"event_id":"id","event_type":"future.type","data":{"amount":12345678901234567890}}`)
	h := http.Header{}
	h.Set("Uniexchange-Signature-Version", "v1")
	h.Set("Uniexchange-Event-Id", "id")
	sign := func(ts int64) {
		stamp := fmt.Sprint(ts)
		h.Set("Uniexchange-Timestamp", stamp)
		h.Set("Uniexchange-Signature", "v1="+mac("secret", []byte(stamp+".id."+string(raw))))
	}
	sign(time.Now().Unix())
	event, err := ParseEvent(raw, h, "secret")
	if err != nil || event.Type != "future.type" || string(event.Raw) != string(raw) {
		t.Fatal(err)
	}
	if VerifyWebhook(append(raw, ' '), h, "secret") == nil {
		t.Fatal("accepted modified bytes")
	}
	sign(time.Now().Unix() + 600)
	if VerifyWebhook(raw, h, "secret") == nil {
		t.Fatal("accepted future timestamp")
	}
}
func TestClient(t *testing.T) {
	for _, origin := range []string{"http://example.test", "https://example.test/api", "https://x:y@example.test"} {
		if _, err := NewClient(Config{Origin: origin}); err == nil {
			t.Fatal(origin)
		}
	}
	c := setup(t, func(r *http.Request) (*http.Response, error) {
		switch r.URL.Path {
		case "/api/v1/orders":
			if r.Header.Get("Idempotency-Key") != "test-order-1" {
				t.Fatal("key missing")
			}
			return reply(202, `{"data":{"order_uuid":null,"order_draft":{"uuid":"demo"},"status":"awaiting_patient_selection"}}`)
		case "/api/v1/order-drafts/demo":
			return reply(200, `{"data":{"order":{"uuid":"final"}}}`)
		case "/api/v1/order-selection/offering-catalogs":
			return reply(200, `{"data":[],"meta":{"pagination":{"current_page":1,"last_page":2}}}`)
		case "/api/v1/order-selection/offering-entries/demo/resolution":
			return reply(200, `{"data":{"selected_option":{"pricing":{"total":"19.9000"}}}}`)
		}
		return reply(422, `{"code":"bad_request","message":"private","meta":{"request_id":"xyz"}}`)
	})
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	in, err := c.Orders.Submit(ctx, OrderParams{ExternalID: "demo", Patient: Fields{"external_id": "fixture"}, Medications: []Fields{{"quantity": 1}}}, "test-order-1")
	if err != nil || in.OrderUUID != nil || in.Draft.UUID != "demo" {
		t.Fatal(err)
	}
	if id, err := c.OrderDrafts.WaitForOrder(ctx, in.Draft.UUID, time.Second); id != "final" || err != nil {
		t.Fatal(err)
	}
	p := Params{Query: Fields{"page": 1, "per_page": 10}}
	r, err := c.Offerings.List(ctx, p)
	if err != nil {
		t.Fatal(err)
	}
	next, ok := r.Next(p)
	if !ok || p.Query["page"] != 1 || next.Query["page"] != 2 || next.Query["per_page"] != 10 {
		t.Fatal(next)
	}
	preview, err := c.Preview(ctx, Resolution{EntryID: "demo", Quantity: "1.25"})
	if err != nil || *preview.Selected.Pricing.Total != "19.9000" {
		t.Fatal(err)
	}
	_, err = c.Auth.Test(ctx, Params{})
	var api *APIError
	if !errors.As(err, &api) || api.StatusCode != 422 || api.RequestID != "xyz" || strings.Contains(err.Error(), "private") {
		t.Fatal(err)
	}
	if _, err := c.Orders.Get(ctx, "../bad", Params{}); err == nil {
		t.Fatal("unsafe path")
	}
}

func TestHostedOrigins(t *testing.T) {
	for _, tc := range []struct{ env, host, wire string }{
		{"", "dev.uniscript.com", "sandbox"},
		{"production", "app.uniscript.com", "production"},
	} {
		c, err := NewClient(Config{Environment: tc.env, ClientID: "test", ClientSecret: "test"})
		if err != nil {
			t.Fatal(err)
		}
		pending, err := c.OAuth.Begin(ConnectOptions{RedirectURI: "https://client.example.test/callback", Scopes: []string{"auth:test"}})
		if err != nil {
			t.Fatal(err)
		}
		u, err := url.Parse(pending.URL)
		if err != nil || u.Scheme != "https" || u.Host != tc.host || u.Query().Get("environment") != tc.wire {
			t.Fatal("Incorrect hosted consent URL")
		}
	}
	if _, err := NewClient(Config{Origin: "https://app.uniscript.com", Environment: "sandbox"}); err == nil {
		t.Fatal("Expected host mismatch")
	}
}
