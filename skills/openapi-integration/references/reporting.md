# Visibility, events and attribution

Use the matching [event origin](component-api.md) plus `/api/wy/report/{event_id}`. Prefer **POST** with a flat JSON body, `Content-Type: application/json`, `ts` (Unix seconds), `sign` and `x-md-global-cid`. GET with a signed query is supported. Choose one transport per action. Sign [the exact fields](authentication.md) before serialization. Never send `event_id` in the body.

| Path event | When and who |
|---|---|
| `show` | All nine. A displayed, usable item or entrance becomes genuinely visible in the foreground. Prefetch, spare, failed image, hidden tab and layout computation are ineligible. |
| `click` | All nine. The user activates the actual entrance to begin navigation. A single tap on a nested button and card produces one action. |
| `vplay` | bigVideo only. One record per actual completed playback interval. Capture start on playing, finalize once on pause, end, background, failure or teardown. A request to play, failed start or click cannot establish an interval. |

| Field | Meaning |
|---|---|
| `slot_id`, `content_ids` | Required strings. Bind the placement and actual game `items[].id`. Use `game_center` for the dedicated lobby entrance. The historical lookup field `app_ids` has no role here. |
| `position` | Optional string. For threeCards report the visible 1-based card index. When sending positions for other lists, preserve the agreed index, e.g. JS gameFlow uses page offset + original index + 1. Align comma-separated positions with IDs. Never send position zero. |
| `session_id` | Optional string. The JS SDK supplies a present response `request_id` here. Preserve this association in direct equivalents. Respect existing compatible session conventions. The unsigned GET continuation field is separate. Sign `session_id` when sent. |
| `app_id` | Optional string for the **host application** or package. |
| `play_start_ts`, `play_stop_ts`, `play_duration` | Positive integers required together for `vplay`, in **milliseconds**. Use Unix epoch boundaries, actual playing time, and exclude pauses. |
| `display_duration` | Optional integer **seconds**. Omit when unset. |
| `device_id`, `device_brand`, `device_model`, `user_id`, `country`, `language`, `app_version`, `viewport` | Optional strings. Viewport uses width x height such as `540x960`. |
| `device_type`, `orientation` | Optional `desktop`, `mobile`, `tablet`, `other` and `horizontal` or `vertical` respectively. |

A synthetic two-card batch for positions 1 and 3 looks like this.

```json
{"slot_id":"mock-three","content_ids":"demo-a,demo-c","position":"1,3","session_id":"demo-response"}
```

Group only real impressions sharing a slot, request and context. Split other groups, clicks and playback intervals. Use a stable per-page, per-placement and per-content exposure set. Do not create a new exposure cycle on rebind, size change or transient scroll. Distinguish returning to a preserved page from a genuine new visit. A different slot showing the same game has its own attribution. Freeze IDs, request, position and timestamps before asynchronous signing. Guard stale view callbacks. Allow an intentional later click after the first navigation closes.

**One sender per instance and event.** Direct HTTP owns each event it implements. The [official JS SDK](https://github.com/TeleMiniGame/OpenAPI-JS-SDK/blob/cbf74ab884a7f3bcfd2c8283952a5166ee2058ef/src/minigame.js) sends game and lobby show/click by default. Its `onEvent` callback is observable independently of network success. With `autoReport: false` the host owns those events. `vplay` is callback-only in this revision. For host reporting, use the stopped interval's `durationMs` and matching epoch boundaries, once. Keep SDK behavior when extending an existing screen. Android SDK batching and dwell rules are SDK policies.

Acknowledge only HTTP success, JSON `code=200` and integer `data.received` equal to the number of submitted content IDs. An optional top-level `tid` can assist authorized support. A mismatch or timeout has uncertain delivery. Avoid blind retries and never block opening the game on telemetry. Record callbacks, actual dispatch, receiver acceptance and downstream attribution as separate evidence. See [verification](verification.md).
