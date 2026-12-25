# Android HTTP integration

Check the target variant, screen, existing networking and image loaders, navigation and event senders. For an official Android SDK placement use `android-sdk-integration` if available. Keep the existing SDK as its sole owner. The following direct HTTP example uses Java 8 source and platform APIs, with no SDK dependency.

## Run offline first

From the Skill root with Python 3.10+ and JDK 17 on PATH, run the [test runner](../../tests/native_android.py). Supply an existing local platform file to compile the Android binding too.

```sh
python -B tests/native_android.py
python -B tests/native_android.py --android-jar "/path to Android SDK/platforms/android-36/android.jar"
```

[Java checks](../../tests/native/HallClientTest.java) exercise the [shared vectors](../../assets/fixtures/signatures.json), endpoint selection, signed GET, two signed POSTs, disabled events, redirect denial, HTTP error and response size limit. A Python loopback receiver independently checks signatures, encoding and event bodies. The harness supplies a fixed test encoder. Android's JSON codec, rendering and navigation require an Android runtime. Exit 0 means the selected checks passed. SKIP means the optional compile was omitted. For nonzero exit check the reported stage, JDK, local platform path, fixtures and loopback policy. Never substitute live URLs.

## Bind one gameCenter entrance

Adapt [HallClient.java](../../assets/android/HallClient.java) and [HallButton.java](../../assets/android/HallButton.java) together under one package in the existing app source set. Keep the host's networking abstractions if already suitable. Verify the app has `android.permission.INTERNET` for live use. Inspect [configuration](../configuration.md) and [mobile key exposure](../security.md). Never package the env file. Keys used in a mobile process can be extracted.

The example binds a host-supplied Button with its existing text, icon, content description and constraints. The Java transport uses worker threads and refuses a process-wide CookieHandler. If one is configured, adapt the transport to the existing isolated HTTP client with cookies, logging, redirects and automatic POST retries disabled. Never change app-wide cookie handling. The five-second connect and read timeouts and response size cap are sample choices.

For Kotlin in an XML Fragment, map the local environment explicitly. Call this only after approving reads for this test placement. Keep the last argument false unless reporting is authorized separately.

```kotlin
val client = HallClient.authorizedRead(
    HallClient.Environment.TEST, config.clientId, config.apiKey, config.hallSlotId, false
)
val entrance = HallButton(binding.gameCenter, host, client, reads, events, receipts)
entrance.load()
```

- Implement `HallButton.Host` on the screen. In `allows` check the parsed HTTPS origin against the site's approved destinations including the port. In `open` pass the unchanged URI to the existing browser or [WebView](webview.md) route and return true only when navigation starts. `failure` receives a stage name. Offer explicit retry with `load()`. No hardcoded lobby fallback.
- Provide a bounded background `ExecutorService` for reads and a separate app-owned background `Executor` for events. Use a nonblocking rejection policy that signals overload. `Receipts.result` must be thread-safe and record counts only. Neither navigation nor exposure waits for receipt. The sample uses the optional response request ID as the event session like the JS SDK.
- After the enabled entrance actually renders, invoke `visibilityChanged(resumed && selected && !covered)`. Reevaluate after scrolling, layout, tab, window and resume changes. Include ancestor clipping and overlays in host eligibility. The binding checks focus, visibility, alpha and bounds. A prefetch, binding or pre-draw alone cannot establish exposure.
- Call `returned()` once the destination is dismissed. Avoid enabling a second request while opening. At view destruction remove host observers and call `dispose()`. Cancellation is best effort for blocking I/O. Generation checks discard late results. A qualifying report stays on the independent queue. Reuse the same screen's shown state outside the binding when rotating or recreating it. Refresh expired entrances on return. The [gameCenter](../gameCenter.md) address is usable for at most one day.

For Compose use a screen-scoped state holder. In `AndroidView` create the button and binding once per placement in `factory`, update eligibility after layout and actual display, and call `dispose` on release. For pure Compose use `LaunchedEffect(placementKey)` for a single load, `DisposableEffect` for lifecycle listeners and `snapshotFlow` over visible lazy-list items plus route/foreground state. Do not start requests in a recomposing body.

For RecyclerView or lazy lists, key each binding by placement, generation and item identity. Cancel old image/video work and remove callbacks on recycle. Verify identity again before applying each result. Preserve server order and attribution when switching to backup artwork or games. Pause video offscreen or in background, release players on disposal, and follow [reporting](../reporting.md) for actual visible items and playback intervals.

Verify slow and failed loads, a covered screen, scroll reuse, background, rotation, rapid taps, rejected navigation and event failures. Record source compilation, device rendering, navigation, transmission and receipt separately.
