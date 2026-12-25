# newGames · 新游列表

按[宿主示例](host.md)初始化 sdk 与 [site](configuration.md)，在选定位置放 `<div id="fresh"></div>`。

```js
await sdk.newGames('#fresh', {slotId: site.newSlot, initialCount: 4});
```

内容区使用同次响应顺序，横图优先 banner，按实际比例缩放。桌面宽容器支持箭头、触摸或鼠标拖动，溢出可查看更多。容器 ≤600px 时收起默认 4 项，initialCount 为正整数。展开先展示最多 max(12, initialCount) 项，再每次追加 12 项，支持收起。不要自行截到两款。

核对 tag-new.svg、M 标和 new_game_published_at 正整数秒生成的天数角标，缩放时不裁上沿。图片失败检查备用图和首字符。测试真实滚动、拖动不误点、更多与收起，只给达到可见条件的游戏记曝光。

默认使用[弹窗](launch.md)。按[布局](layout.md)检查加载、空态和角标，按[事件指引](reporting.md)核对 show/click。卸载前调用 `sdk.destroy('#fresh')`，路由已替换节点时用原元素引用。
