# threeCards · 三联竖卡

按[宿主示例](host.md)初始化 sdk 与 [site](configuration.md)，在选定位置放 `<div id="trio"></div>`。

```js
await sdk.threeCards('#trio', {slotId: site.threeSlot, title: '为你推荐'});
```

用于窄屏内容流。默认 mobile，仅视口小于 768 CSS px 时加载。桌面也显示时显式传 displayOn: 'all'。视口变化可触发清理和重载，不要另写 resize 重复挂载。

三列最多三张，初始比例 9/16，图片加载后跟随自然比例。优先 flash、banner、big_icon，缺图时可用同响应备用项或首字符。有效项少于三张可能只显示部分，无可用内容时区分 EMPTY 和无效响应。不要强制补齐或重复加标。核对 767/768 切换、空白收缩和各张卡独立曝光、点击及实际打开。

默认使用[弹窗](launch.md)。按[布局](layout.md)检查加载、空态和角标，按[事件指引](reporting.md)核对 show/click。卸载前调用 `sdk.destroy('#trio')`，路由已替换节点时用原元素引用。
