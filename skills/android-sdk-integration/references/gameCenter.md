# gameCenter · 游戏中心

## 放置与选型

入口可以放在已有娱乐区或“更多服务”列表中。先确认商户需要在外部入口打开大厅，还是希望保留 App 中已有的大厅 WebView 页面与返回栈。选择一种入口实现，并取得该商户的大厅位 ID。大厅位提供动态 `data.hall_url`，图标、标题由宿主在原有视觉体系内提供。

## 使用 SDK 入口 View

`com.unite.sdk.view.GameCenterView` 通常满宽、高度随内容。先绑定宿主资源，然后只触发一次加载：

```kotlin
hall.setConfig(url = "", imageResId = entryIconRes, title = entryTitle)
hall.setSlotListener(listener)
hall.loadSlot(hallSlotId)
```

使用 XML `app:slotId` 时省略上述 `loadSlot`。传空 URL 可让有效的大厅响应决定跳转目标。在列表回收、切商户、切环境时销毁陈旧入口并在新配置下重新绑定，以免过期可点击状态打开旧地址。

## 使用宿主自己的 WebView

每次进入大厅（首次、切回标签或页面恢复）调用 `GameCenterEntry.resolve(hallSlotId, previous, false) { result -> … }`，类位于 `com.unite.sdk.slot`。首次将 `previous` 传为 `null`。重建时可用 `entry.saveState()` 保存状态，把 `GameCenterEntry.restore(hallSlotId, state)` 的返回值作为 `previous`。从 API 成功取址起不足 24 小时且配置、商户和游戏位匹配时可复用；达到 24 小时或缺少可信时间戳时重新取址。

页面加载失败后，用户点击重试时将第三个参数改为 `true` 强制取址。只处理当前页面最近一次请求的结果。成功时使用完整的 `entry.url`；若 `entry.hasSameDestination(previous)` 且网页正常，可保留浏览进度。失败页即使取回同一地址也要重新加载，取址失败则保留重试入口。地址变化后丢弃旧 WebView 快照。

实际打开时调用 `entry.reportOpen()`。大厅由 AndroidX Fragment 承载时，在至少 50% 可见且连续达到 800 毫秒后调用 `entry.reportImpression(ImpressionPage.forOwner(this))`，其中 `ImpressionPage` 位于 `com.unite.sdk.tracking`。标准 `GameCenterView` 自动处理取址和上报。

## 行为验收

- 验证请求归属大厅位，检查服务端返回有效 `hall_url`、宿主素材显示正常。换用非大厅位和未初始化场景测试失败反馈，禁止将任意固定域名填作兜底大厅。
- 核对 show/click 的 `slot_id` 为大厅位，`content_ids` 为 `game_center`。View 的绑定回调可能先于真实曝光上传。验证真正进入动态大厅、返回原页面、旋转不重复上报。
- 大厅入口不会作为普通游戏写入最近游戏；使用宿主 WebView 的入口验收其导航和实际可见性，不要求普通游戏的开始/关闭回调。

核对上游实现见 [GameCenterView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/GameCenterView.kt) 和 [GameCenterEntry](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/slot/GameCenterEntry.kt)。
