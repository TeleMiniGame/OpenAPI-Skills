# historyGames · 最近打开

按[宿主示例](host.md)初始化 sdk 与 [site](configuration.md)，在选定位置放 `<div id="recent"></div>`。

```js
await sdk.historyGames('#recent', {slotId: site.historySlot});
```

在返回访问的内容区放横向图标列表，图标优先，缺图尝试 big_icon、banner 或首字符。客户源 localStorage 按 environment、clientId、siteId（否则 hallSlot、historySlot 或空串）及 userId 隔离。共用 origin 的不同站点必须显式给不同稳定 siteId，入口和落地保持相同。仅传 historyGames 的 slotId 不会自动填补站点分区。

游戏 iframe 挂载时记录 ID，去重置顶，最多 20 项且逗号连接的 UTF-8 不超过 4096 字节。按 app_ids 获取当前位详情，按本地顺序还原。无记录不请求详情，列表隐藏。监听同页更新、其他同源标签的 storage 变化和页面缓存恢复；弹窗中可能延后到关闭。禁用存储时核对无历史仍能打开其他入口。最近打开不等于游戏存档、落地会话或大厅自己的历史，无法跨源直接读大厅存储。

标题仅在 history_url、hall_url 及返回游戏链接均为安全同源时可跳转。保留 recetlyplayed 拼写。标准小写语言路径在官方主机 ar/tr、商户站 zh/vi/ar/ja/ko/id/th/tr 时回退 en，可用包含 en 的 historyLanguages 数组指定支持语言。非标准路径不强行改写。标题 kind 为 history，不自动报游戏点击或写历史。验证空态、打开后更新、顺序、站点及用户切换、分类页和历史位自己的归因。

默认使用[弹窗](launch.md)。按[布局](layout.md)检查加载、空态和角标，按[事件指引](reporting.md)核对 show/click。卸载前调用 `sdk.destroy('#recent')`，路由已替换节点时用原元素引用。
