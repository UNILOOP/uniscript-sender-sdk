package uniscript

import (
	"context"
	"encoding/json"
	"errors"
	"time"
)

type ResolutionStrategy string

const (
	Priority       ResolutionStrategy = "priority"
	LowestPrice    ResolutionStrategy = "lowest_price"
	PatientSelects ResolutionStrategy = "patient_selects"
	SenderSelects  ResolutionStrategy = "sender_selects"
)

type Resolution struct {
	ConceptID          string             `json:"drug_concept_uuid,omitempty"`
	EntryID            string             `json:"offering_catalog_entry_uuid,omitempty"`
	OptionID           string             `json:"offering_option_uuid,omitempty"`
	LocationID         string             `json:"offering_pharmacy_location_uuid,omitempty"`
	Strategy           ResolutionStrategy `json:"offering_resolution_strategy,omitempty"`
	Quantity           json.Number        `json:"quantity,omitempty"`
	Unit               string             `json:"unit,omitempty"`
	DoseVariationID    string             `json:"dose_variation_uuid,omitempty"`
	DoseAmount         string             `json:"dose_amount,omitempty"`
	DoseUnit           string             `json:"dose_unit,omitempty"`
	Frequency          string             `json:"frequency,omitempty"`
	DaysSupply         int                `json:"days_supply,omitempty"`
	State              string             `json:"state,omitempty"`
	PackagePackChoices map[string]string  `json:"package_pack_choices,omitempty"`
}

type Pricing struct {
	Total            *string `json:"total"`
	CourseTotal      *string `json:"course_total"`
	UnitAmount       *string `json:"unit_amount"`
	ShippingAmount   *string `json:"shipping_amount"`
	ShippingIncluded *bool   `json:"shipping_included"`
	Quantity         *string `json:"quantity"`
	Currency         string  `json:"currency"`
}
type Option struct {
	OfferingOptionID string `json:"offering_option_uuid"`
	Location         struct {
		UUID string `json:"uuid"`
		Name string `json:"display_name"`
	} `json:"location"`
	UUID       string          `json:"option_uuid"`
	LocationID string          `json:"pharmacy_location_uuid"`
	Eligible   bool            `json:"eligible"`
	Pricing    *Pricing        `json:"pricing"`
	Plan       json.RawMessage `json:"plan"`
}
type Preview struct {
	Selected       *Option           `json:"selected_option"`
	Candidates     []Option          `json:"candidates"`
	Options        []Option          `json:"options"`
	Blockers       []json.RawMessage `json:"blockers"`
	DoseVariations []json.RawMessage `json:"dose_variations"`
	CustomDose     bool              `json:"custom_dose"`
}

// Preview sends an entry-specific resolution, or uses concept-based dose
// resolution when EntryID is empty. All decisions remain with Uniscript.
func (c *Client) Preview(ctx context.Context, in Resolution) (*Preview, error) {
	if (in.DoseAmount == "") != (in.DoseUnit == "") || (in.DoseVariationID != "" && in.DoseAmount != "") {
		return nil, errors.New("uniscript: choose a variation or a paired amount and unit")
	}
	var r *Response
	var err error
	if in.EntryID != "" {
		entry := in.EntryID
		in.EntryID = ""
		in.ConceptID = ""
		r, err = c.Offerings.Resolve(ctx, entry, Params{Body: in})
	} else {
		if in.ConceptID == "" || in.Quantity != "" {
			return nil, errors.New("uniscript: quantity needs an offering, dose needs a concept")
		}
		r, err = c.Selection.ResolveDose(ctx, Params{Body: in})
	}
	if err != nil {
		return nil, err
	}
	var result Preview
	if err := r.DecodeData(&result); err != nil {
		return nil, err
	}
	return &result, nil
}

type OrderParams struct {
	ExternalID     string             `json:"external_order_id"`
	Kind           string             `json:"order_kind,omitempty"`
	Strategy       ResolutionStrategy `json:"offering_resolution_strategy,omitempty"`
	Patient        Fields             `json:"patient"`
	Prescriber     Fields             `json:"prescriber,omitempty"`
	Medications    []Fields           `json:"medications"`
	ClinicalSafety Fields             `json:"clinical_safety,omitempty"`
	Attachments    []Fields           `json:"attachments,omitempty"`
}
type Draft struct {
	UUID   string `json:"uuid"`
	Status string `json:"status"`
}
type Intake struct {
	OrderUUID        *string         `json:"order_uuid"`
	ExternalID       string          `json:"external_order_id"`
	Status           string          `json:"status"`
	Draft            *Draft          `json:"order_draft"`
	PatientSelection json.RawMessage `json:"patient_selection"`
}

// Submit requires a previously persisted key. This method never resubmits.
func (s OrdersService) Submit(ctx context.Context, order OrderParams, key string) (*Intake, error) {
	if key == "" || order.ExternalID == "" || len(order.Medications) == 0 || order.Patient == nil {
		return nil, errors.New("uniscript: missing order inputs or idempotency key")
	}
	r, err := s.Create(ctx, Params{Body: order, IdempotencyKey: key})
	if err != nil {
		return nil, err
	}
	var in Intake
	if err := r.DecodeData(&in); err != nil {
		return nil, err
	}
	return &in, nil
}

var ErrDraftClosed = errors.New("uniscript: draft expired or cancelled")

// WaitForOrder waits for a draft to become an order, respecting the caller's
// deadline. No new submissions are made.
func (s OrderDraftsService) WaitForOrder(ctx context.Context, id string, interval time.Duration) (string, error) {
	if _, ok := ctx.Deadline(); !ok || interval <= 0 {
		return "", errors.New("uniscript: polling requires a context deadline and a positive interval")
	}
	for {
		r, err := s.Get(ctx, id, Params{})
		if err != nil {
			return "", err
		}
		var result struct {
			Draft     Draft  `json:"order_draft"`
			Selection Draft  `json:"patient_selection"`
			Order     *Draft `json:"order"`
		}
		if err := r.DecodeData(&result); err != nil {
			return "", err
		}
		if result.Order != nil && result.Order.UUID != "" {
			return result.Order.UUID, nil
		}
		for _, status := range []string{result.Draft.Status, result.Selection.Status} {
			switch status {
			case "cancelled", "expired", "declined":
				return "", ErrDraftClosed
			}
		}
		select {
		case <-ctx.Done():
			return "", ctx.Err()
		case <-time.After(interval):
		}
	}
}
