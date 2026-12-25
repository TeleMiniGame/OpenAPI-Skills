# 入口与游戏页面

## popup

`await sdk.bigCard('#featured', {slotId: site.gameSlot, mode: 'popup'});`

缺省行为。保留原生 dialog、品牌顶栏、关闭和新窗口按钮。检查弹层层级、滚动、安全区、关闭后的焦点与视频恢复。新窗口沿用实际 iframe 游戏地址，不重建 URL，不自制第二套弹窗。

## landing

```js
await sdk.bigCard('#featured', {
    slotId: site.gameSlot, mode: 'landing',
    landing: new URL('./landing.html', document.baseURI).href
});
```

优先复用同源全屏路由。省略 landing 时默认 /games/，子路径部署建议显式传正确路径。在[模板](../assets/landing.html)旁提供 games-sdk/ 和导出 site 的 site.js，或调整两条导入。落地页只需匹配的公开作用域字段，无需再次签名，可让 site.js 仅导出这些字段。入口和落地页都要显式保持环境一致。禁止传入其他来源。

同一标签页通过 sessionStorage 暂存选择 30 分钟，地址片段携带不透明标识。SDK 根据环境、clientId、库内站点分区、userId 和[组件字段](configuration.md)对应的 slot 值校验。`slotId` 只是挂载参数，落地页还需对应的 `gameSlot`、`hallSlot` 等。两个 bigCard 用不同 ID 时，为来源设置不同的同源路径或非敏感位置别名，在落地页从本站受控映射选择正确的 gameSlot。多站点用稳定 siteId。不要从查询参数接收任意游戏 URL 或凭据。

如果入口写入存储失败，跳转不会发生。把下面的处理合并进已有 onEvent，在入口提供 role="status" 的提示节点。

```js
function onEvent(event) {
    if (event.type === 'error' && event.code === 'STORAGE_UNAVAILABLE') {
        document.querySelector('#notice').textContent = '无法保存选择，请允许本站存储后再试。';
    }
}
```

框架应在客户端路由就绪、DOM 已挂载且片段仍在时调用 `const handle = await mountLaunch(el, site)`，离开时调用 `handle.destroy()`。路由先卸载则销毁迟到的 handle。SDK 会设置 URL 片段，哈希路由可能冲突，可另设普通静态路径。测首次进入、刷新、返回、过期、禁用存储和账号切换。恢复不会重新请求选游，刷新同一已打开会话不会反复写最近记录。遇 LAUNCH_EXPIRED 或 STORAGE_UNAVAILABLE 提示返回重新选择，不伪造会话。

## inline

```html
<div id="stage" style="height:75vh;height:75dvh;min-width:0"></div>
```

```js
await sdk.gameCenter('#stage', {slotId: site.hallSlot, mode: 'inline'});
```

直接载入大厅或首个有效游戏，列表组件不会在 iframe 外先展示选择列表。检查父容器有实际高度，iframe 有可见尺寸和正常内容。路由离开调用 destroy。运行中的 inline 游戏跨显示断点会保留。创建 iframe 不产生入口 show/click，不补发事件。

## 设备与归因

入口 displayOn 看视口。标准游戏链接的 /play/pc 与 /play/m 由 SDK 依据设备提示、系统和触摸信息选择，含平板。未知设备或非标准路径保持原样，大厅及历史分类不套用。弹窗、落地、内嵌及新窗口都保留链接中的查询和片段，包括已有 slot_id 和 request_id。不要重新编码、拼接或打印原始地址。
