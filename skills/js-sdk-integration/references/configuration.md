# 配置与实例

在 Partner 技术对接选当前游戏中心站点 → WEB 内嵌 → 完成客户域名 ads.txt 校验 → 确认固定游戏大厅入口 → 知悉要求并联系商务 → 按流程正式发布。由客户在该站点获取选中组件 ID 和商户 ID，在商户凭据管理取得允许浏览器使用的 API Key。资格、校验和发布由 Partner 管理，接入代码不代办、不自行轮询。已有固定入口时直接复用。

## 保持一套配置

优先沿用项目已有配置方式。下表左侧为[样例](../assets/minigame.env.sample)去掉 `MINIGAME_` 的别名。不要从不同商户、站点或环境拼接。

| 配置键 | 实际用途 |
|---|---|
| ENVIRONMENT | `environment` 明确选 test 或 prod。SDK 缺省 prod，示例主动使用 test，绝不把缺测试参数当作启用 prod 的理由 |
| CLIENT_ID / API_KEY | `clientId`、`apiKey` 为非空字符串，保留长数字及前导零，禁止先转数值。SDK 在浏览器通过 Web Crypto 直签并选择服务地址，无需手写签名、接口地址或部署签名服务 |
| COUNTRY / LANGUAGE | 可选 `country`、`language` 字符串，控制请求上下文。例 US、en |
| UI_LANGUAGE | `uiLanguage` 用 zh 或 en，缺省跟随 language，再回退英文。仅影响组件内置文案 |
| SITE_ID / USER_ID | `siteId` 用稳定的本站标识隔离存储。`userId` 为可选字符串，参与请求及存储分区，换用户先销毁再初始化 |
| AUTO_REPORT | `autoReport` 缺省开启。只接受布尔值，显式解析字符串，`Boolean('false')` 为真 |
| 代码选项 | `onEvent` 为可选函数，`timeoutMs` 正整数，默认 10000。`theme` 为 auto/light/dark。`historyLanguages` 见[历史](historyGames.md) |

每个挂载单独传 `slotId` 字符串，无需 `type`。下表中间列补前缀 `MINIGAME_` 和后缀 `_SLOT_ID`。右列是示例 site 属性，落地恢复会核对该字段。

| 方法 | 配置名中段 | site 属性 |
|---|---|---|
| bigCard | BIG_CARD | gameSlot |
| bigVideo | BIG_VIDEO | videoSlot |
| threeCards | THREE_CARDS | threeSlot |
| gameCenter | GAME_CENTER | hallSlot |
| newGames | NEW_GAMES | newSlot |
| historyGames | HISTORY_GAMES | historySlot |
| longBanner | LONG_BANNER | bannerSlot |
| gameFlow | GAME_FLOW | flowSlot |

只配本次所选项。相同组件多实例按位置使用不同键和值，例如 `MINIGAME_BIG_CARD_SLOT_ID__TOP` 与 `MINIGAME_BIG_CARD_SLOT_ID__BOTTOM`。映射到不同变量及容器，不拿默认值顶替。多实例落地见[打开方式](launch.md)。

## 本地检查

```sh
python scripts/check_env.py ../site/minigame.env
python scripts/check_env.py ../site/minigame.env --components bigCard gameCenter
python scripts/check_env.py ../site/minigame.env --components bigCard:TOP bigCard:BOTTOM
```

UTF-8，每行 KEY=value，支持整行注释、简单成对引号，不执行脚本或插值。位置名用大写字母开头加大写字母、数字或下划线。整份文件都要能逐行解析，且须检查 Git 风险。始终检查三项基础字段，提供非空公共选项时也检查其值。只校验本次指定的组件或实例 ID。仅选 `bigCard:TOP` 时不用填写默认 ID，其他未选位置的空值、示例或变量不阻塞。省略 `--components` 时无需任何组件 ID。

原始值中的 `${NAME}` 和整值 `$NAME`、`%NAME%`、`{{NAME}}` 即使带简单外层引号也视为未解析。普通值内部的美元符号可保留。脚本不会从系统取值或验证凭据。Vite、Next.js、Nuxt 等已有注入流程继续使用原有机制，在实际构建和运行阶段核实最终值是否已注入，只记录状态。

0 且 ready 为真表示所选键通过本地检查，不能证明商户资格、组件类型或签名有效。1 表示缺项、占位符、重复、格式或 Git 风险。2 表示无法核实、语法不支持或调用错误。

原始文件应放在非公开区域并排除 Git。已跟踪时停止传播，单加忽略规则无效，向客户说明移除跟踪和轮换风险。无 Git、无 Python 或自定义配置由客户在本地核实必要键、实例唯一性、类型、来源、访问权限、制品白名单及版本控制排除情况。只反馈键名和状态，不打印文件、值、签名、请求头或用户标识。缺项仍可模拟接入。

## 交给浏览器

浏览器不能直接读取系统环境或 .env。不要把原文件复制到静态目录。只由客户在本地注入获准公开的字段，模板及源码不填真实值。**浏览器直签的 API Key 对访问者可见**，包括打包、混淆和运行时注入。若客户要求保密，暂停使用该凭据并请平台确认可公开的受限凭据或另行评估方案。禁止使用后台管理令牌或其他服务密钥。

原生站可由受控构建生成仅含白名单字段的 site.js，或服务端安全序列化到页面配置。Vite 的 React/Vue 可在客户端模块中显式映射，示例只启用大卡及大厅。

```js
const env = import.meta.env;
export const site = {
    environment: env.VITE_MINIGAME_ENVIRONMENT,
    clientId: env.VITE_MINIGAME_CLIENT_ID,
    apiKey: env.VITE_MINIGAME_API_KEY,
    siteId: env.VITE_MINIGAME_SITE_ID,
    gameSlot: env.VITE_MINIGAME_BIG_CARD_SLOT_ID,
    hallSlot: env.VITE_MINIGAME_GAME_CENTER_SLOT_ID
};
```

这些带前缀的键由宿主选择，空白样例不会被构建工具自动映射。Next.js 客户端明确引用 `process.env.NEXT_PUBLIC_MINIGAME_CLIENT_ID` 等，构建时会固化。Nuxt 在配置声明 `runtimeConfig.public.minigame` 的允许字段，在组件 setup 读取 `useRuntimeConfig().public.minigame`，用对应 NUXT_PUBLIC_ 环境项注入。两者都要检查部署产物和运行环境，切换后重新验证。不要整体序列化环境变量。
