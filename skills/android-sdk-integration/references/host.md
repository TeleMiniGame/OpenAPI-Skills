# 工程盘点与 SDK 配置

从商户仓库根目录确认构建入口。可用 Python 3 执行 `python "<Skill目录>/scripts/inventory.py" "<商户项目目录>"`。输出仅含候选位置与命中的 API 名，需人工或 Agent 阅读关联代码。没有 Python 时直接用项目搜索。包含构建产物、动态生成代码、外部 Gradle 插件、别名封装或多个工程时，补查真实的编译输入。

| 找到什么 | 怎样决定改动 |
|---|---|
| settings、catalog、构建插件、应用与 feature 模块、变体 | 从实际启动变体反查 Application 与目标页面，确认依赖的可见性，留意 convention plugin 和 flavor 的覆盖。 |
| AAR、project 依赖、封装层及 SDK 的现有调用 | 检查最终 runtimeClasspath、AAR 来源和签名。只选一条引入路径；不要同时打包源码模块及 AAR。 |
| 启动、用户身份就绪、隐私同意与环境选择点 | 找到真正生效的一处初始化，包括 DI、Startup Provider 或已有封装，保留现有会话、用户切换及打开模式。 |
| 组件实例及父容器、XML 属性、绑定代码、业务跳转 | 记录每个实例的布局与加载所有者，校验重复绑定、遮挡或重复导航。新位置与旧位置分别配置。 |
| 网络栈、合并清单、视频播放器、WebView、广告及统计 SDK | 查看版本冲突、同名类/资源、导航拦截与现有点击统计。仅在有证据时更改依赖或业务行为。 |

## 引入及变体检查

从本次实际解析的 [SDK 构建文件](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/build.gradle.kts) 和 [版本目录](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/gradle/libs.versions.toml) 确认 JDK、compileSdk、minSdk 和依赖要求。先跑目标变体的 AAR metadata 检查和 Manifest 合并。需要变更 minSdk 或全局升级时先说明影响。

- 按[自动准备 SDK](prepare.md)核对最新版和实际宿主版本。保留已有接入方式，检查新版本差异。缺少 SDK 时自动获取并构建，只在实际消费模块登记一次依赖。
- 本地 AAR 不带 Maven 传递依赖。根据当前构建声明和[官方说明](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/README.md)核对 AndroidX、Material、OkHttp、Gson、Browser、Coil、Media3 等实际依赖及兼容性。不要引入 demo 专属依赖。
- 用项目 Wrapper 运行实际变体的 `:<module>:dependencies --configuration <variant>RuntimeClasspath`；有版本差异时运行 `dependencyInsight`。再构建对应 APK。检查合并清单中的 INTERNET、ACCESS_NETWORK_STATE、SDK WebActivity、Custom Tabs 查询与服务；库已有条目时无需重复声明。

## 初始化、挂载与版本差异

按照[项目私有配置](configuration.md)优先使用工程根目录 minigame.env，通过宿主本地配置层读取。禁止在聊天里传递、回显或打印真实值。客户端最终会持有配置，构建注入不能使 APK 内的值保密。联调使用 DEV。AUTO 取 SDK 自身 BuildConfig 的构建类型，使用 release AAR 的 debug 宿主也要显式选择 DEV。

`GameSlotConfig.uid` 必填，SDK 直接将传入值用作请求的 `user_id`。接入时自行从宿主代码找到既有初始化或账户／访客身份提供方，遵循其就绪与切换时机。无账户且无访客标识的匿名宿主可首次生成随机 UUID 并保存在 App 私有存储，后续启动复用。不要用空串、商户 ID 或每次启动新生成的值代替用户标识。不要把 uid、测试 uid 或其来源列入向商户提问的清单。

```kotlin
// 放在宿主现有的初始化所有者中，变量来自该宿主。
// configuredEnvironment 是宿主配置层提供的 UNITE_ENVIRONMENT 原值（String?）。
val environment = when (configuredEnvironment?.trim()) {
    null, "", "DEV" -> GameSlotSdk.Environment.DEV
    "PROD" -> GameSlotSdk.Environment.PROD
    else -> error("UNITE_ENVIRONMENT 仅支持 DEV 或 PROD")
}
GameSlotSdk.init(
    applicationContext,
    GameSlotSdk.GameSlotConfig(
        clientId = clientId,
        secretKey = apiKey,
        uid = currentUserId,
        environment = environment
    )
)
```

包名与 versionName 可由 SDK 推导。初始化应早于 XML View attach 或代码 loadSlot；身份异步就绪时延后挂载或改用显式加载。普通 `init` 的进程初始打开模式是 WEB_VIEW；`initForNewIntegration` 切换默认值到 Custom Tabs。增量接入时保留既有策略和配置；新需求涉及切换容器时说明对历史存储和回调的影响。仅当业务已有语言/地区选择时按需调用 `setLanguage` / `setCountry`。

View 公开类型在 `com.unite.sdk.view`。主线程创建与绑定。单实例选 XML `app:slotId`（命名空间 res-auto）或在初始化完成后调用 `view.loadSlot(slotId)`。需要观测首次回调时优先在显式加载前注册 `com.unite.sdk.slot.SlotListener`。Java 宿主从实际 AAR 检查 Kotlin object 的 INSTANCE、构造参数与 interface 的 JVM 方法；不要把 Kotlin 默认参数、具名参数或接口默认实现直接翻译为 Java。无需为单个 View 将整页改为 Kotlin 或 Compose。

SDK 默认根据响应处理 M 标。使用官方批准的无标素材/模式才可在创建 View 前设置全局 `GameSlotSdk.setMIconEnabled(false)`，先评估其他已接入位置。保留水印、素材比例和 SDK 内部圆角，无需在宿主加工素材或叠加第二个 M 标。

依据见 [SDK 构建配置](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/build.gradle.kts) 与 [初始化实现](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/GameSlotSdk.kt)。
