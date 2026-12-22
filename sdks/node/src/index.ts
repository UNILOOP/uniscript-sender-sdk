import { randomUUID } from 'node:crypto';
import { setTimeout as delay } from 'node:timers/promises';
import { oauthHelpers } from './oauth.ts';
import { resources, type SenderIntake, type SenderMeta, type OrderSelectionDoseResolutionPostParams,
  type OrderSelectionOfferingEntriesResolutionPostParams } from './resources.ts';
import { Transport, type Config, type RequestOptions, type Result } from './transport.ts';
export * from './transport.ts';
export * from './signing.ts';
export * from './oauth.ts';
export type * from './resources.ts';

export const idempotencyKey = () => randomUUID();

type Page<T> = { data: T[]; meta: SenderMeta; links?: Record<string, unknown> };
export async function* paginate<T>(
  list: (params: Record<string, unknown>) => Promise<Result<Page<T>>>,
  filters: Record<string, unknown> = {}
) {
  const params = {...filters};
  const seen = new Set<string>();
  for (;;) {
    const { body: {data, meta, links} } = await list({...params});
    yield* data;
    const page = meta.pagination;
    const current = Number(page?.current_page ?? params.page ?? 1);
    if (meta.next_before != null) params.before = meta.next_before;
    else if (current < Number(page?.last_page)) params.page = current + 1;
    else if (typeof links?.next === 'string' && links.next) {
      // Extract only pagination fields, never send credentials to a response-provided URL.
      const next = new URL(links.next, 'https://localhost').searchParams;
      if (next.has('before')) params.before = next.get('before');
      else if (next.has('page')) params.page = Number(next.get('page'));
      else return;
    } else return;
    const cursor = JSON.stringify([params.page, params.before]);
    if (seen.has(cursor)) throw new Error('Repeated pagination cursor');
    seen.add(cursor);
  }
}

export type Dose = OrderSelectionDoseResolutionPostParams & (
  { dose_variation_uuid: string; dose_amount?: never; dose_unit?: never } |
  { dose_variation_uuid?: never; dose_amount: string; dose_unit: string }
);
export type Quantity = OrderSelectionOfferingEntriesResolutionPostParams & {quantity: number; unit: string};

type Resources = ReturnType<typeof resources>;
export interface Uniscript extends Resources {}
export class Uniscript {
  readonly oauth: Resources['oauth'] & ReturnType<typeof oauthHelpers>;

  constructor(config: Config) {
    const transport = new Transport(config);
    const api = resources(transport);
    Object.assign(this, api);
    this.oauth = {...api.oauth, ...oauthHelpers(transport.origin, config.app, api.oauth)};
  }

  resolveDose(dose: Dose, options?: RequestOptions) {
    if (dose.dose_variation_uuid ? dose.dose_amount != null || dose.dose_unit != null :
        !dose.dose_amount || !dose.dose_unit) throw new TypeError('Use one variation or amount and unit');
    return this.orderSelection.doseResolution.post(dose, options);
  }

  resolveQuantity(entry: string, terms: Quantity, options?: RequestOptions) {
    if (!Number.isFinite(terms.quantity) || terms.quantity <= 0 || !terms.unit) {
      throw new TypeError('Positive quantity and unit required');
    }
    return this.orderSelection.offeringEntries.resolution.post(entry, terms, options);
  }

  async trackOrder(intake: SenderIntake, {timeoutMs = 60000, intervalMs = 2000, signal}: {
    timeoutMs?: number; intervalMs?: number; signal?: AbortSignal;
  } = {}) {
    const timeout = AbortSignal.timeout(timeoutMs);
    const deadline = signal ? AbortSignal.any([signal, timeout]) : timeout;
    if (intake.order_uuid !== null) return this.orders.retrieve(intake.order_uuid, {}, {signal: deadline});
    const draft = intake.order_draft.uuid;
    if (!draft) throw new TypeError('Missing draft identifier');
    for (;;) {
      deadline.throwIfAborted();
      const {body} = await this.orderDrafts.retrieve(draft, {}, {signal: deadline});
      const id = body.data.order?.uuid;
      if (typeof id === 'string' && id) return this.orders.retrieve(id, {}, {signal: deadline});
      await delay(intervalMs, undefined, {signal: deadline});
    }
  }
}
