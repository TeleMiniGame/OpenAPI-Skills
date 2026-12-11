# TeleMiniGame OpenAPI Skills

[English](./README.md) · **简体中文**

本仓库提供 TeleMiniGame 的开发者接入 Skills。Android 渠道开发者可以使用 `android-sdk-integration`，在现有 App 中接入分布式游戏位 SDK，并验证组件展示、游戏打开和事件上报。

[打开 Android SDK 接入 Skill](./skills/android-sdk-integration/SKILL.md) · [查看官方 Android SDK、接入文档与 demo](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK)

## 在现有 Android 项目中使用

1. 将本仓库下载到本地，或使用下方命令克隆仓库。
2. 在开发工具中打开你的 Android 项目，让编程助手读取本仓库的 `skills/android-sdk-integration/SKILL.md`。工具支持安装本地 Skill 时，选择完整的 `skills/android-sdk-integration/` 目录，以便同时使用其中的脚本和组件指引。
3. 告诉助手目标页面、组件类型和期望位置。可以先让它检查项目并给出方案，再决定是否修改代码。

```sh
git clone https://github.com/TeleMiniGame/OpenAPI-Skills.git
```

例如，首次接入一个大卡片时，可以这样描述需求：

> 请使用 `android-sdk-integration` 检查当前 Android 项目。我希望在首页推荐列表下方接入一个 `bigCard`。请先确认应用模块、SDK 初始化位置、依赖和所需配置，给出最小接入方案，等我确认后再修改代码。

## 支持的组件

| 组件 | 接入指引 |
|---|---|
| `bigCard` | [大卡片](./skills/android-sdk-integration/references/bigCard.md) |
| `bigVideo` | [视频卡片](./skills/android-sdk-integration/references/bigVideo.md) |
| `threeCards` | [三联卡片](./skills/android-sdk-integration/references/threeCards.md) |
| `gameCenter` | [游戏中心入口与宿主 WebView 大厅](./skills/android-sdk-integration/references/gameCenter.md) |
| `newGames` | [新游](./skills/android-sdk-integration/references/newGames.md) |
| `randomGames` | [随机游戏](./skills/android-sdk-integration/references/randomGames.md) |
| `historyGames` | [历史游戏与 My Games 入口](./skills/android-sdk-integration/references/historyGames.md) |
| `longBanner` | [长横幅](./skills/android-sdk-integration/references/longBanner.md) |
| `gameFlow` | [游戏库组件，支持单网格和双网格](./skills/android-sdk-integration/references/gameFlow.md) |

## 获取 SDK 与正式接入文档

Skill 从官方 Android SDK 仓库获取源码。每次在线运行时，脚本会确定本次使用的 SDK 提交，并提供该提交中的正式中文接入文档、英文接入文档和 demo README。若旧提交缺少某一语种的正式文档，脚本会标明并提供同一提交的仓库 README。

只想先看文档时，无需填写商户参数。安装 Python 3.9 或更高版本及 Git 后，在本仓库根目录运行：

```sh
python skills/android-sdk-integration/scripts/prepare_sdk.py --guide-only --components bigCard
```

需要构建 AAR 时，还需准备 SDK 对应的 JDK 和 Android SDK。构建、缓存及离线使用方式见[获取与构建指引](./skills/android-sdk-integration/references/prepare.md)。

## 配置商户参数与游戏位

从 [partner 平台](https://business.minigame.com/) 获取商户 ID 和 API Key，并为要接入的组件创建对应类型的游戏位。测试与生产使用同一套商户参数和游戏位 ID，通过 SDK 的 `environment` 选择请求环境。

首次接入时，按[私有配置指引](./skills/android-sdk-integration/references/configuration.md)将参数保存在 Android 项目本地。仓库提供[空白配置模板](./skills/android-sdk-integration/assets/minigame.env.sample)。请勿将真实 API Key 提交到 Git、粘贴到对话或写入共享日志。

## 验证接入结果

先在目标构建变体中确认 SDK 能编译，再在测试设备或隔离环境中检查组件能否加载、点击是否打开对应游戏，以及测试接收端收到的曝光和点击是否归属于正确的游戏位。报告中分别注明已编译、已在设备上验证和已收到事件的项目。

[宿主依赖与初始化](./skills/android-sdk-integration/references/host.md) · [布局与生命周期](./skills/android-sdk-integration/references/layout.md) · [接入验收与排障](./skills/android-sdk-integration/references/verification.md)
