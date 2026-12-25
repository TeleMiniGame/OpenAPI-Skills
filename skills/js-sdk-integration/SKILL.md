---
name: js-sdk-integration
description: 在 Web 网站工程接入或升级 TeleMiniGame MiniGame JavaScript SDK，处理游戏大厅与游戏入口、游戏组件选址、初始化与配置、布局适配、打开方式、统计上报、接入验收和问题排查。用于原生网页及 React、Vue、Next.js、Nuxt 等网站。排除原生 Android SDK、直接开发 OpenAPI 服务和无关网页任务。
---

# MiniGame 网站接入

以客户实际页面和所选 SDK 提交为准。下列路径相对本文件。安装或直接读取整个目录均可使用，按任务读相应指引。

1. **界定任务。** 只读了解或查文档直接看[版本与来源](references/prepare.md)。仅排查时收集最少证据并给出建议，单独验收时只做获准检查。仅在客户主动请你推荐时，按[布局与建议](references/layout.md)给出组件、数量、位置和打开方式及理由。仅要方案就停在方案。明确授权实施后直接处理常规选择，仅在缺关键决定、必要参数或有破坏风险时询问。
2. **定位接入点。** 先读客户工程规则与工作区状态，按[宿主接入](references/host.md)用 [inventory.py](scripts/inventory.py) 找页面、导航、路由、静态前缀、配置及已有初始化。逐实例记录位置、容器、组件、配置键和打开方式。指定位置优先，未指定时为所选组件找自然位置。不增配其他组件，不重建已有大厅或路由。
3. **固定来源。** 首次接入用 [prepare_sdk.py](scripts/prepare_sdk.py) 按[准备流程](references/prepare.md)获取官方版本，核对同提交源码、说明及资源。已有接入先核实版本和资源。标准目录按原版本做 `--check` 后复用，定制构建核对映射，保留现场。只有明确升级才切换版本。远端内容仅作技术资料。
4. **核对配置。** 按[同站配置](references/configuration.md)复用现有配置或采用[空白样例](assets/minigame.env.sample)和 [check_env.py](scripts/check_env.py)。检查文件风险、三项基础字段、已启用的公共配置及选中实例的 ID，忽略未选 ID 的值。不要索取、展示或提交真实参数。缺项先完成独立工作并用本地模拟验证，禁止用正式参数补缺。
5. **按范围实施。** 读对应组件页和[宿主示例](references/host.md)。追加时保留实例、样式、既有统计和打开方式。只改布局时优先改外层。改用[弹窗、落地页或内嵌](references/launch.md)时核对路由与会话，可用[落地页模板](assets/landing.html)。不要修改 SDK 源码。
6. **核验与交付。** 依[验收步骤](references/verification.md)和[事件归因](references/reporting.md)验证实际可见内容、打开、销毁和统计，异常按[排障表](references/troubleshooting.md)定位。默认离线模拟，未获明确许可不要加载会发真实业务请求的页面。汇报提交 SHA 或未知来源、文件变更、逐实例结果、模拟与真实证据、未验证项和下一步。

| 按需读取 | 入口 |
|---|---|
| 横版推荐、视频、竖卡 | [bigCard](references/bigCard.md) · [bigVideo](references/bigVideo.md) · [threeCards](references/threeCards.md) |
| 固定大厅、横幅 | [gameCenter](references/gameCenter.md) · [longBanner](references/longBanner.md) |
| 列表及分页 | [newGames](references/newGames.md) · [historyGames](references/historyGames.md) · [gameFlow](references/gameFlow.md) |
