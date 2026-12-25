# MiniGame.Com OpenAPI Skills

**English** · [简体中文](./README.zh-CN.md)

Use an AI Agent to add MiniGame.Com game components to an existing website or app. Check that games open correctly and that impressions and clicks are attributed to the right component. For a plan only, ask the AI Agent to review your project without editing any files.

## Choose an integration

| What you want to do | Skill directory to install | Official resources |
|---|---|---|
| Use the official SDK in an Android app | [`android-sdk-integration`](./skills/android-sdk-integration/SKILL.md) | [Android SDK, guides and demo](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK) |
| Add official components to a site built with plain HTML and JavaScript, React, Vue, Next.js or Nuxt | [`js-sdk-integration`](./skills/js-sdk-integration/SKILL.md) | [JavaScript SDK](https://github.com/TeleMiniGame/OpenAPI-JS-SDK) · [Integration guide](https://business.minigame.com/console/documents/2f8e6bf6-8e9b-49dc-8c05-5ab8352db493) |
| Integrate the MiniGame.Com Distributed API into a website, static HTML5 page, mobile app, WebView, cross-platform app or backend | [`openapi-integration`](./skills/openapi-integration/SKILL.md) | [Component API](./skills/openapi-integration/references/component-api.md) · [Static website guide](./skills/openapi-integration/references/platforms/web.md) |

Keep the existing loading and reporting logic for components that already use an SDK. Load each component only once per placement, and make sure only one source reports each event type for that placement. For example, you can keep using the JS SDK for the large card on your homepage. Since the JS SDK does not support `randomGames`, use the Distributed API to add random games elsewhere on the page.

## Install and update

Download the repository or clone it.

```sh
git clone https://github.com/TeleMiniGame/OpenAPI-Skills.git
```

1. Open your project in your editor or IDE. Under `skills/`, select the skill you want and install its **entire directory** so your AI Agent can access its scripts, examples and guides. You can also ask the AI Agent to read that directory’s `SKILL.md` directly and follow its relative links.
2. Specify the page, placement, component and actions you authorize. You don’t need to provide merchant credentials to request a plan.
3. Before updating, compare the new version with your local customizations. Update the entire skill directory, then check any examples or SDK files you’ve already copied into your app separately.

## Prompts you can copy

**Android SDK**

> Use `android-sdk-integration` to check how to add a `bigCard` below the recommendations list on my app’s home screen. Identify the app module, dependencies and where to initialize the SDK. Propose the smallest change and wait for my approval before editing any code.

**JavaScript SDK**

> Use `js-sdk-integration` to add a single `bigCard` below the recommendations on my homepage. Open the game in a popup when someone clicks the card. Keep the existing navigation and analytics. On desktop and mobile, use simulated data to verify that the card appears, the popup closes and impressions and clicks are attributed to the card.

**Distributed API**

> Use `openapi-integration` to add `gameFlow` to my static site with 20 games per page. Keep the existing card design and sign requests directly in the browser. Use only simulated data to verify pagination, game launch, back navigation and event deduplication.

## Component and platform guides

| Component | Purpose | Android SDK | JS SDK | Distributed API |
|---|---|---|---|---|
| `bigCard` | Large card | [Android](./skills/android-sdk-integration/references/bigCard.md) | [JS](./skills/js-sdk-integration/references/bigCard.md) | [Distributed API](./skills/openapi-integration/references/bigCard.md) |
| `bigVideo` | Video card | [Android](./skills/android-sdk-integration/references/bigVideo.md) | [JS](./skills/js-sdk-integration/references/bigVideo.md) | [Distributed API](./skills/openapi-integration/references/bigVideo.md) |
| `threeCards` | Three-card layout | [Android](./skills/android-sdk-integration/references/threeCards.md) | [JS](./skills/js-sdk-integration/references/threeCards.md) | [Distributed API](./skills/openapi-integration/references/threeCards.md) |
| `longBanner` | Long banner | [Android](./skills/android-sdk-integration/references/longBanner.md) | [JS](./skills/js-sdk-integration/references/longBanner.md) | [Distributed API](./skills/openapi-integration/references/longBanner.md) |
| `gameCenter` | Game lobby entry | [Android](./skills/android-sdk-integration/references/gameCenter.md) | [JS](./skills/js-sdk-integration/references/gameCenter.md) | [Distributed API](./skills/openapi-integration/references/gameCenter.md) |
| `gameFlow` | Paginated game library | [Android](./skills/android-sdk-integration/references/gameFlow.md) | [JS](./skills/js-sdk-integration/references/gameFlow.md) | [Distributed API](./skills/openapi-integration/references/gameFlow.md) |
| `newGames` | New games list | [Android](./skills/android-sdk-integration/references/newGames.md) | [JS](./skills/js-sdk-integration/references/newGames.md) | [Distributed API](./skills/openapi-integration/references/newGames.md) |
| `historyGames` | Recently played | [Android](./skills/android-sdk-integration/references/historyGames.md) | [JS](./skills/js-sdk-integration/references/historyGames.md) | [Distributed API](./skills/openapi-integration/references/historyGames.md) |
| `randomGames` | Random games | [Android](./skills/android-sdk-integration/references/randomGames.md) | Not supported. Use the Distributed API | [Distributed API](./skills/openapi-integration/references/randomGames.md) |

**Distributed API platform guides** · [Web and static HTML5](./skills/openapi-integration/references/platforms/web.md) · [Android](./skills/openapi-integration/references/platforms/android.md) · [iOS](./skills/openapi-integration/references/platforms/ios.md) · [WebView](./skills/openapi-integration/references/platforms/webview.md) · [Flutter and React Native](./skills/openapi-integration/references/platforms/cross-platform.md) · [Backend](./skills/openapi-integration/references/platforms/backend.md)

## Configuration and verification

In the [Partner console](https://business.minigame.com/), verify the merchant, environment and component ID for each placement. Keep the merchant ID as a string. If the same component appears in multiple places, assign a different component ID to each placement. Obtain separate authorization for live data requests and event reporting.

Store private configuration files outside the public web root. Keep real configuration values out of chat, Git, logs and URLs.

- **Android SDK** · Set `environment` to the target environment. Check the SDK version, app build variant and lifecycle handling. Building an AAR requires the corresponding JDK and Android SDK. [Setup and builds](./skills/android-sdk-integration/references/prepare.md) · [Private configuration](./skills/android-sdk-integration/references/configuration.md) · [Blank template](./skills/android-sdk-integration/assets/minigame.env.sample) · [Initialization](./skills/android-sdk-integration/references/host.md) · [Layout and lifecycle](./skills/android-sdk-integration/references/layout.md) · [Verification](./skills/android-sdk-integration/references/verification.md)
- **JavaScript SDK** · In Partner, select the same Game Center site under Web Embed. Verify the domain and ads.txt, confirm the permanent lobby entry, acknowledge the requirements and contact your representative. Publish the site before going live. Games can open in a popup, on a same-origin landing page or inline. The SDK automatically reports `show` and `click` by default. Don’t send these events again in `onEvent`. [Version checks](./skills/js-sdk-integration/references/prepare.md) · [Configuration](./skills/js-sdk-integration/references/configuration.md) · [Blank template](./skills/js-sdk-integration/assets/minigame.env.sample) · [Frameworks](./skills/js-sdk-integration/references/host.md) · [Layout](./skills/js-sdk-integration/references/layout.md) · [Launch and return](./skills/js-sdk-integration/references/launch.md) · [Reporting](./skills/js-sdk-integration/references/reporting.md) · [Verification](./skills/js-sdk-integration/references/verification.md) · [Troubleshooting](./skills/js-sdk-integration/references/troubleshooting.md)
- **Distributed API** · Explicitly select the `test` or `prod` environment. Verify how your integration signs requests, retrieves component data, opens games and reports events. [Configuration guide](./skills/openapi-integration/references/configuration.md) · [Configuration template](./skills/openapi-integration/assets/minigame.env.sample) · [Request signing](./skills/openapi-integration/references/authentication.md) · [Security guidelines](./skills/openapi-integration/references/security.md) · [Opening games and returning](./skills/openapi-integration/references/navigation.md) · [Event reporting](./skills/openapi-integration/references/reporting.md) · [Integration checklist](./skills/openapi-integration/references/verification.md) · [Common issues](./skills/openapi-integration/references/troubleshooting.md)

Before launch, test on your website or target device. Check that game components display correctly and that users can open a game, close it and return to the previous page or screen. Confirm that impressions, clicks and other events are reported and recorded correctly.
