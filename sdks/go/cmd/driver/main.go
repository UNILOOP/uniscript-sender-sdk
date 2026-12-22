// Command driver adapts the public Go SDK to the common newline JSON protocol.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	uniscript "github.com/uniloop/uniscript-sender-sdk/sdks/go"
	"net/http"
	"os"
	"strings"
	"time"
)

type command struct {
	ID          string
	Origin      string
	Credentials struct {
		Key          string `json:"key_identifier"`
		Secret       string
		Environment  string
		ClientID     string `json:"client_id"`
		ClientSecret string `json:"client_secret"`
	}
	Input struct {
		Path    map[string]string
		Query   uniscript.Fields
		Body    json.RawMessage
		Headers map[string]string
		Raw     string
	}
}

func execute(cmd command) (any, error) {
	c := cmd.Credentials
	headers := make(http.Header)
	for k, v := range cmd.Input.Headers {
		headers.Set(k, v)
	}
	if cmd.ID == "webhooks.verify" {
		err := uniscript.VerifyWebhook([]byte(cmd.Input.Raw), headers, c.Secret)
		return map[string]bool{"valid": err == nil}, nil
	}
	client, err := uniscript.NewClient(uniscript.Config{Origin: cmd.Origin, KeyIdentifier: c.Key, Secret: c.Secret, Environment: c.Environment, ClientID: c.ClientID, ClientSecret: c.ClientSecret})
	if err != nil {
		return nil, err
	}
	params := uniscript.Params{Query: cmd.Input.Query, IdempotencyKey: headers.Get("Idempotency-Key")}
	if cmd.Input.Body != nil {
		params.Body = cmd.Input.Body
	}
	ctx, cancel := context.WithTimeout(context.Background(), 7*time.Second)
	defer cancel()
	r, err := dispatch(ctx, client, cmd.ID, cmd.Input.Path, params)
	var api *uniscript.APIError
	if err != nil && !errors.As(err, &api) {
		return nil, err
	}
	var body any = json.RawMessage(r.Raw)
	if !strings.Contains(r.Header.Get("Content-Type"), "json") {
		body = map[string][]byte{"base64": r.Raw}
	}
	return map[string]any{"status": r.StatusCode, "body": body}, nil
}
func main() {
	d := json.NewDecoder(os.Stdin)
	d.UseNumber()
	out := json.NewEncoder(os.Stdout)
	for {
		var cmd command
		if err := d.Decode(&cmd); err != nil {
			return
		}
		result, err := execute(cmd)
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			result = map[string]string{"error": "go_sdk_error"}
		}
		if err := out.Encode(result); err != nil {
			return
		}
	}
}
