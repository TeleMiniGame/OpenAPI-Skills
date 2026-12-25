# Backend-only integration

Fit the customer's existing client and tests. Backend work needs no UI changes. A direct static Web client can operate independently. Keep the key in the host's existing configuration source, verify the target pair and tenant binding on every operation, bound requests and reuse the existing connection pool. Avoid a general-purpose signing or forwarding endpoint. Request only approved fields. Pass a trusted observed user IP via `x-user-ip` only if appropriate.

The [Node 20.3+ adapter](../../assets/backend/client.mjs) exposes `slot(params, signal)` and `report(event, params, signal)`. Default live access is disabled. This example runs offline when saved at the Skill root as an ES module or adapted to the project's test harness.

```js
import {createClient} from './assets/backend/client.mjs'
const client = createClient({
  environment: 'test', clientId: '12345678901234567890', apiKey: 'fictional-key'
}, async () => Response.json({
  code: 200, data: {request_id: 'demo', items: [], total: 0}
}))
const page = await client.slot({slot_id: 'demo-flow', page: 1, page_size: 20})
if (page.total !== 0) throw new Error('unexpected fixture')
```

The second argument is a local test double. For authorized live use remove it, supply the approved configuration and explicitly set `allowComponents: true` for reads. `allowEvents: true` independently enables reports. Never enable either in offline tests. Preserve typed errors, apply the [component-specific checks](../component-api.md), and keep retries bounded. On a business error the adapter throws a numeric category. `FLOW_SESSION` identifies the two documented restart messages. Avoid replay on ambiguous event delivery. Never generate impressions when returning data to a frontend. Require real visibility/click/playback signals bound to an issued placement. Record no key, header set, identifiers, full URL or response payload.

| Stack | Equivalent building blocks |
|---|---|
| Java | Reusable HttpClient with redirects disabled, per-request timeout, UTF-8 MessageDigest and a JSON codec. |
| Python | A pooled host HTTP client with connect/read deadlines, hashlib.sha256 and urllib.parse.urlencode after signing. |
| PHP | cURL with TLS checks, follow-location disabled and explicit timeouts, ksort SORT_STRING, hash('sha256', ...), http_build_query in RFC3986 mode. |
| Go | Reuse http.Client and Transport with a deadline and CheckRedirect, sort.Strings, sha256.Sum256, url.Values and encoding/json. |

Use [the same synthetic vectors](../../assets/fixtures/signatures.json) in every language. Separate model validation, sorted raw strings, encoding, transport and [event acceptance](../reporting.md). Run `node --test tests/backend.test.mjs` from the Skill directory.
