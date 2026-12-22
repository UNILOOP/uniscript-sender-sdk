// Package examples contains compilable excerpts used by the reference generator.
// All example identifiers are synthetic.
package examples

import (
	"context"
	"errors"
	"fmt"
	uniscript "github.com/uniloop/uniscript-sender-sdk/sdks/go"
	"net/http"
	"net/url"
	"os"
	"time"
)

func Setup() (*uniscript.Client, error) {
	// @uniscript setup | Install with go get github.com/uniloop/uniscript-sender-sdk/sdks/go and import as uniscript. Set the trusted sender origin without /api.
	return uniscript.NewClient(uniscript.Config{
		Origin:        os.Getenv("UNISCRIPT_ORIGIN"),
		KeyIdentifier: os.Getenv("UNISCRIPT_KEY"),
		Secret:        os.Getenv("UNISCRIPT_SECRET"),
		Environment:   "sandbox",
	})
	// @uniscript end
}

func TestKey(ctx context.Context) (*uniscript.Response, error) {
	// @uniscript credentials | Test the direct key configured by Setup without logging its value.
	client, err := Setup()
	if err != nil {
		return nil, err
	}
	return client.Auth.Test(ctx, uniscript.Params{})
	// @uniscript end
}

func Connect() (*uniscript.Authorization, error) {
	// @uniscript oauth.authorize | Bind the returned authorization to one browser session. Redirect the sender to its URL.
	app, err := uniscript.NewClient(uniscript.Config{
		Origin:       os.Getenv("UNISCRIPT_ORIGIN"),
		ClientID:     os.Getenv("UNISCRIPT_CLIENT_ID"),
		ClientSecret: os.Getenv("UNISCRIPT_CLIENT_SECRET"),
	})
	if err != nil {
		return nil, err
	}
	return app.OAuth.Begin(uniscript.ConnectOptions{
		RedirectURI: "https://client.example.test/callback",
		Scopes:      []string{"auth:test", "orders:read"},
	})
	// @uniscript end
}
func Callback(r *http.Request, pending *uniscript.Authorization) (*uniscript.Grant, error) {
	// @uniscript oauth.callback | Retrieve pending from this browser's server-side session. Store the resulting grant in your secret store.
	grant, err := pending.Complete(r.Context(), r.URL.Query())
	if err != nil {
		return nil, err
	}
	return grant, nil
	// @uniscript end
}

func Signed(ctx context.Context, client *uniscript.Client) (*uniscript.Response, error) {
	// @uniscript signing | The client signs the exact method, path, query and bytes of this request.
	return client.Offerings.List(ctx, uniscript.Params{Query: uniscript.Fields{
		"include_dose_fulfillment": true, "per_page": 20,
	}})
	// @uniscript end
}
func Pages(ctx context.Context, client *uniscript.Client, consume func(*uniscript.Response) error) error {
	// @uniscript pagination | Iterate over pages without discarding filters. Return an error from consume to stop early.
	params := uniscript.Params{Query: uniscript.Fields{"per_page": 10}}
	for {
		page, err := client.Offerings.List(ctx, params)
		if err != nil {
			return err
		}
		if err := consume(page); err != nil {
			return err
		}
		next, ok := page.Next(params)
		if !ok {
			return nil
		}
		params = next
	}
	// @uniscript end
}
func Inspect(err error) string {
	// @uniscript errors | Inspect safe status and request ID without printing the raw response.
	var api *uniscript.APIError
	if errors.As(err, &api) {
		return fmt.Sprintf("HTTP %d, request %s", api.StatusCode, api.RequestID)
	}
	return "Check local configuration or transport"
	// @uniscript end
}
func Build(patient, prescriber uniscript.Fields, entry string) uniscript.OrderParams {
	// @uniscript orders.build | Attach an eligible offering entry to a synthetic prescription line. Supply reviewed patient and prescriber data.
	return uniscript.OrderParams{
		ExternalID: "example-001", Kind: "new", Patient: patient, Prescriber: prescriber,
		Medications: []uniscript.Fields{{
			"offering_catalog_entry_uuid": entry, "quantity": 30, "unit": "tablet",
			"requested_name": "Example item", "days_supply": 30, "directions": "Synthetic example only",
		}},
	}
	// @uniscript end
}
func Resolve(ctx context.Context, client *uniscript.Client, entry string) (*uniscript.Preview, error) {
	// @uniscript offerings.resolve | Compare quantity-based quotes. Check Selected and Pricing for nil before displaying totals.
	return client.Preview(ctx, uniscript.Resolution{
		EntryID: entry, Quantity: "30", Unit: "tablet", Strategy: uniscript.LowestPrice,
	})
	// @uniscript end
}

func Track(ctx context.Context, client *uniscript.Client, draft string) (string, error) {
	// @uniscript orders.track | Wait up to two minutes for a patient choice, preserving the draft ID on timeout.
	bounded, cancel := context.WithTimeout(ctx, 2*time.Minute)
	defer cancel()
	return client.OrderDrafts.WaitForOrder(bounded, draft, 5*time.Second)
	// @uniscript end
}
func Receive(raw []byte, headers http.Header, secret string) (*uniscript.Event, error) {
	// @uniscript webhooks.verify | Use raw, size-limited request bytes before JSON parsing. Deduplicate event.ID before processing.
	return uniscript.ParseEvent(raw, headers, secret)
	// @uniscript end
}
func Route(event *uniscript.Event, accept, fallback func(*uniscript.Event) error) error {
	// @uniscript webhooks.unknown | Handle a known type and preserve unrecognized versions for deferred processing.
	if event.Type == "order.accepted" && event.Version == "2026-06-27" {
		return accept(event)
	}
	return fallback(event)
	// @uniscript end
}

func Disconnect(ctx context.Context, app *uniscript.Client, grant uniscript.Grant) error {
	// @uniscript flow.connect-and-revoke | After consent, verify the signed client and later disconnect by connection ID. Revoke only on an explicit disconnect request.
	client, err := app.WithGrant(grant)
	if err != nil {
		return err
	}
	if _, err = client.Auth.Test(ctx, uniscript.Params{}); err != nil {
		return err
	}
	_, err = app.OAuth.Revoke(ctx, uniscript.Params{Body: uniscript.Fields{"connection_id": grant.ConnectionID}})
	return err
	// @uniscript end
}
func Prices(ctx context.Context, client *uniscript.Client, entry string) (*uniscript.Pricing, error) {
	// @uniscript flow.catalog-and-pricing | Preview the selected catalog entry with an order-level strategy and preserve unknown prices.
	preview, err := client.Preview(ctx, uniscript.Resolution{EntryID: entry, Quantity: "30", Unit: "tablet", Strategy: uniscript.LowestPrice})
	if err != nil {
		return nil, err
	}
	if preview.Selected == nil {
		return nil, errors.New("no option selected")
	}
	return preview.Selected.Pricing, nil
	// @uniscript end
}
func Dose(ctx context.Context, client *uniscript.Client, concept, variation string) ([]uniscript.Option, error) {
	// @uniscript flow.dose-and-pharmacy-options | Obtain pharmacy options for a selected dose variation. The server calculates eligibility and quantities.
	preview, err := client.Preview(ctx, uniscript.Resolution{
		ConceptID: concept, DoseVariationID: variation, Frequency: "once_daily", DaysSupply: 30,
	})
	if err != nil {
		return nil, err
	}
	if len(preview.Blockers) > 0 {
		return nil, errors.New("review dose blockers")
	}
	return preview.Options, nil
	// @uniscript end
}
func Submit(ctx context.Context, client *uniscript.Client, order uniscript.OrderParams, key string) (*uniscript.Response, error) {
	// @uniscript flow.submit-and-track | Submit a reviewed order with a durable key. Follow the resulting order or held draft.
	intake, err := client.Orders.Submit(ctx, order, key)
	if err != nil {
		return nil, err
	}
	if intake.OrderUUID != nil {
		return client.Orders.Get(ctx, *intake.OrderUUID, uniscript.Params{})
	}
	if intake.Draft == nil {
		return nil, errors.New("missing order and draft")
	}
	return client.OrderDrafts.Get(ctx, intake.Draft.UUID, uniscript.Params{})
	// @uniscript end
}
func Patient(ctx context.Context, client *uniscript.Client, order uniscript.OrderParams, key string) (string, error) {
	// @uniscript flow.patient-choice | Request patient selection and retain the draft identifier. Resume via OrderDrafts.Get.
	order.Strategy = uniscript.PatientSelects
	intake, err := client.Orders.Submit(ctx, order, key)
	if err != nil {
		return "", err
	}
	if intake.Draft == nil {
		return "", errors.New("inspect intake status")
	}
	return intake.Draft.UUID, nil
	// @uniscript end
}
func Documents(ctx context.Context, client *uniscript.Client, orderID, ref string) (*uniscript.Response, error) {
	// @uniscript flow.documents-and-attachments | Add an approved secure reference, then read document metadata. Never send public URLs.
	_, err := client.Orders.CreateAttachment(ctx, orderID, uniscript.Params{Body: uniscript.Fields{
		"type": "clinical_note", "secure_reference": ref,
	}})
	if err != nil {
		return nil, err
	}
	return client.Orders.ListDocumentReferences(ctx, orderID, uniscript.Params{})
	// @uniscript end
}
func Evidence(ctx context.Context, client *uniscript.Client, fulfillment, attachment string) ([]byte, error) {
	// @uniscript flow.fulfillment-and-evidence | Read a fulfillment request and download one authorized evidence file. Keep the bytes private.
	if _, err := client.FulfillmentRequests.Get(ctx, fulfillment, uniscript.Params{}); err != nil {
		return nil, err
	}
	file, err := client.FulfillmentRequests.Evidence(ctx, fulfillment, attachment, uniscript.Params{})
	if err != nil {
		return nil, err
	}
	return file.Raw, nil
	// @uniscript end
}
func TestEndpoint(ctx context.Context, client *uniscript.Client, endpoint string) (*uniscript.Response, error) {
	// @uniscript flow.webhook-lifecycle | Use installation credentials to send a test event and inspect delivery history.
	if _, err := client.WebhookEndpoints.Test(ctx, endpoint, uniscript.Params{}); err != nil {
		return nil, err
	}
	return client.WebhookEndpoints.ListDeliveries(ctx, endpoint, uniscript.Params{})
	// @uniscript end
}
func ERx(ctx context.Context, client *uniscript.Client, messageID, transactionID string) (*uniscript.Response, error) {
	// @uniscript flow.erx-acceptance | After message acceptance, inspect the message and the transaction separately.
	if _, err := client.ERx.GetMessage(ctx, messageID, uniscript.Params{}); err != nil {
		return nil, err
	}
	return client.ERx.GetTransaction(ctx, transactionID, uniscript.Params{})
	// @uniscript end
}
func SingleUse(ctx context.Context, pending *uniscript.Authorization, callback url.Values) (*uniscript.Grant, error) {
	// @uniscript flow.oauth-code-reuse | Complete once. On failure restart consent with fresh state and PKCE instead of retrying the same code.
	grant, err := pending.Complete(ctx, callback)
	if err != nil {
		return nil, fmt.Errorf("restart consent: %w", err)
	}
	return grant, nil
	// @uniscript end
}
func Direct(ctx context.Context, client *uniscript.Client) (*uniscript.Response, error) {
	// @uniscript flow.direct-access | Check an issued sandbox key and use its separate pharmacies:read permission.
	if _, err := client.Auth.Test(ctx, uniscript.Params{}); err != nil {
		return nil, err
	}
	return client.Pharmacies.List(ctx, uniscript.Params{})
	// @uniscript end
}
func Discover(ctx context.Context, client *uniscript.Client, location, search string) (*uniscript.Response, error) {
	// @uniscript flow.discovery | Inspect a pharmacy and search its order-selection catalog.
	if _, err := client.Pharmacies.Get(ctx, location, uniscript.Params{}); err != nil {
		return nil, err
	}
	return client.Selection.ListLocationCatalog(ctx, location, uniscript.Params{Query: uniscript.Fields{"q": search}})
	// @uniscript end
}
func Provision(ctx context.Context, client *uniscript.Client, destination string) (*uniscript.Response, error) {
	// @uniscript flow.uniemr | Provision only for an eligible UniEMR client. Store the returned secret immediately.
	return client.Integrations.UpdateUniEMRWebhook(ctx, uniscript.Params{Body: uniscript.Fields{"url": destination}})
	// @uniscript end
}
