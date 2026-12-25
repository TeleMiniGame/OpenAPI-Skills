# bigVideo · 视频推荐

按[宿主示例](host.md)初始化 sdk 与 [site](configuration.md)，在选定位置放 `<div id="preview"></div>`。

```js
await sdk.bigVideo('#preview', {slotId: site.videoSlot});
```

为内容区保留自适应横版封面，图片顺序同大卡，视频来自 detail.video。预览默认静音、循环、行内播放。可见比例至少一半的候选中优先播放更可见者，文档隐藏或 SDK 弹窗打开时暂停。自动播放被拒、视频失败或无视频时仍核对封面入口。不要诱导浏览器强制播放。

分别检查合成封面和视频层 M 标、声音按钮、预览与游戏点击。实际播放段暂停或等待时可回调 vplay 和 durationMs，未开始或已经卸载时不能依赖回调。没有自动 vplay 上报。滚离、开关弹窗、销毁后验证停止、释放视频及监听。

默认使用[弹窗](launch.md)。按[布局](layout.md)检查加载、空态和角标，按[事件指引](reporting.md)核对 show/click。卸载前调用 `sdk.destroy('#preview')`，路由已替换节点时用原元素引用。
