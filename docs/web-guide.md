# Web 组件库使用指南（Vue 3 + TypeScript / Tauri）

`@zgy-ui/tokens` 与 `@zgy-ui/vue` 为独立桌面应用（优先 Vue 3 + Tauri）提供原生 Web 渲染实现，与 Python / PySide `zgy_ui` 共享同一套 `design-tokens/tokens.json` 视觉规范，**零 PySide / Maya 运行时依赖**。

## 目录结构

```text
web/
  packages/
    tokens/   # @zgy-ui/tokens — 共享令牌 TS 常量、作用域 CSS 变量与 SVG 图标
    vue/      # @zgy-ui/vue    — Vue 3 + TS 组件库与节点视觉原语（./graph）
  apps/
    demo/     # @zgy-ui/demo   — 独立交互式组件演示站（可直接接入 Tauri WebView）
```

## 开发与本地构建

需要 Node.js 22+ 与 pnpm 11+：

```bash
pnpm --dir web install
pnpm --dir web build       # 构建 @zgy-ui/tokens、@zgy-ui/vue 与 @zgy-ui/demo
pnpm --dir web typecheck   # 全工作区 tsc / vue-tsc 类型检查
pnpm --dir web test        # 运行 Vitest 组件与无障碍测试
pnpm --dir web bench       # 运行 happy-dom 大数据量与拖拽基准
pnpm --dir web dev         # 启动本地交互演示站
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

2. 使用 `ZThemeProvider` 包裹应用根节点：

```vue
<script setup lang="ts">
import { ref } from "vue";
import { ZThemeProvider, ZCard, ZButton, type ZgyThemeId, type ZgyQualityTier } from "@zgy-ui/vue";

const theme = ref<ZgyThemeId>("liquid-dark");
const quality = ref<ZgyQualityTier>("full");
</script>

<template>
  <ZThemeProvider :theme="theme" :quality="quality" ambient>
    <ZCard title="Tool Panel" subtitle="Scoped Liquid Glass surface">
      <ZButton variant="primary">Run</ZButton>
    </ZCard>
  </ZThemeProvider>
</template>
```

## 主题、画质降级与动效

- **主题 ID**（与 Python 完全一致）：
  - `liquid-dark`（兼容别名 `frosted-dark`）：统一真实 **Liquid Glass** 光学材质（`ZThemeProvider` 共享缓存 SDF SVG `feDisplacementMap` 折射 + 清透低模糊晶面 + `1.5px` 菲涅耳光边，覆盖工具栏/侧栏/卡片/统计卡/状态栏/弹窗/菜单/按钮/节点；列表、表格、树与日志行内严格零逐行模糊）
  - `daiqing-dark`：黛青现代扁平深色（零模糊、清晰亮度层级）
  - `heritage`：藏青现代扁平深色（零模糊、沉金强调色）
- **画质档位**（`quality`）：`full` / `reduced` / `minimal`。`minimal` 档自动关闭 `backdrop-filter`、微颗粒肌理与指针高光，动效立即收敛。可搭配零空转定时器的 `usePerformanceGuard()`（迟滞升降级，对齐 Python `zgy_ui.performance`）按实测帧耗时自动切换。
- **减少动效**：自动响应系统 `prefers-reduced-motion: reduce`，也可通过 `reduced-motion` 属性显式开启；交互过渡与弹簧物理（`useSpring()`）自动收敛至即时生效，仅使用 `transform` / `opacity`。

## 组件清单

| 分类 | 组件 / Composable |
| --- | --- |
| 基础与主题 | `ZThemeProvider`, `ZIcon`, `ZButton`, `ZDivider`, `ZBadge`, `ZAlert`, `ZSkeleton`, `ZProgress`, `ZCard`, `ZLiquidGlass`（SDF SVG `feDisplacementMap` 光学折射 + 三通道色散 + 弹簧弹性）, `ZEmptyState` |
| 表单与输入 | `ZInput`, `ZTextarea`, `ZNumberInput`, `ZSlider`, `ZCheckbox`, `ZRadioGroup`, `ZSwitch`, `ZSearchField` |
| 导航与布局 | `ZSidebar`（响应式自动切横向条）, `ZToolbar`, `ZStatusBar`, `ZTabs`（`line` / `segment`）, `ZSplitPane`（窄屏自动垂直堆叠） |
| 弹层与反馈 | `ZSelect`（可搜索/分组下拉）, `ZMenu`（嵌套子菜单 / 右键菜单）, `ZPopover`（自动避让浮层）, `ZDialog`（焦点陷阱 + `Esc`）, `ZTooltip`, `ZToastContainer` + `useToast()` |
| 高密度数据 | `ZList`（虚拟滚动 20k 行）, `ZTable`（虚拟排序表 10k 行）, `ZTree`（场景层级树）, `ZLogView`（虚拟化日志台、级别过滤、安全高亮、回到最新） |
| 节点视觉原语（`@zgy-ui/vue/graph`） | `ZGraphNode`, `ZGraphPort`, `ZGraphEdge`, `ZBreadcrumb`, `ZCommandSearch` |

## 节点编辑器边界说明

`@zgy-ui/vue/graph` **只提供纯粹的视觉与交互原语**（节点外壳、端口插座、SVG 连线、选中状态、层级面包屑、可过滤搜索面板）。

- 工作流编译、模块封装、图拓扑校验、撤销/重做、DCC 通信与执行逻辑**必须由上层应用（例如 Workflow Studio）自行实现**。
- `ZCommandSearch` 支持模糊子序列匹配与安全字符级切片高亮，绝不对用户输入使用 `v-html`。
- `ZGraphNode` 支持 `scale` 缩放拖拽、`locked` 与 `#actions`；`ZGraphPort` 支持 `multi` 与 `typeLabel`；`ZGraphEdge` 支持反向回环、`draft` 预览、`arrow` 与 `deletable`；`ZBreadcrumb` 支持 `max-items` 溢出菜单折叠。
