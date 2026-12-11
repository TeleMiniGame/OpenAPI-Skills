# gameFlow · 游戏库组件

## 放置与绑定

适用于发现页下半部或游戏库中可容纳多行方形图标的区域。使用满宽、自然高的 `com.unite.sdk.view.GameFlowView`；每行三列，单实例最多九款，保留 16dp 圆角和右下 M 标。根据页面信息密度选择是否调用 `setGameTitlesEnabled(true)` 展示名称，检查大字体、窄屏与 RTL 下各列布局。

取得游戏库组件的游戏位 ID。单网格可在初始化后走 XML 自动加载，或设置 listener 后调用 `loadSlot(slotId)`。若商户要让两个区块展示同一序列的前后段，在两个不同实例上省略 XML 的 `app:slotId`，分别设置监听器，**只由首个实例调用一次**：

```kotlin
firstGrid.setSlotListener(firstListener)
nextGrid.setSlotListener(nextListener)
firstGrid.loadSlot(gameFlowSlotId, nextGrid)
```

SDK 1.1.2 默认省略 `page_size`，每页取 10 款。如需指定页长，以下两种调用按布局任选一种，替换原 `loadSlot` 调用：

```kotlin
firstGrid.loadSlot(gameFlowSlotId, 20)           // 单网格
firstGrid.loadSlot(gameFlowSlotId, nextGrid, 20) // 配对网格
```

`pageSize` 可取 1–50。续页沿用首请求的页长，更换页长时重新调用加载方法开始新会话。每格仍最多展示 9 款，两格合计最多 18 款。

配对模式等待两者均已 attach，两个格子须能同时挂载。跨目的页、互斥 Tab 或会回收尚未挂载第二格的列表，应另选放置方案。配对后对任一格 `refresh()` 均刷新整组。

## 数据与归因

SDK 按页请求，校验同一 `request_id`，按游戏 ID 去重并跳过不可用图标，按源顺序分配可用项。有效图少于 9 或 18 款时按实际数量显示。show 和 click 均带 `slot_id`、该序列的 `session_id = request_id`、真实游戏 ID 及从 1 起的**源分页位置**。过滤条目后位置可不连续；第二格不能重新从 1 计算。

## 行为验收

1. 单格检查 1–9 款与方形素材，双格检查同一会话内的连续分页，两个区域共用一个首屏请求。点第二格中的游戏核对源位置、slot、请求会话和启动目标。
2. 验证不足 10 款、重复项、坏图、翻页切换 request ID 和断网。第二段确实无数据时折叠其外侧标题和留白；翻页失败时保留可用内容，区别 FAILED 和 EMPTY。
3. 各区域需分别进入可视范围并满足曝光门槛。切页后返回、刷新或旋转时检查旧请求不会覆盖新结果。

核对上游实现见 [GameFlowView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/GameFlowView.kt) 和 [GameFlowSequence](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/slot/GameFlowSequence.kt)。
