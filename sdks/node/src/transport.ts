import { randomUUID } from 'node:crypto';
import { signRequest } from './signing.ts';
import type { SenderError, OAuthError } from './resources.ts';

export type Credentials = {
  key_identifier: string;
  secret: string;
  environment: 'sandbox' | 'production';
};
export type App = { client_id: string; client_secret: string };
export interface Config {
  origin?: string;
  environment?: Credentials["environment"];
  credentials?: Credentials;
  app?: App;
  timeoutMs?: number;
  fetch?: typeof fetch;
}
export interface RequestOptions {
  idempotencyKey?: string;
  signal?: AbortSignal;
}
export interface Result<T> {
  status: number;
  body: T;
  headers: Headers;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code?: string;
  readonly requestId?: string;
  readonly errors?: SenderError["errors"];
  readonly retryAfter: string | null;
  readonly body: SenderError & Partial<OAuthError>;

  constructor(status: number, body: SenderError & Partial<OAuthError>, headers: Headers) {
    super('Uniscript request failed (HTTP ' + status + ')');
    this.name = new.target.name;
    this.status = status;
    this.body = body;
    this.code = body?.code ?? body?.error;
    this.requestId = body?.meta?.request_id ?? headers.get('x-request-id') ?? undefined;
    this.errors = body?.errors;
    this.retryAfter = headers.get('retry-after');
    Object.defineProperty(this, 'body', { enumerable: false });
    Object.defineProperty(this, 'errors', { enumerable: false });
  }
}
export class AuthenticationError extends ApiError {}
export class PermissionError extends ApiError {}
export class NotFoundError extends ApiError {}
export class ConflictError extends ApiError {}
export class ValidationError extends ApiError {}
export class RateLimitError extends ApiError {}
export class ServerError extends ApiError {}
export class TransportError extends Error {}

const errors: Record<number, typeof ApiError> = {
  401: AuthenticationError, 403: PermissionError, 404: NotFoundError,
  409: ConflictError, 422: ValidationError, 429: RateLimitError,
};

function queryString(values: Record<string, unknown> = {}) {
  const query = new URLSearchParams();
  function add(key: string, value: unknown) {
    if (value === undefined || value === null) return;
    if (Array.isArray(value)) value.forEach(item => add(key + '[]', item));
    else if (typeof value === 'object') {
      for (const [child, v] of Object.entries(value)) add(key + '[' + child + ']', v);
    } else query.append(key, String(typeof value === 'boolean' ? Number(value) : value));
  }
  for (const [key, value] of Object.entries(values)) add(key, value);
  return query.toString();
}

export class Transport {
  readonly origin: string;
  #config: Config;
  constructor(config: Config) {
    const environment = config.environment ?? config.credentials?.environment ?? 'sandbox';
    if (!['sandbox', 'production'].includes(environment) ||
        (config.credentials && config.credentials.environment !== environment)) {
      throw new TypeError('Invalid or conflicting environment');
    }
    const hosted = environment === 'production' ? 'https://app.uniscript.com' : 'https://dev.uniscript.com';
    const url = new URL(config.origin ?? hosted);
    if (['app.uniscript.com', 'dev.uniscript.com'].includes(url.hostname) &&
        url.hostname !== new URL(hosted).hostname && (config.credentials || config.environment)) {
      throw new TypeError('Uniscript host does not match environment');
    }
    const local = url.protocol === 'http:' && ['127.0.0.1', '[::1]', 'localhost'].includes(url.hostname);
    if ((!local && url.protocol !== 'https:') || url.href !== url.origin + '/') {
      throw new TypeError('Use an HTTPS origin without a path or credentials, or HTTP on loopback');
    }
    this.origin = url.origin;
    this.#config = config;
  }

  async send<T>(method: string, path: string, access: string,
    input: {query?: Record<string, unknown>; body?: unknown}, options: RequestOptions = {}): Promise<Result<T>> {
    const { credentials, app, timeoutMs = 30000, fetch: request = fetch } = this.#config;
    const query = queryString(input.query);
    const body = JSON.stringify(input.body);
    const headers = new Headers({ Accept: 'application/json, application/pdf' });
    if (body !== undefined) headers.set('Content-Type', 'application/json');
    if (options.idempotencyKey !== undefined) headers.set('Idempotency-Key', options.idempotencyKey);
    if (access === 'app') {
      if (!app?.client_id || !app.client_secret) throw new TypeError('App credentials required');
      headers.set('Authorization', 'Basic ' + Buffer.from(app.client_id + ':' + app.client_secret).toString('base64'));
    } else if (access !== 'public') {
      if (!credentials?.secret || !credentials.key_identifier || !credentials.environment) {
        throw new TypeError('Sender credentials required');
      }
      const { key_identifier, environment, secret } = credentials;
      const timestamp = new Date().toISOString();
      const nonce = randomUUID();
      headers.set('X-Uniscript-Key', key_identifier);
      headers.set('X-Uniscript-Environment', environment);
      headers.set('X-Uniscript-Timestamp', timestamp);
      headers.set('X-Uniscript-Nonce', nonce);
      headers.set('X-Uniscript-Signature', signRequest(secret, method, path, query, body ?? '',
        timestamp, nonce, environment));
    }
    const timeout = AbortSignal.timeout(timeoutMs);
    const signal = options.signal ? AbortSignal.any([timeout, options.signal]) : timeout;
    let response: Response, decoded;
    try {
      response = await request(this.origin + path + (query ? '?' + query : ''),
        { method, headers, body, redirect: 'manual', signal });
      const bytes = new Uint8Array(await response.arrayBuffer());
      const json = response.headers.get('content-type')?.includes('json');
      decoded = json && bytes.length ? JSON.parse(Buffer.from(bytes).toString()) : bytes;
    } catch {
      if (signal.aborted) throw signal.reason;
      throw new TransportError('Network failure or malformed response');
    }
    const {status} = response;
    if (!response.ok) {
      const Failure = errors[status] ?? (status >= 500 ? ServerError : ApiError);
      throw new Failure(status, decoded, response.headers);
    }
    return {status, body: decoded, headers: response.headers};
  }
}
