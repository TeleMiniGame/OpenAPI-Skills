# iOS HTTP integration

Inspect the app target, deployment version, scene lifecycle, navigation, URLSession configuration, image cache, analytics and any existing SDK owner. Reuse compatible layers. [HallClient.swift](../../assets/ios/HallClient.swift) is an async Swift example for one [gameCenter](../gameCenter.md) placement using Foundation and CryptoKit. Integrate it into the selected target or adapt its request logic to the host.

## Run the offline example

Use macOS 12+, Swift 5.7+ in Swift 5 language mode and an installed Apple toolchain. From the Skill root run the [injected transport tests](../../tests/native_ios.swift) in a temporary directory.

```sh
out="$(mktemp -d)" &&
xcrun swiftc -swift-version 5 -parse-as-library \
  assets/ios/HallClient.swift tests/native_ios.swift -o "$out/hall-check" &&
"$out/hall-check" assets/fixtures/signatures.json
```

The tests use [fixed vectors](../../assets/fixtures/signatures.json), inspect URLRequest values, and supply synthetic replies for success, zero received, invalid JSON, redirect status and destination rejection. The event permission check must prevent dispatch. Exit 0 means the selected checks passed. On failure distinguish toolchain or fixture path errors from a failed request or response check. No network is used. With Xcode and the simulator SDK installed, also type-check the iOS 15+ source. Use the appropriate simulator architecture.

```sh
xcrun --sdk iphonesimulator swiftc -swift-version 5 -typecheck \
  -sdk "$(xcrun --sdk iphonesimulator --show-sdk-path)" \
  -target arm64-apple-ios15.0-simulator assets/ios/HallClient.swift
```

Neither command runs the app, exercises the live URLSession delegate nor establishes real receipt.

## Bind an entrance

Keep the merchant ID as text. Check [configuration](../configuration.md) and [client key exposure](../security.md). A key used at runtime can be extracted even with obfuscation or local protected storage. Never include the private env file in Copy Bundle Resources. Preserve the customer's chosen signing architecture.

Use the following inside the app's async loading path **only after authorizing live test reads**. Supply the site's existing HTTPS origin policy, including the expected port. The snippet leaves events disabled. Enable them only with separate authorization.

```swift
let client = try HallClient(environment: .test, clientID: config.clientID,
                            key: config.apiKey, slot: config.hallSlotID,
                            eventsAuthorized: false, exchange: HallClient.authorizedNetwork)
let entry = try await client.load(allows: approvedOrigin)
try Task.checkCancellation()
```

1. Store the client, selected placement and load generation in a screen model. Return to the main actor before updating UI. Publish the client and entry together only if the generation still matches. Cancel superseded loads and invalidate both on scope changes. On error offer retry. A successful lobby response has empty items and total zero. Never capture a fixed lobby address.
2. UIKit can bind a UIButton target once in `viewDidLoad`. SwiftUI can keep the model in `@StateObject`, perform cancellable loads via `.task(id: placementKey)` and handle scene changes with `scenePhase`. Recheck `entry.fresh` on resume and tap. Reload before opening an expired entrance. Use the unmodified `entry.url` in the customer's [WKWebView or browser route](webview.md).
3. On visibility updates, intersect the rendered view with the visible scroll and window bounds. Require an active scene, selected route, loaded content and no covering view. `willDisplay`, `onAppear` and cell creation alone are insufficient. Record one qualified show per configured exposure scope. Keep the deduplication set across layout changes.
4. Gate rapid taps until dismissal or opening failure. Once navigation starts, snapshot the same client and entry and enqueue one click. Keep the sender independent of the view's load task. An app-owned serial queue can dispatch `try await client.report(.click, entry: entry)` or `.show`, handle cancellation and keep a redacted outcome counter. A failed report must leave the game usable. A callback, a positive receipt and attribution need separate evidence.
5. For image-backed placements, downsample off the main actor, match the item identity and generation before applying a result, and cancel stale tasks in `prepareForReuse` or on removal. Use the component's backup policy. On scene inactivity stop visibility timing, pause media and close an actual playback interval once. Remove observers on teardown.

Verify foreground and background transitions, safe-area layout in both rotations, Dynamic Type, reused cells with late image results, a denied destination, double tap, offline recovery, event failure and return to the prior scroll position. Keep these device checks separate from the command-line tests.
