# V4 component transport

Use one HTTPS **GET** to `/openapi/v4/game/slot` for the selected placement. Choose an explicit matching pair before signing.

| Environment | Component origin | Event origin |
|---|---|---|
| `test` | https://openapi-sandbox.minigame.ai | https://stats-sandbox.minigame.com |
| `prod` | https://openapi.minigame.ai | https://stats.minigame.com |

Use the [three authentication headers](authentication.md). The slot selects the component. Send no client-invented type, sort, count, credential or merchant query field.

| Query | Contract |
|---|---|
| `slot_id` | Required nonempty string belonging to the selected site, merchant and component. |
| `user_id`, `device_id`, `device_brand`, `device_model` | Optional strings. Use only approved host context. |
| `language`, `country` | Optional locale or market strings such as `en` and `US`. Preferences may affect results. |
| `categories`, `orientation` | Optional comma-delimited category text where supported, or `vertical` / `horizontal` orientation filter. |
| `page`, `page_size`, `request_id` | [gameFlow](gameFlow.md) only for paging. Page and size are positive integers. First page starts at 1. Omit paging for other slots. New, random and history accept only omitted page or 1. |
| `app_ids` | Only [historyGames](historyGames.md). One original comma-separated string. |

## Decode before replacing the current view

Enforce a bounded timeout. Cancel stale reads when the binding changes. Disable redirects, ambient credentials and shared caching of personalized requests. Check transport, HTTP success and JSON object with integer `code=200` separately. A 200 HTTP response can carry an error. The envelope also carries `message` and response `ts`. Check the shape of `data` before mutating the view.

- Keep `request_id` as opaque text with each result. The current JS SDK also recognizes `requestId`. Expect nonnegative integer `total` and an `items` array. For lists without paging, total tracks returned games including available spares. An empty successful list can be valid. Handle [gameCenter](gameCenter.md) by its URL and [historyGames](historyGames.md) by both entrance URLs.
- An item has string `id` (game), complete `link` and `detail`. Preserve names, array order and unknown extensions. Read available `name`, `categories` (array), `description`, `how_to_play`, `orientation`, `icon` (string or object with `url`), `small_icon`, `big_icon`, `banner`, `flash`, `video` and `m_icon` defensively. Some customized responses omit detail fields. Use the component's permitted fallback when material is absent or fails. Preserve the returned link and all media query parameters verbatim.
- `data.m_icon_mode=composited` means the applicable images already contain the badge. Never overlay those images again. For video playback use the [video exception](bigVideo.md). `overlay` alone does not instruct every list to draw badges. Follow the [long banner](longBanner.md) rule for that placement. Never manufacture a watermark URL.
- Separate a valid empty state from a malformed response or outage. Keep prior content only in the same valid scope. Provide a bounded user retry. Avoid treating stale placeholders as new impressions. See [errors](troubleshooting.md).

### Select the renderer

[bigCard](bigCard.md), [threeCards](threeCards.md), [bigVideo](bigVideo.md) and [longBanner](longBanner.md) have primary/backup semantics. [newGames](newGames.md) and [randomGames](randomGames.md) return single lists. [gameFlow](gameFlow.md) carries the only page session. Use [reporting](reporting.md) after actual display and [navigation](navigation.md) for approved targets.
