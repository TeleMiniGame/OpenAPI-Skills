# WebView and WKWebView

Trace which layer renders the placement, loads content, knows when it is visible, handles the tap, opens the destination and reports each event. Document the choice for each position before adding callbacks.

| Placement | Load and report | Open and return |
|---|---|---|
| Native card, H5 game | Native loads and owns the card's show, click and applicable video report. The destination cannot infer an extra card impression from page load. | Native validates the returned link, pushes the existing game container, then restores the source route. |
| Hosted H5 with direct HTTP | [Web layer](web.md) signs, loads and reports qualified events. Combine document visibility with host route and app activity. | H5 uses its existing navigation or asks native to open once. Native acknowledges the outcome. |
| H5 using the official JS SDK | Keep SDK show/click when automatic. With `autoReport=false` give the host sole ownership. Assign playback reporting separately because the SDK callback alone sends no vplay. | Select one navigation handler. Prevent simultaneous browser default navigation, SDK opening and a native push. |

If native performs HTTP for an H5 renderer, agree on a narrow message schema. Transfer the minimum placement context and rendered state. Each qualified interaction needs its original immutable request and item mapping, an instance generation and a unique action ID. Accept only the active trusted main frame and known message types. Resolve an opaque action token against previously validated entries. Drop stale, repeated or malformed actions. Never expose arbitrary URL loading, a general-purpose signer, API keys, cookie values or privileged app methods to a page. Untrusted game origins get no privileged bridge.

## Keep the game usable

- Apply [navigation checks](../navigation.md) to the initial URL, subsequent main-frame redirects, new windows and external schemes. Preserve the entire approved target, including custom query strings and fragments. Do not send signed API headers to the destination. Require a genuine tap for a new window. Provide a safe fallback when opening is rejected.
- On Android use the host WebViewClient and back handling. Keep file/content access and mixed content disabled unless separately justified for an isolated trusted page. Never bypass TLS errors. On iOS implement WKNavigationDelegate policy and use WKUIDelegate for allowed new windows. Retire message handlers and delegates on teardown. Avoid exposing interfaces to frames that cannot be authenticated.
- Keep a reachable, accessible close control in the native safe area with sufficient inset from system gestures. Reserve its space or coordinate with the H5 page. Test status bars, cutouts, keyboards, orientation changes and fullscreen video. Avoid covering game controls. Route Back to valid in-game history when appropriate, otherwise close and restore the prior screen and scroll position. A retry must not reissue the original click.
- On tab switch, cover, background or navigation away, suspend exposure checks and playback. Complete a qualifying interval once. On resume verify the active generation before restoring the page. Keep qualifying reports independent of view cancellation. Dispose observers and loading tasks on destruction. Decide whether a reusable container should preserve state before destroying it.
- Keep history scoped to environment, account, site and user. Native storage, WebViews, private stores and external browsers may have separate histories. Verify the actual store and synchronization agreement. Use [historyGames](../historyGames.md) cleanup rules. Never transfer hidden browser state to force synchronization.

Test direct H5 from a trusted HTTPS origin with Web Crypto, CSP and CORS intact. Do not weaken WebView security or grant broad local-file access to make a demo work. Simulate blocked navigation, renderer loss, offline reload, duplicate bridge messages and background return. Record container creation, page load, playable interaction, event dispatch and receipt separately.
