# 按一次真实展示核对归因

在 [协议源码](https://github.com/TeleMiniGame/OpenAPI-JS-SDK/blob/main/src/protocol.js) 对应的实际提交核对 reportEvent，另查 minigame.js 的 emit、entries.js 的 observe、video.js 的 preview。只在本地比较值，对外保留实例别名、布尔值、错误类别与计数。

| 环境 | 组件 GET /openapi/v4/game/slot | 事件 POST /api/wy/report/{event_id} |
|---|---|---|
| test | openapi-sandbox.minigame.ai | stats-sandbox.minigame.com |
| prod | openapi.minigame.ai | stats.minigame.com |

两者使用 HTTPS。默认自动签名和发送 show、click。`onEvent` 只观察，不补发。客户已有自报时先明确唯一发送方；明确保留自报才设 `autoReport: false`，回调仍可观察。不要将字符串 false 当布尔值。

## 证据链

1. **组件与回调。** configured 表示非空配置，mounted 表示 iframe 挂载。相交观察器按入口可见比例 ≥50%、连续 800ms、文档可见且无打开的 SDK 弹窗计 show。中途离开、隐藏或弹窗会中断计时。普通卡片需素材或回退就绪。另用 getBoundingClientRect 核实目标宽高和可点击区域。零宽元素也可能得到足够高的相交比例。同一挂载按 contentId 去重，真正重挂会开始新周期。实际点入口才算 click。历史分类标题可产生 kind=history 回调但不自动报游戏点击。vplay 仅回调。inline 无入口，不凭创建 iframe 补报。
2. **发出请求。** 在 Network 区分 OPTIONS 与 POST、阻断和实际派发。SDK 发送一次事件快照，keepalive 开启。落地跳转最多等约 150ms 让请求开始派发，不等回执。正在发送的合格事件不会因组件销毁主动取消。不要将重试或多次监听伪装成新曝光。
3. **归因与接收。** 比对实际条目的 slotId → slot_id，contentId → content_ids，大厅为 game_center。可用时由组件响应 request_id 或 requestId → requestId → session_id，正整数 position 以字符串传输。GameFlow 用原始页位置。其他组件有正位置也随事件发送。相同游戏在两个组件各自核对，不能用最近一次全局响应覆盖。HTTP 成功、JSON 数字 code=200 且 data.received>0 才表示接收成功。失败可在仍挂载时收到 reportError 的 eventType 和 code，不阻塞正常打开，不自动重发。
4. **后台入库。** 需要获准的后台记录按环境、时间窗、位置和事件匹配。回调、浏览器派发、接口接收、报表入库分列记录，任一层证据缺失就标未验证。
