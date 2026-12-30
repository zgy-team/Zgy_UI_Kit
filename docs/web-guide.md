# Web 组件库使用指南（Vue 3 + TypeScript / Tauri）

`@zgy-ui/tokens` 与 `@zgy-ui/vue` 为独立桌面应用（优先 Vue 3 + Tauri）提供原生 Web 渲染实现，与 Python / PySide `zgy_ui` 共享同一套 `design-tokens/tokens.json` 视觉规范，**零 PySide / Maya 运行时依赖**。

## 目录结构

```text
web/
  packages/
    tokens/   # @zgy-ui/tokens — 共享令牌 TS 常量、作用域 CSS 变量与 27 个 SVG 图标
    vue/      # @zgy-ui/vue    — 57 个 Vue 3 + TS 组件与 9 个节点视觉原语（./graph）
  apps/
    demo/     # @zgy-ui/demo   — 独立交互式组件演示站（可直接接入 Tauri WebView）
  scripts/
    check-budgets.mjs      # 产物体积 gzip 预算校验
    check-pack.mjs         # pnpm pack 外部消费端安装/类型/导入冒烟校验
    build-web-release.mjs  # 生成 Web 发布包 (.tgz) 与 zgy-ui-web-manifest.json
examples/
  tauri-starter/       # 独立 Tauri + Vue 3 参考模板（CI 已覆盖 Ubuntu/Windows 前端构建与 cargo check，物理窗口与安装包未实测）
```

## 开发与本地构建

需要 Node.js 22+ 与 pnpm 11+：

```bash
pnpm --dir web install
pnpm --dir web build          # 构建 @zgy-ui/tokens、@zgy-ui/vue 与 @zgy-ui/demo
pnpm --dir web check:budgets  # 校验 JS / CSS / ./graph 产物 gzip 体积预算
pnpm --dir web check:pack     # 打包 .tgz 并在临时外部消费项目中校验类型与 ESM 导入
pnpm --dir web typecheck      # 全工作区 tsc / vue-tsc 类型检查
pnpm --dir web test           # 运行 Vitest 组件与回归测试
pnpm --dir web bench          # 运行 happy-dom 大数据量与拖拽基准
pnpm --dir web dev            # 启动本地交互演示站
```

同步跨平台设计令牌：

```bash
python design-tokens/sync_tokens.py          # 从 design-tokens/tokens.json 重新生成 Python 与 Web 产物
python design-tokens/sync_tokens.py --check  # 校验产物与源令牌是否一致
```

## 接入 Vue 3 / Tauri 应用

1. 在入口文件中引入样式（作用域限定在 `.zgy-root` / `[data-zgy-theme]` 与弹层 `[data-zgy-portal]`，不污染全局 `:root` 或 `body`）：

```ts
import { createApp } from "vue";
import "@zgy-ui/vue/styles.css";
import App from "./App.vue";

createApp(App).mount("#app");
```

2. 使用 `ZThemeProvider` 包裹应用根节点（支持 `follow-system` 自动跟随系统明暗偏好）：

```vue
<script setup lang="ts">
import { ref } from "vue";
import { ZThemeProvider, ZCard, ZButton, type ZgyThemeId, type ZgyQualityTier } from "@zgy-ui/vue";

const theme = ref<ZgyThemeId>("liquid-dark");
const quality = ref<ZgyQualityTier>("full");
</script>

<template>
  <ZThemeProvider :theme="theme" :quality="quality" follow-system ambient>
    <ZCard title="Tool Panel" subtitle="Scoped Liquid Glass surface">
      <ZButton variant="primary">Run</ZButton>
    </ZCard>
  </ZThemeProvider>
</template>
```

> `@zgy-ui/tokens` 与 `@zgy-ui/vue` 均声明 `"sideEffects": ["**/*.css"]`，支持现代打包器安全摇树优化。

## 主题、画质降级与动效

- **Web 主题 ID**（共 5 套，源自 `design-tokens/tokens.json` 的 `themes` + `web_themes`）：
  - `liquid-dark`（兼容别名 `frosted-dark`）：暗色 **Liquid Glass** 光学材质（`ZThemeProvider` 共享缓存 SDF SVG `feDisplacementMap` 折射 + 清透晶面 + 方向性菲涅耳光边；列表/表格/树/日志数据行严格零逐行模糊）
  - `liquid-light`：日光磨砂白玻璃（`color-scheme: light`，使用原生 CSS `backdrop-filter` 与亮色高光斜边避免 Chromium 大面积 SVG 位移滤镜灰底合成）
  - `daiqing-dark`：黛青现代扁平深色（零模糊、清晰亮度层级）
  - `daiqing-light`：宣纸浅青现代扁平浅色（`color-scheme: light`，零模糊）
  - `heritage`：藏青现代扁平深色（零模糊、沉金强调色）
- **Python 端兼容**：`zgy_ui` 继续保持 `THEME_IDS = ("daiqing-dark", "heritage", "liquid-dark")` 与 API 1 完全不变。
- **画质档位**（`quality`）：`full` / `reduced` / `minimal`。`minimal` 档自动关闭全部 `backdrop-filter`、微颗粒肌理与指针高光，动效立即收敛。可搭配零空转定时器的 `usePerformanceGuard()`（迟滞升降级，对齐 Python `zgy_ui.performance`）按实测帧耗时自动切换。
- **切换过渡与缩减动效**：`ZThemeProvider` 在切主题时仅挂 `180ms` 短时 `data-zgy-switching` 过渡（`reduced` / `minimal` 下为 `0ms`）；自动响应 `prefers-reduced-motion: reduce`，也可通过 `reduced-motion` 属性显式开启；弹簧物理（`useSpring()`）自动收敛至即时生效，仅动画 `transform` / `opacity`。

## 从 GitHub Release 离线安装与校验

外部 Vue 3 / Tauri 工程可直接从 GitHub Release 下载已构建好的 Web `.tgz` 包与清单，无需克隆本仓库：

```bash
gh release download v1.19.2 -D ./zgy-release
python tools/verify_release_assets.py --dir ./zgy-release
npm install ./zgy-release/zgy-ui-tokens-1.19.2.tgz ./zgy-release/zgy-ui-vue-1.19.2.tgz
```

## 组件清单（共 57 个组件）

| 分类 | 组件 / Composable |
| --- | --- |
| 基础与主题（12） | `ZThemeProvider`（`followSystem`、`storageKey`）, `ZIcon`, `ZKbd`（键帽）, `ZButton`, `ZDivider`, `ZBadge`, `ZAlert`, `ZSkeleton`, `ZProgress`, `ZCard`, `ZLiquidGlass`（SDF SVG `feDisplacementMap` 折射 + 三通道色散 + 弹簧弹性；亮色模式使用原生 `backdrop-filter`）, `ZEmptyState` |
| 表单与工具控件（12） | `ZInput`, `ZTextarea`, `ZNumberInput`, `ZSlider`, `ZRangeSlider`（双滑块区间）, `ZCheckbox`, `ZRadioGroup`, `ZSwitch`, `ZSearchField`, `ZColorPicker`（HSV/RGB/HEX 与色板）, `ZTagInput`（多标签输入）, `ZDropZone`（纯视觉拖放目标） |
| 导航与布局（10） | `ZSidebar`（响应式自动切横向条）, `ZToolbar`, `ZStatusBar`, `ZTabs`（`line` / `segment`）, `ZSegmentedControl`（独立分段切换、`role="radiogroup"`）, `ZAccordion`（受控/非受控手风琴）, `ZStepper`（步骤条）, `ZPagination`（分页器）, `ZSplitPane`（窄屏自动垂直堆叠）, `ZTitleBar`（Tauri 无边框标题栏壳层、`data-tauri-drag-region`、Windows/macOS 布局） |
| 桌面检查器与弹层反馈（13） | `ZSplitButton`（分离按钮）, `ZSelect`（可搜索/分组下拉）, `ZMultiSelect`（搜索多选下拉）, `ZMenu`（嵌套子菜单）, `ZContextMenu`（右键 / `Shift+F10`）, `ZPopover`（自动避让浮层）, `ZConfirmPopover`（轻量行内确认）, `ZDialog`（焦点陷阱 + LIFO `Esc`）, `ZDrawer`（右/左/底滑出，与 `ZDialog` 共享 `useModalStack`）, `ZInspector`, `ZPropertyRow`（修改圆点与一键重置）, `ZTooltip`, `ZToastContainer` + `useToast()` |
| 高密度数据与代码（6） | `ZList`（虚拟滚动 20k 行）, `ZVirtualGrid`（二维虚拟网格 20k 项，零逐卡模糊）, `ZTable`（虚拟排序表 10k 行，支持列宽拖拽与列显隐）, `ZTree`（场景层级树）, `ZLogView`（虚拟化日志台、级别过滤、安全高亮、回到最新）, `ZCodeBlock`（行号与复制、零 `v-html`） |
| 节点画布视觉原语（`@zgy-ui/vue/graph`，9 + 几何辅助） | `ZGraphCanvas`（平移/光标缩放、`fitToBounds`、`centerOn`、`F`/`Ctrl+0`/`+`/`-` 与 `Fit` 按钮）, `ZGraphGroup`（可拖移/缩放分组框，支持 `scale` 换算）, `ZGraphMarquee`（框选矩形）, `ZGraphMinimap`（俯视小地图导航，已修正 letterbox 坐标偏移）, `ZGraphNode`, `ZGraphPort`（悬停事件）, `ZGraphEdge`（`highlighted` / `animated` / `draft`）, `ZBreadcrumb`, `ZCommandSearch`, `normalizeRect` / `rectsIntersect` / `selectIdsInRect` / `computeItemsBounds` / `snapToGrid` / `snapPointToGrid` / `computeViewportRect` |

> 注：表格按功能归类列出（总计 57 个导出组件 + `useZgyTheme`、`isLiquidTheme`、`useSpring`、`useToast`、`useShortcuts`、`matchesShortcut`、`usePerformanceGuard` 等组合式 API）。

## 节点编辑器边界说明

`@zgy-ui/vue/graph` **只提供纯粹的视觉与交互原语**（画布视口、分组框、框选矩形、小地图、节点外壳、端口插座、SVG 连线、选中状态、层级面包屑、可过滤搜索面板）。

- 工作流编译、模块封装、图拓扑校验、撤销/重做、DCC 通信与执行逻辑**必须由上层应用（例如 Workflow Studio）自行实现**。
- `ZCommandSearch` 支持模糊子序列匹配与安全字符级切片高亮，绝不对用户输入使用 `v-html`。
- `ZGraphCanvas` 将 `Space` 平移监听限定在画布聚焦范围内，并在 `window.blur` 清理状态。
- `ZGraphNode` / `ZGraphGroup` 支持 `scale` 缩放拖拽与 `locked` / `disabled`；`ZGraphPort` 支持 `multi` 与 `typeLabel`；`ZGraphEdge` 支持反向回环、`animated`、`draft` 预览、`arrow` 与 `deletable`；`ZBreadcrumb` 支持 `max-items` 溢出菜单折叠。

## 参考模板

独立 Tauri + Vue 3 最小参考工程位于 `examples/tauri-starter/`，演示了 `ZThemeProvider`（`follow-system`）、`ZTitleBar`、`ZSidebar`、`ZContextMenu`、`ZInspector`、`ZPropertyRow` 与 `ZDrawer` 的组合方式。该目录独立于 `web/` pnpm 工作区，原生 Rust / Tauri 编译与打包需在安装 Rust 工具链后自行执行。
