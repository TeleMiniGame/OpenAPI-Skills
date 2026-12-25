# longBanner · 长横幅

按[宿主示例](host.md)初始化 sdk 与 [site](configuration.md)，在选定位置放 `<div id="banner"></div>`。

```js
await sdk.longBanner('#banner', {slotId: site.bannerSlot, size: 'auto'});
```

适合横向内容间隙，留可测宽度。size 支持 auto、720x90、746x90、750x200。自动模式按容器宽度选择，小于 600px 用 750x200，否则 746x90。按比例缩放，不把素材像素当固定 CSS 宽度。

从同次响应依次找 detail.banner_variants 中宽高匹配的图。失败换下一款，均失败时用第一款的真实图标、名称及角标回退。不要跨组件借图。检查 599/600 边界、手选尺寸、断图和 M 标，核对最终展示游戏的点击、曝光和链接一致。

默认使用[弹窗](launch.md)。按[布局](layout.md)检查加载、空态和角标，按[事件指引](reporting.md)核对 show/click。卸载前调用 `sdk.destroy('#banner')`，路由已替换节点时用原元素引用。
