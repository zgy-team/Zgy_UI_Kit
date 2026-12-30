<div align="center">

<img src="docs/logo.svg" width="80" alt="Zgy UI Kit">

# Zgy UI Kit

**跨平台通用设计系统 · 一套视觉语言，两套原生渲染实现**

为独立桌面软件（优先 **Vue 3 + TypeScript / Tauri**）与传统 Python/DCC 工具（**PySide2 / PySide6**）提供统一设计令牌、克制磨砂玻璃与精致扁平主题。

[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.19.2-2E5A6F)](https://github.com/zgy-team/Zgy_UI_Kit/releases)
[![Web](https://img.shields.io/badge/Web-Vue%203%20%7C%20TypeScript-4D78A8)](docs/web-guide.md)
[![Qt](https://img.shields.io/badge/Qt-PySide2%20%7C%20PySide6-134155)](#python--pyside-快速开始)

[下载](https://github.com/zgy-team/Zgy_UI_Kit/releases) · [Web 指南](docs/web-guide.md) · [Python 接入](docs/usage.md) · [组件手册](docs/components.md) · [架构契约](docs/architecture.md) · [更新记录](CHANGELOG.md)

</div>

## 界面预览

### Web 端真实预览（Vue 3 + TypeScript / Tauri）

![Web 液态玻璃暗色预览](docs/web-liquid-dark.png)

[液态玻璃暗色](docs/web-liquid-dark.png) · [日光液态玻璃](docs/web-liquid-light.png) · [节点画布原语](docs/web-node-graph.png)

### Python / Qt 真实渲染

![真实 Qt 组件预览](docs/component-studio.png)

[磨砂玻璃](docs/component-studio.png) · [交互四态](docs/liquid-interaction.png) · [背景图实景](docs/liquid-dark.png) · [黛青扁平](docs/component-flat.png) · [藏青扁平](docs/component-heritage.png) · [树 / 表格 / 标签页 / 分割器](docs/component-overlays-data.png) · [菜单](docs/component-menu.png) · [弹窗](docs/component-dialog.png)

Web 端交互式演示站位于 `web/apps/demo/`，运行 `pnpm --dir web dev` 即可体验全部主题、画质档位、虚拟列表、日志台与节点视觉原语。

## 功能与目标

- [x] 单一权威设计令牌源（`design-tokens/tokens.json` + 27 个 SVG 图标），通过 `sync_tokens.py` 同步驱动 Python 与 Web
- [x] 共享主题规范：Web 端提供 2 套 **Liquid Glass**（`liquid-dark`、`liquid-light`）+ 3 套精致扁平主题（`daiqing-dark`、`daiqing-light`、`heritage`）；Python 端保持 `THEME_IDS = ("daiqing-dark", "heritage", "liquid-dark")` 兼容，零全局样式污染
- [x] 完整 **Web 组件库（`@zgy-ui/tokens` + `@zgy-ui/vue`，共 57 个组件）**：按钮、**分离按钮 `ZSplitButton`**、**键帽 `ZKbd`**、**行内二次确认 `ZConfirmPopover`**、**代码预览块 `ZCodeBlock`**、**步骤条 `ZStepper`**、**分页器 `ZPagination`**、**独立分段切换 `ZSegmentedControl`**、**手风琴 `ZAccordion`**、输入、文本域、数字步进、滑块、**双滑块 `ZRangeSlider`**、复选框、单选组、开关、搜索、**颜色选择器 `ZColorPicker`**、**标签输入 `ZTagInput`**、**文件拖放区 `ZDropZone`**、下拉、**多选下拉 `ZMultiSelect`**、Popover、弹窗、**侧滑抽屉 `ZDrawer`**、菜单、**右键菜单 `ZContextMenu`**、**无边框标题栏 `ZTitleBar`**、**检查器 `ZInspector` / `ZPropertyRow`**、侧栏、工具栏、状态栏、标签、卡片、**`ZLiquidGlass` 光学折射透镜**、分割面板、Tooltip、Alert、Skeleton、Toast、虚拟化列表（20k 行）、**虚拟化缩略图网格 `ZVirtualGrid`（20k 项）**、虚拟化排序表格（10k 行，支持**列宽拖拽与列显隐**）、可过滤场景树、虚拟化日志台（10k 行）及 `useShortcuts()` 快捷键组合式 API
- [x] 节点编辑器纯视觉原语（`@zgy-ui/vue/graph`，共 9 个原语 + 纯几何辅助函数）：`ZGraphCanvas`（含 `fitToBounds`、`centerOn`、`F` / `Ctrl+0` / `+` / `-` 与 `Fit` 按钮）、`ZGraphGroup`、`ZGraphMarquee`、`ZGraphMinimap`（修正 letterbox 点击偏移）、`ZGraphNode`、`ZGraphPort`（端口悬停事件）、`ZGraphEdge`（`highlighted` 关联高亮）、`ZBreadcrumb`、`ZCommandSearch`、`selectIdsInRect` / `computeItemsBounds` / `snapToGrid` / `snapPointToGrid` / `computeViewportRect`（不含工作流编译、DCC 通信或执行逻辑）
- [x] 独立 Web 交互演示站（`web/apps/demo/`），支持 5 主题切换、画质档位与 `Auto (Guard)` 自适应性能监测、缩减动效与 `380 / 740 / Full` 宽度预览；另附独立 Tauri 参考模板 `examples/tauri-starter/`
- [x] 完整保留 **Python / PySide UI Kit（`zgy_ui`）** API 1 兼容，继续服务 Maya 2024–2027 与独立 Python 工具
- [x] `full` / `reduced` / `minimal` 三档画质自适应、键盘操作、焦点陷阱、禁用语义与 `prefers-reduced-motion`
- [x] 固定版本、离线缓存、SHA256 校验与回退的 Python 更新通道（`zgy_ui/update.py`）
- [ ] 真实 Tauri 原生桌面打包窗口与真实浏览器 GPU 帧率实测
- [ ] 真实物理 125 / 150% 显示器缩放验收（已完成物理双屏 100% / 96 DPI、交互式 Maya 2024 & 2027 GUI `workspaceControl` 停靠与硬件 GPU Chromium 实测）

## Web / Vue 3 + Tauri 快速开始

```bash
pnpm --dir web install
pnpm --dir web build       # 构建 @zgy-ui/tokens、@zgy-ui/vue 与 @zgy-ui/demo
pnpm --dir web dev         # 启动独立交互式演示站
```

```vue
<script setup lang="ts">
import "@zgy-ui/vue/styles.css";
import { ZThemeProvider, ZCard, ZButton } from "@zgy-ui/vue";
</script>

<template>
  <ZThemeProvider theme="liquid-dark" quality="full" ambient>
    <ZCard title="Zgy UI Kit" subtitle="Vue 3 + Tauri">
      <ZButton variant="primary">Run</ZButton>
    </ZCard>
  </ZThemeProvider>
</template>
```

完整组件列表、画质降级与节点原语边界见 [Web 指南](docs/web-guide.md)。

## Python / PySide 快速开始

在已有 PySide2 或 PySide6 的 Python 环境安装固定版本（无 Node / Web 依赖）：

```bash
python -m pip install --no-deps "git+https://github.com/zgy-team/Zgy_UI_Kit.git@v1.19.2"
```

```python
from zgy_ui.qt import QtWidgets
from zgy_ui.theme import apply_theme

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
window = QtWidgets.QWidget()
window.setWindowTitle("My Tool")
apply_theme(window, "liquid-dark")   # 仅作用于当前窗口树，不修改全局 QSS
window.resize(640, 420)
window.show()
```

详细控件示例、离线安装与更新器说明见 [组件手册](docs/components.md)、[接入指南](docs/usage.md) 与 [通用更新器](docs/generic-updater.md)。

## 最近更新

| 版本 | 主要变化 |
| --- | --- |
| **1.19.2** | 修复 `tools/maya_gui_verify.py` 在未初始化 `mayapy`（`maya.cmds` 空模块无 `about`）下的 `AttributeError` 崩溃（覆盖 Maya 2024–2027 实测），为 Demo `index.html` 补充内联 SVG `<link rel="icon">` 消除 `/favicon.ico` 404 |
| **1.19.1** | `poteto-mode` 全量缺陷审计先复现后修复 29 项根因：修复嵌套模态 `Tab` 劫持、抽屉/弹窗点击背景 LIFO、`ZVirtualGrid` 多选反选与无 `selectedKey` 键盘、`ZMultiSelect` 子按钮按键、`ZSegmentedControl`/`ZAccordion` 重排 `:ref`、`ZColorPicker`/`ZRangeSlider`/`ZTable` 指针释放与边界、`ZSplitButton`/`ZContextMenu` 禁用关菜单、`useShortcuts` `defaultPrevented`/`+`、`ZTagInput`/`ZDropZone`/`ZLiquidGlass`/`ZInspector`/`ZPagination`/`ZCodeBlock`/`ZTitleBar`、`ZGraphCanvas`/`ZGraphNode`/`ZGraphGroup`/`ZGraphPort`/`ZGraphMinimap`、CSS `checkbox`/`alert`/`gnode`/`ggroup`/`cmd__kbd`/`ghost:hover`/`minimal` 不透明令牌/嵌套扁平隔离、`verify_release_assets.py` 路径遍历与 schema 校验、`maya_gui_verify.py` 宿主 QSS 兼容、`build-web-release.mjs` `--ref`/脏树校验、Python `MotionButton` 无 NumPy 磨砂与全量 `LensCache` 释放及 `tauri-starter` `beforeDev/BuildCommand` |
| **1.19.0** | 新增 **`ZSegmentedControl`**（`role="radiogroup"` 弹簧滑动分段切换）与 **`ZAccordion`**（受控/非受控手风琴折叠容器，全库达 57 个组件）；修复 `ZGraphMinimap` `xMidYMid meet` letterbox 坐标偏移与 `ZGraphCanvas` `deltaY === 0` 横向滚轮误缩放；`ZGraphCanvas` 新增 `centerOn` 与 `+`/`=`/`-` 快捷键，`geometry.ts` 新增 `snapToGrid` / `snapPointToGrid` / `computeViewportRect`；CI `web` 任务补齐双端 5 资产联合校验（`verify_release_assets.py`） |
| **1.18.2** | 修复 Issue #1：`materials.css` 统一 `reduced` 覆写严格限定到液态主题，并移除 `ZGraphCanvas` / `ZGraphGroup` / `ZGraphMinimap` 的无条件 scoped `backdrop-filter`，新增 5×3×8=120 项真浏览器 `getComputedStyle` 矩阵校验 |
| **1.18.1** | 修复 `ZGraphCanvas` 放大后节点文字发虚（移除常驻 `will-change: transform`、改用 2D `translate`）与 `ZGraphPort` 长类型标签挤压端口名 |
| **1.18.0** | 新增 `ZMultiSelect`、`ZRangeSlider`（55 组件）与 `ZThemeProvider` `storageKey` 持久化；消除打包脚本 `DEP0190` 告警；完成全站 5 标签页 ARIA 可访问名称审计 |
| **1.17.0** | 修复 Tauri v2 CI 双平台构建失败（图标与 GNU `tar` 路径），新增 `ZCodeBlock`、`ZStepper`、`ZPagination`、WebKit 三引擎 E2E、5 主题 WCAG AA 对比度门禁与 `tools/verify_release_assets.py` |
| **1.16.0** | 确立 Python + Web 双端 5 资产发布链路、可编译 `examples/tauri-starter/` 与 CI、新增 `useShortcuts` / `ZKbd` / `ZSplitButton` / `ZConfirmPopover`、Firefox E2E 与 `tools/maya_gui_verify.py` |
| **1.15.0** | 新增 `ZVirtualGrid`（20k）、`ZColorPicker`、`ZTagInput`、`ZDropZone`、`ZTable` 列宽拖拽与显隐、`graph/geometry.ts`、`fitToBounds` / `Fit` 与端口悬停高亮 |
| **1.14.0–1.14.3** | 新增 `liquid-light` / `daiqing-light` 浅色主题、`ZContextMenu` / `ZTitleBar` / `ZDrawer` / `ZInspector` / `ZPropertyRow`、`ZGraphCanvas` / `ZGraphGroup` / `ZGraphMarquee` / `ZGraphMinimap`、Playwright E2E、`check:budgets` 与 `check:pack`，并修复 `reduced` `8px` 层叠与 `ZLiquidGlass` 亮色渲染 |
| **1.13.13** | 柔化 `Liquid Glass` 子栏、表头、徽章与输入槽位底色，保持数据行零 `backdrop-filter` |
| **1.13.12** | `poteto-mode` 全量审计先复现后修复 23 项真实缺陷：修复退场 Teleport 弹层残留 `data-zgy-refract="on"`、自属性 `.zgy-overlay-surface`（`ZSelect`/`ZMenu`/`ZPopover`/`ZTooltip`）漏配玻璃态、`quality="minimal"` 漏关模糊、CSS 打包顺序覆盖与 `ZInput` 校验色丢失、`.zgy-specular:active` 扁平主题漏光、`ZTable`/`ZGraphNode`/`ZCommandSearch`/`ZTree` 键盘与 `pointercancel`、`ZDialog` LIFO 叠层、`ZSlider`/`ZNumberInput` 拖曳提交、`ZSidebar` 横滚截断、`ZTabs` 首帧跳滚、`ZLogView` 自动置底、`ZList` 锚点重置及 SSR `useId`；修复 Python `MotionValue` 冷却误消耗、`LiquidSegments` 不等宽偏移、`SearchField` 只读 Escape、`GlassMenu` 已删源防护与主题保持、`CompactItemDelegate` 非 `QWidget` 父对象、`_draw_frosted_bg`/`minimal` 泄漏、`MotionSlider` 方向/反转/隐藏、`LensCache` 切扁平清理、`sync_tokens.py` `liquid-light` 别名与 `build_release.py` 校验对齐 |
| **1.13.11** | `liquid-dark` 全量升级为通透高光液态玻璃（Apple iOS 26 / visionOS 风格）：升级 `glass_blur: 18px`、`glass_saturate: 195%`、`glass_brightness: 1.12`、暖金暮色与深青光场、`22px` 大圆角卡片与 `999px` 全圆胶囊按钮（真实 `backdrop-filter` + 柔光乳白内厚度 + 亮白外棱，移除暗黑外框）；提升 `[data-zgy-quality]` 选择器权重击败 `<style scoped>` 覆盖；修复暖金光场上禁用态文字对比度并升级 `ZEmptyState`、`ZLiquidGlass` 与演示光学舞台 |
| **1.13.10** | 消除 Liquid Glass 按钮与胶囊的廉价均匀白边/顶白线：用暗色物理接触外框 + `mask-composite: exclude` 方向性菲涅耳斜边 + 柔和内体积光替代均匀白描边；移除 `ZLiquidGlass` 双层均匀白环；修复嵌套 `ZTabs` 时外层 `line` 变体 `height: 2px` 压扁内层 `segment` 滑块的 Bug |
| **1.13.9** | 收口剩余审计缺口：`ZButton` 禁用/加载态复位高光、`ZTabs` rAF `ResizeObserver` 滑块同步、`ZSlider`/`ZCommandSearch` 去硬编码色、`ZTooltip` 精确视口钳位/模态层级/滚动隐藏、`ZToastContainer` 常驻 live 区域与精确暂停续计、`ZSplitPane`/`ZSidebar` 防 `ResizeObserver` 抖动、`ZTree` 过滤折展与键盘滚入、`ZGraphNode` 拖曳事件配对、Python `auto/minimal` 冷却探测恢复、`FlowLayout.__del__` 防护及 `build_release.py` Py3.8/保留名校验 |
| **1.13.8** | 全量 `poteto-mode` 缺陷审计与根因修复：弹窗内嵌套弹层层级、全局 `useDismiss` 栈、虚拟化缩数据钳位、`ZThemeProvider` 可写 setter 与滤镜交接、`ZCommandSearch`/`ZGraphNode`/`ZGraphEdge`/`ZSelect`/`ZDialog`/`ZCard`/`ZToast`/`ZNumberInput`/`ZSlider`/`useSpring` 缺陷、扁平主题 `reduced` 模糊隔离、Python `MotionValue` 重入、`MotionSlider` 信号、`parse_color` 浮点透明、`LiquidSegments` 隔离、`GlassMenu` 主题保持、`AnimatedProgressBar`/`CollapsiblePanel`/`FlowLayout`/`CompactItemDelegate` 与 `build_release.py` 校验 |
| **1.13.7** | 将整套 **`liquid-dark`** 主题统一升级为真正的液态玻璃：`ZThemeProvider` 共享缓存 SVG `feDisplacementMap` 折射滤镜 + 清透低模糊晶面层级（工具栏/侧栏/卡片/统计卡/状态栏/弹窗/菜单/按钮/节点全统一）+ 可折射建筑光场网格（扁平主题与长列表行零影响） |
| **1.13.6** | 新增光学折射组件 **`ZLiquidGlass`**（参考 `rdev/liquid-glass-react`：分桶缓存 SDF 圆角棱边 SVG `feDisplacementMap` + 边缘遮罩三通道 RGB 色散 + 双层 `screen`/`overlay` 动态光边 + 弹簧弹性回弹，共 34 个组件）、重构 Liquid Glass 质感与可打断弹簧引擎 **`useSpring`** |
| **1.13.5** | 补全 7 个高频 Web 组件缺口（`ZTable` 虚拟排序表、`ZTree` 场景大纲树、`ZRadioGroup`、`ZPopover`、`ZAlert`、`ZSkeleton`、`ZStatusBar`），全库达 33 个组件；新增 `overlay_bg` / `table_stripe` / `tree_guide` / `status_bar_bg` / `focus_ring` 主题令牌；新增交互式 Design System & Theme Studio |
| **1.13.4** | 精雕视觉与手感：`base.css` 聚焦环、玻璃顶光衰减、卡片平滑折叠、`ZSwitch` 弹性拉伸、`ZCheckbox` 弹入、`ZSlider` 浮动数值气泡、`ZProgress` 微光泽、Toast 动作按钮与倒计时进度线、`usePerformanceGuard` 自适应守卫、列表/日志 rAF 滚动合并与零分配快路径；固化 6 步发版流程进 `AGENTS.md` |
| **1.13.3** | 精修节点编辑器纯视觉原语：缩放感知拖拽与锁定、`multi` 胶囊端口与类型徽章、反向回环/草稿/箭头/可删除连线、`ZBreadcrumb` 溢出下拉、`ZCommandSearch` 模糊匹配分组；升级交互演示站 |
| **1.13.2** | 深化桌面级交互：`ZMenu` 嵌套子菜单与右键触发、`ZSelect` 分组/清除/尺寸/首字母定位、`ZNumberInput` 标签拖曳微调与滚轮、`ZSlider` 刻度与双击复位、`ZList` 多选与动态高度、`ZLogView` 安全搜索高亮/级别计数/回到最新、`ZDialog` 尺寸预设、`ZTooltip` 智能避让翻转 |
| **1.13.1** | 精修 Web **Liquid Glass** 定向折射发丝边与半透晶面控件；为弹层/菜单/对话框/Tooltip/Toast 接入可打断 GPU 过渡；修复侧栏与标签页首帧指示器滑动闪烁；统一数字 `tabular-nums` |
| **1.13.0** | 升级为**跨平台通用设计系统**：新增单一权威 `design-tokens/` 与同步器；新增独立 Web 包 **`@zgy-ui/tokens`**、**`@zgy-ui/vue`**（含虚拟化列表/日志台与 **`./graph`** 节点视觉原语）及 **`web/apps/demo/`** 交互演示站；Python `zgy_ui` 完全保持 API 1 兼容并接入统一令牌 |
| **1.12.6** | 转向克制现代**磨砂玻璃（Frosted Glass）**：中性深石墨柔光背景、平滑磨砂 + 2.5% 微颗粒肌理与极细 1px 发丝边；保留全部 API 1 / 主题 ID 兼容 |
| **1.12.5** | 石墨灰 Liquid Glass 重构与全主题低饱和护眼配色 |
| **1.12.4** | 新增内置柔和模糊环境光场 `ambient_backdrop()` 与半透折射玻璃质感 |
| **1.12.3** | 修正暗色背景图上的 Liquid Glass 光学透射与半透层次 |
| **1.12.2** | 全面去灰雾与按钮质感重制，统一 `33px` 桌面控件高度并完成 Maya 2024–2027 `mayapy` 实测 |
| **1.12.1** | 新增 `FlowLayout` 与 `GlassSplitter(stack_below=...)` 自动堆叠 |
| **1.12.0** | 动态指针追踪高光、对侧内折射焦散与悬停微弹性 |
| **1.11.0** | Liquid Glass 物理晶体光学重构（凸超椭圆斯涅尔折射） |
| **1.10.0** | 扁平主题重调、`StatusBadge` / `CompactItemDelegate` 与 CI 回归 |
| **1.9.0** | 窗口级性能自适应降级、Blender 伴生适配示例与架构契约 |

[完整版本记录](CHANGELOG.md) · [验证记录](docs/validation.md) · [开发协作](AGENTS.md)

## 开源许可

[Apache-2.0](LICENSE)：可用于独立工具、商业项目或再分发，保留原许可、版权及声明。
Python 发行包内包含 `zgy_ui/LICENSE.txt` 和 `zgy_ui/NOTICE.txt`。
