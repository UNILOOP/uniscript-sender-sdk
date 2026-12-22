#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sdk=$PWD
temp=$(mktemp -d)
archive=$(npm pack --pack-destination "$temp" --silent | tail -n 1)
cd "$temp"
npm install --offline --ignore-scripts --no-audit --no-fund --no-package-lock "./$archive"
cat > example.mts <<'EOF'
import { Uniscript, canonicalQuery, type SenderGrant } from '@uniscript/sender';
const client = new Uniscript({origin:'https://sandbox.example.test'});
if (typeof client.orders.create !== 'function' || canonicalQuery('b=2&a=1') !== 'a=1&b=2') {
  throw new Error('Package smoke test failed');
}
async function grant(): Promise<SenderGrant> {
  return (await client.oauth.token({grant_type:'authorization_code',code:'x',code_verifier:'x',redirect_uri:'x'})).body;
}
EOF
"$sdk/node_modules/.bin/tsc" --module NodeNext --target ES2022 --strict example.mts
node example.mjs
echo "Packed package verified in $temp"
