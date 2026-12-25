# bigCard · 横版推荐

按[宿主示例](host.md)初始化 sdk 与 [site](configuration.md)，在选定位置放 `<div id="featured"></div>`。

```js
await sdk.bigCard('#featured', {slotId: site.gameSlot});
```

适合推荐区或轮播下方。单列宽度跟随内容区，初始比例 327/220，加载后跟随素材比例。按 banner、big_icon、图标尝试，图片失败可换同次响应备用条目，全部失败可能显示首字符。保留图标、分类和标题。不要用全局 object-fit 或固定高度裁掉 M 标。

默认展示一个入口。多位置分别使用不同容器和 ID，不把两个位置合并到同一加载调用。验证窄宽、断图、弹窗关闭、落地刷新和实际展示条目的曝光及点击。

默认使用[弹窗](launch.md)。按[布局](layout.md)检查加载、空态和角标，按[事件指引](reporting.md)核对 show/click。卸载前调用 `sdk.destroy('#featured')`，路由已替换节点时用原元素引用。
