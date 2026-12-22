package uniscript

import (
	"crypto/hmac"
	"encoding/json"
	"errors"
	"net/http"
	"strconv"
	"time"
)

var ErrWebhookSignature = errors.New("uniscript: webhook signature or timestamp invalid")

type Event struct {
	ID          string          `json:"event_id"`
	Type        string          `json:"event_type"`
	Version     string          `json:"contract_version"`
	Environment string          `json:"environment"`
	CreatedAt   time.Time       `json:"created_at"`
	Data        json.RawMessage `json:"data"`
	Raw         json.RawMessage `json:"-"`
}

// VerifyWebhook authenticates exact request bytes within a five-minute window.
// Apply a durable deduplication check before processing the event.
func VerifyWebhook(raw []byte, h http.Header, secret string) error {
	const prefix = "Uniexchange-"
	for _, k := range []string{"Event-Id", "Timestamp", "Signature", "Signature-Version"} {
		if len(h.Values(prefix+k)) != 1 {
			return ErrWebhookSignature
		}
	}
	id, stamp := h.Get(prefix+"Event-Id"), h.Get(prefix+"Timestamp")
	ts, err := strconv.ParseInt(stamp, 10, 64)
	now := time.Now().Unix()
	if err != nil || secret == "" || id == "" || h.Get(prefix+"Signature-Version") != "v1" || ts < now-300 || ts > now+300 {
		return ErrWebhookSignature
	}
	expected := "v1=" + mac(secret, append([]byte(stamp+"."+id+"."), raw...))
	if !hmac.Equal([]byte(expected), []byte(h.Get(prefix+"Signature"))) {
		return ErrWebhookSignature
	}
	return nil
}

// ParseEvent verifies before decoding. Unknown event types retain their bytes.
func ParseEvent(raw []byte, h http.Header, secret string) (*Event, error) {
	if err := VerifyWebhook(raw, h, secret); err != nil {
		return nil, err
	}
	var event Event
	if json.Unmarshal(raw, &event) != nil || event.ID != h.Get("Uniexchange-Event-Id") || event.Type == "" {
		return nil, errors.New("uniscript: invalid webhook envelope")
	}
	event.Raw = append(json.RawMessage(nil), raw...)
	return &event, nil
}
