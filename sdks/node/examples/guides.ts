// @uniscript setup | Install the package and configure the service origin.
// npm install @uniscript/sender
import { Uniscript, ApiError, constructEvent, idempotencyKey, paginate, signRequest } from '@uniscript/sender';
const origin = process.env.UNISCRIPT_ORIGIN ?? 'https://sandbox.example.test';
export const defaultClient = new Uniscript({ origin, app: {
  client_id: process.env.UNISCRIPT_CLIENT_ID!,
  client_secret: process.env.UNISCRIPT_CLIENT_SECRET!,
} });
// @uniscript end
import type { AuthorizationSession, Credentials, OrdersCreateParams, SenderEvent, SenderIntake } from '@uniscript/sender';

export function direct(credentials: Credentials) {
  // @uniscript credentials | Test a server-side signing key against its configured environment.
  const sender = new Uniscript({ origin, credentials });
  return sender.auth.test();
  // @uniscript end
}

export function start(client: Uniscript = defaultClient) {
  // @uniscript oauth.authorize | Save the session server-side and redirect the browser to url.
  const {url, session} = client.oauth.authorize({
    redirect_uri: 'https://client.example.test/callback',
    environment: 'sandbox', scope: 'auth:test',
  });
  return {url, session};
  // @uniscript end
}

export async function finish(query: URLSearchParams, session: AuthorizationSession, client: Uniscript = defaultClient) {
  // @uniscript oauth.callback | Atomically remove the session from storage before this exchange.
  const grant = await client.oauth.callback(query, session);
  return new Uniscript({origin, credentials: grant});
  // @uniscript end
}

export function signing(credentials: Credentials) {
  // @uniscript signing | Reproduce the signature for an empty GET body. SDK methods sign automatically.
  return signRequest(credentials.secret, 'GET', '/api/v1/orders', 'page=1', '',
    new Date().toISOString(), crypto.randomUUID(), credentials.environment);
  // @uniscript end
}

export async function pages(client: Uniscript) {
  // @uniscript pagination | Follow page metadata while keeping the original filters.
  const ids = [];
  for await (const order of paginate(client.orders.list, {per_page: 20})) {
    ids.push(order.order_uuid);
  }
  return ids;
  // @uniscript end
}

export async function errors(client: Uniscript) {
  // @uniscript errors | Return diagnostic identifiers without logging response data.
  try {
    return await client.auth.test();
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    return {status: error.status, code: error.code, requestId: error.requestId, retryAfter: error.retryAfter};
  }
  // @uniscript end
}

export function build(entry: string) {
  // @uniscript orders.build | Save this synthetic order and key together before calling orders.create.
  const order: OrdersCreateParams = {
    external_order_id: 'demo-001', order_kind: 'new',
    patient: {external_id: 'demo-patient', given_name: 'Demo', family_name: 'Example',
      date_of_birth: '1980-01-01', address: {line1: '1 Example Way', city: 'Demo', state: 'CA', postal_code: '90001'}},
    prescriber: {name: 'Demo Provider', npi: '1234567893'},
    medications: [{line_number: 1, offering_catalog_entry_uuid: entry, requested_name: 'Example item',
      quantity: 30, unit: 'tablet', days_supply: 30, directions: 'Synthetic example only', refills: 0}],
    clinical_safety: {allergy_status: 'no_known'},
  };
  return {order, key: idempotencyKey()};
  // @uniscript end
}

export async function compare(client: Uniscript, entry: string, concept: string) {
  // @uniscript offerings.resolve | Preserve price availability, blockers and server ordering for both requests.
  const quantity = await client.resolveQuantity(entry, {quantity: 30, unit: 'tablet'});
  const dose = await client.resolveDose({drug_concept_uuid: concept, dose_amount: '2.50', dose_unit: 'mg',
    frequency: 'once_daily', days_supply: 30});
  return {quantity: quantity.body.data, dose: dose.body.data};
  // @uniscript end
}

export function track(client: Uniscript, intake: SenderIntake) {
  // @uniscript orders.track | Retrieve immediately or poll a held draft for up to one minute.
  return client.trackOrder(intake, {timeoutMs: 60000, intervalMs: 2000});
  // @uniscript end
}

export function receive(raw: Uint8Array, headers: Headers, secret: string) {
  // @uniscript webhooks.verify | Verify original bytes before parsing. Deduplicate per installation and event ID.
  return constructEvent(raw, headers, secret);
  // @uniscript end
}

export function route(event: SenderEvent) {
  // @uniscript webhooks.unknown | Keep unrecognized signed payloads intact for later review.
  if (event.contract_version === '2026-06-27' && event.event_type === 'order.fulfillment.updated') {
    return {queue: 'fulfillment', event};
  }
  return {queue: 'review', event};
  // @uniscript end
}
