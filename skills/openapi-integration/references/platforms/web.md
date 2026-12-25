# Web and static H5

Default to browser-signed HTTP on desktop and mobile websites. A static HTTPS host is enough. Reuse the [official JS SDK](https://github.com/TeleMiniGame/OpenAPI-JS-SDK/tree/cbf74ab884a7f3bcfd2c8283952a5166ee2058ef) when requested or already active at that placement. Trace the loader, event owners and navigation before adding another integration.

## Run the local example

From this Skill directory with Node 20.3+ run the following.

```sh
node scripts/web_mock.mjs
```

Open [the library](http://127.0.0.1:4173/) in recent Chrome or Chromium. Scroll, load more games, change the open mode and return. Stop with Ctrl+C. [The server](../../scripts/web_mock.mjs) binds only to loopback. Port 4173 serves ordinary [static files](../../assets/web/index.html). Port 4174 simulates only the slot and event APIs and independently verifies synthetic signatures. It never signs on behalf of a browser. There is no bundler, application backend or SDK dependency.

To use a separate static server, run one command per terminal from this same directory. Keep the exact host and ports for this mock's CORS policy. Serve only the example files.

```sh
node scripts/web_mock.mjs --api-only
python -m http.server 4173 --bind 127.0.0.1 --directory "assets/web"
```

For a customer site use `--api-only` and the site's own static server on `http://127.0.0.1:4173`. The included static server serves only the bundled demo. Copy `hills.svg`, `lake.svg`, `orbit.svg` and `mock-game.html` from the demo into the local test site's document root, even if its scripts live in a subfolder. The local peer generates root-relative asset and player paths. Keep these fixtures out of production. To load 20 at a time in a local page with the modules beside it, use the following.

```js
import {mountFlow} from './flow.js';
import {mockConfig} from './http.js';
const dispose = mountFlow(document.querySelector('#games'), {...mockConfig(), pageSize: 20});
// Call dispose() when this route leaves.
```

For automated acceptance use an existing Node Playwright installation resolvable from the tests and a local Chrome or Chromium. Set `CHROME_BIN` to its executable if needed. The runner chooses temporary loopback ports. The optional second run reads a **local** official SDK checkout with its original `src/` tree, simulates its destinations and creates silent test frames in memory. Use a Chromium build with VP9 recording and playback for that check.

```sh
node tests/browser.mjs
node tests/browser.mjs --sdk "/path/to/OpenAPI-JS-SDK"
```

The [runner](../../tests/browser.mjs) returns 0 for passing selected checks and 1 on missing prerequisites or failure. It prints SKIP when the [SDK test](../../tests/web_sdk.mjs) was omitted. Optional `--screenshots "/existing/private/output folder"` writes synthetic browser views. The mock exits 1 on a bind failure or 2 on unknown options. Resolve port conflicts or setup failures locally. These tests cannot establish live CORS, gameplay, service receipts or attribution.

## Switch one placement to direct HTTP

1. Keep the distributed files unchanged. Copy [assets/web](../../assets/web/index.html) into the website. Use its [settings module](../../assets/web/settings.js) to select the mode at deployment. Avoid URL flags. The mock cannot fall back to live hosts.
2. Verify the [configuration mapping](../configuration.md). Assign one gameFlow slot to this example. Keep `clientId` a decimal **string** from the start. Converting a rounded Number back to text loses digits. Never serve the source env file. Inject only the approved values through the site's existing configuration mechanism.
3. In the site's copy replace the settings module with the following pattern. Here `site` is the host's approved browser configuration. Both approvals must be explicit booleans. Set `allowSlotRead` only for authorized reads. Leave `allowReports` false until live events are separately approved. An unauthorized direct setup fails closed.

```js
import {site} from './site-config.js'; // host-provided, excluded from source control
export const config = {
  mode: 'direct', environment: 'test',
  authorized: site.allowSlotRead === true,
  eventsAuthorized: site.allowReports === true,
  clientId: site.clientId, apiKey: site.apiKey, siteId: site.siteId,
  slotId: site.homeFlowSlot, pageSize: 20, language: 'en',
  gameOrigins: site.gameOrigins, assetOrigins: site.assetOrigins
};
```

Use arrays of exact approved HTTPS origins without paths or trailing slashes for game links and images. Include any approved custom hosts. The separate `siteId` is local scope. Use `environment: 'prod'` only when that target and mapping are approved. Both sandbox and production are real services.

| Environment | Component GET origin | Event JSON POST origin |
| --- | --- | --- |
| `test` | `https://openapi-sandbox.minigame.ai` | `https://stats-sandbox.minigame.com` |
| `prod` | `https://openapi.minigame.ai` | `https://stats.minigame.com` |

**Trust boundary.** Visitors can read an API key delivered to their browser and may reuse its privileges. Environment substitution, minification, obfuscation and Git ignore rules cannot hide it. Keep it out of chat, repositories, browser storage, URLs, logs, error payloads, analytics, captures and reports. A browser may compute the signature locally. Use a trusted signing service if the customer specifically requires end-user secrecy or already has one that supports the selected fields. See [security](../security.md).

## Use the transport or adapt the UI

[http.js](../../assets/web/http.js) uses TextEncoder, Web Crypto SHA-256 and fetch. It signs raw values before URL encoding, sends `ts`, `sign` and `x-md-global-cid`, omits cookies, rejects redirects, skips caching and times out after 10 seconds by default. See [authentication](../authentication.md). Configured identity, language and country come from the client options. The slot query accepts device fields, categories, orientation, page, page_size, request_id and app_ids. Keep the [component-specific restrictions](../component-api.md). Validate the returned data for the chosen component before display.

```js
import {createClient, mockConfig} from './http.js';

const stop = new AbortController();
const random = createClient({...mockConfig(), slotId: 'demo-random'});
const recent = createClient({...mockConfig(), slotId: 'demo-history'});
const list = await random.slot({}, stop.signal);
const historyData = await recent.slot({app_ids: ' ridge, lake, ridge '}, stop.signal);
// Bind list.items and historyData.items in returned order. Preserve both history links.
// Cancel pending reads on route disposal with stop.abort().
```

These are separate HTTP instances. Replace the mock settings with matching placement configurations to use them on the site. See [randomGames](../randomGames.md) and [historyGames](../historyGames.md). In an existing SDK project the SDK can hide empty local history. The HTTP endpoint can return navigation URLs with no items.

[flow.js](../../assets/web/flow.js) implements [gameFlow](../gameFlow.md) in plain DOM. Call `const destroy = mountFlow(element, config)` and call `destroy()` on route disposal. It isolates requests, drops obsolete responses, uses a text fallback after image failure and preserves response order. It uses page-offset positions, forwards request ID as event session ID and restarts an expired session once. An empty page ends the list. The demo also stops after three consecutive pages without a new usable item. A 50% intersection and 800 ms dwell are example UI choices. A separate exposure Set per visit and placement prevents repeats across rebinds. Never share it with a different placement, account or visit.

### Exposure around dialogs

A dialog can cover a card without moving it. The example observes dialog changes in the document and rechecks each mounted card independently. It checks the center hit target as well as intersection, foreground state and readiness. A covered card loses its pending time. After the dialog closes or is removed, it needs another continuous 800 ms of qualifying visibility. An uncovered card beside a nonmodal dialog can still qualify. Closing a game through the back control, Escape or the native dialog `close()` releases the player. Destroy the binding on unmount to detach listeners and pending timers.

Test the website's own overlay as well as a second game placement. For custom overlays use appropriate dialog semantics. Integrate the host's actual visibility signals for canvas overlays, shadow roots, animated transitions or layers that allow pointer events through. Center hit testing alone cannot measure those reliably. Do not synthesize visibility events.

### Destination checks

`No games available.` indicates an empty result with zero total. `Game links blocked.` means that no games could be displayed and link validation rejected destinations. Verify the exact `gameOrigins` entries and returned URL format locally without logging links. With partial success the status gives loaded and blocked counts. A rejected link never creates a card, navigation or event. Keep usable games in order with their original positions. Never expand the allowlist automatically.

### Framework bindings

React example using stable placement settings and a caller-owned exposure Set.

```jsx
import {useEffect, useRef} from 'react';
import {mountFlow} from './flow.js';
export function Library({config, shown}) {
  const host = useRef(null);
  useEffect(() => mountFlow(host.current, {...config, shown}), [config, shown]);
  return <div ref={host} />;
}
```

Vue 3 example using replacement objects on scope changes.

```vue
<script setup>
import {ref, watchPostEffect} from 'vue';
import {mountFlow} from './flow.js';
const props = defineProps({config: Object, shown: Set});
const host = ref(null);
watchPostEffect(onCleanup => {
  if (host.value) onCleanup(mountFlow(host.value, {...props.config, shown: props.shown}));
});
</script>
<template><div ref="host"></div></template>
```

Use `navigation: 'popup'`, `'inline'` or `'landing'`. The example opens a modal from the click, embeds after activation or uses the same-tab [player page](../../assets/web/player.html). A short-lived, single-use sessionStorage ticket contains the scoped selection without the key. Keep both pages on one origin with matching settings. Handle blocked storage, provide close/back controls and check actual playability. Preserve returned links exactly, including custom templates. Only adapt confirmed standard player paths using device signals beyond screen width. See [navigation](../navigation.md).

## Existing SDK placements

At the linked revision, `createMiniGame` defaults to production. Explicitly set `environment: 'test'`, the matching string `clientId` and approved `apiKey`, then pass each placement's `slotId` to its mount. The eight methods are bigCard, threeCards, bigVideo, gameCenter, gameFlow, historyGames, longBanner and newGames. Use direct HTTP for randomGames. Keep the SDK CSS and media beside its modules. Destroy the existing SDK binding on route exit.

[The SDK protocol](https://github.com/TeleMiniGame/OpenAPI-JS-SDK/blob/cbf74ab884a7f3bcfd2c8283952a5166ee2058ef/src/protocol.js) calls `signSlot(slotId, signal, appIds, paging)` when configured. It expects `{ts, sign}` and rejects extra query values such as language, country or userId with that callback. `signEvent(type, body, ts, signal)` returns the lowercase signature for automatic show/click when an API key is absent. A supplied key takes precedence for those events. Validate signer coverage before choosing either callback.

The SDK owns show and click by default. With `autoReport: false` the host owns both. The SDK emits vplay callbacks only. For an approved video placement with browser signing, adapt the following existing initialization. Keep one SDK instance and one event sender per action.

```js
import {createMiniGame} from './sdk/minigame.js';
import {sdkReporter} from './http.js';

function mountVideo(host, videoConfig) {
  if (videoConfig.mode !== 'direct' || videoConfig.authorized !== true) throw Error('Approval required');
  const autoReport = videoConfig.eventsAuthorized === true;
  const forward = sdkReporter(videoConfig, autoReport);
  const {clientId, apiKey, language, country, userId, slotId} = videoConfig;
  const sdk = createMiniGame({environment: videoConfig.environment, clientId, apiKey,
    language, country, userId, autoReport, onEvent(event) { forward(event); }});
  const ready = sdk.bigVideo(host, {slotId});
  return {ready, destroy: () => sdk.destroy(host)};
}
```

To keep an existing host sender, set `autoReport` false and connect only the missing events. The adapter sends each positive `durationMs` interval once and estimates epoch start and stop from callback time. Prefer measured wall-clock boundaries where available. For host-controlled immediate landing navigation, give eligible reports a bounded chance to start before leaving. An SDK callback alone cannot guarantee dispatch. The direct demo tracks dispatch separately from the keepalive receipt. Never block opening on the receipt or automatically resend ambiguous events. See [reporting](../reporting.md).

## Browser acceptance

- Require HTTPS outside loopback. Check secure context, Web Crypto, AbortSignal timeout/any, IntersectionObserver and dialog support. Test CSP `connect-src` for the matching pair, `img-src`, `media-src`, `frame-src` and the destination's frame-ancestors and X-Frame-Options.
- Confirm OPTIONS allows the actual page origin, GET and POST, custom headers and JSON content type. Verify actual responses also allow the origin. Never use no-cors, disable browser protections or route via a public relay. On failure report the origin, stage and outstanding policy check without sensitive URL parameters.
- Test an initially hidden item, foreground dwell, scroll-back, duplicate clicks, blocked frames, close/back, offline, navigation and unmount during reads and delivery. Separate DOM mount, callbacks, browser requests, simulated receipt, live receipt and attribution. See [verification](../verification.md).
- For Partner Web Embed, confirm site selection, ads.txt, the permanent lobby entry, required acknowledgment and publication with the site owner. These steps depend on the product and site, separate from V4 request fields.
