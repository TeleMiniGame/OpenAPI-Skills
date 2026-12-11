# newGames · 新游戏

## 放置与绑定

在“新上线”或发现页预留两列等宽横图、单行标题和角标空间。使用 `com.unite.sdk.view.NewGamesView` 满宽、自然高。封面设计比例 167.5∶112，图片自身采用 8dp 圆角，上沿保留标签伸出空间；避免祖先容器裁掉 New 标签、日期标或右下 M 标。

取得新游戏位 ID，初始化后使用 XML 的 `app:slotId`，或依次调用 `setSlotListener(listener)`、按需 `setContentStateListener { … }`、`loadSlot(slotId)`。主线程绑定一次，明确需要重新取数时才 `refresh()`。

## 数据与显示数量

SDK 校验组件响应的 `request_id`、`items` 和 `total`，读取 `GameSlot.banner`。SDK 按服务端顺序解析完整列表，0 款进入空态，1 款使用单张封面，数据充足时只取前两款展示。只有封面就绪的卡片才可展示与点击。合法的秒级 `detail.new_game_published_at` 才参与上架天数计算，缺失或无效时不应由宿主伪造标签。保留 SDK 的排序及主图绑定。

## 行为验收

- 用 100 款有效游戏且前两张封面可加载的响应测试：页面只展示前两款。让两张卡均达到曝光门槛，核对接收端只有这两款的曝光，其余 98 款均无曝光。
- 核对曝光、点击中的 `content_ids` 与选中游戏、`slot_id` 与商户新游位、`position` 与实际卡位（1 或 2）一致。点击标题或图均由同一 SDK 路径启动游戏。
- 提供空数组、全部坏图、无效响应，检查 EMPTY 或 FAILED 和恢复处理。加载回调仅表示组件收到数据，需另查真实图片、可见曝光以及事件传输。卸载页面后已过期的图片响应不能使旧卡恢复可点。

核对上游实现见 [NewGamesView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/NewGamesView.kt) 和 [BaseComponentView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/components/BaseComponentView.kt)。
