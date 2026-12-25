# 找到宿主中的唯一接入点

从 Skill 目录运行 `python scripts/inventory.py ../site`。输出框架线索和相对路径，不执行项目配置。按需核实 AGENTS.md、包管理器和锁文件、构建配置、首页路由、导航、布局组件、静态目录、环境注入、全局样式、CSP、既有 SDK 及事件处理。没有 Python 时按上述清单手动盘点，不执行未知配置。脚本有深度、文件大小、总量上限，跳过常见私有及生成目录，partial 表示需再核对。结果是候选，尤其检查函数导入别名、封装、服务端模板、嵌套项目和服务工作线程。

查看 `runtime_checks` 中各相对目录的 `missing` 和 `invalid`。`standard` 表示文件名齐全，仍要检查异常文件。`partial_or_legacy` 可能是残缺资源、旧版或改名构建。`check_runtime_files` 提醒核查，不能仅凭 minigame.js 或结构检查确认可用。标准自托管目录按[原版本核验](prepare.md)做 `--check`。遇到 `review_custom_build`、合并或哈希文件时对照构建清单、实际导入及浏览器资源加载，文件名不同本身不足以判定失败。扫描可能漏掉改名产物，需人工核实。

确认版本和资源后复用已有 sdk，检查目标位置是否已经挂载。一个页面上下文按同一配置共享一个实例，每个位置有独立空容器。普通重渲染不触发挂载，路由卸载只销毁自己的元素。不要把 SDK 挂在框架还会接管子节点的节点上。账号、环境或商户改变时统一销毁旧实例，重建配置。

## 原生网页与静态模板

假设页面、[配置模块](configuration.md) site.js 与 games-sdk/ 同级，site 导出具名 site。示例新增一个大卡，组件指引中的片段替换对应挂载代码。服务端模板生成真实静态前缀，禁止在模板求值时执行 SDK。失败只显示安全分类。

```html
<div id="featured"></div>
<p id="notice" role="status"></p>
<script type="module">
    import { createMiniGame } from './games-sdk/minigame.js';
    import { site } from './site.js';
    try {
        const sdk = createMiniGame(site);
        await sdk.bigCard('#featured', {slotId: site.gameSlot});
    } catch {
        document.querySelector('#notice').textContent = '暂时无法加载游戏';
    }
</script>
```

模块脚本默认延迟到文档解析后执行。局部导航时在页面控制器保存 sdk 和原始元素引用，替换 DOM 前调用 `sdk.destroy(element)`，仅整个页面退出时用 `sdk.destroy()`。不要因后台切换就销毁。多位并行时单独处理每位失败，可用 Promise.allSettled。

## 客户端模块与子路径

在原生静态模块中用 `new URL('./games-sdk/minigame.js', import.meta.url)` 以该模块位置为准。Vite 的 public/ 目录在浏览器地址中省略 public，使用实际 BASE_URL。以下 sdk-client.js 供框架共用，site 须为稳定配置。改变配置时先由宿主整体销毁并重建该服务。

```js
import { site } from './site.js';
let loading;
export function getSDK() {
    const base = new URL(import.meta.env.BASE_URL, document.baseURI);
    const url = new URL('games-sdk/minigame.js', base).href;
    return loading ??= import(/* @vite-ignore */ url)
        .then(({createMiniGame}) => createMiniGame(site))
        .catch(error => { loading = undefined; throw error; });
}
```

相对 BASE_URL 在深层路由可能解析到错误目录，改用站点明确的部署前缀（末尾带 /）。确认生产构建后所有依赖、动态样式和图片仍同版同目录。若构建器改写动态导入，改由自托管原生外部模块加载。静态资源跨域时检查模块 CORS、MIME 和缓存。

## React 和 Next.js

```jsx
'use client';
import { useEffect, useRef } from 'react';
import { getSDK } from './sdk-client.js';

export function Featured({slotId}) {
    const host = useRef(null);
    useEffect(() => {
        const el = host.current;
        let active = true, owner;
        getSDK().then(sdk => {
            if (!active) return;
            owner = sdk;
            return sdk.bigCard(el, {slotId});
        }).catch(() => {
            if (active) el.setAttribute('aria-label', '游戏加载失败');
        });
        return () => { active = false; owner?.destroy(el); };
    }, [slotId]);
    return <div ref={host} />;
}
```

StrictMode 首次清理后旧异步结果会被忽略。不要将每次创建的配置对象列为依赖。Next.js App Router 保留客户端边界，Pages Router 同样在 effect 调用。把上面 getSDK 的 base 换成含 basePath 的实际 public 前缀，如 `new URL('/shop/', location.origin)`，Webpack 构建用 `import(/* webpackIgnore: true */ url)`，其他构建器确认输出能从该地址加载。不要在服务端模块顶层访问浏览器对象。

## Vue 3 和 Nuxt

```vue
<template><div ref="host"></div></template>
<script setup>
import { ref, onMounted, onActivated, onDeactivated, onBeforeUnmount, watch } from 'vue';
import { getSDK } from './sdk-client.js';
const props = defineProps({slotId: {type: String, required: true}});
const host = ref(null);
let generation = 0, active = false, owner, el;
async function start() {
    if (active || !host.value) return;
    active = true;
    const current = ++generation;
    el = host.value;
    try {
        const sdk = await getSDK();
        if (current !== generation) return;
        owner = sdk;
        await sdk.bigCard(el, {slotId: props.slotId});
    } catch {
        if (current === generation) el.setAttribute('aria-label', '游戏加载失败');
    }
}
function stop() {
    active = false;
    generation++;
    owner?.destroy(el);
    owner = undefined;
}
onMounted(start);
onActivated(start);
onDeactivated(stop);
onBeforeUnmount(stop);
watch(() => props.slotId, () => { if (active) { stop(); start(); } });
</script>
```

清理放在 onBeforeUnmount 以保留元素，也可在 onUnmounted 用保存的原引用。Nuxt 在 setup 读取配置，将服务放在客户端插件或 .client.vue 内使用，按 app.baseURL 解析 public 资源。需要时用 ClientOnly 包装。SSR 与 hydration 保留空容器，等客户端挂载再使用存储或 DOM。测试 KeepAlive 返回、动态路由和快速切页。
