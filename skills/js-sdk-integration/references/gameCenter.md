# gameCenter · 固定大厅入口

按[宿主示例](host.md)初始化 sdk 与 [site](configuration.md)，在选定位置放 `<div id="hall" class="lobby-slot"></div>`。

```js
await sdk.gameCenter('#hall', {slotId: site.hallSlot, variant: 'compact'});
```

优先复用网站已有同站固定入口。导航栏用 compact，内容区可省略 variant。按钮文案可设 title，留出图标、文字及触摸空间，不将按钮嵌套在另一个链接内。无需游戏封面或额外 M 标。

必须由对应大厅位返回可信 HTTPS hall_url，允许 items 为空。点击先按原展示记录 click，再刷新大厅地址，新的打开请求标识可能不同。保留原链接与归因，禁止拼接公开主页。核验弹窗、同源落地或有高度的 inline，大厅入口以 game_center 归因。刷新失败看 error，不能以点击代替打开成功。

默认使用[弹窗](launch.md)。按[布局](layout.md)检查加载、空态和角标，按[事件指引](reporting.md)核对 show/click。卸载前调用 `sdk.destroy('#hall')`，路由已替换节点时用原元素引用。

## 导航中的实际宽度

SDK 根元素使用 inline-size 容器查询。flex 导航中只有 min-width: 0 的自动宽度外壳可能收缩到零，即便收到 show 也可能点不到。给紧凑大厅外层明确的非零基准，例如下例，再测窄屏、键盘焦点、实际可点击区域和关闭恢复。

```css
nav .lobby-slot { flex: 0 1 7rem; min-width: 6rem; }
```
