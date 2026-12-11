# threeCards · 三联卡片

## 在商户页面中放置

首页推荐区或游戏详情的“还可以玩”区域适合并排比较竖向封面。使用满可用宽度、`wrap_content` 高度的 `com.unite.sdk.view.ThreeCardsView`。它按实际宽度分配最多三个卡位，卡型 106∶188。保留白色描边、圆角、底部蒙版和名称。

## 已合成图片的 M 标怎样处理

- **宿主遵循 API。** 《OpenAPI-V4 对接文档》§4.10 规定，`m_icon_mode=composited` 时三联卡的 `flash`、`banner` 图片已含 M 标。按原 URL（含全部素材处理参数）加载，不在宿主布局或自定义渲染器中另加 M 标。该节单列的视频规则不适用于三联卡图片。
- **记录实际 SDK 的差异。** 已核实的[竖卡实现及注释](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/041e4a9160a054e0865c1e0e01ff5c9ce00c6400/unite_sdk_lib/src/main/java/com/unite/sdk/view/cards/GameAdCardVertical106_188View.kt#L180-L192)在未隐藏 M 标时会绘制自己的角标。源码给出的理由是竖图原标被底部蒙版遮住，横图回退时原标被居中裁切。这只说明该提交的绘制意图。不要在宿主复制此逻辑，也不要为此关闭全局角标。每次更新用实际 AAR 对应提交重新核对。
- **逐张验收。** 对需要展示 M 标的合成封面，在本地对照原始响应素材与同一卡片加载完毕的设备画面。分别测 `flash` 竖图、实际触发的 `banner` 横图回退，覆盖目标页面支持的最窄和常用宽度。若命中其他回退图，单记素材来源与实测结果。每张卡的右下角应恰好有一个完整、清晰的 M 标，不能有第二枚残影。三个卡位分别计数。
- **判定与处理。** 恰好一枚完整角标可记为视觉通过，另行记录 SDK 与 API 的实现差异。双标、残影、缺标或裁缺均为失败；无对应库存、未触发回退或未见最终画面记为未验证。先移除宿主额外叠标或排除父容器裁切。若官方原生 View 仍能复现，记录 SDK 提交、素材类型、卡宽及脱敏画面对照，向 SDK 维护方核实可用修复版本。不要在宿主遮盖角标或改写素材 URL 来消除现象。

## 接入与数据

通过项目私有配置绑定三联卡片位。初始化后用 XML `app:slotId`，或在加载前按以下顺序设置实例。

```kotlin
// strip 已从宿主当前页面取得；slotId 是商户三联卡片位。
strip.setSlotListener(listener)
strip.setGameFilter { it.id != currentGameId } // 仅详情页要求排除当前游戏时使用
strip.loadSlot(slotId)
```

默认显示 PLAY，可用 `setPlayButtonVisible(false)` 保留标题和整卡点击。若商户需要轮换，加载前调用 `setRotateIntervalMillis(正毫秒数)`，有超过三项数据时才轮换。组件自行管理轮换和定时刷新，无需宿主 Handler。普通加载固定使用该卡型；传入其他显示数不会将其改成双卡。图像链使用 `GameSlot.flash`、`banner`、`image`，由组件完成裁切、回退和角标绘制。

## 行为验收

- 用至少四项有效库存测试前三项、过滤与换页，测试少于三项时的实际尺寸。检查不同字体大小下的蒙版、M 标和按钮均可见。
- 用最终响应中实际显示的游戏核对 show/click 的 `content_ids` 和 `slot_id`；`position` 取当前页从 1 开始的位置。三项的初次展示回调会在渲染时触发；检查可见阈值后的事件请求，分别点击整卡和 PLAY 确认只打开一次。
- 覆盖空列表、过滤后全空、素材失败、滚出并销毁页面、重新进入。用 `setContentStateListener` 区分 READY、EMPTY 和 FAILED；监听器需在首次加载前注册。

核对上游实现见 [ThreeCardsView](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/ThreeCardsView.kt) 和 [竖卡实现](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/blob/main/unite_sdk_lib/src/main/java/com/unite/sdk/view/cards/GameAdCardVertical106_188View.kt)。
