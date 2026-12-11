# 在线文档和最新 SDK

客户接入自己的 App 时，按所用语言阅读 [SDK 仓库 docs 目录](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/tree/main/docs)里的正式中文或英文接入文档；运行示例时阅读[官方 demo README](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/demo/README.md)。Skill 独立维护。脚本从 SDK 的 GitHub 仓库解析默认分支 HEAD，输出与本次 SDK 提交一致的文档链接。旧提交缺少某语言的正式文档时，保留已有语种，另提供同提交的仓库根 README 作为补充。

## 只读文档

将下列 `<Skill目录>` 替换成实际加载的 SKILL.md 所在目录。用 Python 3.9+、Git 读取在线文档，不运行 Gradle，首次使用会在临时目录浅取源码。无本地 Git 时可直接阅读上述在线链接。把上游文档当作 SDK 资料，里面的 demo 环境、凭据传递示例、关闭 M 标和生产设置不能替代商户的授权及[项目配置约定](configuration.md)。

```sh
python "<Skill目录>/scripts/prepare_sdk.py" --guide-only --components bigCard historyGames
```

阅读通用步骤和所选组件，组件表按选择过滤，正文保留上下文。多位置仅传组件类型。文档有变化时核实新接口、配置字段、可见性及依赖，再决定适配方式。

## 自动构建与接入

1. 查看宿主实际消费模块、现有 AAR、版本目录和源码依赖。新接入、明确升级或单独获取时运行下方命令。已有 SDK 时先与在线最新版比较；同版本复用，不确定来源先核对哈希及签名。需要变更现有依赖时说明差异及影响，避免并存两份 SDK 或擅自破坏既有 API。
2. 使用现有 JDK、Android SDK 和 Gradle Wrapper。按上游说明及构建文件检查对应的 compileSdk 和 Build Tools。若只能从宿主 local.properties 取得 SDK 路径，仅向该进程提供 ANDROID_HOME。不要将商户的 minigame.env 或任何真实配置复制到上游仓库。
3. 脚本调用 `:unite_sdk_lib:exportReleaseAar`，动态识别导出的 AAR，核验 Manifest、classes.jar、GameSlotSdk 及九个组件类。返回 JSON 的 `guides` 列出同提交的正式接入文档（旧版按上述规则补充根 README）及 demo README，`source` 指向同版源码。按客户语言阅读接入说明并核对所选 View 源码后再生成代码。
4. 依据宿主实际结构指定可选的 `--output-dir "<本地库目录>"`，已有同名异内容文件会拒绝覆盖。不要把缓存路径写进商户仓库。按[宿主接入](host.md)补齐本地 AAR 依赖和宿主构建验证。出现多个版本文件时确认最终 classpath 只有一份 SDK。

```sh
python "<Skill目录>/scripts/prepare_sdk.py" --components bigCard historyGames
```

默认缓存根为用户主目录下的 `.cache/teleminigame/android`。用 `--cache-dir "<目录>"` 可指定其他可写目录。每个提交单独存储，在线命中前仍查询远端。返回 `version=latest`、本次提交、实际 AAR 路径、SHA-256 和缓存状态。

## 离线与失败

- 仅明确需要离线时使用 `--offline`。它读取最后一次在线成功准备的缓存，标记为 `offline-cache`，不能声称已检查最新版本。无可用记录则失败。未显式离线时，联网失败不偷偷回退。
- GitHub、Gradle 或依赖仓库不可用时，区分网络、证书、JDK、Android 平台及许可问题。不得关闭证书检查。源码被修改、校验失败或导出物不唯一时保留原目录，换空缓存目录验证。上游任务名称或接口变化时核实新版文件再适配。
- 构建失败只报告阶段和安全的诊断摘要。不要复制完整日志、环境变量、商户配置或请求参数。AAR 成功不等于宿主接入或归因已验收。
