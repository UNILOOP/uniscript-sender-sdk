package uniscript

import (
	"bytes"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"math/big"
	"net/url"
	"sort"
	"strings"
)

func randomToken() (string, error) {
	var b [32]byte
	if _, err := rand.Read(b[:]); err != nil {
		return "", err
	}
	return base64.RawURLEncoding.EncodeToString(b[:]), nil
}

// NewIdempotencyKey returns a fresh value for one logical mutation.
// Persist the key before sending, and reuse only with identical input.
func NewIdempotencyKey() (string, error) { return randomToken() }

func encodeQuery(fields Fields) (url.Values, error) {
	out := url.Values{}
	if len(fields) == 0 {
		return out, nil
	}
	raw, err := json.Marshal(fields)
	if err != nil {
		return nil, err
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.UseNumber()
	var values map[string]any
	if err := decoder.Decode(&values); err != nil {
		return nil, err
	}
	var appendValue func(string, any) error
	appendValue = func(name string, v any) error {
		switch x := v.(type) {
		case bool:
			if x {
				out.Add(name, "1")
			} else {
				out.Add(name, "0")
			}
		case string:
			out.Add(name, x)
		case json.Number:
			out.Add(name, x.String())
		case map[string]any:
			for key, value := range x {
				if key == "" || strings.ContainsAny(key, "[]") {
					return errors.New("uniscript: invalid nested query key")
				}
				if err := appendValue(name+"["+key+"]", value); err != nil {
					return err
				}
			}
		case []any:
			for i, value := range x {
				k := name + "[]"
				switch value.(type) {
				case map[string]any, []any:
					k = name + "[" + big.NewInt(int64(i)).String() + "]"
				}
				if err := appendValue(k, value); err != nil {
					return err
				}
			}
		case nil:
		default:
			return errors.New("uniscript: invalid query type")
		}
		return nil
	}
	for key, v := range values {
		if key == "" || strings.ContainsAny(key, "[] .") {
			return nil, errors.New("uniscript: provide unbracketed query keys")
		}
		if err := appendValue(key, v); err != nil {
			return nil, err
		}
	}
	return out, nil
}

func less(a, b string) bool {
	if !strings.ContainsAny(a+b, "/_xX") {
		x, ok := new(big.Rat).SetString(a)
		y, ok2 := new(big.Rat).SetString(b)
		if ok && ok2 {
			return x.Cmp(y) < 0
		}
	}
	return a < b
}
func canonical(query url.Values) string {
	grouped := map[string][]string{}
	for key, items := range query {
		k, _, _ := strings.Cut(key, "[")
		grouped[k] = append(grouped[k], items...)
	}
	out := url.Values{}
	for k, items := range grouped {
		sort.SliceStable(items, func(i, j int) bool { return less(items[i], items[j]) })
		out.Set(k, strings.Join(items, ","))
	}
	return strings.ReplaceAll(out.Encode(), "+", "%20")
}
func hash(b []byte) string { d := sha256.Sum256(b); return hex.EncodeToString(d[:]) }
func mac(secret string, raw []byte) string {
	h := hmac.New(sha256.New, []byte(secret))
	h.Write(raw)
	return hex.EncodeToString(h.Sum(nil))
}
func signature(secret, method, path string, query url.Values, raw []byte, stamp, nonce, env string) string {
	message := strings.Join([]string{method, path, canonical(query), hash(raw), stamp, nonce, env}, "\n")
	return "sha256=" + mac(hash([]byte(secret)), []byte(message))
}
