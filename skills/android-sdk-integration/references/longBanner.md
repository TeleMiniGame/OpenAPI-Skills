# longBanner · 长横幅

## 放置与规格

先测量首页分区之间或工具页下方的实际容器宽度及可留高度。使用 `com.unite.sdk.view.LongBannerView` 满宽、自然高。默认规格 746 × 90；另支持 720 × 90、750 × 200。SDK 按源图等比 fit 居中，让 M 标跟随实际图像边界。保留原图边角；避免外层圆角裁切、用背景图拉伸、把触摸层覆盖到右下标识上。若用户指定空间与可选比例冲突，展示换尺寸或挪动位置对其他内容的影响，请商户选择。

## 接入与数据

取得长横幅位 ID。初始化后选择 XML `app:slotId` 或手动加载。非默认大小可以在加载前设置：

```kotlin
banner.setBannerSize(com.unite.sdk.slot.LongBannerSize.BANNER_750_200)
banner.setSlotListener(listener)
banner.loadSlot(bannerSlotId)
```

SDK 校验当前位返回的 `request_id` 和 `m_icon_mode`，按服务端顺序从各候选的 `detail.banner_variants` 匹配所选宽高。候选缺指定规格或加载失败时继续尝试后续候选。只展示一张成功图，未命中或全失败时收起，空库存与错误可从 `setContentStateListener` 区分。若商户有占位容器，同步折叠外侧留白。商户应从平台核实当前位供应的规格。

## 行为验收

- 用三款候选测试：第一款缺指定规格，第二款图片加载失败，第三款有效。确认只显示第三款且仅第三款达标后产生曝光；另测首选命中和全部不可用。把返回项的对应规格与实际显示的完整图片对照，切规格后检查旧图与旧点击失效。
- 满足可见门槛后核对 show 的 `content_ids`、`slot_id`、`session_id`，最后一项等于响应 `request_id`。本组件在同一页面周期内按游戏位和游戏 ID 去重，不套用通用曝光队列的上传时序。暂显数据不计曝光。
- 点击图片验证实际游戏、对应 click 与打开目标，核实填充外的空白处不会触发。测试透明父层、滚出屏幕、快速切换位置、销毁重建及 `refresh()` 后的新请求。

核对上游实现见 [LongBannerView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/LongBannerView.kt) 和 [LongBannerContract](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/slot/LongBannerContract.kt)。
