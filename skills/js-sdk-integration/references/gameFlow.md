# gameFlow · 分页游戏库

按[宿主示例](host.md)初始化 sdk 与 [site](configuration.md)，在选定位置放 `<div id="library"></div>`。

```js
await sdk.gameFlow('#library', {slotId: site.flowSlot, initialRows: 2, pageSize: 10});
```

为内容主体留多行网格，按 banner、big_icon、图标及首字符回退，保留实际图片比例。当前列数取 1 + floor(容器宽度 / 300)，视口 ≥768 时最多 6 列，否则最多 2 列。调整外层宽度，不传 columns 或 mobileColumns。

initialRows 是首次及每次加载更多的行数，默认 5。pageSize 是请求页长，省略按 10，两者均为 1–50 整数。展示目标为行数乘列数，受可用项限制，可跨多次请求填充。显式 page_size 只传首页。续页沿用 request_id，不将其加入续页签名。SDK 校验会话与 total、跨页去重，指定过期或无效会话错误会从首页最多重启一次。首屏失败处理异常，追加失败检查已展示内容和重试按钮。

测缩放、加载更多、重复项、短页、失败重试和会话恢复。position 取原响应页偏移加项索引再加一，去重后可有间隙。按实际项目的 requestId 与 position 逐条核对，不用当前 DOM 索引重算。

默认使用[弹窗](launch.md)。按[布局](layout.md)检查加载、空态和角标，按[事件指引](reporting.md)核对 show/click。卸载前调用 `sdk.destroy('#library')`，路由已替换节点时用原元素引用。
