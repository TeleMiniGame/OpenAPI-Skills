# bigVideo · 大视频

## 在商户页面中放置

优先在首页或推荐页寻找有连续停留时间、能容纳封面及底部信息条的区块。对快速滚动列表估计预览实际可见时长，对已有视频区检查两者的播放与滚动影响。使用 `com.unite.sdk.view.BigVideoView`，先以两维 `wrap_content` 测量；设计尺寸为 327 × 275，封面区 327 × 219，由 SDK 缩放。为窄屏、平板或分栏实测封面、信息条、圆角、M 标。避免把固定高度压进狭窄的横幅容器。

## 接入与数据

确认实际 AAR 所需 Media3 ExoPlayer 等依赖与商户解析出的版本兼容。取得大视频位专用 ID，确保初始化先于 XML 自动加载，或手动 `view.setSlotListener(listener)` 后 `view.loadSlot(slotId)`。封面须先从返回项的 `GameSlot.banner` 加载成功，坏图会换下一项。组件根据 `GameSlot.video`、支持的视频地址格式和网络能力选择预览或封面，使用静音循环预览。封面、视频画面和底部小图标的 M 标由 SDK 分开处理。

在 API 23+，当前实现允许 Wi-Fi、以太网及满足网络能力检查的蜂窝连接；API 28+ 蜂窝还要求非拥塞能力。基于设备实际网络与播放日志检查，不能用“非 Wi-Fi”推断播放必定降级。

## 行为验收

1. 非暂显内容可见 ≥50% 且持续 ≥800 ms 后核对 show；绑定成功时可能先收到 `onSlotShow`。有视频时，检查跨越 50% 可见门槛后的播放和暂停，以及焦点、滚动和 detach 后播放器释放。
2. 实际播放后滚出或离页，在事件请求中核对 `vplay` 的 `slot_id`、`content_ids`、`play_start_ts`、`play_stop_ts`、`play_duration`。封面模式应仍能正常点击打开游戏，无需宿主虚构播放时长。
3. 验证视频缺失、解码失败、封面失败、未联网和恢复后的 UI；重复进出页面观察画面与音视频资源。点击后核对一个 click 和对应游戏启动；宿主继续沿用 SDK 当前打开模式。

核对上游实现见 [BigVideoView 的网络、播放和可见性实现](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/BigVideoView.kt)。
