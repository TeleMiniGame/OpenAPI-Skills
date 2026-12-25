# Flutter and React Native

Choose one owner per placement. A host-level HTTP client, an existing native adapter, or an embedded [H5 placement](webview.md) can each serve that role. Preserve the customer's framework and navigation conventions. Use [configuration](../configuration.md), [authentication](../authentication.md), the selected component guide and [reporting](../reporting.md). Do not add a second HTTP load or event sender beside an SDK.

## HTTP and identity

- Model client, slot, game, request and session IDs as strings across Dart, JavaScript, JSON and native channels. Carry the original item and absolute position with each rendered row. Store placement and generation separately from the row index. Never pass a key to a game page or include request headers in development logs.
- Sign an immutable snapshot of raw fields. Use the existing UTF-8 SHA-256 implementation and compare against [the shared vectors](../../assets/fixtures/signatures.json). Encode query values once afterward. Check how the HTTP library handles redirect, retry, cookie, caching and cancellation policies. Keep the typed body and signed values aligned. Use an existing native HTTP adapter when the runtime cannot enforce the selected policy.
- A packaged or runtime key can be inspected on a device. Respect the chosen [client trust model](../security.md). Keep offline mocks and live reads separate, with independent event permission. A native method channel is not a secrecy boundary.
- For platform-backed views, retain one stable instance per placement. Exchange a narrow set of lifecycle and visibility messages. Match every response to its initiating generation. Keep previously qualified reports with the original owner on unmount.

## Flutter

1. Create a controller in `initState` or the existing state layer. Compare the placement scope in `didUpdateWidget`. Change the generation and cancel obsolete work on replacement. Avoid starting requests from `build`. After awaiting a result, check `mounted` and the generation before updating state.
2. Key lazy children by placement, request and item. Measure visible bounds after layout and on scroll, including clipping and overlays. Combine with route visibility and `WidgetsBindingObserver` lifecycle state. Prebuilt list children do not establish exposure. Scope video players to the active row and pause on route cover or background.
3. Gate a single Navigator push, preserve the original URL and report one accepted tap. Release the gate on dismissal or opening failure. Keep the report independent of the returned route future. In `dispose` detach observers, cancel reads and release media. Respect `SafeArea` and platform back behavior.

## React Native

1. Use a stable placement key and a screen-scoped store or hook. In an effect, capture the current generation, create a per-load cancellation handle, and discard stale completions. Abort reads in cleanup. Keep report dispatch outside the cleanup path. Repeated development mounts must not duplicate visible actions.
2. Use `FlatList` stable keys and viewability callbacks with current navigation focus, `AppState` and modal coverage. Preserve the original event snapshot even when cells are recycled. Cancel image work or reject late callbacks. Video intervals must come from playback transitions. Converting player time to milliseconds is a separate step from Unix clock capture.
3. Guard duplicate Pressable callbacks and nested targets. Push the host screen or use an approved link handler once. Restore focus, safe insets and scroll position after return. Clear any pending-open flag on cancellation or failure.

For each runtime test a narrow phone, rotation, background, hidden tab, list recycling, rapid rebinding, double tap, blocked launch and failed reporting. Assert exact owner and counts per placement. Distinguish a JavaScript or Dart unit test from a native bridge callback, a rendered device and an acknowledged event.
