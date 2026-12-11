# TeleMiniGame OpenAPI Skills

**English** · [简体中文](./README.zh-CN.md)

Use the `android-sdk-integration` skill to add TeleMiniGame game slots to an existing Android app. It guides you through displaying a component, opening the selected game, and verifying impression and click events.

[Open the Android SDK integration skill](./skills/android-sdk-integration/SKILL.md) · [Official Android SDK, integration guides, and demo](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK)

## Use the skill in your Android project

1. Download this repository or clone it with the command below.
2. Open your Android project and ask your coding assistant to read `skills/android-sdk-integration/SKILL.md` from this repository. If your tool supports installing local skills, select the entire `skills/android-sdk-integration/` directory to include the scripts and component guides.
3. Tell the assistant which component you want, which screen it belongs on, and where to place it. You can ask it to inspect the project and propose changes before editing any code.

```sh
git clone https://github.com/TeleMiniGame/OpenAPI-Skills.git
```

For example, to add your first large card:

> Use `android-sdk-integration` to inspect my Android project. I want a `bigCard` below the recommendations list on the home screen. Identify the app module, SDK initialization point, dependencies, and required settings. Propose the smallest change and wait for my approval before editing.

## Supported components

| Component | Integration guide (Chinese) |
|---|---|
| `bigCard` | [Large card](./skills/android-sdk-integration/references/bigCard.md) |
| `bigVideo` | [Video card](./skills/android-sdk-integration/references/bigVideo.md) |
| `threeCards` | [Three-card layout](./skills/android-sdk-integration/references/threeCards.md) |
| `gameCenter` | [Game center entry and in-app WebView lobby](./skills/android-sdk-integration/references/gameCenter.md) |
| `newGames` | [New games](./skills/android-sdk-integration/references/newGames.md) |
| `randomGames` | [Random games](./skills/android-sdk-integration/references/randomGames.md) |
| `historyGames` | [Recently played games and the My Games entry](./skills/android-sdk-integration/references/historyGames.md) |
| `longBanner` | [Long banner](./skills/android-sdk-integration/references/longBanner.md) |
| `gameFlow` | [Game library with a single or paired grid](./skills/android-sdk-integration/references/gameFlow.md) |

## Get the SDK and its integration guides

The skill fetches source code from the official Android SDK repository. Each online run resolves the SDK commit and provides the English guide, Chinese guide, and demo README from that revision. If an older revision lacks a guide in either language, the script identifies the repository README from the same commit as a fallback.

To read the guides before configuring a merchant account, install Python 3.9 or later and Git, then run this command from the repository root:

```sh
python skills/android-sdk-integration/scripts/prepare_sdk.py --guide-only --components bigCard
```

To build the AAR, you also need the JDK and Android SDK required by that SDK revision. See the [build, cache, and offline instructions](./skills/android-sdk-integration/references/prepare.md).

## Configure your merchant account and game slots

Get your merchant ID and API key from the [partner platform](https://business.minigame.com/). Create a slot of the corresponding type for each component you plan to use. Testing and production use the same merchant credentials and slot IDs. Set the SDK’s `environment` to select the endpoint environment.

Follow the [private configuration guide](./skills/android-sdk-integration/references/configuration.md) to store these values locally in your Android project. Start with the [blank configuration template](./skills/android-sdk-integration/assets/minigame.env.sample). Keep your API key out of Git, chats, and shared logs.

## Verify your integration

Build the target app variant. On a test device or in an isolated environment, confirm that the component loads, tapping a game opens that game, and the test receiver attributes impressions and clicks to the correct slot. Record which checks passed at build time, on the device, and at the event receiver.

[Host dependencies and initialization](./skills/android-sdk-integration/references/host.md) · [Layout and lifecycle](./skills/android-sdk-integration/references/layout.md) · [Verification and troubleshooting](./skills/android-sdk-integration/references/verification.md)
