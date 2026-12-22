import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash, createHmac } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { Uniscript, ApiError, RateLimitError, AuthorizationError, WebhookError, paginate,
  canonicalQuery, signRequest, verifyWebhook, type Config } from '@uniscript/sender';
import * as operations from '../examples/operations.ts';
import * as guide from '../examples/guides.ts';
import * as flow from '../examples/workflows.ts';

const origin = 'https://sender.example.test';
const credentials = {key_identifier: 'key', secret: 'secret', environment: 'sandbox'} as const;
const app = {client_id: 'app', client_secret: 'secret'};
const config = {origin, credentials, app};
const id = '00000000-0000-4000-8000-000000000001';
const grant = {...credentials, connection_id: id, token_type: 'uniscript_hmac'};
const token = {code: 'code', code_verifier: 'a'.repeat(48), redirect_uri: origin, grant_type: 'authorization_code'} as const;
const json = (path: string) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const client = (request: typeof fetch) => new Uniscript({...config, fetch: request});

test('independent PHP signatures, numeric sorting and RFC3986 encoding', () => {
  for (const v of json('../../../conformance/vectors.json')) {
    assert.equal(canonicalQuery(v.query), v.canonical);
    assert.equal(signRequest(v.secret, v.method, v.path, v.query, v.body, v.stamp, v.nonce, v.env), v.signature);
  }
  assert.equal(canonicalQuery("q=!*'()~&x[]=1.02&x[]=-2&x[]=1.001"), 'q=%21%2A%27%28%29~&x=-2%2C1.001%2C1.02');
  assert.match(guide.signing(credentials), /^sha256=[0-9a-f]{64}$/);
});

test('each example calls its contract route once through the built SDK', async () => {
  const ops = json('../../../contract/operations.json');
  const cases = json('../../../conformance/cases.json');
  const dispatch = json('../dispatch.json');
  assert.equal(Object.keys(operations).length, 73);
  for (const [key, spec] of Object.entries<any>(ops)) {
    const sample = cases[key];
    const name = dispatch[key][0].map((v:string) => v[0].toUpperCase() + v.slice(1)).join('') as keyof typeof operations;
    const requests: Request[] = [];
    const sender = client(async (url, init) => {
      requests.push(new Request(url, init));
      return Response.json({data:{}, meta:{}});
    });
    await operations[name](sender);
    assert.equal(requests.length, 1);
    const req = requests[0];
    assert.equal(req.method, spec.method);
    assert.equal(new URL(req.url).pathname, spec.path.replace(/{(\w+)}/g, (_:string, k:string) => sample.path[k]));
    assert.deepEqual((await req.text()), JSON.stringify(sample.body) ?? '');
    assert.equal(req.headers.get('idempotency-key'), sample.headers['Idempotency-Key'] ?? null);
    assert.equal(req.headers.has('authorization'), spec.access === 'app');
    assert.equal(req.headers.has('x-uniscript-signature'), !['app','public'].includes(spec.access));
    assert.equal(req.redirect, 'manual');
  }
});

test('OAuth PKCE, callback validation, expiry, refusal and single consumption', async () => {
  let calls = 0;
  const sender = client(async () => {
    calls++;
    return Response.json(grant);
  });
  const {session, url} = sender.oauth.authorize({redirect_uri: origin, scope:'auth:test', installation_id:id});
  assert.equal(url.searchParams.get('code_challenge'), createHash('sha256').update(session.verifier).digest('base64url'));
  assert.equal(url.searchParams.get('installation_id'), id);
  assert.equal(url.searchParams.get('code_challenge_method'), 'S256');
  assert.ok(!url.href.includes(session.verifier));
  const query = new URLSearchParams({state:session.state, code:'demo'});
  await assert.rejects(sender.oauth.callback(query, {...session, state:'wrong'}), AuthorizationError);
  await assert.rejects(sender.oauth.callback(query, {...session, expiresAt:1}), AuthorizationError);
  await assert.rejects(sender.oauth.callback(new URLSearchParams({state:session.state,error:'access_denied'}), {...session}), /access_denied/);
  assert.equal(calls, 0);
  assert.deepEqual(await sender.oauth.callback(query, session), grant);
  await assert.rejects(sender.oauth.callback(query, session), AuthorizationError);
  assert.equal(calls, 1);
});

test('guide setup, direct key and callback exchange', async t => {
  t.mock.method(globalThis, 'fetch', async (url:string) => Response.json(url.endsWith('/token') ? grant : {data:{}}));
  assert.equal((await guide.direct(credentials)).status, 200);
  const appClient = new Uniscript(config);
  const {session} = guide.start(appClient);
  const sender = await guide.finish(new URLSearchParams({state:session.state,code:'demo'}),session,appClient);
  assert.equal((await sender.auth.test()).status,200);
});

test('JSON errors preserve details but avoid logging bodies and never retry', async () => {
  let calls = 0;
  const sender = client(async () => {
    calls++;
    return Response.json({code:'limited', errors:{field:'private'}, meta:{request_id:'a'}},
      {status:429, headers:{'Retry-After':'12'}});
  });
  await assert.rejects(sender.orders.create(guide.build(id).order), e => {
    assert.ok(e instanceof RateLimitError && e instanceof ApiError);
    assert.equal(e.retryAfter, '12');
    assert.ok(!Array.isArray(e.errors));
    assert.equal(e.errors?.field, 'private');
    assert.ok(!JSON.stringify(e).includes('private'));
    return true;
  });
  assert.equal(calls, 1);
  assert.deepEqual(await guide.errors(sender), {code:'limited',status:429,requestId:'a',retryAfter:'12'});
});

test('pagination retains filters across pages, links and before cursors', async () => {
  const requests: URL[] = [];
  const sender = client(async input => {
    requests.push(new URL(String(input)));
    const n = requests.length;
    const meta = n === 1 ? {pagination:{current_page:n,last_page:2}} : {};
    const links = n === 2 ? {next:'https://other.example.test/?page=3'} : {};
    return Response.json({data:[{order_uuid:n}],meta,links});
  });
  assert.deepEqual(await guide.pages(sender), [1,2,3]);
  assert.ok(requests.every(u => u.origin === origin && u.searchParams.get('per_page') === '20'));
  const results = [];
  for await (const item of paginate(async params => ({
    status:200, headers:new Headers(), body:{data:[params.before],meta:{next_before:params.before ? null : 42}}
  }))) results.push(item);
  assert.deepEqual(results,[undefined,42]);
});

test('patient selection follows draft only until order, with cancellation', async () => {
  const draft = {order_uuid:null, status:'awaiting_patient_selection', order_draft:{uuid:id}, patient_selection:{}} as const;
  let calls = 0;
  const sender = client(async url => {
    calls++;
    return Response.json({data:String(url).includes('order-drafts') ? {order:calls > 1 ? {uuid:id} : null} : {order_uuid:id}});
  });
  assert.equal((await sender.trackOrder(draft,{intervalMs:1})).body.data.order_uuid,id);
  assert.equal(calls,3);
  await assert.rejects(sender.trackOrder(draft,{signal:AbortSignal.abort()}));
  assert.equal(calls,3);
  assert.equal((await guide.track(sender,{order_uuid:id})).body.data.order_uuid,id);
});

test('webhook verification checks original bytes, version, skew and event ID', () => {
  const raw = Buffer.from(JSON.stringify({event_id:id,event_type:'future.event',extra:'café'}));
  const now = Math.floor(Date.now()/1000);
  const mac = createHmac('sha256','hook').update(now+'.'+id+'.').update(raw).digest('hex');
  const headers = new Headers({'Uniexchange-Signature-Version':'v1','Uniexchange-Event-Id':id,
    'Uniexchange-Timestamp':String(now),'Uniexchange-Signature':'v1='+mac});
  assert.equal(guide.route(guide.receive(raw,headers,'hook')).event.extra,'café');
  assert.equal(verifyWebhook(raw,headers,'hook',now-301),false);
  assert.equal(verifyWebhook(raw,headers,'hook',now+301),false);
  assert.throws(() => guide.receive(Buffer.concat([raw,Buffer.from(' ')]),headers,'hook'),WebhookError);
  headers.set('Uniexchange-Signature-Version','v2');
  assert.equal(verifyWebhook(raw,headers,'hook'),false);
});

test('workflow examples use the public package with synthetic results',async () => {
  const opts: Config = {...config, fetch:async (url,init) => {
    if (String(url).endsWith('/token')) return Response.json(grant);
    const choice = String(init?.body).includes('patient_selects');
    const data = choice ? {order_uuid:null,order_draft:{uuid:id}} :
      {uuid:id,order_uuid:id,one_time_secret:{plaintext_once:'test'},one_time:true,options:[],blockers:[],evidence:[]};
    return Response.json({data,meta:{}});
  }};
  const sender = new Uniscript(opts);
  const {order,key} = guide.build(id);
  assert.ok((await guide.compare(sender,id,id)).dose);
  assert.equal((await flow.connect(opts,token)).status,200);
  assert.equal((await flow.catalog(sender,id)).price,null);
  assert.deepEqual((await flow.doseOptions(sender,id,id)).options,[]);
  assert.equal((await flow.submit(sender,order,key)).status,200);
  assert.ok('draft' in await flow.patientChoice(sender,order,key));
  assert.equal((await flow.documents(sender,id,'a'.repeat(64))).status,200);
  assert.deepEqual(await flow.fulfill(sender,json('../../../conformance/cases.json')['v1.fulfillment-requests.store'].body,key),[]);
  assert.equal((await flow.webhooks(sender,id)).status,200);
  assert.equal((await flow.erx(sender,id,'demo')).status,200);
  const invalid = client(async () => Response.json({error:'invalid_grant'},{status:400}));
  assert.equal(await flow.invalidGrant(invalid,token),'restart_consent');
  assert.equal((await flow.direct(sender)).status,200);
  assert.ok((await flow.discovery(sender,id)).items);
  let saved = '';
  await flow.uniemr(sender,origin,async secret => {saved = secret});
  assert.equal(saved,'test');
});

test('order validation returns a list of field issues', async () => {
  const errors = [{field: 'medications[0].dose', code: 'invalid'}];
  const sender = client(async () => Response.json({code: 'validation_failed', errors}, {status: 422}));
  await assert.rejects(sender.orders.create(guide.build(id).order), error => {
    assert.ok(error instanceof ApiError);
    assert.deepEqual(error.errors, errors);
    return true;
  });
});

test('hosted OAuth and signed credentials select the same environment', async () => {
  for (const environment of ['sandbox', 'production'] as const) {
    const host = environment === 'sandbox' ? 'https://dev.uniscript.com' : 'https://app.uniscript.com';
    const client = new Uniscript(environment === 'sandbox' ? {app} : {app, environment});
    const {url} = client.oauth.authorize({redirect_uri: origin, scope:'auth:test'});
    assert.equal(url.origin, host);
    assert.equal(url.searchParams.get('environment'), environment);
    const signed = new Uniscript({credentials: {...credentials, environment}, fetch: async (input, init) => {
      const request = new Request(input, init);
      assert.equal(new URL(request.url).origin, host);
      assert.equal(request.headers.get('X-Uniscript-Environment'), environment);
      return Response.json({data:{}});
    }});
    await signed.auth.test();
  }
  assert.throws(() => new Uniscript({origin:'https://app.uniscript.com', credentials}), TypeError);
});
