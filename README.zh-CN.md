# MiniGame.Com OpenAPI Skills

[English](./README.md) · **简体中文**

使用 AI Agent 在现有网站或应用中接入 MiniGame.Com 游戏组件，验证游戏能否正常打开，以及曝光和点击是否归因到对应组件。你也可以先让 AI Agent 检查项目，只给出接入方案。

## 选择接入方式

| 你的需求 | 选择完整的 Skill 目录 | 官方资料 |
|---|---|---|
| 在 Android 应用里使用官方 SDK | [`android-sdk-integration`](./skills/android-sdk-integration/SKILL.md) | [Android SDK、文档与示例](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK) |
| 在原生网页、React、Vue、Next.js 或 Nuxt 中使用官方组件 | [`js-sdk-integration`](./skills/js-sdk-integration/SKILL.md) | [JavaScript SDK](https://github.com/TeleMiniGame/OpenAPI-JS-SDK) · [客户接入文档](https://business.minigame.com/console/documents/2f8e6bf6-8e9b-49dc-8c05-5ab8352db493) |
| 在 Web、静态 H5、移动端、WebView、跨平台应用或后端接入 MiniGame.Com 分布式 API | [`openapi-integration`](./skills/openapi-integration/SKILL.md) | [组件 API](./skills/openapi-integration/references/component-api.md) · [静态网站接入](./skills/openapi-integration/references/platforms/web.md) |

已通过 SDK 接入的组件继续沿用原有的加载和上报逻辑。同一位置不要重复加载组件，每类事件只由一方上报。例如，首页大卡片可以继续使用 JS SDK。由于 JS SDK 不支持 `randomGames`，可在另一位置通过分布式 API 接入随机游戏组件。

## 安装与更新

下载仓库，或运行以下命令。

```sh
git clone https://github.com/TeleMiniGame/OpenAPI-Skills.git
```

1. 在开发工具中打开项目，为 AI Agent 安装 `skills/` 下选中的**完整目录**，保留脚本、示例和指引。也可以让 AI Agent 直接读取该目录的 `SKILL.md`，按相对路径查阅资料。
2. 说明页面、位置、组件和允许的操作。只需方案时，无需提供商户参数。
3. 更新前先比对本地定制，再从新版本整体更新所选目录。已复制到应用中的示例和 SDK 需单独核对。

## 可直接复制的提示词

**Android SDK**

> 请用 `android-sdk-integration` 检查如何在首页推荐列表下方接入 `bigCard`。确认应用模块、依赖和初始化位置，给出最小改动方案，等我确认后再改代码。

**JavaScript SDK**

> 请用 `js-sdk-integration` 只在首页推荐区下方接入一个 `bigCard`，点击后用弹窗打开游戏。保留导航和现有统计，用模拟数据验证桌面和移动端的展示、关闭与曝光点击归因。

**分布式 API**

> 请用 `openapi-integration` 在静态网站接入 `gameFlow`，每页 20 款，沿用现有卡片样式。由浏览器直接签名，只用模拟数据验证翻页、打开、返回和事件去重。

## 组件与平台指引

| 组件 | 用途 | Android SDK | JS SDK | 分布式 API |
|---|---|---|---|---|
| `bigCard` | 大卡片 | [Android](./skills/android-sdk-integration/references/bigCard.md) | [JS](./skills/js-sdk-integration/references/bigCard.md) | [分布式 API](./skills/openapi-integration/references/bigCard.md) |
| `bigVideo` | 视频卡片 | [Android](./skills/android-sdk-integration/references/bigVideo.md) | [JS](./skills/js-sdk-integration/references/bigVideo.md) | [分布式 API](./skills/openapi-integration/references/bigVideo.md) |
| `threeCards` | 三联卡片 | [Android](./skills/android-sdk-integration/references/threeCards.md) | [JS](./skills/js-sdk-integration/references/threeCards.md) | [分布式 API](./skills/openapi-integration/references/threeCards.md) |
| `longBanner` | 长横幅 | [Android](./skills/android-sdk-integration/references/longBanner.md) | [JS](./skills/js-sdk-integration/references/longBanner.md) | [分布式 API](./skills/openapi-integration/references/longBanner.md) |
| `gameCenter` | 游戏大厅入口 | [Android](./skills/android-sdk-integration/references/gameCenter.md) | [JS](./skills/js-sdk-integration/references/gameCenter.md) | [分布式 API](./skills/openapi-integration/references/gameCenter.md) |
| `gameFlow` | 分页游戏库 | [Android](./skills/android-sdk-integration/references/gameFlow.md) | [JS](./skills/js-sdk-integration/references/gameFlow.md) | [分布式 API](./skills/openapi-integration/references/gameFlow.md) |
| `newGames` | 新游列表 | [Android](./skills/android-sdk-integration/references/newGames.md) | [JS](./skills/js-sdk-integration/references/newGames.md) | [分布式 API](./skills/openapi-integration/references/newGames.md) |
| `historyGames` | 最近玩过 | [Android](./skills/android-sdk-integration/references/historyGames.md) | [JS](./skills/js-sdk-integration/references/historyGames.md) | [分布式 API](./skills/openapi-integration/references/historyGames.md) |
| `randomGames` | 随机游戏 | [Android](./skills/android-sdk-integration/references/randomGames.md) | 不支持，请使用分布式 API | [分布式 API](./skills/openapi-integration/references/randomGames.md) |

**分布式 API 平台指引** · [Web 与静态 H5](./skills/openapi-integration/references/platforms/web.md) · [Android](./skills/openapi-integration/references/platforms/android.md) · [iOS](./skills/openapi-integration/references/platforms/ios.md) · [WebView](./skills/openapi-integration/references/platforms/webview.md) · [Flutter 与 React Native](./skills/openapi-integration/references/platforms/cross-platform.md) · [后端](./skills/openapi-integration/references/platforms/backend.md)

## 配置与验收

在 [Partner 平台](https://business.minigame.com/) 核对商户、环境和各位置的组件 ID。商户 ID 保留为字符串。同一组件在多个位置展示时，请为每个位置配置不同的组件 ID。真实取数和上报需分别确认授权。

请将私有配置文件保存在公开静态目录之外，不要将真实参数写入对话、Git、日志或 URL。

- **Android SDK** · 用 `environment` 选择环境，核对 SDK 版本、应用变体和生命周期。构建 AAR 需要对应的 JDK 和 Android SDK。[获取与构建](./skills/android-sdk-integration/references/prepare.md) · [私有配置](./skills/android-sdk-integration/references/configuration.md) · [空白模板](./skills/android-sdk-integration/assets/minigame.env.sample) · [初始化](./skills/android-sdk-integration/references/host.md) · [布局与生命周期](./skills/android-sdk-integration/references/layout.md) · [验收](./skills/android-sdk-integration/references/verification.md)
- **JavaScript SDK** · 在 Partner「WEB 内嵌」选择同一游戏中心站点，完成域名与 ads.txt 校验，确认固定大厅入口，知悉要求并联系商务，上线前完成站点发布。可选择弹窗、同源落地页或页内嵌入。默认自动上报 `show` 和 `click`，勿在 `onEvent` 中重复发送。[版本核验](./skills/js-sdk-integration/references/prepare.md) · [配置](./skills/js-sdk-integration/references/configuration.md) · [空白模板](./skills/js-sdk-integration/assets/minigame.env.sample) · [框架接入](./skills/js-sdk-integration/references/host.md) · [布局](./skills/js-sdk-integration/references/layout.md) · [打开与返回](./skills/js-sdk-integration/references/launch.md) · [上报](./skills/js-sdk-integration/references/reporting.md) · [验收](./skills/js-sdk-integration/references/verification.md) · [排障](./skills/js-sdk-integration/references/troubleshooting.md)
- **分布式 API** · 明确选择 `test` 或 `prod` 环境，确认接口签名、组件数据获取、游戏打开方式及事件上报逻辑。[配置说明](./skills/openapi-integration/references/configuration.md) · [配置模板](./skills/openapi-integration/assets/minigame.env.sample) · [接口签名](./skills/openapi-integration/references/authentication.md) · [安全说明](./skills/openapi-integration/references/security.md) · [游戏打开与返回](./skills/openapi-integration/references/navigation.md) · [事件上报](./skills/openapi-integration/references/reporting.md) · [接入验收](./skills/openapi-integration/references/verification.md) · [常见问题](./skills/openapi-integration/references/troubleshooting.md)

上线前，请在实际网站或设备上确认游戏组件能够正常展示，游戏能够正常打开、关闭和返回，并检查曝光、点击等统计数据是否正确上报及记录。
