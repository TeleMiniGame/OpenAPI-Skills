---
name: openapi-integration
description: Use when a customer integrates, upgrades, reviews or debugs TeleMiniGame / MiniGame OpenAPI V4 direct HTTP game slots, browser signing, GameFlow paging, attribution or show/click/vplay events. 适用于 MiniGame 分布式 API 客户接入、游戏位、静态 H5 直连、签名、分页、事件排障与只读验收。Exclude generic OpenAPI/Swagger tasks. Keep an existing official SDK in charge of its own placement.
---

# MiniGame OpenAPI V4 · 1.0.1

Work in the customer's language and project. Read only the relevant guides below. Resolve links from this directory. Run example commands here, or quote the absolute script path from the customer project.

## Choose the owner and scope

1. Read project rules. For review or diagnosis only, inspect and report findings without edits or initialization. For backend-only work, deliver a client and tests. Preserve the customer's layout, navigation, configuration and tests. Identify each screen, placement alias, component, environment, data source, renderer and event sender.
2. Use direct HTTP when requested. A static site can sign and call both APIs in the browser. No customer backend or SDK is required. Explain [client key visibility](references/security.md) before enabling live use. Reuse a chosen signer if compatible. For an Android SDK task use `android-sdk-integration` if available. For an existing JS SDK placement keep its loader and event ownership. Add HTTP only for separate direct placements such as `randomGames`. Ask only when an unresolved choice changes the work.
3. Follow [configuration and inventory](references/configuration.md) and the relevant platform. Missing credentials leave offline work available. Never solicit or print values. Default to synthetic data. Require explicit target and permission before live component requests, and separate permission for events. Publishing, creating slots and changing accounts need their own instructions.

| Need | Open |
|---|---|
| Signing or verification only | [Authentication and vectors](references/authentication.md) |
| Loading, rendering, changing components | [Component API](references/component-api.md) and the matching rows below |
| Real visibility, click, video or attribution | [Reporting](references/reporting.md) |
| Open, close and return | [Navigation](references/navigation.md) |
| Diagnostics or launch review | [Troubleshooting](references/troubleshooting.md) · [Verification](references/verification.md) · [Offline tools](references/offline-tools.md) |
| Target | [Web / static H5 / JS SDK](references/platforms/web.md) · [Android HTTP](references/platforms/android.md) · [iOS](references/platforms/ios.md) · [WebView](references/platforms/webview.md) · [Backend](references/platforms/backend.md) · [Flutter / React Native](references/platforms/cross-platform.md) |

| Cards | Lists | Entrances and media |
|---|---|---|
| [bigCard](references/bigCard.md) | [gameFlow](references/gameFlow.md) | [gameCenter](references/gameCenter.md) |
| [threeCards](references/threeCards.md) | [newGames](references/newGames.md) | [historyGames](references/historyGames.md) |
| [longBanner](references/longBanner.md) | [randomGames](references/randomGames.md) | [bigVideo](references/bigVideo.md) |

## Implement and verify

Bind each selected instance once. Preserve decimal IDs as strings, response order, original links and request attribution. Guard asynchronous results by binding generation. Report only qualified actions through one owner per event. Keep navigation working on telemetry failure.

Run focused offline checks and the customer's applicable tests. Return changes, per-placement evidence, failed checks, untested layers and remaining risks. Distinguish rendering, dispatch, receiver counts and confirmed attribution. A local mock proves only the tested local path.

**Examples** · “Use openapi-integration to add a 20-item gameFlow to my static site with my existing cards. Test locally.” · “只读排查 MiniGame 三联卡的签名和曝光归因，按实例给出证据。”
