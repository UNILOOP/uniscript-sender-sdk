import { createHash, randomBytes, timingSafeEqual } from 'node:crypto';
import type { App } from './transport.ts';
import type { resources, SenderAuthorization } from './resources.ts';

export interface AuthorizationSession {
  state: string;
  verifier: string;
  redirectUri: string;
  expiresAt: number;
}

export class AuthorizationError extends Error {}

export function oauthHelpers(origin: string, app: App | undefined,
  oauth: ReturnType<typeof resources>['oauth']) {
  return {
    authorize(input: Pick<SenderAuthorization, 'scope' | 'redirect_uri' | 'organization_hint' |
      'environment' | 'installation_id' | 'medication_mode'>) {
      if (!app?.client_id || !input.scope.trim()) throw new TypeError('Client ID and scope required');
      const verifier = randomBytes(48).toString('base64url');
      const state = randomBytes(32).toString('base64url');
      const url = new URL('/oauth/authorize', origin);
      const hosted = url.hostname === 'app.uniscript.com' ? 'production'
        : url.hostname === 'dev.uniscript.com' ? 'sandbox' : undefined;
      if (hosted && input.environment && input.environment !== hosted) {
        throw new TypeError('Uniscript host does not match environment');
      }
      const params: SenderAuthorization = {
        redirect_uri: input.redirect_uri, scope: input.scope, environment: input.environment ?? hosted,
        installation_id: input.installation_id, medication_mode: input.medication_mode,
        organization_hint: input.organization_hint, client_id: app.client_id,
        response_type: 'code', state, code_challenge_method: 'S256',
        code_challenge: createHash('sha256').update(verifier).digest('base64url'),
      };
      for (const [key,value] of Object.entries(params)) {
        if (typeof value === 'string') url.searchParams.set(key, value);
      }
      return { url, session: { state, verifier, redirectUri: input.redirect_uri, expiresAt: Date.now() + 600000 } };
    },

    async callback(query: URLSearchParams, session: AuthorizationSession) {
      const state = Buffer.from(query.get('state') ?? '');
      const expected = Buffer.from(session.state);
      if (!expected.length || query.getAll('state').length !== 1 || state.length !== expected.length ||
          !timingSafeEqual(state, expected) || !(Date.now() < session.expiresAt)) {
        throw new AuthorizationError('Invalid or expired OAuth state');
      }
      session.expiresAt = 0;
      if (query.has('error')) throw new AuthorizationError(
        query.get('error') === 'access_denied' ? 'access_denied' : 'Authorization failed');
      const code = query.get('code');
      if (!code || query.getAll('code').length !== 1) throw new AuthorizationError('Expected one authorization code');
      const {body} = await oauth.token({grant_type: 'authorization_code', redirect_uri: session.redirectUri,
        code, code_verifier: session.verifier});
      if (body.token_type !== 'uniscript_hmac') throw new AuthorizationError('Unexpected grant type');
      return body;
    }
  };
}
