import { createInterface } from 'node:readline';
import { readFileSync } from 'node:fs';
import { Uniscript, ApiError, verifyWebhook } from './src/index.ts';

const dispatch = JSON.parse(readFileSync(new URL('./dispatch.json', import.meta.url)));
async function call({ id, credentials, origin, input }) {
  if (id === 'webhooks.verify') return { valid: verifyWebhook(input.raw, input.headers, credentials.secret) };
  const client = new Uniscript({
    origin, timeoutMs: 4000,
    credentials: credentials?.key_identifier ? credentials : undefined,
    app: credentials?.client_id ? credentials : undefined,
  });
  const [parts, path, field] = dispatch[id];
  const method = parts.reduce((api, key) => api[key], client);
  const args = path.map(key => input.path[key]);
  const {status, body} = await method(...args, input[field], {idempotencyKey: input.headers['Idempotency-Key']});
  return {status, body: body instanceof Uint8Array ? {base64: Buffer.from(body).toString('base64')} : body};
}

for await (const line of createInterface({input: process.stdin})) {
  try { console.log(JSON.stringify(await call(JSON.parse(line)))); }
  catch (error) {
    console.log(JSON.stringify(error instanceof ApiError ? {status: error.status, body: error.body} :
      {error: 'Driver request failed'}));
  }
}
