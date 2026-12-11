# bigCard · 大卡片

## 在商户页面中放置

找到能容纳完整头图、游戏名称、说明和按钮的推荐区。信息流内让卡片随所在条目滚动，详情页宜放在主操作后。以 `com.unite.sdk.view.BigCardView` 的自然尺寸起步，两维可用 `wrap_content`。满宽时封面高度按实际内宽 × 219.88 / 327 计算，底部还有信息条。给下层保留测量空间并保护 SDK 圆角、角标与点击区域。

## 接入与数据

通过项目私有配置绑定大卡片位。在 SDK 初始化完成后，为这一页面实例选择 XML 的 `app:slotId`，或在主线程取得 View 后先 `setSlotListener(listener)` 再 `loadSlot(slotId)`。需要区分空库存、失败和可展示状态时，在加载前设置 `setContentStateListener`。SDK 从游戏位列表中依次尝试游戏，对每项按 `GameSlot.banner`、`bigIcon`、`cover` 加载封面；无可用图则尝试下一项。底部标题和描述取自同一项，封面和小图标分别决定是否叠 M 标。

## 行为验收

1. 对照该实例的 slot ID、成功封面的游戏 ID 和标题；让第一项坏图、第二项正常，核实最终点击属于第二项。全部坏图与空列表应进入对应的失败或空状态。
2. 同一最终响应先快速滑过，再让卡片达到 ≥50% 连续可见 ≥800 ms。检查 SDK 的实际 show 归因；`onSlotShow` 会在绑定时触发，回调不能作为上传回执。过期暂显数据不计曝光。
3. 分别从卡片和按钮点击，检查 click 的 `slot_id` 和 `content_ids`，验证打开的游戏及返回后的页面。卡片本身处理点击和启动，保留该路径。页面复用时测试先离开后返回的曝光与点击，避免在滚动绑定或 Compose 重组时反复加载。

核对上游实现见 [BigCardView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/BigCardView.kt)。
