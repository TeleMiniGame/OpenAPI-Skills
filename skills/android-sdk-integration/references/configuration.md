# 商户私有配置

## 先检查项目根目录

确定商户实际 Android Gradle 根目录（settings.gradle 或 settings.gradle.kts 所在位置），多工程时选目标 App 所属根目录。先运行 [配置检查](../scripts/check_env.py)，不要先读取其他配置或在终端打印文件。只传目录、组件名及非敏感位置别名，不传配置值。

```sh
python "<Skill目录>/scripts/check_env.py" "<Android项目根目录>" --components bigVideo gameCenter
```

- `fields_ready` 表示所选字段完整且格式有效，`protection` 表示文件的 Git 保护状态。**`ready=true` 且退出码为 0 表示本地检查通过，可以开始联调**。商户鉴权及组件是否可用，以目标环境的实际 SDK 请求结果为准。退出码 2 表示字段或保护仍待处理，其他非零退出也不能继续使用配置。输出只有状态、修复建议、键名和行号，无配置值。
- 首选根目录 `minigame.env`。文件存在时，商户凭据和本次新增位置都由该文件提供。若缺项，不从对话、其他环境或另一商户拼接。文件不存在时，已有接入可以继续复用宿主既有的完整私有配置，禁止挖掘其他工程或对话中的凭据。新项目、需要补充配置或商户要求使用样例时，运行下方命令。已有私有文件和已有样例不会被覆盖。仅静态分析时不写文件。
- `--init` 只复制[空白样例](../assets/minigame.env.sample)到工程根目录并补充缺少的忽略规则。填写真实值之前，按下表确认文件保护。各命令都在目标 Android 工程根目录运行。

| `git` | `protection` | 下一步 |
|---|---|---|
| `ignored` | `protected` | 文件未被跟踪，且 Git 当前实际忽略它。按缺项键名或行号完成配置后复检。 |
| `not-ignored` | `unprotected` | 用 `--init` 补充 `/minigame.env`。若已有该规则，检查后面的否定规则；调整后用 `git check-ignore -q -- minigame.env` 确认退出码 0，再运行完整检查。 |
| `tracked` | `unprotected` | 加入忽略规则仍不能保护已跟踪文件。让仓库所有者检查暂存、提交及共享范围，确认后可用 `git rm --cached -- minigame.env` 仅移出索引，保留本地文件。若密钥已泄露应轮换。重新检查，不擅自改索引或重写历史。 |
| `unknown` | `unknown` | 检查 Git 是否安装、目录是否正确、仓库和索引是否可读。修复后复检，不把探测失败当成非 Git 工程。 |
| `outside-repo` | `not-applicable` | 已确认当前目录不在 Git 工作树，字段合格即可本地使用。以后初始化 Git 或移入仓库时，先加忽略规则并复检。 |

```sh
python "<Skill目录>/scripts/check_env.py" "<Android项目根目录>" --init --components bigVideo gameCenter
```

提示示例：“请在项目根目录把 minigame.env.sample 复制为 minigame.env，在本机补齐以下字段。保存后告诉我已配置即可。”已有文件只列缺失键名或格式错误行号。重新运行检查，缺项不阻塞阅读、布局或 SDK 构建，不用假 ID 发请求。不要要求在聊天里发送值、截图、文件内容或 uid。即使用户主动发来配置，也不要复制或回显。

## 文件格式与实例

使用 UTF-8，每行一个 `KEY=value`，首个等号之后全部作为文本，保留大小写，首尾去空白。忽略空行和以 # 开头的整行注释。不要使用 export、引号、行内注释、变量展开或 shell 命令，禁止 source、eval 和打印环境。文件键名遵循[官方 demo 约定](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/demo/README.md)，另有宿主环境和位置别名约定。

- 登录 Partner 平台获取当前商户的 `client_id` 和 API Key，并创建所需类型的组件，取得平台生成的 `slot_id`。在本地 `minigame.env` 中，分别将商户 ID（仅限数字 `0–9`）和 API Key 填入 `UNITE_CLIENT_ID`、`UNITE_SECRET_KEY`，将 `slot_id` 填入所选组件对应的键。游戏中心使用 `UNITE_HALL_SLOT_ID`。
- 测试和生产使用同一套 Partner 商户参数与游戏位 ID。`UNITE_ENVIRONMENT` 选择请求环境，缺省 DEV；正式发布显式选择 PROD，沿用宿主已有发布配置。
- 同类多位置用 `--components bigCard:HOME bigCard:DETAIL`，分别对应 `UNITE_BIG_CARD_SLOT_ID__HOME`、`UNITE_BIG_CARD_SLOT_ID__DETAIL`。位置别名只用大写字母、数字和下划线，首字符为字母。一个位置一个配置键，不复用无关 ID。用户身份由宿主提供。

## 宿主如何取得值

检查脚本只做状态检查，不把值传给模型。由宿主本地配置层在构建或私有部署时直接读取文件并注入已有的 SDK 初始化和所选实例。SDK 不会自动读取根目录文件。不要把整个 env 文件加入 assets、资源、版本库、测试报告或日志。只把所需键交给宿主现有私有配置机制，发布包中的客户端常量可被提取，需沿用商户既有的发布和密钥管理方案。

若项目没有读取器，下面是 Kotlin DSL 的本地读取示例。Groovy 或其他系统应保持相同解析语义。不要把值拼进命令行、Gradle 任务名、异常或构建输出。

```kotlin
val envFile = rootProject.file("minigame.env")
val miniGame = mutableMapOf<String, String>()
if (envFile.isFile) {
    envFile.readLines(Charsets.UTF_8).forEachIndexed { index, line ->
        val row = line.removePrefix("\uFEFF").trim()
        if (row.isEmpty() || row.startsWith("#")) return@forEachIndexed
        val key = row.substringBefore('=').trim()
        require('=' in row && key.matches(Regex("[A-Za-z_][A-Za-z0-9_]*")) && key !in miniGame) {
            "Invalid minigame.env line ${index + 1}"
        }
        miniGame[key] = row.substringAfter('=').trim()
    }
}
```

### 首次接入一个 BigCard

先按[宿主依赖说明](host.md)引入 SDK，运行 `python "<Skill目录>/scripts/check_env.py" "<Android项目根目录>" --components bigCard`。配置通过后，在应用模块的 `build.gradle.kts` 中接在上述读取代码后，为联调用的 debug 变体注入该组件所需字段：

```kotlin
android {
    buildFeatures { buildConfig = true }
    buildTypes.named("debug") {
        for (key in listOf("UNITE_CLIENT_ID", "UNITE_SECRET_KEY", "UNITE_BIG_CARD_SLOT_ID")) {
            val value = requireNotNull(miniGame[key]?.takeIf { it.isNotBlank() }) { "Missing $key" }
            buildConfigField("String", key, groovy.json.JsonOutput.toJson(value))
        }
        val env = miniGame["UNITE_ENVIRONMENT"].orEmpty().ifBlank { "DEV" }
        require(env in setOf("DEV", "PROD")) { "Invalid UNITE_ENVIRONMENT" }
        buildConfigField("String", "UNITE_ENVIRONMENT", groovy.json.JsonOutput.toJson(env))
    }
}
```

在该变体的 Kotlin 代码中使用应用模块的 `BuildConfig`，导入 `com.unite.sdk.GameSlotSdk` 和 `com.unite.sdk.view.BigCardView`。用户身份就绪后，由宿主的初始化入口执行一次：

```kotlin
GameSlotSdk.init(applicationContext, GameSlotSdk.GameSlotConfig(
    clientId = BuildConfig.UNITE_CLIENT_ID,
    secretKey = BuildConfig.UNITE_SECRET_KEY,
    uid = currentUserId,
    environment = GameSlotSdk.Environment.valueOf(BuildConfig.UNITE_ENVIRONMENT)
))
```

在页面布局放置 `com.unite.sdk.view.BigCardView`，设置 ID 为 `@+id/bigCard`，宽高为 `wrap_content`，省略 `app:slotId`。Activity 设置布局后，在主线程加载一次：

```kotlin
val card = findViewById<BigCardView>(R.id.bigCard)
card.loadSlot(BuildConfig.UNITE_BIG_CARD_SLOT_ID)
```

若共用 `src/main` 的接入代码，应为所有参与编译的变体提供同名字段，按变体选择环境。

验收在本地程序内比较请求、游戏位和回执，仅返回组件别名、状态、计数和匹配布尔值。真实的商户 ID、组件 ID、API Key 和用户标识不得出现在回复、代码示例、控制台输出或共享证据中，尾号也不展示。
