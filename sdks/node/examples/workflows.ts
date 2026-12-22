import { Uniscript, ApiError } from '@uniscript/sender';
import type { Config, OrdersCreateParams, OauthTokenParams, FulfillmentRequestsCreateParams } from '@uniscript/sender';

export async function connect(config: Config, token: OauthTokenParams) {
  // @uniscript flow.connect-and-revoke | Test an installation and disconnect it when requested.
  const app = new Uniscript(config);
  const {body: grant} = await app.oauth.token(token);
  const installation = new Uniscript({...config, credentials: grant});
  await installation.auth.test();
  return app.oauth.revoke({connection_id: grant.connection_id});
  // @uniscript end
}

export async function catalog(client: Uniscript, entry: string) {
  // @uniscript flow.catalog-and-pricing | Request dose availability and inspect server-selected pricing.
  const catalogs = await client.orderSelection.offeringCatalogs.list({include_dose_fulfillment: true});
  const {body} = await client.resolveQuantity(entry, {
    quantity: 30, unit: 'tablet', offering_resolution_strategy: 'lowest_price',
  });
  return {catalogs: catalogs.body.data, candidates: body.data.candidates,
    price: body.data.selected_option?.pricing ?? null};
  // @uniscript end
}

export async function doseOptions(client: Uniscript, concept: string, variation: string) {
  // @uniscript flow.dose-and-pharmacy-options | Check pharmacy options for a known variation.
  const {body} = await client.resolveDose({drug_concept_uuid: concept, dose_variation_uuid: variation,
    frequency: 'once_daily', days_supply: 30});
  return {options: body.data.options, blockers: body.data.blockers};
  // @uniscript end
}

export async function submit(client: Uniscript, order: OrdersCreateParams, key: string) {
  // @uniscript flow.submit-and-track | Follow an order submitted with a previously stored key.
  const {body} = await client.orders.create(order, {idempotencyKey: key});
  return client.trackOrder(body.data);
  // @uniscript end
}

export async function patientChoice(client: Uniscript, order: OrdersCreateParams, key: string) {
  // @uniscript flow.patient-choice | Return the draft for durable storage before polling.
  const {body} = await client.orders.create({...order, offering_resolution_strategy: 'patient_selects'},
    {idempotencyKey: key});
  if (body.data.order_uuid === null) {
    return {draft: body.data.order_draft, invitation: body.data.patient_selection};
  }
  return client.orders.retrieve(body.data.order_uuid);
  // @uniscript end
}

export async function documents(client: Uniscript, order: string, fingerprint: string) {
  // @uniscript flow.documents-and-attachments | Add an uploaded attachment and a mapped reference to one order.
  await client.orders.attachments.create(order, {type: 'clinical_note', secure_reference: 'attachment-upload:demo-001'});
  await client.orders.documentReferences.create(order, {source_system: 'sender_mapped',
    mapped_document_type: 'clinical_note', document_format: 'pdf', content_fingerprint: fingerprint});
  return client.orders.documentReferences.list(order);
  // @uniscript end
}

export async function fulfill(client: Uniscript, request: FulfillmentRequestsCreateParams, key: string) {
  // @uniscript flow.fulfillment-and-evidence | Preview a request, check blockers, then read its evidence metadata.
  const preview = await client.fulfillmentRequests.preview(request);
  if (preview.body.data.blocker) return preview.body.data.blocker;
  const {body} = await client.fulfillmentRequests.create(request, {idempotencyKey: key});
  if (!body.data.uuid) throw new Error('Missing fulfillment ID');
  return (await client.fulfillmentRequests.retrieve(body.data.uuid)).body.data.evidence;
  // @uniscript end
}

export async function webhooks(client: Uniscript, endpoint: string) {
  // @uniscript flow.webhook-lifecycle | Check subscriptions, send a test and inspect delivery history.
  await client.webhookEvents.list();
  await client.webhookEndpoints.subscriptions(endpoint, {subscriptions: ['order.fulfillment.updated']});
  await client.webhookEndpoints.test(endpoint, {});
  return client.webhookEndpoints.deliveries(endpoint);
  // @uniscript end
}

export async function erx(client: Uniscript, pharmacy: string, correlation: string) {
  // @uniscript flow.erx-acceptance | Retrieve routing information and follow an accepted synthetic message.
  await client.erx.pharmacies.routingProfile.retrieve(pharmacy);
  const {body} = await client.erx.messages.create({
    script_version: '2017071', transaction_type: 'new_rx', message_correlation_id: correlation,
    canonical_order: { external_order_id: correlation, order_kind: 'new',
      pharmacy: { identifier_type: 'ncpdp', identifier_value: '1234567' },
      medication_lines: [{ line_number: 1, concept_present: true, quantity_present: true }] },
  });
  const id = body.data.message_uuid ?? body.data.uuid;
  if (!id) throw new Error('Missing message ID');
  return client.erx.messages.retrieve(id);
  // @uniscript end
}

export async function invalidGrant(client: Uniscript, token: OauthTokenParams) {
  // @uniscript flow.oauth-code-reuse | On invalid_grant start new consent. Never retry the code.
  try {
    return await client.oauth.token(token);
  } catch (error) {
    if (error instanceof ApiError && error.code === 'invalid_grant') return 'restart_consent';
    throw error;
  }
  // @uniscript end
}

export async function direct(client: Uniscript) {
  // @uniscript flow.direct-access | Check a direct key before accessing the pharmacy list.
  await client.auth.test();
  return client.pharmacies.list();
  // @uniscript end
}

export async function discovery(client: Uniscript, location: string) {
  // @uniscript flow.discovery | Search for an item and inspect a pharmacy catalog.
  const drugs = await client.drugs.search({q: 'example'});
  const catalog = await client.orderSelection.pharmacyLocations.catalog.list(location);
  return {drugs: drugs.body.data, items: catalog.body.data};
  // @uniscript end
}

export async function uniemr(client: Uniscript, url: string, save: (secret: string) => Promise<void>) {
  // @uniscript flow.uniemr | Use the authorized UniEMR signing key and store the returned secret immediately.
  const {body} = await client.integrations.uniemr.webhook.update({url});
  const secret = body.data.one_time_secret?.plaintext_once;
  if (secret) await save(secret);
  return body.data.endpoint;
  // @uniscript end
}
