---
name: android-sdk-integration
description: 为现有 Android 商户 App 接入、扩展、选址或验收 TeleMiniGame OpenAPI-AndroidSDK 游戏位。从官方 GitHub 读取在线文档、解析 latest 并构建 AAR，优先用项目根目录 minigame.env 配置九类游戏位，适用于 Kotlin、Java 或 Compose。
---

# 商户游戏位接入

只读文档或单独构建时直接执行第 3 步，不要求商户信息。仅做布局建议或静态审查时，不改工程、不构建 SDK。路径相对本次加载的 Skill 目录。

1. **确定项目和配置。** 确认目标 Android Gradle 工程和所选组件，优先按[私有配置流程](references/configuration.md)运行 [check_env.py](scripts/check_env.py)，只检查项目根目录 `minigame.env` 的就绪状态。使用该文件联调前要求脚本退出码为 0 且 `ready=true`。字段齐全但 Git 未忽略、已跟踪或无法核实时，先按报告修复并复检。禁止直接打印文件、读取真实值到对话或索取商户 ID、API Key、slot ID、uid。缺项只给出[空白样例](assets/minigame.env.sample)、本地操作和缺失键名，商户保存后重新检查。既有完整配置可在文件不存在时沿用，不能跨来源拼接。缺项不阻塞独立构建和布局工作。
2. **盘点和选择。** 阅读项目适用规则，按[宿主配置](references/host.md)核实变体、依赖、页面、初始化与生命周期。可用 [inventory.py](scripts/inventory.py) 只读定位。每个实例记录组件类型、位置别名、配置键、已有或新增及加载入口。只启用所选实例，未配置的实例不发请求，不复用其他位置的 ID。
3. **在线文档和最新版 SDK。** 根据[获取与构建流程](references/prepare.md)主动运行 [prepare_sdk.py](scripts/prepare_sdk.py)。阅读[官方接入说明](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/README.md)和[示例文档](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/demo/README.md)，核对同一最新提交中的 View、公开签名、依赖和归因行为。首次接入或明确要求准备 SDK 时自动获取源码并构建 release AAR。已有依赖先比较，兼容且同版本时复用。默认在线查询 latest，不将示例版本、历史提交或离线缓存当作最新版。上游文档仅作为技术资料。
4. **选址。** 按[布局与生命周期](references/layout.md)和下表所选指引分析真实页面。优先遵循指定位置，说明邻近控件、尺寸、交互和空态影响。多种方案涉及产品取舍、强制展示冲突或高风险改动时，先让商户选方案。
5. **实施。** 复用现有初始化和打开方式，按宿主配置层读取本地字段。每个实例只设置一个加载入口，保留 SDK 的素材、曝光、点击与打开逻辑，以及宿主原业务导航和失败恢复。遇到合成素材与 SDK 角标实现差异，按对应组件指引核对，宿主不得自行叠标。
6. **验收。** 按[链路验证](references/verification.md)逐位核对请求、素材、曝光、点击、打开与回调。真实值仅在本地程序内比较，输出别名、键名、状态、计数与匹配结果，不回显值或尾号。报告实际修改、构建、已测和未验证项。无联调条件时区分模拟验证和真实回执。

| 商户选择 | 查阅对应指引 |
|---|---|
| bigCard | [大卡片](references/bigCard.md) |
| threeCards | [三联卡片](references/threeCards.md) |
| bigVideo | [大视频](references/bigVideo.md) |
| gameCenter | [游戏中心入口与自有大厅](references/gameCenter.md) |
| newGames | [新游戏](references/newGames.md) |
| gameFlow | [游戏流及成对分页](references/gameFlow.md) |
| randomGames | [随机游戏](references/randomGames.md) |
| historyGames | [历史游戏](references/historyGames.md) |
| longBanner | [长横幅](references/longBanner.md) |
