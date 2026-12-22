import { createHash, createHmac, timingSafeEqual } from 'node:crypto';

function encode(value: string) {
  return encodeURIComponent(value).replace(/[!'()*]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase());
}

function compare(a: string, b: string) {
  const numeric = /^[+-]?\d+(?:\.\d+)?$/;
  if (numeric.test(a) && numeric.test(b)) {
    // Align decimal places without losing precision to floating point.
    const scaled = (value: string, places: number) => {
      const [whole, fraction = ''] = value.split('.');
      return BigInt(whole + fraction.padEnd(places, '0'));
    };
    const places = Math.max(a.length, b.length);
    const delta = scaled(a, places) - scaled(b, places);
    return delta < 0n ? -1 : delta > 0n ? 1 : 0;
  }
  return Buffer.compare(Buffer.from(a), Buffer.from(b));
}

export function canonicalQuery(query: string) {
  const values = new Map<string, string[]>();
  for (const [key, value] of new URLSearchParams(query)) {
    const base = key.split('[')[0];
    const group = key === base ? [] : values.get(base) ?? [];
    group.push(value);
    values.set(base, group);
  }
  return [...values.keys()].sort().map(key =>
    encode(key) + '=' + encode(values.get(key)!.sort(compare).join(','))
  ).join('&');
}

export function signRequest(secret: string, method: string, path: string, query: string,
  body: string | Uint8Array, timestamp: string, nonce: string, environment: string) {
  const hash = (value: string | Uint8Array) => createHash('sha256').update(value).digest('hex');
  const message = [method.toUpperCase(), path, canonicalQuery(query), hash(body),
    timestamp, nonce, environment].join('\n');
  return 'sha256=' + createHmac('sha256', hash(secret)).update(message).digest('hex');
}

type EventHeaders = Headers | Record<string, string | string[] | undefined>;
export class WebhookError extends Error {}

export function verifyWebhook(raw: string | Uint8Array, headers: EventHeaders, secret: string,
  now = Date.now() / 1000): boolean {
  const get = (name: string) => {
    if (headers instanceof Headers) return headers.get(name);
    const matches = Object.entries(headers).filter(([key]) => key.toLowerCase() === name);
    return matches.length === 1 && typeof matches[0][1] === 'string' ? matches[0][1] : null;
  };
  const id = get('uniexchange-event-id');
  const stamp = get('uniexchange-timestamp');
  const signature = get('uniexchange-signature');
  if (!secret || !id || !stamp || !/^\d+$/.test(stamp) || !Number.isFinite(now) ||
      Math.abs(now - Number(stamp)) > 300 || get('uniexchange-signature-version') !== 'v1' ||
      !signature || !/^v1=[0-9a-f]{64}$/.test(signature)) return false;
  const digest = createHmac('sha256', secret).update(stamp + '.' + id + '.').update(raw).digest();
  return timingSafeEqual(digest, Buffer.from(signature.slice(3), 'hex'));
}

export type SenderEvent = { event_id: string; event_type: string; [key: string]: unknown };
export function constructEvent(raw: string | Uint8Array, headers: EventHeaders, secret: string): SenderEvent {
  if (!verifyWebhook(raw, headers, secret)) throw new WebhookError('Invalid webhook signature or timestamp');
  let event;
  try { event = JSON.parse(Buffer.from(raw).toString()); }
  catch { throw new WebhookError('Invalid event JSON'); }
  const id = headers instanceof Headers ? headers.get('uniexchange-event-id')
    : Object.entries(headers).find(([k]) => k.toLowerCase() === 'uniexchange-event-id')?.[1];
  if (event?.event_id !== id || typeof event.event_type !== 'string') throw new WebhookError('Invalid event');
  return event;
}
