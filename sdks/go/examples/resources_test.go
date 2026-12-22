package examples

import (
	"context"
	uniscript "github.com/uniloop/uniscript-sender-sdk/sdks/go"
	"io"
	"net/http"
	"strings"
	"testing"
)

type stub struct{}

func (stub) RoundTrip(req *http.Request) (*http.Response, error) {
	return &http.Response{StatusCode: 200, Header: http.Header{"Content-Type": {"application/json"}}, Body: io.NopCloser(strings.NewReader(`{"data":{}}`))}, nil
}

func TestAllExamples(t *testing.T) {
	if len(operations) != 73 {
		t.Fatal("missing documented resources")
	}
	c, err := uniscript.NewClient(uniscript.Config{Origin: "https://fixture.example.test", KeyIdentifier: "key", Secret: "secret", ClientID: "app", ClientSecret: "secret", HTTPClient: &http.Client{Transport: stub{}}})
	if err != nil {
		t.Fatal(err)
	}
	for name, run := range operations {
		t.Run(name, func(t *testing.T) {
			if _, err := run(context.Background(), c); err != nil {
				t.Fatal(err)
			}
		})
	}
}
