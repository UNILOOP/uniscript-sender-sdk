module Uniscript
  class OAuth < Resource
    # Disconnect an OAuth installation.
    def revoke(**options)
      @client.request("POST", "/api/oauth/revoke", :app, **options)
    end

    # Exchange an authorization code.
    def token(**options)
      @client.request("POST", "/api/oauth/token", :app, **options)
    end
  end

  class SenderRegistrations < Resource
    # Register a sender organization.
    def create(**options)
      @client.request("POST", "/api/sender-registrations", :public, **options)
    end
  end

  class Auth < Resource
    # Test signed credentials.
    def test(**options)
      @client.request("POST", "/api/v1/auth/test", :signed, **options)
    end
  end

  class ControlledSubstance < Resource
    # Check controlled substance attestation.
    def attest(**options)
      @client.request("POST", "/api/v1/controlled-substance/attestation-gate", :signed, **options)
    end
  end

  class Drugs < Resource
    # List drug alternatives.
    def list_alternatives(drug, **options)
      @client.request("GET", "/api/v1/drugs/#{segment(drug)}/alternatives", :signed, **options)
    end

    # Check drug availability.
    def list_availability(drug_uuid, **options)
      @client.request("GET", "/api/v1/drugs/#{segment(drug_uuid)}/availability", :signed, **options)
    end

    # Search drugs.
    def search(**options)
      @client.request("GET", "/api/v1/drugs/search", :signed, **options)
    end
  end

  class Erx < Resource
    # Submit an inbound eRx envelope.
    def create_inbound(**options)
      @client.request("POST", "/api/v1/erx/inbound", :signed, **options)
    end

    # Read eRx message status.
    def retrieve_message(message_uuid, **options)
      @client.request("GET", "/api/v1/erx/messages/#{segment(message_uuid)}", :signed, **options)
    end

    # Submit an eRx message.
    def create_message(**options)
      @client.request("POST", "/api/v1/erx/messages", :signed, **options)
    end

    # Read eRx pharmacy capabilities.
    def pharmacy_capabilities(identifier, **options)
      @client.request("GET", "/api/v1/erx/pharmacies/#{segment(identifier)}/capabilities", :signed, **options)
    end

    # Read the eRx routing profile.
    def pharmacy_routing_profile(identifier, **options)
      @client.request("GET", "/api/v1/erx/pharmacies/#{segment(identifier)}/routing-profile", :signed, **options)
    end

    # Read transaction status.
    def retrieve_transaction(transaction_uuid, **options)
      @client.request("GET", "/api/v1/erx/transactions/#{segment(transaction_uuid)}", :signed, **options)
    end
  end

  class FulfillmentRequests < Resource
    # Accept a fulfillment quote.
    def accept_quote(fulfillment, **options)
      @client.request("POST", "/api/v1/fulfillment-requests/#{segment(fulfillment)}/accept-quote", :signed, **options)
    end

    # Cancel a fulfillment request.
    def cancel(fulfillment, **options)
      @client.request("POST", "/api/v1/fulfillment-requests/#{segment(fulfillment)}/cancel", :signed, **options)
    end

    # Download evidence.
    def evidence(fulfillment, attachment, **options)
      @client.request("GET", "/api/v1/fulfillment-requests/#{segment(fulfillment)}/evidence/#{segment(attachment)}", :signed, **options)
    end

    # List fulfillment requests.
    def list(**options)
      @client.request("GET", "/api/v1/fulfillment-requests", :signed, **options)
    end

    # Preview fulfillment options.
    def preview(**options)
      @client.request("POST", "/api/v1/fulfillment-requests/preview", :signed, **options)
    end

    # Reroute a fulfillment request.
    def reroute(fulfillment, **options)
      @client.request("POST", "/api/v1/fulfillment-requests/#{segment(fulfillment)}/reroute", :signed, **options)
    end

    # Read a fulfillment request.
    def retrieve(fulfillment, **options)
      @client.request("GET", "/api/v1/fulfillment-requests/#{segment(fulfillment)}", :signed, **options)
    end

    # Create a fulfillment request.
    def create(**options)
      @client.request("POST", "/api/v1/fulfillment-requests", :signed, **options)
    end

    # Update evidence.
    def update_evidence(fulfillment, **options)
      @client.request("POST", "/api/v1/fulfillment-requests/#{segment(fulfillment)}/evidence", :signed, **options)
    end
  end

  class Integrations < Resource
    # Configure the UniEMR webhook.
    def update_uniemr_webhook(**options)
      @client.request("PUT", "/api/v1/integrations/uniemr/webhook", :uniemr, **options)
    end
  end

  class OrderDrafts < Resource
    # Find drafts by external order ID.
    def list(**options)
      @client.request("GET", "/api/v1/order-drafts", :signed, **options)
    end

    # Read draft and patient choice.
    def retrieve(draft, **options)
      @client.request("GET", "/api/v1/order-drafts/#{segment(draft)}", :signed, **options)
    end
  end

  class OrderSelection < Resource
    # Preview dose by query.
    def preview_dose(**options)
      @client.request("GET", "/api/v1/order-selection/dose-resolution", :signed, **options)
    end

    # Preview dose by JSON.
    def resolve_dose(**options)
      @client.request("POST", "/api/v1/order-selection/dose-resolution", :signed, **options)
    end

    # List fulfillment options by drug.
    def fulfillment_options(type, uuid, **options)
      @client.request("GET", "/api/v1/order-selection/drugs/#{segment(type)}/#{segment(uuid)}/fulfillment-options", :signed, **options)
    end

    # Find orderable drugs.
    def search_drugs(**options)
      @client.request("GET", "/api/v1/order-selection/drugs/search", :signed, **options)
    end

    # Browse offering catalogs.
    def list_offering_catalogs(**options)
      @client.request("GET", "/api/v1/order-selection/offering-catalogs", :signed, **options)
    end

    # Resolve an offering by query.
    def preview_offering(entry, **options)
      @client.request("GET", "/api/v1/order-selection/offering-entries/#{segment(entry)}/resolution", :signed, **options)
    end

    # Resolve an offering by JSON.
    def resolve_offering(entry, **options)
      @client.request("POST", "/api/v1/order-selection/offering-entries/#{segment(entry)}/resolution", :signed, **options)
    end

    # Read the default routing strategy.
    def offering_resolution_settings(**options)
      @client.request("GET", "/api/v1/order-selection/offering-resolution-settings", :signed, **options)
    end

    # Change the default routing strategy.
    def update_offering_resolution_settings(**options)
      @client.request("PUT", "/api/v1/order-selection/offering-resolution-settings", :signed, **options)
    end

    # Browse a location catalog.
    def location_catalog(location, **options)
      @client.request("GET", "/api/v1/order-selection/pharmacy-locations/#{segment(location)}/catalog", :signed, **options)
    end

    # Find selectable pharmacy locations.
    def list_pharmacy_locations(**options)
      @client.request("GET", "/api/v1/order-selection/pharmacy-locations", :signed, **options)
    end
  end

  class Orders < Resource
    # List amendments.
    def list_amendments(order, **options)
      @client.request("GET", "/api/v1/orders/#{segment(order)}/amendments", :signed, **options)
    end

    # Submit an amendment.
    def create_amendment(order, **options)
      @client.request("POST", "/api/v1/orders/#{segment(order)}/amendments", :signed, **options)
    end

    # Remove an attachment.
    def delete_attachment(order, attachment, **options)
      @client.request("DELETE", "/api/v1/orders/#{segment(order)}/attachments/#{segment(attachment)}", :signed, **options)
    end

    # Expire attachment access.
    def expire_attachment_access(order, attachment, **options)
      @client.request("POST", "/api/v1/orders/#{segment(order)}/attachments/#{segment(attachment)}/expire-access", :signed, **options)
    end

    # Replace an attachment.
    def replace_attachment(order, attachment, **options)
      @client.request("POST", "/api/v1/orders/#{segment(order)}/attachments/#{segment(attachment)}/replace", :signed, **options)
    end

    # Add an attachment.
    def create_attachment(order, **options)
      @client.request("POST", "/api/v1/orders/#{segment(order)}/attachments", :signed, **options)
    end

    # Cancel an order.
    def cancel(order, **options)
      @client.request("POST", "/api/v1/orders/#{segment(order)}/cancel", :signed, **options)
    end

    # Expire a document reference.
    def expire_document_reference(order, document_reference, **options)
      @client.request("POST", "/api/v1/orders/#{segment(order)}/document-references/#{segment(document_reference)}/expire", :signed, **options)
    end

    # List document references.
    def list_document_references(order, **options)
      @client.request("GET", "/api/v1/orders/#{segment(order)}/document-references", :signed, **options)
    end

    # Add a document reference.
    def create_document_reference(order, **options)
      @client.request("POST", "/api/v1/orders/#{segment(order)}/document-references", :signed, **options)
    end

    # Read fulfillment details.
    def fulfillment(order, **options)
      @client.request("GET", "/api/v1/orders/#{segment(order)}/fulfillment", :signed, **options)
    end

    # Check fulfillment eligibility.
    def fulfillment_eligibility(order, **options)
      @client.request("GET", "/api/v1/orders/#{segment(order)}/fulfillment-eligibility", :signed, **options)
    end

    # List orders.
    def list(**options)
      @client.request("GET", "/api/v1/orders", :signed, **options)
    end

    # Amend a prescription schedule.
    def update_prescription_schedule(order, **options)
      @client.request("PATCH", "/api/v1/orders/#{segment(order)}/prescription-schedule", :signed, **options)
    end

    # Reroute an order.
    def reroute(order, **options)
      @client.request("POST", "/api/v1/orders/#{segment(order)}/reroute", :signed, **options)
    end

    # List reroutes.
    def list_reroutes(order, **options)
      @client.request("GET", "/api/v1/orders/#{segment(order)}/reroutes", :signed, **options)
    end

    # Read an order.
    def retrieve(order, **options)
      @client.request("GET", "/api/v1/orders/#{segment(order)}", :signed, **options)
    end

    # Submit an order.
    def create(**options)
      @client.request("POST", "/api/v1/orders", :signed, **options)
    end
  end

  class Pharmacies < Resource
    # List pharmacy capabilities.
    def list_capabilities(identifier, **options)
      @client.request("GET", "/api/v1/pharmacies/#{segment(identifier)}/capabilities", :signed, **options)
    end

    # List pharmacies.
    def list(**options)
      @client.request("GET", "/api/v1/pharmacies", :signed, **options)
    end

    # Look up a pharmacy.
    def retrieve(identifier, **options)
      @client.request("GET", "/api/v1/pharmacies/#{segment(identifier)}", :signed, **options)
    end
  end

  class Sender < Resource
    # Search the sender pharmacy catalog.
    def search_pharmacy_catalog(**options)
      @client.request("GET", "/api/v1/sender/pharmacy-catalog/search", :signed, **options)
    end
  end

  class WebhookDeliveries < Resource
    # Replay a delivery.
    def replay(delivery, **options)
      @client.request("POST", "/api/v1/webhook-deliveries/#{segment(delivery)}/replay", :installation, **options)
    end
  end

  class WebhookEndpoints < Resource
    # List endpoint deliveries.
    def deliveries(endpoint, **options)
      @client.request("GET", "/api/v1/webhook-endpoints/#{segment(endpoint)}/deliveries", :installation, **options)
    end

    # Delete an endpoint.
    def delete(endpoint, **options)
      @client.request("DELETE", "/api/v1/webhook-endpoints/#{segment(endpoint)}", :installation, **options)
    end

    # Disable an endpoint.
    def disable(endpoint, **options)
      @client.request("POST", "/api/v1/webhook-endpoints/#{segment(endpoint)}/disable", :installation, **options)
    end

    # Enable an endpoint.
    def enable(endpoint, **options)
      @client.request("POST", "/api/v1/webhook-endpoints/#{segment(endpoint)}/enable", :installation, **options)
    end

    # Check endpoint health.
    def health(endpoint, **options)
      @client.request("GET", "/api/v1/webhook-endpoints/#{segment(endpoint)}/health", :installation, **options)
    end

    # List webhook endpoints.
    def list(**options)
      @client.request("GET", "/api/v1/webhook-endpoints", :installation, **options)
    end

    # Rotate the signing secret.
    def rotate_secret(endpoint, **options)
      @client.request("POST", "/api/v1/webhook-endpoints/#{segment(endpoint)}/rotate-secret", :installation, **options)
    end

    # Read a webhook endpoint.
    def retrieve(endpoint, **options)
      @client.request("GET", "/api/v1/webhook-endpoints/#{segment(endpoint)}", :installation, **options)
    end

    # Register a webhook endpoint.
    def create(**options)
      @client.request("POST", "/api/v1/webhook-endpoints", :installation, **options)
    end

    # Replace event subscriptions.
    def subscriptions(endpoint, **options)
      @client.request("PUT", "/api/v1/webhook-endpoints/#{segment(endpoint)}/subscriptions", :installation, **options)
    end

    # Send a test event.
    def test(endpoint, **options)
      @client.request("POST", "/api/v1/webhook-endpoints/#{segment(endpoint)}/test", :installation, **options)
    end

    # Edit a webhook endpoint.
    def update(endpoint, **options)
      @client.request("PATCH", "/api/v1/webhook-endpoints/#{segment(endpoint)}", :installation, **options)
    end
  end

  class WebhookEvents < Resource
    # List available webhook events.
    def list(**options)
      @client.request("GET", "/api/v1/webhook-events", :installation, **options)
    end
  end

  class Client
    def auth = Auth.new(self)
    def controlled_substance = ControlledSubstance.new(self)
    def drugs = Drugs.new(self)
    def erx = Erx.new(self)
    def fulfillment_requests = FulfillmentRequests.new(self)
    def integrations = Integrations.new(self)
    def oauth = OAuth.new(self)
    def order_drafts = OrderDrafts.new(self)
    def order_selection = OrderSelection.new(self)
    def orders = Orders.new(self)
    def pharmacies = Pharmacies.new(self)
    def sender = Sender.new(self)
    def sender_registrations = SenderRegistrations.new(self)
    def webhook_deliveries = WebhookDeliveries.new(self)
    def webhook_endpoints = WebhookEndpoints.new(self)
    def webhook_events = WebhookEvents.new(self)
  end
end
