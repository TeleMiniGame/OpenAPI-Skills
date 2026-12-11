# historyGames · 历史游戏

## 放置与绑定

优先考虑账号页、“继续玩”区域或已有游戏入口附近。用 `com.unite.sdk.view.HistoryGamesView` 满宽、自然高，容纳内置 My Games 入口与可横滑的 80dp 方形游戏图标。使用自己的“最近玩过”标题时，在加载前设置 `setMyGamesEntryVisible(false)`，标题点击调用 `openHistoryPage()` 并处理其 Boolean 返回值。使用默认入口时由 SDK 处理点击。

取得历史位 ID。SDK 初始化并确定打开模式和历史来源后选择 XML `app:slotId` 或 `loadSlot(slotId)`。先 `setSlotListener(listener)` 和 `setHistoryStateListener { state -> … }`。该类公开 `HistoryGamesView.HistoryState`：LOADING 保留加载占位或上次内容，CONTENT 展示，确认 EMPTY 时折叠商户自定义历史区块（自定义标题调用的 `openHistoryPage()` 仅使用历史页地址，不能代替空历史的内置大厅入口），FAILED 显示非侵入式重试。区分读取不可用与确认没有历史。

## 数据与路由

SDK 先用历史位取得合法同源的 `hall_url`、`history_url`，再从当前商户、用户和容器对应的历史来源取得游戏 ID，按批次携带 `app_ids` 取详情，保留历史顺序与最多 20 款图标。WebView 默认来源依赖可信 HTTPS 大厅响应；Custom Tabs 还取决于选定浏览器和历史能力。保留既有 provider 语义，不能从其他商户、用户、浏览器或任意页面本地存储回填。

内置入口仅在确认空历史时选择原 `hall_url`，有历史时前往服务端 `history_url`。特定语言下的 `/{lang}/recetlyplayed` 路径由 SDK 调整为英文路径，保留原商户 origin、查询和片段。宿主只通过 SDK 打开。页面重获可见性会重新检查历史；`refresh()` 是明确的刷新，在本地 provider 下可能清理已确认失效的历史，避免在每次重组时调用。

## 行为验收

- 首次进入、游玩一款后返回、换账号、浏览器能力缺失、读取失败、仅缓存空快照时分别观察状态和跳转目标。记录配置模式及实际使用的 provider；不能仅凭显示 My Games 判定历史数据可用。
- 已有历史时核对图标、顺序、游戏 ID 和可见后 show，点击某个图标后核对 click 的 `slot_id` 和对应游戏启动。内置 My Games 或宿主标题走大厅/历史 URL 导航，无需伪造普通游戏的 show、click 或游戏生命周期。
- 非同源响应、坏图、部分详情失效时测试重试和旧内容保护；检查账号切换后的界面和事件只属于当前用户。

核对上游实现见 [HistoryGamesView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/HistoryGamesView.kt) 和 [组件响应契约](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/slot/ComponentPage.kt)。
