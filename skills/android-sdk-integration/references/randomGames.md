# randomGames · 随机游戏

## 放置与绑定

使用 `com.unite.sdk.view.RandomGamesView` 接入发现页的二行横滑区。为纵向页面预留两行方形图标与标题高度；如果父布局也接管横向翻页，在真实设备上测试手势，必要时优先换到无横向竞争的区块。默认标题 For You；已有商户区块标题时，在加载前对这一实例调用 `setTitleVisible(false)`，使内容与原有标题对齐。

通过项目私有配置绑定随机游戏位。初始化后用 XML 的 `app:slotId`，或依次调用 `setSlotListener(listener)`、按需 `setContentStateListener { … }` 和 `loadSlot(slotId)`。展示类名称为 RandomGamesView；工程中的 RandomCardsView 是另一个实现。仅在明确的刷新动作中调用 `refresh()`。

## 数据、素材与交互

SDK 按返回顺序读取最多 20 个游戏的 `GameSlot.icon`，采用先第一行后第二行的顺序，自行分列。每格为 64 × 64 的 SDK 设计单位、有内置圆角，加载实际素材后才可见和可点。保留右下 M 标，允许用户手动横滑，不增加自动滚动、随机打乱或客户端定时换批。

## 行为验收

- 验证奇数、偶数和仅一款返回时的行列布局。核对第二行及滑出首屏的游戏 ID 与响应对应，测试手势不会误触 SDK 点击或上层导航。
- 滑出再滑回，核对只有达到可见阈值的游戏进入 show；同批次多个 ID 时按传输顺序对齐相应的 `slot_id` 和 `position`。选择第二行项目时检查 click 的位置为原序号（从 1 开始）及打开的游戏。
- 空库存应走 EMPTY，全图失败应走 FAILED；若部分可用，只让真实图承接点击。通过页面状态监听处理标题、外侧空白和重试；重进页面检查未重复绑定。

核对上游实现见 [RandomGamesView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/RandomGamesView.kt) 和 [BaseComponentView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/components/BaseComponentView.kt)。
