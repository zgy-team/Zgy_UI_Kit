# 更新记录

## 1.19.2 · 修复 `mayapy` 空 `maya.cmds` 崩溃与 Demo `favicon` 404
- **修复 `tools/maya_gui_verify.py` 在未初始化 `mayapy` 下崩溃**：`import maya.cmds` 在未执行 `maya.standalone.initialize()` 的 Maya 2024–2027 `mayapy` 中返回空模块，直接调用 `about(version=True)` 会抛出 `AttributeError`；改为 `hasattr(_cmds, "about")` 检查并捕获 `(ImportError, AttributeError)`，补充回归单测 `test_maya_gui_verify_handles_uninitialized_maya_cmds_stub`。
- **修复 `web/apps/demo/index.html` 缺少站点图标导致的 404**：内联与 `docs/logo.svg` 一致的 SVG `data:image/svg+xml` `<link rel="icon">`，消除有头浏览器 `/favicon.ico` 控制台 `404 Not Found`。

## 1.19.1 · `poteto-mode` 全量缺陷审计、先复现后修复
- **Web 组合式 API 与交互组件根因修复**：
  - `useFocusTrap`：维护 LIFO 陷阱栈，避免嵌套 `ZDrawer` + `ZDialog` 时底层模态劫持 `Tab` 焦点；`ZDrawer` / `ZDialog` 点击遮罩增加 `hasActiveOverlay()` LIFO 保护。
  - `ZVirtualGrid`：多选模式下不再并入 `selectedKey`，修复 `Ctrl/Cmd+Click` 反选无效及仅绑定 `selectedKeys` 时方向键/`Enter` 失效（同时修复 Shift 范围选择锚点）。
  - `ZMultiSelect`：嵌套芯片删除/清空按钮按键不再被外层触发器劫持，`searchable: false` 支持 `Space` 切换高亮项。
  - `ZSegmentedControl` / `ZAccordion`：元素引用改为按稳定 key 的 `Map`，修复前置插入/重排时 inline `:ref` 置空导致的滑块消失与键盘聚焦失效。
  - `ZColorPicker`：修复 `lostpointercapture`/`disabled`/卸载后残留 `svPid` 导致悬停改色及 Hue `360` 回弹至 `0`。
  - `ZRangeSlider`：补充 `NaN` 守卫、`step`/`minGap` 对齐、禁用中止拖拽、`@lostpointercapture`/`@pointercancel` 不误发 `change` 及 `[max, max]` 低位滑块可拖回。
  - `ZMenu` / `ZSplitButton` / `ZContextMenu`：`ZMenu` 新增 `disabled` prop 并在禁用/加载中自动收起。
  - `useShortcuts`：跳过 `defaultPrevented` 按键，修复 `mod++` / `mod+plus` 匹配。
  - `ZTagInput`（尾分隔符同步清空 DOM + 粘贴保留草稿）、`ZTable`（`lostpointercapture`/隐藏列清理调整状态）、`ZDropZone`（拖放遵守 `accept` 与 `multiple: false`）、`ZLiquidGlass`（`pointercancel`/`interactive: false` 复位）、`ZInspector`（`collapsible: false` 强制展开与零过渡）、`ZPagination`（`NaN` 保护）、`ZCodeBlock`（卸载防护）、`ZTitleBar`（标题/副标题补齐 `data-tauri-drag-region`）、`ZToastContainer`/`ZButton`/`ZSlider`（缩减动效/最小档零过渡与倒计时停止）。
- **节点画布、CSS 材质层叠与设计令牌修复**：
  - `ZGraphCanvas`：`safeZoom()` 防 `zoom <= 0`/`NaN`、中键拖移不吞下一次左键 `canvas-click`、`disabled`/`defaultPrevented` 阻止快捷键与 `Space` 冲突。
  - `ZGraphNode`（跟踪 `activePointerId`、守卫 `releasePointerCapture`、`onBeforeUnmount` 清理）、`ZGraphGroup`（`pointercancel` 不误选、非可拖组可点击选中、守卫释放捕获）、`ZGraphPort`/`ZGraphMinimap`（忽略右键、复用 `computeViewportRect`、跟踪 `activePid`）。
  - `design-tokens/sync_tokens.py`：`[data-zgy-quality="minimal"]` 补充 `--zgy-overlay-bg: var(--zgy-panel)`、`--zgy-status-bar-bg: var(--zgy-surface)`、`--zgy-glass-brightness: 1`。
  - `materials.css`：修复 `.zgy-check` / `.zgy-radio` 选择器、`.zgy-alert` 语义色与 `minimal` 漏光、液态 `ZGraphNode`/`ZGraphGroup`/`ZTagInput`/`ZMultiSelect` 激活与选中态优先级、重命名死选择器 `.zgy-cmd__shortcut` → `.zgy-cmd__kbd`、补齐 `reduced` `.zgy-btn--ghost:hover`、将扁平/最小档重置移至 `liquid-light` 之后并保留 Toast 语义边框、补齐 `minimal` 抽屉/Toast 复合过渡清零。
  - Demo `App.vue`：修复 Shift+框选被 `@canvas-click` 清空与丢捕获卡死、`onNodeDrag` 高倍率慢拖冻结（拖拽浮点累积、`drag-end` 吸附）、`drillIntoSubgraph` 初始无效。
- **Python、发布工具链与 Tauri Starter 修复**：
  - `tools/verify_release_assets.py`：严格校验 `schema == 1`、`1.x.y` 版本、40 位小写 commit、64 位小写 SHA256、正整数 size、规范文件名并杜绝路径遍历与符号链接。
  - `tools/maya_gui_verify.py`：改为校验 `global_qss_after == global_qss_before`（不再要求宿主 Maya 全局 QSS 为空），并在 `ptr is None` 时显式 `root.show()`。
  - `web/scripts/build-web-release.mjs`：拒绝 `--ref !== HEAD` 或 `design-tokens/` / `web/` 存在未提交改动，并核验已提交版本号一致。
  - `zgy_ui/widgets.py` / `zgy_ui/liquid.py`：修复无 NumPy 首绘前 `MotionButton` 跳过 `backdrop.ensure()`，并在扁平/`minimal`/禁用分支清理 `MotionButton`/`LiquidButton`/`LiquidSwitch`/`LiquidSegments`/`LiquidComboBox` 的残留 `LensCache` 像素缓存。
  - `examples/tauri-starter/`：补充 `beforeDevCommand` / `beforeBuildCommand` 与准确的 `npx @tauri-apps/cli dev` 文档。

## 1.19.0 · `ZSegmentedControl`、`ZAccordion`、画布精度修复与 CI 双端发布门禁（M7）
- **新增 2 个高频纯 UI 桌面组件（`@zgy-ui/vue`，共 57 个组件）**：
  - `ZSegmentedControl`（独立分段切换器，`role="radiogroup"` / `role="radio"`，弹簧滑动高亮块、`sm`/`md` 尺寸、`fullWidth` 与 `ArrowLeft`/`ArrowRight`/`Home`/`End` 跳禁用项）。
  - `ZAccordion`（受控/非受控手风琴折叠容器，支持单开/多开、`dense` 密度、具名 `#item-<id>` 插槽、`ArrowDown`/`ArrowUp`/`Home`/`End` 焦点切换及关闭态 `inert` + `aria-hidden`）。
  - 两者 `<style scoped>` 严格零 `backdrop-filter`，液态主题晶面样式统一收口在 `materials.css` 液态作用域下（位于末尾 `reduced`/`minimal` 覆写之前）。
- **修复 2 项真实节点画布交互 Bug 并增强纯几何/视口原语（`@zgy-ui/vue/graph`）**：
  - 修复 `ZGraphMinimap` 在 `<svg preserveAspectRatio="xMidYMid meet">` 留白（letterbox）下的点击坐标偏移。
  - 修复 `ZGraphCanvas` 对 `deltaY === 0` 横向滚轮误触发缩放的问题，补充 `isContentEditable` 按键过滤，新增 `+`/`=`/`-` 键盘缩放快捷键与 `defineExpose({ centerOn })`。
  - `geometry.ts` 新增导出 `snapToGrid`、`snapPointToGrid` 与 `computeViewportRect`。
- **工程门禁与文档同步**：
  - `.github/workflows/ci.yml` 的 `web` 任务升级为构建并联合校验全部 5 个双端发布资产（`tools/build_release.py` + `pack:release` + `tools/verify_release_assets.py`）。
  - 更新 `README.md`、`docs/web-guide.md` 与 `web/scripts/check-pack.mjs`，并在 `web/apps/demo/` 接入 `ZSegmentedControl`、`ZAccordion`、`centerOn` 与 `snapPointToGrid`。
  - 新增 `web/packages/vue/src/__tests__/m7-primitives.spec.ts` 与 Playwright M7 交互 E2E 用例。

## 1.18.2 · 修复扁平主题在 `reduced` 与画布组件中意外开启实时 `backdrop-filter`（Fixes #1）
- **修复 `materials.css` 全主题 `reduced` 覆写泄漏（Issue #1）**：将末尾统一 `reduced` 档模糊覆写（`.zgy-overlay-surface::before` `blur(12px)` 与 `.zgy-gnode`/`.zgy-ggroup`/`.zgy-gcanvas__hud`/`.zgy-gminimap`/`.zgy-statusbar`/`.zgy-table__header`/`.zgy-log__jump`/`.zgy-slider__bubble`/`.zgy-card--*`/`.zgy-empty`/`.zgy-btn` `blur(8px)`）严格限定到液态主题 `:is([data-zgy-theme="liquid-dark"], [data-zgy-theme="frosted-dark"], [data-zgy-theme="liquid-light"])[data-zgy-quality="reduced"]`，确保扁平主题（`daiqing-dark`、`daiqing-light`、`heritage`）在全部画质档位下均为 `none`；同时在 `minimal` 禁用块补齐 `.zgy-overlay-surface::before`。
- **修复画布组件 `<style scoped>` 无条件模糊泄漏**：从 `ZGraphCanvas.vue`（`.zgy-gcanvas__hud`）、`ZGraphGroup.vue`（`.zgy-ggroup`）与 `ZGraphMinimap.vue`（`.zgy-gminimap`）移除 scoped `backdrop-filter`，移入 `materials.css` 液态主题作用域下。
- **回归测试与 CI 稳定性**：`regressions.spec.ts` 增加禁无限定 `reduced` 规则与图组件无 scoped `backdrop-filter` 断言；`web/e2e/zgy-ui.spec.ts` 新增 **5 主题 × 3 画质档 `getComputedStyle` 全矩阵验证**；`playwright.config.ts` 将 `timeout` 提升至 `60_000` 并限制 CI `workers: 2` 以消除 Ubuntu runner WebKit 瞬时超时。

## 1.18.1 · 修复节点画布放大字体模糊与长类型标签挤压端口名
- **修复 `ZGraphCanvas` 放大后节点文字模糊（Chromium / Edge WebView2）**：移除 `.zgy-gcanvas__stage` 与 `.zgy-gnode` 上常驻的 `will-change: transform`，并将 `ZGraphCanvas`、`ZGraphNode`、`ZGraphGroup` 的 `translate3d(...)` 改为 2D `translate(...)`，避免合成器按 `1×` 位图缓存后双线性拉伸导致字体发虚；保持 `backdrop-filter` 开启下放大文字仍按矢量重新光栅化。
- **优化 `ZGraphPort` 长类型标签挤压端口名的问题**：为 `.zgy-gport__label` 与 `.zgy-gport__type` 补齐 `title` 悬停提示；限制 `.zgy-gport__type` 最大宽度并允许优先省略（`max-width: 96px`、`flex-shrink: 1`），提升端口名保留比例。
- **回归测试**：更新 `graph.spec.ts` 并新增 2D `translate` 与禁 `will-change: transform` 回归断言；在 `web/e2e/zgy-ui.spec.ts` 增加放大后无 `will-change` 与 `matrix3d` 的真实 Chromium 校验。

## 1.18.0 · `ZMultiSelect`、`ZRangeSlider`、主题持久化、零告警打包脚本与全站 ARIA 审计（M6）
- **新增 2 个高频工作室控件（`@zgy-ui/vue`，共 55 个组件）**：
  - `ZMultiSelect`（搜索过滤、多选勾选、`+N` 溢出徽章、独立芯片移除、清空按钮及禁用项跳过）。
  - `ZRangeSlider`（双滑块区间选择、`minGap` 最小间距约束、拖动与 `Arrow`/`Shift`/`Home`/`End` 键盘控制）。
- **`ZThemeProvider` 可选持久化（`storageKey`）**：自动保存并恢复校验后的 `theme` 与 `quality` 至 `localStorage`，安全忽略损坏数据与无痕模式异常。
- **消除打包脚本 Node `DEP0190` 告警**：`web/scripts/build-web-release.mjs` 与 `web/scripts/check-pack.mjs` 在 Windows 下通过 `cmd.exe /d /s /c pnpm.cmd`（`shell: false`）执行 `pnpm`。
- **全站 ARIA 可访问名称审计 & 离线消费文档**：`web/e2e/zgy-ui.spec.ts` 遍历全部 5 个演示标签页校验所有可见交互控件具备可访问名称；`docs/web-guide.md` 补充 GitHub Release `.tgz` 离线下载、SHA256 核验与安装说明。

## 1.17.0 · 修复 Tauri v2 CI（双平台）、WebKit 三引擎 E2E、WCAG AA 门禁与桌面组件补完（M5）
- **修复 GitHub Actions `tauri-starter` 双平台失败**：
  - 生成 `examples/tauri-starter/src-tauri/icons/icon.png`（128×128）与 `icon.ico`（32×32 PNG-in-ICO）并写入 `tauri.conf.json` `bundle.icon`，解决 Linux/Windows `tauri::generate_context!()` 缺图标失败。
  - 修复 `web/scripts/build-web-release.mjs` 与 `web/scripts/check-pack.mjs` 在 Windows 上将 `D:\...` 传给 GNU `tar -xzf` 导致误解析为远程主机的缺陷（改为 `cwd: dirname(tgzPath)` + `basename(tgzPath)`）。
- **新增 3 个纯 UI 桌面组件（`@zgy-ui/vue`，共 53 个组件）**：`ZCodeBlock`（行号/安全渲染/一键复制）、`ZStepper`（步骤条/状态推导/可点击与禁用跳过）及 `ZPagination`（页码窗口/省略号/范围提示）。
- **三浏览器引擎 E2E 与 WCAG AA 对比度门禁**：新增 Playwright WebKit 项目（Chromium + Firefox + WebKit），`cross-engine.spec.ts` 兼容 `-webkit-backdrop-filter`；`m5-polish.spec.ts` 自动校验全部 5 套主题的 `text` vs `canvas/surface/panel >= 4.5:1`。
- **双端发布资产校验器**：新增标准库脚本 `tools/verify_release_assets.py`（一次核验全部 5 个发布资产的版本/提交一致、字节数与小写 SHA256），并在 `test_release_updater.py` 补齐单测。

## 1.16.0 · 双端发布包链路、可编译 Tauri v2 模板、桌面原语、Firefox 跨引擎 E2E 与 Maya 自检脚本（M4）
- **双端发布包链路（`AGENTS.md` + `docs/release-contract.md`）**：新增 `web/scripts/build-web-release.mjs`（`pnpm --dir web pack:release`），每次正式 Release 同时发布并回校验 Python（`zgy_ui-X.Y.Z.zip` + `zgy-ui-manifest.json`）与 Web（`zgy-ui-tokens-X.Y.Z.tgz`、`zgy-ui-vue-X.Y.Z.tgz`、`zgy-ui-web-manifest.json`）全部 5 个正式资产；`test_release_updater.py` 验证 Python 更新器安全忽略同 Release 的 Web 包。
- **可编译 Tauri v2 参考模板（`examples/tauri-starter/`）与 CI 门禁**：补齐 `index.html`、`vite.config.ts`、`src/main.ts`、`src-tauri/Cargo.toml`、`build.rs`、`src/lib.rs`、`src/main.rs` 与 `capabilities/default.json`；在 `.github/workflows/ci.yml` 增加 `ubuntu-latest` / `windows-latest` `tauri-starter` 任务（消费打包 `.tgz` 执行前端构建与 `cargo check`）。
- **高频桌面原语与快捷键底座（`@zgy-ui/vue`）**：新增 `useShortcuts` / `matchesShortcut`（自动跳过输入框焦点、支持 `mod`/`ctrl`/`meta`/`alt`/`shift`）、`ZKbd` 键帽组件、`ZSplitButton` 分离按钮及 `ZConfirmPopover` 行内二次确认浮层；`web/apps/demo/` 与 `check-pack.mjs` 同步接入。
- **跨引擎 Playwright E2E 与基准升级**：`bench-perf.ts` 新增 20,000 项 `ZVirtualGrid` 挂载与滚动基准；`playwright.config.ts` 新增 Chromium + Firefox 双项目，实测 Firefox 5 主题切换、`Reduced` `8px` / `Minimal` `none` 降级，以及 Chromium `380px` / `740px` 零横向溢出、M4 新控件与 `rAF` 滚动检查。
- **Maya 2024–2027 实机自检脚本**：新增 `tools/maya_gui_verify.py`（支持真实 Maya `workspaceControl` 停靠窗口及 `--standalone-check` 离屏自检，输出可直接回填 `docs/validation.md` 的 Markdown 报告并校验零全局 QSS 污染）。

## 1.15.0 · 虚拟网格 `ZVirtualGrid`、工具参数控件、表格列工具与节点画布交互升级（M3）
- **高密度资产与表格能力**：
  - 新增 `ZVirtualGrid`（二维虚拟化缩略图/卡片网格，支持 20,000 项恒定 DOM 窗口、rAF 合并 `ResizeObserver` 自动列数计算、单选/Ctrl/Shift 多选与方向键/Home/End/Enter 导航，严格保证 `.zgy-vgrid__card` 零 `backdrop-filter`）。
  - 增强 `ZTable`：新增 `resizableColumns`（列宽右边缘拖拽调整、`column-resize` 事件，不误触排序）与 `columnToggle` / `v-model:hiddenColumns`（`Columns` 显隐浮层，禁止隐藏最后一列）。
- **纯 UI 工具参数控件（零文件 IO / DCC 逻辑）**：
  - 新增 `ZColorPicker`（HSV 二维色盘、色相滑杆、HEX/RGB 输入校验与预设色板）、`ZTagInput`（`Enter`/分隔符添加、去重、`maxTags`、`Backspace` 与 `×` 移除）及 `ZDropZone`（拖放计数防闪烁、键盘 `Enter`/`Space` 唤起文件选择，仅抛事件不做读写）。
- **节点画布交互与纯几何辅助（`@zgy-ui/vue/graph`）**：
  - 新增 `geometry.ts` 导出 `normalizeRect`、`rectsIntersect`、`selectIdsInRect`、`computeItemsBounds`。
  - `ZGraphCanvas` 新增暴露 `fitToBounds(bounds, padding)`、画布聚焦下 `F`（触发 `fit-request`）与 `Ctrl/Cmd+0`（重置视图）快捷键，以及 HUD `Fit` 按钮。
  - `ZGraphPort` 新增 `hover-start` / `hover-end` 悬停事件；`ZGraphEdge` 新增 `highlighted` 关联连线高亮。
- **演示站与验证门禁**：
  - `web/apps/demo/` 接入 `ZColorPicker`、`ZTagInput`、`ZDropZone`、`ZVirtualGrid`（20k）、`ZTable` 列工具、多栏工作区组合示范、`Fit` / 框选多选与端口悬停高亮；同步扩充 Vitest 单元测试、Playwright 真 Chromium E2E 与 `check-pack.mjs`。

## 1.14.3 · 修复 `Reduced` 画质 `blur(12px)` 层叠覆盖 & 接入 Playwright 真机自动回归
- **修复 `Reduced` 画质下表头、日志悬浮按钮等模糊未降至 `8px` 的 CSS 层叠缺陷**（`materials.css`）：将分散在文件中部的 `[data-zgy-quality="reduced"]` 与 `[data-zgy-quality="minimal"]` 模糊覆写合并并移至全部 `liquid-dark` / `liquid-light` 规则之后，确保 `reduced` 档下 `.zgy-table__header`、`.zgy-log__jump`、`.zgy-statusbar`、`.zgy-gnode`、`.zgy-gcanvas__hud`、`.zgy-gminimap`、`.zgy-ggroup`、`.zgy-slider__bubble` 及按钮在暗色与亮色玻璃主题下均稳定降至 `blur(8px)`，`.zgy-overlay-surface::before` 降至 `blur(12px)`，`minimal` 档彻底归零。
- **接入 Playwright 真 Chromium 自动回归套件（里程碑 M2）**：新增 `web/playwright.config.ts` 与 `web/e2e/zgy-ui.spec.ts`，自动断言 `Reduced` `8px` / `Minimal` `none` / 数据行零模糊、5 主题切换、0 控制台错误、`Liquid Light` 防灰底、`ZDrawer` & `ZContextMenu` `Escape` 行为与 `Adaptive Performance Guard` 迟滞升降级。
- **`tauri-starter` 离线类型门禁与 CI 升级**：在 `web/scripts/check-pack.mjs` 新增对 `examples/tauri-starter/src/App.vue` 的离线 `vue-tsc` 校验（基于打包 `.tgz` 与 Tauri stub），并在 `.github/workflows/ci.yml` 接入 Playwright E2E。
- **回归测试**：在 `regressions.spec.ts` 增加 `reduced` `8px` 规则位于所有 `12px` 规则之后的顺序断言。

## 1.14.2 · Web 文档与预览图同步、CI 体积预算与外部消费端打包冒烟
- **文档与真实预览图**：将 `v1.14.1` Chromium 实机截图（`docs/web-liquid-dark.png`、`docs/web-liquid-light.png`、`docs/web-node-graph.png`）纳入仓库并接入 `README.md`；将 `docs/web-guide.md` 同步至 5 套 Web 主题、43 个组件、9 个画布原语、`followSystem` 与 `examples/tauri-starter/`；在 `docs/components.md` 增加双端交叉链接。
- **工程门禁与分发校验**：新增离线外部消费端打包冒烟脚本 `web/scripts/check-pack.mjs`（校验 `pnpm pack` 产物无 `workspace:` 协议残留、`sideEffects` 声明、`exports` 文件完整性、TypeScript 类型解析及 `@zgy-ui/tokens` ESM 导入），并在 `.github/workflows/ci.yml` 的 `web` 任务接入 `check:budgets` 与 `check:pack`。

## 1.14.1 · `Liquid Light` 透镜与控件修复 & Node Graph 玻璃质感统一
- **修复 `ZLiquidGlass` 在 `liquid-light` 下失效变扁平的问题**：改用 `isLiquidTheme()` 判断，补齐亮色阴影、内厚度与透光玻璃层（`ZLiquidGlass.vue`）。
- **修复 Node Graph 功能缺陷与视觉割裂**：
  - `ZGraphGroup.vue` 支持 `scale` 缩放坐标换算，避免缩放画布下拖移/调整大小偏移；`ZGraphCanvas.vue` 将 `Space` 平移监听限制在画布聚焦范围内并在 `window.blur` 清理状态。
  - `ZGraphNode.vue` 将顶部色带内收为圆角胶囊线，避免裁切直角。
  - `materials.css` 修复失效选择器 `.zgy-gport__dot -> .zgy-gport:not(.zgy-gport--connected) .zgy-gport__socket`，并在 `liquid-dark` / `liquid-light` 下统一 `ZGraphCanvas`、`ZGraphGroup`、`ZGraphNode`、`ZGraphPort` 类型标签、HUD 与小地图的通透玻璃材质。
- **修复 `Liquid Light` 控件细节与演示站默认状态不一致**：补齐 `liquid-light` 开关轨道/滑块与 `reduced` 画质降级规则，增强滑块轨槽对比度；修正 Demo `perfGuard` 初始模式为 `"full"`、`glassBlur` 默认值 `12`、折叠节点连线高度与节点间距，并为 `.demo-canvas__svg` 开启 `overflow: visible`。
- **回归测试**：新增 `ZLiquidGlass` 亮色激活、`ZGraphGroup` 缩放、`ZGraphCanvas` `Space` 作用域与样式选择器回归断言。

## 1.14.0 · 日光浅色主题、桌面/Tauri 与节点画布原语、Liquid Glass 全面收口
- **真正浅色主题（Web，`liquid-light` + `daiqing-light`）**（`design-tokens/tokens.json`、`design-tokens/sync_tokens.py`、`materials.css`）：
  - 在 `tokens.json` 新增 `web_theme_ids` 与 `web_themes`，为 Web 端提供完整的日光磨砂白玻璃（`liquid-light`）与宣纸浅青扁平（`daiqing-light`）两套独立设计令牌与 `color-scheme: light`，同时保留 Python 端 `THEME_IDS = ("daiqing-dark", "heritage", "liquid-dark")` 与 API 1 完全不变。
  - `ZThemeProvider` 新增 `followSystem` 跟随系统明暗偏好及 `180ms` 短时主题切换柔过渡（`data-zgy-switching`，在 `reduced` / `minimal` 下为 `0ms`）。
- **Liquid Glass 最后 10% 视觉死角收口**（`materials.css`）：
  - 统一 `liquid-dark` 下 `ZSearchField`/`ZMenu`/`ZCommandSearch` 快捷键键帽、`ZSkeleton` 加载条、禁用/只读输入与开关槽位、`ZSelect` 搜索与高亮选项、`ZToastContainer` 动作按钮、`ZSlider` 数值气泡、端口/连线标签背景、圆角玻璃滚动条及柔和双层 `:focus-visible` 光环。
- **桌面 / Tauri 纯 UI 原语（4 类 5 组件）**：
  - 新增 `ZContextMenu`（复用 `ZMenu` 键盘与关闭栈，支持右键与 `Shift+F10`）、`ZTitleBar`（无边框窗口壳层，`data-tauri-drag-region`，Windows/macOS 布局）、`ZDrawer`（右/左/底滑出抽屉，通过共享 `useModalStack` 与 `ZDialog` 保持严格 LIFO `Escape`）、`ZInspector` 与 `ZPropertyRow`（可折叠检查器分组、修改圆点与重置按钮）。
- **节点画布纯视觉原语第二阶段（`@zgy-ui/vue/graph`）**：
  - 新增 `ZGraphCanvas`（平移/光标缩放、`translate3d+scale`、HUD 倍率条）、`ZGraphMarquee`（框选矩形）、`ZGraphGroup`（可拖移/缩放玻璃注释分组）、`ZGraphMinimap`（俯视小地图点击导航），并为 `ZGraphEdge` 增加 `animated` 流动动画属性。
- **工程化与演示升级**：
  - `@zgy-ui/tokens` 与 `@zgy-ui/vue` 声明 `"sideEffects": ["**/*.css"]`，新增 `web/scripts/check-budgets.mjs` 产物体积预算校验。
  - 新增独立参考模板 `examples/tauri-starter/`（原生 Rust/Tauri 打包未在本环境实测）。
  - Demo 新增 5 主题切换、`Auto (Guard)` 自适应性能监测面板（默认关闭 rAF 保持零闲置开销，提供模拟慢/快帧按钮）、桌面壳层预览及交互式节点画布。
  - Python `zgy_ui/liquid.py` 微调无图深色晶面内厚度 `veil`（API 1 零变动）。

## 1.13.13 · Liquid Glass 子栏、表头、徽章与输入槽位去黑化
- **消除深色不透明横条与高对比割裂**（`materials.css`）：
  - 在 `liquid-dark` / `frosted-dark`（排除 `minimal` 画质）下，将 `ZLogView` 工具栏 / 底栏 / 筛选标签 / 跳底悬浮胶囊、`ZTable` 吸顶表头与条纹/悬停/选中行、`ZList` / `ZTree` 悬停与选中行、`ZSidebar` / `ZTree` / `ZBadge` 各语义色徽章、`ZNumberInput` 前缀标签、`ZCheckbox` 已选任务行与未选框、`ZRadioGroup` 单选环、`ZProgress` 轨道及 `ZSlider` 轨槽由实心扁平深灰令牌（`#1E2024` / `#26282E` / `#2E323A` / `#15171A`）替换为通透磨砂乳白/烟熏玻璃表面。
  - 柔化数据容器与输入槽位底色至 `rgba(14, 24, 38, 0.22)` / `0.24`，日志工具栏搜索框柔化至 `rgba(255, 255, 255, 0.10)`。
  - 严格保持列表 / 表格 / 树 / 日志数据行零 `backdrop-filter`（仅单个吸顶 `.zgy-table__header` 与单个悬浮 `.zgy-log__jump` 启用轻量磨砂，并在 `reduced` 降档、在 `minimal` 彻底归零）。
  - `daiqing-dark`、`heritage`、`quality="minimal"` 与 Python API 1 零变动。
- **回归测试**：新增 `materials.css` 子栏、表头、输入前缀、徽章覆盖及数据行零模糊断言。

## 1.13.12 · `poteto-mode` 全量缺陷审计、先复现后修复（23 项 Web / CSS / Python / 工具链修复）
- **Web 叠层、CSS 与画质隔离**：
  - `useZgyTheme.ts` 新增 `syncPortalElementAttrs()` 并在 `applyWebTheme()` 同步写入 `data-zgy-refract`；`ZSelect`/`ZDialog`/`ZMenu`/`ZPopover`/`ZTooltip` 在 `<Transition @before-leave>` 同步退场属性，彻底消除切扁平主题后遗留的 `[data-zgy-refract="on"]` 节点。
  - `materials.css` 补全自属性 `.zgy-overlay-surface` 选择器与 `reduced`/`minimal` 自匹配过渡清零规则；将 `import "./styles/materials.css"` 移至 `index.ts` 组件导出末尾，并统一用 `:not([data-zgy-quality="minimal"])` 严格隔离 `minimal` 档零模糊；排除 `ZInput` 校验/只读边框覆写；补齐 `.zgy-btn:active` 玻璃按压底色；为 `.zgy-specular:active::after` 加上主题/画质/动效守卫；移除 `ZGraphNode.vue` 旧 scoped `[data-zgy-theme="liquid-dark"]` 规则。
- **Web 交互、键盘、虚拟化与 SSR**：
  - `ZTable.vue` 表头排序按钮与单元格内控件按 `Enter` 不再被视口键盘监听劫持；`ZGraphNode.vue` 忽略子控件键盘事件，并在 `pointercancel` 与超时回退下清理 `suppressNextClick`；`ZDialog.vue` 维护 LIFO 叠层栈使 `Escape` 仅关闭顶层弹窗；`useFocusTrap.ts` 在 microtask 内复查 `active.value`。
  - `ZSlider.vue` 与 `ZNumberInput.vue` 在 `pointerup` 发射实时拖曳值（非过期 `props.modelValue`），`ZNumberInput` 消除 `Enter+blur` 重复 `change`，`ZSlider` 禁用时中止拖曳；`ZSidebar.vue` 横向列表补齐 `min-width: 0`（防止滚出玻璃底板）并监听标签/徽章变化；`ZTabs.vue` 不再于挂载或缩放时调用 `scrollIntoView` 跳滚外层页面。
  - `ZLogView.vue` 在 `autoScroll=true` 时首帧置底并同步 `pendingScrollTop`；`ZList.vue` 在 `scrollToIndex` 同步 `pendingScrollTop` 并在 `items` 变更时重置 `lastAnchorIndex`；`ZCommandSearch.vue` 将 `@keydown` 移至根容器并为选项设置 `tabindex="-1"`；`ZTree.vue` 安全回退 `CSS.escape` 并拦截禁用节点展开；`useId.ts` 在 setup 内复用 Vue `useId()`。
- **Python、令牌生成器与发版脚本**：
  - `zgy_ui/motion.py` 先做无操作/即时/隐藏/禁用早退再执行 `should_probe_recovery()`，防止 `minimal` 8s 冷却被空调用不断刷新；`zgy_ui/liquid.py` 新增 `_segment_rect()` 对不等宽 `LiquidSegments` 精确插值 `x`/`width`，修复 `_draw_frosted_bg()` 在 `ensure()` 前误判空值，补齐 `import math`，并在 `LiquidButton`/`MotionButton`/`LiquidComboBox` 隔离 `minimal` 档底图且在非液态主题清理 `LensCache` 与 `GlassCheckBox` 缓存。
  - `zgy_ui/controls.py` 与 `zgy_ui/theme.py`：只读 `SearchField` 忽略 `Escape`；`CompactItemDelegate.paint()` 与 `theme_for()` 防御非 `QWidget` 父对象；`MotionSlider` 支持动态 `setOrientation()`、`invertedAppearance()` 及隐藏/禁用清理 `_dragging`。
  - `zgy_ui/overlays.py`：`GlassMenu.sync_theme()` 防御已销毁 C++ `_theme_source` 并保持显式主题来源优先。
  - `design-tokens/sync_tokens.py` 动态展开液态主题别名，补齐 `liquid-light` 的 `[data-zgy-quality="reduced"]` 降级 CSS；`tools/build_release.py` 对齐 `zgy_ui/update.py` 的逐级前缀 `.casefold()`、安全字符与尾点校验，并支持规范化 `refs/tags/vX.Y.Z`。

## 1.13.11 · 通透高光 Liquid Glass（大圆角晶面卡片、全圆胶囊按钮、暖金暮色光场）
- **液态玻璃令牌与光学材质升级**（`design-tokens/tokens.json`、`materials.css`、`ZLiquidGlass.vue`、`web/apps/demo/src/style.css`）：
  - `liquid-dark.web` 升级为 `glass_blur: 18px`、`glass_saturate: 195%`、`glass_brightness: 1.12`、`glass_surface: rgba(255,255,255,0.10)`、`overlay_bg: rgba(18,24,34,0.72)`；`daiqing-dark`、`heritage` 与 Python `colors` 零改动。
  - `.zgy-root--ambient[data-zgy-theme="liquid-dark"]` 与演示光学舞台升级为离线纯 CSS 暖金黄昏与深青高反差光场，使玻璃真正透出暖/冷色差与光感；`App.vue` 透镜默认模糊调整为 `12px`。
  - `.zgy-surface`（`22px`）、`.zgy-card--stat` / `--inset` / `.zgy-empty`（`20px`）、`.zgy-overlay-surface`（`18px`）与 `.zgy-btn` / `.zgy-statusbar` / 侧边栏及分段滑块（`999px` 全圆胶囊）移除全部暗黑外框与 `mix-blend-mode: overlay`，改为真实 `backdrop-filter` 透底提亮 + 柔光乳白内厚度阴影 + 清晰发光外棱。
  - `ZLiquidGlass.vue` 移除暗色外环，补充 `.zgy-liquid__shell` 柔光乳白内厚度与高亮透光外缘。
- **修复 scoped CSS 权重覆盖与禁用对比度**（`materials.css`）：
  - 为 `liquid-dark` / `frosted-dark` 覆盖规则增加 `[data-zgy-quality]` 属性权重（兼容 Teleport 弹层），避免 `ZCard`、`ZButton`、`ZSidebar`、`ZTabs`、`ZRadioGroup` 与 `ZEmptyState` 的 `<style scoped>` 将玻璃样式回覆盖为深灰实心底。
  - 局部覆盖 `--zgy-disabled: rgba(255,255,255,0.56)` 与微弱 `text-shadow`，修复暖金光场上的 `Locked`、`Disabled checked`、`System Native` 及 `Disabled` 标签可读性；增强 `Danger` 为通透宝石红晶面，`Disabled` / `Loading` 按钮改为磨砂半透明玻璃。

## 1.13.10 · Liquid Glass 按钮与胶囊方向性菲涅耳斜边精修 & 嵌套 `ZTabs` 滑块修复
- **消除廉价白边与平直白顶线**（`materials.css`、`ZLiquidGlass.vue`）：
  - `.zgy-btn`（`secondary` / `primary` / `accent-outline` / `ghost:hover` / `danger` / `active`）、`.zgy-sidebar__indicator`、`.zgy-tabs--segment .zgy-tabs__thumb` 与 `.zgy-radio--card.zgy-radio--checked` 移除均匀白色描边与 `inset 0 1px 0` 硬白线，改为暗色物理接触外框 + `::before` `mask-composite: exclude` 方向性 1px 菲涅耳渐变斜边 + 柔和内体积阴影（`daiqing-dark`、`heritage` 与 `quality="minimal"` 零泄漏）。
  - `.zgy-surface`、`.zgy-overlay-surface`、`.zgy-card--stat` / `--inset` 与 `.zgy-statusbar` 柔化边框与内光。
  - `ZLiquidGlass.vue` `.zgy-liquid__rim` 移除双层叠加的 `inset 0 0 0 0.5px rgba(255,255,255,0.42)` 均匀白环，补充暗色外接触阴影。
- **修复嵌套 `ZTabs` 滑块被压扁的 CSS 泄漏**（`ZTabs.vue`、`materials.css`）：
  - 将 `.zgy-tabs--line` / `.zgy-tabs--segment` 变体规则由后代选择器改为直接子元素 `>` 选择器，并为分段滑块补充 `height: auto`，修复 `Layout & Overlays` 中 `Day | Week | Month` 嵌套在 `line` 变体 `ZTabs` 内时被 `height: 2px` 压成顶部亮条的问题。

## 1.13.9 · 剩余缺口收口（材质令牌、Tooltip/Toast、树与节点、ResizeObserver、Maya/Qt 兼容）
- **材质与主题一致性**：`ZButton` 在 `disabled`/`loading` 切换时清理悬停高光状态（防 `data-zgy-hover` 卡死）；`ZTabs` 增加 rAF 合并 `ResizeObserver` 与标签文本变动监听，避免滑块失步；`ZSlider` 与 `ZCommandSearch` 移除硬编码 `rgba(77,120,168,...)`，改用 `--zgy-focus-ring` / `--zgy-accent`。
- **弹层可读性与定位**：`ZTooltip` 接入 `useOverlayZIndex()`（弹窗内抬升至 `420+`），改为无 `translate(-50%)` 的精确左上角视口钳位、首帧定位、`scroll`/`resize` 及 `disabled`/空文案自动隐藏；`ZToastContainer` 保持 `aria-live="polite"` 容器常驻（修复最后一条通知退场动画），并精确记录暂停剩余毫秒数。
- **节点、树与布局稳定性**：`ZTree` 过滤模式下仅显示有可见匹配子节点的展开箭头、支持手动折展过滤结果并在键盘导航时 `scrollIntoView`；`ZGraphNode` 仅在真实移动（`>=2px`）时成对发射 `drag-start`/`drag-end`；`ZSplitPane` 钳位 `modelValue`、忽略右键拖曳、响应 `orientation`/`stackBelow` 变化；`ZSidebar` 与 `ZSplitPane` 对 `ResizeObserver` 回调做 rAF 合并以消除 Chromium 警告。
- **Maya / Qt 兼容与发版预检**：`PerformanceGuard` 与 `MotionValue` 新增零后台定时器 `MINIMAL_PROBE_COOLDOWN_S = 8.0` 单次冷却恢复探测，使 `auto` 模式可从 `minimal` 自动恢复至 `reduced`；`FlowLayout.__del__` 防御未初始化销毁异常；`tools/build_release.py` 新增 `validate_archive_members()`，强制校验文件数上限（512）、白名单扩展名、大小写碰撞、Windows 保留名与 Python 3.8 语法兼容性。

## 1.13.8 · `poteto-mode` 全量缺陷排查、先复现后修复（Web / Python / 令牌 / 发版脚本）
- **Web 叠层、焦点与主题根因修复**：
  - `ZDialog` 提供 `ZGY_OVERLAY_Z_KEY = 320`，`ZSelect` / `ZMenu` / `ZPopover` 自动抬升至遮罩上方且首帧即写入 `zIndex`；`ZDialog` 改为 `document` 冒泡 `Escape` 监听（点击不可关背景后仍可 `Esc` 关闭）并修正 `#header` 插槽时的 `aria-labelledby`。
  - `useDismiss` 升级为单一全局栈（捕获 `pointerdown` + 冒泡 `keydown`），修复子菜单 `Escape` 误关根菜单、`ZPopover` 内点击 `ZSelect` 选项误关父浮层。
  - `ZThemeProvider` 使用本地可写 refs 并向父级 emit 更新，修复 `useZgyTheme().setTheme/setQuality/setReducedMotion` 写只读 props 报错；共享 SVG 滤镜改用响应式栈交接，防止多实例卸载丢失滤镜。
  - `useFocusTrap` 仅向仍挂载节点恢复焦点、卸载时清理、过滤 `inert`/隐藏元素并避让 Teleport 子弹层；`ZCard` 折叠时标记 `inert`；`ZRadioGroup` / `ZTabs` / `ZSidebar` 补齐 roving `tabindex` 首项回退；`ZSelect` 消除嵌套 `<button>`、搜索重置 `activeIndex` 并在禁用时自动收起；`ZPopover` 支持初始 `open: true` 定位。
- **Web 数据、交互、动效与 CSS 根因修复**：
  - `ZList` / `ZTable` / `ZLogView` 在缩数据时钳位 `scrollTop` 防止白屏；`ZLogView.toggleLevel` 同步重置 DOM `scrollTop`；`ZTable` 同步 `pendingScrollTop` 与动态 `height`；`ZList` 多选方向键支持回退到 `selectedKeys`；`ZToastContainer` 仅调度新增通知以保留悬停暂停。
  - `ZCommandSearch` 严格按渲染分组顺序进行键盘导航并在挂载时跳过首项禁用；`ZGraphNode` 修复单击双发、拖曳后误选及禁用态误选；`ZGraphEdge` 修正 `step` 反向连线箭头方向；`useSpring` 过滤 `NaN`/`Infinity` 防死循环；`ZNumberInput` 修复 `Escape` 触发 `change`、接受 `Infinity`、方向键丢弃草稿及无拖曳误发 `change`；`ZSlider` 忽略右键拖曳并支持科学计数法步长。
  - `sync_tokens.py` 将 `[data-zgy-quality="reduced"]` 模糊变量限定至 `liquid-dark` / `frosted-dark`；`materials.css` 修正 `.zgy-check--task` 与 `.zgy-log__chip--active` 死选择器。
- **Python、渲染与发版脚本根因修复**：
  - `MotionValue._set()` 触发同步 `reduced -> minimal` 降级后立即返回，避免覆盖 `target`；`blend()` 与 `liquid.py` 改用 `parse_color()`；`parse_color()` 支持 CSS 浮点透明 `rgba(r,g,b,a)` 与整数 alpha。
  - `MotionSlider.mouseReleaseEvent()` 移除重复手动 `sliderReleased.emit()`；`LiquidSegments` 隔离扁平主题/`minimal` 并在禁用时跳过采样；`GlassMenu` 记忆弱引用主题源；`AnimatedProgressBar` 恢复 `QPainter` 裁切并对齐反转/RTL 液面高光；`CollapsiblePanel` 反转折叠时屏蔽瞬时 `settled` 以保住子输入焦点；`FlowLayout` 钳位 `ElidedLabel` 宽度；`CompactItemDelegate.helpEvent()` 使用 `Qt.FontRole` 字体度量；`tools/build_release.py` 增加严格 schema-1 版本、`--ref` 标签一致与包内 `design_tokens.json` 版本校验。

## 1.13.7 · 全库 `liquid-dark` 主题统一升级为真实光学液态玻璃
- **共享文档级 SVG 折射引擎**（`ZThemeProvider.vue`、`useZgyTheme.ts`、`liquidDisplacement.ts`）：
  - 在 Chromium + `liquid-dark` + `quality="full"` 下由 `ZThemeProvider` 统一挂载唯一一份零尺寸共享 `<svg>`（含模块级防重入锁），定义 `zgy-liquid-surface-refract`（面板/浮层）与 `zgy-liquid-pill-refract`（工具栏）两个对称三通道 R/G/B `feDisplacementMap` 滤镜，并经 `usePortalAttrs()` 将 `data-zgy-refract` 自动传播至所有 Teleport 弹层。
  - 滤镜严格仅作用于 `::before` 背景层（`z-index: -1` + `isolation: isolate`），保持前景文字 100% 锐利；Firefox / Safari / `reduced` / `minimal` 与两套扁平主题自动零成本关闭。
- **全库液态玻璃厚度层级统一**（`design-tokens/tokens.json`、`materials.css`、`style.css`）：
  - `liquid-dark` 令牌升级为清透折射晶面：`glass_blur: 11px`、`glass_saturate: 185%`、`glass_brightness: 1.10`、`glass_surface: rgba(20,26,38,0.24)`、`glass_surface_strong: rgba(18,24,36,0.44)`、`overlay_bg: rgba(14,18,28,0.88)`（配合 `blur(22px)` 兼顾厚玻璃质感与清晰可读）、`status_bar_bg: rgba(18,24,36,0.28)`。
  - 统一 `ZToolbar`、`ZSidebar`、`ZCard`（含 `stat` / `inset` 统计卡）、`ZStatusBar`、`ZDialog`、`ZPopover`、`ZMenu`、`ZSelect`、`ZToastContainer`、`ZButton`（激活态改为透亮晶面胶囊、移除廉价蓝线框）、输入框、`ZAlert`、`ZRadioGroup`（选中卡片改为晶面柔光）、`ZLogView` 过滤标签、`ZGraphNode` 与演示站色板卡的晶透玻璃 + `inset: 0` 1.5px `overlay` 菲涅耳光边，消除割裂的实心灰底板。
  - 升级整页 `ambient` 光场为柔和可折射建筑光带 + 低对比微网格/轮廓环；高密度列表/表格/树/日志行内严格保持零 `backdrop-filter` 与零 SVG 滤镜。

## 1.13.6 · 真实光学 `ZLiquidGlass` 折射引擎与可打断弹簧物理动效
- **新增真实光学折射组件 `ZLiquidGlass`**（参考 `rdev/liquid-glass-react` 架构，`@zgy-ui/vue` 达 **34** 个组件）：
  - 新增分桶缓存 SDF 圆角棱边位移图生成器 `generateLiquidDisplacementMap()`（`web/packages/vue/src/utils/liquidDisplacement.ts`，支持 `shader` / `standard` / `prominent` 三种光学预设、尺寸/圆角分桶缓存上限 32 条与 SSR/`happy-dom` 安全回退，绝不逐帧生成画布）。
  - SVG `<filter>` 仅作用于空背景 `.zgy-liquid__warp` 层（保持前景文字 100% 锐利），通过 `feImage` + 边缘遮罩 + R/G/B 三通道 `feDisplacementMap` 色散 + `feBlend mode="screen"` 合成真实边缘弯曲与色散；Firefox / Safari / `minimal` 档与扁平主题自动无损降级为磨砂/纯平表面。
  - 叠加双层 `mix-blend-mode: screen` + `overlay` 指针追踪 `1.5px` 折射光边，并接入 4 通道 `useSpring` 阻尼弹簧弹性牵引与按压回弹。
- **真实 Liquid Glass 光学重构与缺陷修复**（`design-tokens/tokens.json`、`materials.css`、`ZTable.vue`、`ZMenu.vue`、`ZStatusBar.vue`）：
  - `liquid-dark` 升级为通透烟晶折射玻璃（`blur(22px) saturate(168%) brightness(1.08)`、雕塑感石墨蓝微网格光场、`overlay_bg` 提升至 `rgba(18,20,26,0.94)` 杜绝浮层透字）；`daiqing-dark` 与 `heritage` 维持纯色扁平零模糊。
  - 修复 `ZTable` 窄屏表头与行宽度失步（共享横向滚动容器 + 粘性表头 + 最小列宽对齐）、`ZMenu` 子菜单悬停首帧定位（同步计算坐标）与 `ZStatusBar` 在 `380px` 窄屏下的文字重叠。
- **可打断弹簧物理动效引擎 `useSpring`**（`web/packages/vue/src/composables/useSpring.ts`）：
  - 零后台空转定时器阻尼弹簧求解器，中途重定向保留实时速度、静止自动停止 rAF、缩减动效与 `minimal` 档即时收敛；接入 `ZTabs`、`ZSidebar`、`ZSlider`、`ZLiquidGlass` 及页面/弹层过渡。
- **演示站与实验室**：`web/apps/demo/` Overview 新增可拖曳 **`ZLiquidGlass`** 光学交互舞台（含实时位移/色散/模糊/弹性滑块）；同步升级独立 `generative_ui` Artifact `zgy-liquid-glass-motion-lab.html`。

## 1.13.5 · 补全高频 Web 组件缺口（33 组件）与主题语义令牌完善
- **新增 5 个 Web 专属语义主题令牌**（`design-tokens/tokens.json`）：为 `liquid-dark`、`daiqing-dark`、`heritage` 分别定义 `overlay_bg`（`liquid-dark` 提升至 `rgba(22, 24, 29, 0.95)` 消除浮层透字）、`table_stripe`、`tree_guide`、`status_bar_bg`、`focus_ring`；Python API 1 零破坏。
- **补全 7 个高频 Web 组件**（`@zgy-ui/vue` 共 **33** 个导出组件）：
  - `ZTable`：10,000+ 行虚拟化数据表、三态列排序（`aria-sort`）、前缘 rAF 滚动合并、`ResizeObserver` 与键盘导航 / `Enter` 激活。
  - `ZTree`：可扩展层级大纲树、`--zgy-tree-guide` 缩进参考线、过滤自动展开、`ArrowRight/Left` 展开/回跳父节点、禁用节点跳过。
  - `ZRadioGroup`：支持 `default` / `card` 变体、横纵布局、弹性圆点动画与方向键循环。
  - `ZPopover`：通用玻璃浮层，Teleport 继承主题、视口自动翻转与 `Esc` 关闭。
  - `ZAlert`（4 语义色调 + 可关闭 + `#actions`）、`ZSkeleton`（`text/rect/circle` 缩减动效安全加载态）、`ZStatusBar`（桌面窗口底部状态条）。
- **演示站与基准**：`web/apps/demo/` 全量接入 7 个新组件；`bench-perf.ts` 新增 10,000 行 `ZTable` 挂载/排序/滚动基准；新增 `extended.spec.ts` 回归测试。

## 1.13.4 · 精致光学手感、弹性微动效、自适应性能守卫与发版流程固化
- **视觉与动效精雕**：
  - `base.css` 统一克制 `:focus-visible` 聚焦轮廓；`materials.css` 新增 `liquid-dark` 顶部柔光衰减、按压镜面衰减与输入框柔焦环（无布局偏移）。
  - `ZCard` 改为 `grid-template-rows` 平滑折叠动画；`ZSwitch` 新增按压微拉伸与 `emphasized` 弹性曲线；`ZCheckbox` 勾选弹入动画；`ZSlider` 拖曳/键盘浮动数值气泡；`ZProgress` 玻璃顶光棱线与可选 `shimmer` 微光泽；`ZSplitPane` 握把悬停强调拉长；`ZTabs` 自动滚动露出激活标签。
  - `ZToastContainer` & `useToast` 新增内联 `action` 按钮（如 Undo）与底部 `2px` 悬停暂停倒计时细线；`ZGraphNode` 新增 `contain: layout style`、分类淡色顶栏与拖曳浮起阴影。
- **高性能与自适应降级**：
  - 新增零空转定时器 `usePerformanceGuard()`（`auto` / `full` / `reduced` / `minimal` 迟滞升降级，对齐 Python `zgy_ui.performance`）。
  - `ZList` / `ZLogView` 接入前缘 `requestAnimationFrame` 滚动合并；`ZLogView` 无搜索词时走零切片分配快路径。
- **演示站与协作规范**：
  - `web/apps/demo/` 接入全局 `Ctrl+K` / `⌘K` 命令面板、节点端口拖线真实连线（含兼容高亮与 Toast Undo）。
  - `AGENTS.md` 升级跨平台定位并固化 **6 步发版标准流程**（同步与升版 → 顺序验证 → 提交推送 → 打 Tag 推送 → `build_release.py` + `gh release create --latest` → 回下载 SHA256/大小校验清理）。

## 1.13.3 · 节点编辑器视觉原语精修、模糊命令搜索与交互演示站升级
- **`ZGraphNode`**：新增 `scale` 缩放感知拖拽（适应缩放画布）、`locked`、`category` 与 `#actions` 标题插槽。
- **`ZGraphPort`**：新增 `multi` 纵向胶囊多输入端口形态与 `typeLabel` 轻量类型徽章。
- **`ZGraphEdge`**：优化 `x2 < x1` 反向回环贝塞尔曲率，新增 `draft` 连线预览、`arrow` 方向箭头与 `deletable` 悬停/选中删除按钮。
- **`ZBreadcrumb`**：新增 `maxItems` 深层路径折叠溢出下拉（复用 `ZMenu`），适应窄屏标题栏。
- **`ZCommandSearch`**：升级为模糊子序列 + 子串加权评分（安全字符级 `<mark>` 高亮，零 `v-html`）与分类分组标题。
- **`web/apps/demo/`**：接入全部 Round 2 / Round 3 交互特性（拖曳数值、刻度滑块、分组下拉、子菜单、多选列表、日志高亮、端口草稿拖线、画布缩放、可删连线、折叠面包屑与模糊搜索）。

## 1.13.2 · 桌面级交互深度打磨（子菜单、分组下拉、拖曳数值、多选列表、日志高亮）
- **`ZMenu`**：支持 `trigger="contextmenu"` 右键定位与真实嵌套子菜单（悬停 / `ArrowRight` 展开、`ArrowLeft` 收起、自动视口左翻防溢出）。
- **`ZSelect`**：支持 `group` 分组标题、`clearable` 清空按钮、`sm` / `md` / `lg` 尺寸、`Home` / `End` 与非搜索模式首字母定位（type-ahead）及 `scrollIntoView`。
- **`ZNumberInput`**：支持可选 `label` 前缀横向拖曳微调（`scrub`，支持 `Shift` 10× / `Alt` 0.1×）及聚焦滚轮步进。
- **`ZSlider`**：支持 `marks` 刻度线、双击复位（`defaultValue`）与 `Shift` 精细拖曳（0.1× 灵敏度）。
- **`ZList`**：接入 `ResizeObserver` 实时响应容器高度，新增 `multiple` 多选（`Ctrl`/`Meta` 切换与 `Shift` 区间）及 `Enter` / 双击 `activate` 事件。
- **`ZLogView`**：接入 `ResizeObserver`、安全文本切片 `<mark>` 搜索高亮（零 `v-html`）、各级别实时计数与“Jump to latest”悬浮回底按钮。
- **`ZDialog` & `ZTooltip`**：新增 `size` 预设（`sm` / `md` / `lg`）、`confirmDisabled` / `confirmLoading` 以及 Tooltip 视口边缘自动翻转避让。

## 1.13.1 · Liquid Glass 定向折射发丝边、半透晶面控件与可打断 GPU 过渡
- **Liquid Glass 光学层次精修**（`web/packages/vue/src/styles/materials.css`）：
  - 为 `.zgy-surface` 与 `.zgy-overlay-surface` 新增 `mask-composite: exclude` 1px 定向渐变折射发丝边（150° 高光至冷灰底缘反光），`minimal` 画质与两套扁平主题自动关闭。
  - 仅在 `liquid-dark` 下将次按钮、`accent-outline`、`ZSelect`、`ZTabs` 分段器与关闭态 `ZSwitch` 轨道升级为柔和半透暗晶材质；`daiqing-dark` 与 `heritage` 保持纯色扁平。
  - 为弹层增加 `background-clip: padding-box; isolation: isolate` 杜绝圆角溢出与黑边闪烁。
- **可打断 GPU 过渡与首帧去闪烁**：
  - 为 `ZDialog`（`zgy-modal`）、`ZSelect` / `ZMenu`（`zgy-pop`）、`ZTooltip`（`zgy-fade`）与 `ZToastContainer`（`TransitionGroup` `zgy-toast`）接入纯 `transform`/`opacity` 过渡，时长绑定令牌并自动收敛至 `0ms`（`reduced` / `minimal`）。
  - 修复 `ZSidebar` 与 `ZTabs` 选中指示器首帧从 `(0, 0)` 滑入的跳动，并在 `ZNumberInput`、`ZBadge`、`ZLogView` 统一 `tabular-nums`。

## 1.13.0 · 跨平台通用设计系统（共享令牌 + Vue 3 / Tauri Web 组件库 + 保留 PySide API 1）
- **单一权威设计令牌与同步管线**（`design-tokens/`）：
  - 新增 `design-tokens/tokens.json`（涵盖字体、字号/行高、间距、圆角、控件高度、z-index、状态色、动效时长与 CSS 曲线、三套主题与 Web 光学/端口令牌）与 27 个 16×16 几何 SVG 图标源 `design-tokens/icons/*.svg`。
  - 新增纯标准库同步脚本 `design-tokens/sync_tokens.py`（支持 `--check` 漂移校验），自动生成 Python 内置 `zgy_ui/resources/design_tokens.json` 与 Web 端 `@zgy-ui/tokens`（`generated.ts`、`icons.ts`、`tokens.css`）。
  - Python `zgy_ui/tokens.py` 与 `zgy_ui/theme.py` 切换为读取内置 `resources/design_tokens.json`，保持顶层 `import zgy_ui` 零 Qt 加载与 100% API 1 兼容。
- **新增独立 Web 工作区与 `@zgy-ui/vue` 组件库**（`web/`）：
  - 作用域 CSS（`.zgy-root` / `[data-zgy-theme]` / `[data-zgy-portal]`），不污染全局 `:root` / `body`。
  - **1 套克制磨砂玻璃主题**（`liquid-dark` / `frosted-dark`：分层 `backdrop-filter`、发丝高光边、微颗粒肌理、rAF 合并指针高光）与 **2 套扁平主题**（`daiqing-dark`、`heritage`：零模糊清晰层级），完整支持 `full` / `reduced` / `minimal` 三档画质与 `prefers-reduced-motion`。
  - 完整组件集：`ZThemeProvider`、`ZIcon`、`ZButton`、`ZInput`、`ZTextarea`、`ZNumberInput`、`ZSlider`、`ZCheckbox`、`ZSwitch`、`ZSearchField`、`ZDivider`、`ZBadge`、`ZProgress`、`ZCard`、`ZEmptyState`、`ZSidebar`、`ZToolbar`、`ZTabs`、`ZSplitPane`、`ZSelect`、`ZMenu`、`ZDialog`、`ZTooltip`、`ZToastContainer` + `useToast`、虚拟化 `ZList`（20k 行常量 DOM 窗口）与虚拟化 `ZLogView`（10k 行级别筛选/搜索）。
- **新增纯视觉节点编辑器原语 `@zgy-ui/vue/graph`**：
  - `ZGraphNode`、`ZGraphPort`、`ZGraphEdge`、`ZBreadcrumb`、`ZCommandSearch`（安全文本切片高亮，零 `v-html`）；不包含任何工作流编译、模块封装、DCC 通信或执行逻辑。
- **新增独立交互演示站与 CI / 文档**：
  - 新增 `web/apps/demo/`（5 个交互页面，实时切换主题、画质、缩减动效与 `380 / 740 / Full` 视口宽度）。
  - 新增 [docs/web-guide.md](docs/web-guide.md)，更新 [docs/architecture.md](docs/architecture.md)、`README.md` 与 `.github/workflows/ci.yml`（新增 `web` 任务）。

## 1.12.6 · 转向克制现代磨砂玻璃（Frosted Glass）材质，彻底移除廉价亮白折射边
- **材质定位切换为现代磨砂玻璃（保留全部 API 1 与主题 ID 兼容）**（`zgy_ui/material.py`、`zgy_ui/liquid.py`、`zgy_ui/widgets.py`、`zgy_ui/interaction.py`、`zgy_ui/theme.py`）：
  - `THEME_IDS` 保持 `("daiqing-dark", "heritage", "liquid-dark")` 不变，显示标签更新为 **`磨砂玻璃`**，并新增 `"frosted-dark"` 兼容别名；`lens_map()` / `render_lens()` 公共接口保留。
  - **背景**：`ambient_backdrop()` 移除球体与斜向缎带，改为中性深石墨柔光基底（`#25272B → #1C1E22 → #15171A`）与极宽低对比度光影过渡，两段平滑散焦无色偏。
  - **磨砂卡片**：`GlassSurface` 彻底移除 12px 折射边与高亮度白边，改为平滑模糊背景 + 中性深雾面层 + 确定性 `64×64` 单色微颗粒喷砂肌理（`2.5%` 透明度，独立模块缓存不触碰 `backdrop._grain`）+ 极克制的 `1px` 低存在感发丝边（`rgba(255,255,255,30 → 18)`）与柔和贴地阴影。
  - **磨砂控件**：`MotionButton`、`LiquidButton`、`LiquidSegments`、`LiquidComboBox`、`LiquidSwitch` 全部去除透镜畸变与亮白反光边框，统一为半透磨砂面 + 极细发丝边 + 哑光白圆钮开关 + 克制的悬停/按压反馈。
- **跨运行时验证**：独立 PySide6 6.8.3 与本机 Maya 2024（PySide2 5.15.2.1）、Maya 2025 / 2026（PySide6 6.5.3）全部 109/109 单测与 `smoke.py` 一次通过。

## 1.12.5 · 石墨灰 Liquid Glass 真实折射边重构与全主题低饱和护眼配色
- **中性石墨灰背景与六层玻璃卡片折射边**（`zgy_ui/liquid.py`、`zgy_ui/material.py`）：
  - 重写 `ambient_backdrop()` 为中性石墨灰柔焦摄影感背景（`#3A3C41 → #232528` 垂直基底、3 颗柔焦浅灰球体、1 条左下至右上斜向缎带、2 处暗灰景深池与顶部 12% 标题安全暗化区，1/3 温和散焦保留可辨轮廓），彻底移除蓝紫发光氛围。
  - `GlassSurface` 在有背景图/环境光场时升级为六层玻璃材质栈：双层接触阴影 → 模糊磨砂主体 → `Screen` 微提亮 → 纯中性黑烟雾 → **5 环无重叠羽化 12px 清透折射边**（背景形体在边缘真实弯曲放大，中心文字零畸变）→ 左上 1px 强高光 / 右下弱高光与顶部内光棱。
  - 移除 `LiquidButton`、`LiquidSegments`、`LiquidComboBox`、`MotionButton` 次按钮与 `paint_feedback` 对侧焦散上的蓝色色偏，统一为中性清透晶棱；`render_lens` 默认饱和度下调至 `1.18`。
- **全主题低饱和、低刺眼护眼配色**（`zgy_ui/theme.py`、`zgy_ui/widgets.py`）：
  - `liquid-dark`：中性石墨灰底色（`#141518`）+ 柔和雾霾钢蓝强调色（`#4D78A8`）+ 灰绿/暖赭/烟玫语义色，`field_bg` 调整为中性暗玻璃井 `rgba(10,11,13,118)`。
  - `daiqing-dark` 与 `heritage` 同步下调强调色与语义色饱和度（黛青瓷灰青 `#3B7E8C`、藏青沉金 `#B89352`），避免刺眼高饱和色块。
- **跨运行时验证**：刷新全部真实 Qt 截图并在独立 PySide6 6.8.3、本机 Maya 2024（PySide2 5.15.2.1）、Maya 2025 / 2026（PySide6 6.5.3）通过 109/109 单测与 `smoke.py`。

## 1.12.4 · 柔和模糊环境光场与晶莹剔透 Liquid Glass 控件材质
- **新增内置柔和模糊环境光场 `ambient_backdrop(width, height)`**（`zgy_ui.liquid`，并从 `zgy_ui` 顶层惰性导出）：
  - 纯代码合成深黑曜石上的柔焦散景环境光场（两段平滑光学散焦，无外部图片、无杂乱线条），配合 `set_liquid_backdrop(root, ambient_backdrop())` 一行即可为 Liquid Glass 提供真实纵深与折射光源，同时保持默认纯色画布零改动、且扁平主题自动忽略背景图。
- **晶莹剔透控件材质升级**（`zgy_ui/widgets.py`、`zgy_ui/liquid.py`、`zgy_ui/material.py`、`zgy_ui/theme.py`）：
  - 有背景图或模糊环境光场时，`MotionButton` 主按钮改为半透背光蓝宝石晶感（折射透镜 + 半透宝石釉 + 内焦散回光 + 锐利 1px 对角高光），次按钮与 `LiquidButton`、`LiquidComboBox` 改用透明晶棱与底缘微焦散，危险按钮改为半透红宝石晶感；`GlassSurface` 卡片增强顶缘柔光与 1px 菲涅耳棱边；`field_bg` 细调为 `rgba(5,8,14,126)`。
  - `tools/component_studio.py` 与 `demo.py` 在 `liquid-dark` 下默认接入 `ambient_backdrop()`，并消除 `docs/liquid-interaction.png` 四态展板接缝；新增 `test_ambient_backdrop_provides_smooth_defocused_texture` 单元测试（总计 109 项）。

## 1.12.3 · 暗色背景 Liquid Glass 光学透射与半透层次修正
- **解决暗色背景图上玻璃发脏、发暗与双边框突兀的问题**（`zgy_ui/liquid.py`、`zgy_ui/material.py`、`zgy_ui/theme.py`、`zgy_ui/widgets.py`）：
  - `render_lens()` 摒弃会冲淡暗部产生灰雾的常数白膜，改为**保对比度乘性透射提亮**（暗景 `1.12–1.18×` + 极低雾底 `0.008–0.012` + 高饱和色散）与**各向异性菲涅耳棱边**（转角锐利聚光、直边近乎隐形），让暗部保持深邃通透、背景色彩在玻璃内晶莹折射，不再比原图更暗或发灰。
  - `MaterialBackdrop` 显式背景图改用两段式平滑模糊（消除 1/16 块状锯齿）；`GlassSurface` 卡片移除多层冲突白雾，统一为暗烟晶卡片 + 单条 1px 顶部发丝高光。
  - 去除 `LiquidButton` / `LiquidSegments` 在有背景图时的双层重叠边框与过暗凹槽（凹槽降为轻半透 `alpha=88`，按钮直接由折射透镜呈现完整晶边）；`liquid-dark` 输入框底色改为半透暗晶（`rgba(5,8,14,142)`），在纯色画布保持深沉，在暗色背景图上自然通透而不挖出死黑方块；同步精修 `NavigationTrack` 选中晶丸高光。
- 刷新 `docs/liquid-dark.png`、`docs/liquid-refraction.png`、`docs/component-studio.png`、`docs/component-overlays-data.png` 与 `docs/liquid-interaction.png`。

## 1.12.2 · 全面美学与按钮质感重制（去灰雾、精雕层级与 Maya 2024–2027 实测）
- **修复 QSS 单位叠加缺陷并统一桌面级控件比例**（`zgy_ui/resources/glass.qss`、`zgy_ui/tokens.py`）：
  - 修复 `min-height:{{h_button}}px` / `{{h_field}}px` 展开成 `25pxpx` 导致 Qt 忽略最小高度、按钮被压扁且 `"Danger"` 等字符下伸部裁切的根本缺陷。
  - 控件圆角收紧至桌面建筑级圆角（`r_control=7px`、`r_panel=10px`、`r_surface=14px`），`Primary / Secondary / Ghost / Danger / Disabled / LiquidButton / LiquidComboBox / QSpinBox` 在同一行精确等高（`33px`）并彻底消除胶囊堆砌感。
- **彻底去除灰雾感，重塑三套主题色彩与按钮物理质感**（`zgy_ui/theme.py`、`zgy_ui/widgets.py`、`zgy_ui/liquid.py`、`zgy_ui/material.py`、`zgy_ui/interaction.py`）：
  - **按钮质感重做**：新增 `btn_top / btn_bottom / btn_border / btn_hover_* / primary_border / hairline / good_border / warn_border` 令牌；主按钮升级为饱和深宝石色配高对比清晰文字（Liquid 深钴蓝 `#0A84FF` 配纯白字、黛青深瓷青 `#0F8FA6` 配纯白字、藏青鎏金 `#D49A35` 配深墨字）与 1px 顶部高光棱线；次按钮改为微顶光实体键帽渐变 + 锐利 1px 边界，彻底消除“发灰无边框胶囊”的 AI 模板感。
  - **去灰雾玻璃材质**：大幅下调 `render_lens` 白色雾度（`0.115 → 0.026`），`GlassSurface` 卡片改为深黑曜石底色 + 紧贴接地阴影 + 1px 顶部锐利发丝高光（移除模糊白雾角光斑）；`LiquidButton` 重制为 `33px` 暗晶按钮；`LiquidSwitch` 改为深凹槽 + 纯净珠白滑块；`LiquidSegments` 收紧为 `34px` 精致桌面分段器；按压时衰减悬停光斑并增强内压阴影。
  - 同步优化进度条（`8px` 纤细进度轨）、数据视图细网格线（`hairline`）、语义徽章统一细边框、以及 Studio 与演示页眉排版，并刷新全部真实 Qt 截图。
- **跨 Maya 运行时实测**：在本机 Maya 2024（PySide2 5.15.2.1）、Maya 2025（PySide6 6.5.3）、Maya 2026（PySide6 6.5.3）通过 108/108 全量单测与 `smoke.py`，Maya 2027（PySide6 6.8.3）通过 `smoke.py`。

## 1.12.1 · 窄屏响应式流式布局、自动堆叠分割器与边角精修
- 新增 `FlowLayout`（`zgy_ui.controls`，并从 `zgy_ui` 顶层惰性导出）：标准 Qt 响应式流式换行布局，解决窄屏停靠面板（`350px`）下多按钮操作条与徽章行向右溢出裁切的问题，零定时器。
- 增强 `GlassSplitter`：新增可选 `stack_below` / `setAutoStackWidth(px)` 阈值，窄屏自动由水平分栏切换为垂直堆叠，拉宽后自动恢复水平分栏并保留全部子控件。
- 视觉与样式精修：
  - `zgy_ui/resources/glass.qss` 补齐 `QTreeView::branch:selected:!active`（消除非活动树选中行分支区与单元格底色接缝）与 `QTabBar QToolButton`（美化窄屏标签栏溢出滚动按钮）。
  - `zgy_ui/material.py` 按紧凑尺寸动态缩放玻璃圆角高光半径，使窄屏顶栏更克制柔和。
  - `demo.py` 默认同步展示 `Liquid Glass` 主题、接入 `FlowLayout` 与 `GlassSplitter(stack_below=460)`、优化页眉窄屏换行与省略。

## 1.12.0 · 动态指针追踪高光、对侧内折射焦散与微弹性交互
- **Liquid Glass 动态光学交互升级**（`zgy_ui/interaction.py`、`zgy_ui/liquid.py`）：
  - `surface_rect()` 引入悬停指针方向微弹性倾斜（严格限定 `<= 0.85px` 视觉位移，零布局跳动、零命中区域偏移，静止与释放回弹归零）。
  - `paint_feedback()` 升级为纯白晶体指针高光 + 同侧锐利菲涅耳缘高光 + 对侧弧面内折射焦散回光（仅在 `full` 画质启用，`minimal` 档自动回退为轻量纯色反馈），按压时叠加顶部内压暗影与底缘回弹亮边；移动指针不触发任何透镜重建。
  - `LiquidButton` 统一为仅键盘聚焦显示清晰焦点框（与 `MotionButton`、`LiquidComboBox` 一致），消除鼠标点击按压时多余的虚线外框。
- 新增真实 Qt 四态交互对照图 `docs/liquid-interaction.png`（`Rest / Hover · Left / Hover · Right / Pressed`）与 `test_pointer_tracking_specular_and_bounded_elastic_lean` 回归测试。

## 1.11.0 · Liquid Glass 物理晶体光学重构
- **第一性原理重构 Liquid Glass 光学模型**（彻底移除浑浊蓝雾渐变与塑料光泽感，对标真实光学玻璃与 `liquid-glass-react`）：
  - `zgy_ui/liquid.py`：`lens_map` 改用物理凸超椭圆（convex squircle）曲面导数结合斯涅尔定律（高折射晶体 `n=1.68`）计算弯边折射位移，保证中心区域位移严格为 `0.0`（文字零畸变），弯边呈现自然流体拉伸与放大；`render_lens` 采用无色差烟晶透射（不再叠加浑浊蓝漆）、1.5–3px 内全反射（TIR）暗边厚度、135° / 315° 对角双菲涅耳锐利高光与弯角微棱镜色散（`saturation=1.42`）。
  - `zgy_ui/material.py`：`GlassSurface` 卡片改为中性黑曜石烟晶材质（深接地双层阴影 + 清透中性暗晶本体 + 135°/315° 锐利对角菲涅耳轮廓 + 1.4px 内全反射倒角，移除大面积模糊蓝雾光斑）。
  - `zgy_ui/theme.py`、`zgy_ui/widgets.py`、`zgy_ui/components.py`、`zgy_ui/controls.py`：`liquid-dark` 切换为深黑曜石中性底色（`#090C11`）配高对比中性文字与清透晶蓝强调色；同步重做 `LiquidSwitch` 透明水滴滑块、`LiquidSegments` 暗晶凹槽与浮起胶囊、`AnimatedProgressBar` 顶部玻璃高光线与 `MotionSlider` 中性晶透旋钮。
- 同步刷新全部真实 Qt 截图与光学折射对照图（`docs/component-studio.png`、`docs/liquid-refraction.png`、`docs/liquid-dark.png`、`docs/component-overlays-data.png`）。

## 1.10.0 · Liquid Glass 光学材质升级、现代扁平配色重调与零缺口组件补全
- **Liquid Glass 光学重做**（参考 `liquid-glass-react` 光学模型，保持零桌面截图与零外部着色器依赖）：
  - `zgy_ui/liquid.py`：`render_lens` 新增亮度保持饱和度增强（Rec.709 `saturation=1.35`）、弯边三通道色散（`aberration=1.0`）、顶部天空穹顶反射、底缘内折射焦散回光、双层定向菲涅耳弯月面高光与边缘微棱镜分色；保留显式应用背景图的真实像素折射。
  - `zgy_ui/material.py`：`GlassSurface` 卡片改为多层缓存玻璃材质（柔和双层接地阴影、通透玻璃体梯度、柔和左上反射穹顶、右下内部焦散回光、非对称菲涅耳外轮廓与 1.25px 内厚度倒角），消除纯色画布上卡片退化为纯色矩形的问题。
  - 升级 `LiquidSwitch`（3D 水滴晶透滑块与凹槽光效）、`LiquidSegments`（暗透凹槽与悬浮折射胶囊）、`LiquidButton` / `MotionButton` 与 `MotionSlider`（晶透水滴旋钮）。
- **扁平主题配色与层次重调**（`zgy_ui/theme.py`）：
  - 黛青扁平（`daiqing-dark`）与藏青扁平（`heritage`）全面采用现代克制扁平色阶：纯色主按钮与进度条（无伪渐变）、低对比度发丝边框、柔和中性滚动条手柄，并修正扁平开关关闭态滑块为中性柔和色、开启态为高对比亮色。
  - 新增 `theme.parse_color()` 统一解析 `#hex` 与 `rgba()` 令牌，消除 `CompactItemDelegate` 与 `minimal` 降级卡片在 `rgba()` 令牌下的无效黑底风险。
- **补齐剩余组件缺口与高频工具**：
  - `zgy_ui/resources/glass.qss` 补全 `QRadioButton`（全状态同心圆指示器）、`QTextEdit`、`QGroupBox`、`QStatusBar`、无割裂竖线的 `QSpinBox`/`QDoubleSpinBox` 微调按钮与语义胶囊徽章。
  - 新增 `StatusBadge` 与 `CompactItemDelegate`（`zgy_ui.controls`，并从 `zgy_ui` 顶层惰性导出）；升级 `demo.py`（顶栏窗口级画质选择器 + 队列页事件驱动性能状态条）、`smoke.py`、`tools/bench_large_model.py` 与 `.github/workflows/ci.yml`。

## 1.9.0 · 性能自适应降级、Blender 伴生适配与架构边界
- 新增 `zgy_ui.performance`：窗口级 `PerformanceGuard`（零空转定时器、无后台线程），支持 `full` / `reduced` / `minimal` 三档画质与 `auto` 迟滞升降级（防止单帧抖动振荡），并通过 `set_quality_tier()`、`quality_tier()`、`record_frame_time()`、`performance_snapshot()`、`reset_performance()` 暴露显式控制与观测接口。
- 动效与光学层接入性能守卫：`reduced` 档将每窗动画预算减半、缩小透镜缓存分辨率并关闭边缘色散、跳过切页光带；`minimal` 档跳过 NumPy 光学折射并即时收敛动效，同时完整保留原生控件交互与业务状态；`GlassDialog` 自动继承父窗口画质策略。
- 新增 Blender 独立进程伴生窗口适配示例 [examples/blender_companion.py](examples/blender_companion.py) 与 [docs/blender-host.md](docs/blender-host.md)：明确区分 Blender 纯标准库宿主侧（零 Qt 导入）与外部 PySide 伴生进程，通过 `stdin`/`stdout` JSON-lines 双向通信，不假装 `bpy` 原生 UI 支持 Qt。
- 统一包入口与 dead-code 清理：`zgy_ui/__init__.py` 通过惰性 `__getattr__` 统一导出公开组件与性能 API，保持顶层 `import zgy_ui` 零 Qt 加载；清除 `zgy_ui/material.py` 中已确认无调用的旧颗粒生成函数与退役浅色环境表；新增 [docs/architecture.md](docs/architecture.md) 明确模块分层、API 1 预检契约与未来 API 2 目录规划。
- 新增 `tests/test_performance_and_hosts.py` 与 `tools/bench_large_model.py`（20,000 行 `QAbstractTableModel` + `QSortFilterProxyModel` 滚动、筛选、主题切换、RSS 与降级验证）。

## 1.8.0 · 数据视图、标签页、分割器与弹层组件
- 新增 `zgy_ui.overlays`：`GlassMenu`（本地主题继承、Windows/Qt5/Qt6 圆角原生窗口遮罩、勾选/禁用/分隔线/子菜单 `addGlassMenu`）、`GlassDialog`（继承父窗口主题与动效策略、标题/正文/操作栏、原生 `Esc` 取消与默认按钮 `Enter` 确认、关闭立即收敛动效）、`confirm_dialog()`、`message_dialog()` 与 `attach_tooltip()`（长文本 HTML 安全转义与自动换行）。
- 扩展 `zgy_ui.controls`：新增 `GlassSplitter`（保留原生拖动/折叠语义，居中绘制克制握把条并响应悬停/按压）、`ElidedLabel`（支持 `ElideRight`/`ElideMiddle`/`ElideLeft` 单行省略，仅在截断时自动填充完整 Tooltip 且不覆盖用户显式提示，窄屏与大字号下无水平溢出）。
- 补全令牌化 QSS 与矢量资源：新增 `arrow-right.svg`；完善 `QTabWidget` / `QTabBar`、`QSplitter::handle`、`QTreeView::branch`（折叠/展开箭头、悬停与整行无缝选中）、`QHeaderView`（悬停/按压/禁用与排序箭头）、`QTableWidget`（网格线与非活动选中）、`QMenu`（指示器与子菜单箭头）、`QToolTip` 与 `QDialog` 状态；三套主题保持布局尺寸一致。
- 修复扁平主题（黛青/藏青）中禁用 `LiquidSwitch` 与 `LiquidSegments` 轨道与卡片底色同色导致轮廓隐身的问题。
- 升级 `demo.py`、`smoke.py` 与 `tools/component_studio.py`，新增 [组件与状态手册](docs/components.md)、`tests/test_overlays_and_data.py` 与 `tools/bench_data.py`（5,000 行表格/列表滚动、弹窗反复销毁与进程 RSS 采样）。
- 公开 API 向后兼容（API 1）：保留全部已有模块、导出符号与主题 ID，仅新增 `zgy_ui.overlays`、`GlassSplitter`、`ElidedLabel` 与 `arrow-right.svg`。

## 1.7.0 · 设计令牌与表单控件
- 新增 `zgy_ui.tokens` 作为唯一令牌源：字体、字号、间距、圆角、控件高度、状态与动效时长/曲线集中定义；`theme.stylesheet()` 与 `MotionValue/DURATION` 共用同一份数据。
- 令牌测试确认三套主题的 QSS 去除颜色后逐字符一致，`metrics_for()` 跨主题相等；字体大小、圆角、控件高度不再在模板中硬编码像素。
- 新增 `zgy_ui.controls`：`SearchField`（内嵌放大镜、清除按钮、`Esc` 清空、只读/禁用隐藏清除且不改变 `sizeHint`）、`MotionSlider`（原生键盘/滚轮/拖动语义，视觉游标缓动并在拖动时贴合原生值，隐藏、禁用或缩减动效立即收敛）、`EmptyState`（图标、标题、说明与可选动作，窄屏自动换行）、`Divider`。
- 补齐按钮、输入框、数字输入（含上下箭头）、下拉框、复选框、树/表格/列表项、表头、菜单、Tooltip、进度条与滚动条的悬停、按压、焦点、选中、禁用样式；新增上箭头矢量资源。
- `demo.py` 更新为四个可交互页面（总览、表单、数据、队列）；数据页支持实时筛选与可恢复空状态；`tools/component_studio.py` 展示新控件并重新生成三套主题的真实 Qt 截图。
- `smoke.py` 扩展为 3 主题 × 3 响应式宽度 × 4 页面、空状态筛选与清空动作验证。
- 公开 API 向后兼容：保留既有导入路径与主题 ID，仅新增 `zgy_ui.tokens`、`zgy_ui.controls` 与上箭头资源；无新增运行时依赖。

## 1.6.1 · 简洁主题与纯色画布
- 主题收敛为 Liquid Glass 与两种扁平深色；移除昼主题选择，历史主题 ID 自动归一。
- 默认画布统一纯色，移除装饰光斑、丝带与噪点；保留显式应用自有纹理 API。
- 扁平卡片不构建光学缓存，交互采用纯色反馈；Liquid 的控件近边反射与原生输入保留。

## 1.6.0 — 通用宿主更新通道
- 独立标准库 CLI/Python API，支持稳定 release、固定版本及提交声明校验、匿名限流备用入口。
- 各工具自选缓存目录及目标 Python/PySide 运行时；暂存、激活、离线选择、回退相互独立，禁止静默热更新。
- 保持 API1/ABC 更新协议兼容，统一单 Qt 绑定识别；Blender 无 Qt 环境可查询更新，安全跳过 UI。
- 增加独立桌面伴随程序示例及完整安全边界。

## 1.5.4 — 组件光学与交互精修
- 依据 Maya 中 ABC 实际界面，柔化背景硬曲面，改善卡片与底栏层次；任务选项增加缓存玻璃材质和整块点击。
- 加强局部弧形反光、内缘厚度和软反射，小尺寸光学部件 1.5× 超采样，普通控件仍有原缓存上限。
- 玻璃开关使用随动颜色、银白玻璃滑块和自然压缩；明确开启、关闭、禁用及部分选中状态。
- 分段选择、复选框和按钮的悬停、按压及轻微回弹统一，原生状态、命中范围、键盘操作不变。
- 禁用的玻璃按钮与下拉框不再计算新光学贴图，状态区分明确。

## 1.5.3 — 长页面滚动材质
- 滚动时复用同主题同尺寸的玻璃缓存，新出现控件使用主题色轻量预览，停稳后精确重建可见材质。
- 不逐滚动事件遍历控件或重新计算像素折射；停止滚动、隐藏或切换主题时正确恢复。
- 修正自定义背景刷新 Qt6 的 update(index) 重载冲突。

## 1.5.2 · 无黑边切页
- 原生 stack 边框及滚动 viewport 背景透明，消除宿主残留黑边随切页闪烁。
- 全页暗色蒙层改为轻微顶部光效，保留滑动导航、原生交互和缩减动效。
- 新增 Qt5/Qt6 三主题、三布局逐帧像素回归。
- 修复 Qt6 列表 update(index) 重载导致窗口大小变化后重绘中断；只请求可见控件重绘。

## 1.5.1 · 下拉菜单原生圆角
- 真实原生弹层轮廓剪裁，修复 Windows/Maya 圆角外黑色矩形底面；兼容 Qt5/Qt6。
- 弹出与布局后复核实际遮罩，主题、滚动、键盘选择和自定义视图不受影响。
- 增加原生 HWND 区域与跨 Qt 轮廓回归。

## 1.5.0 · 光学材质与微交互
- 更柔和的应用光场与方向性透镜边缘，细化卡片层次与清晰反光。
- 复用 InteractionState 实现真实指针跟随、按压形变及回弹；主按钮、导航、复选框、光学按钮和选择器一致反馈，布局和命中不变。
- 新增原生 GlassCheckBox，保留现有功能与配置；禁用、隐藏、减少动效和无NumPy回退。

## 1.4.0 · Liquid 动态导航与选择器
- 三种宽度共用同一套按钮与页面；窄屏横向标签，溢出可滚动并自动露出选中项。
- 单一选中折射胶囊在实际按钮位置间插值滑动，快速连切从当前呈现值重定向；支持键盘、减弱动效以及停用。
- 新增 LiquidComboBox 闭合与弹出光学材质，保留 Qt 原生模型、选择、键盘和退出语义；缺少 NumPy 自动回退。

## 1.3.0 · Liquid 光学材质候选
- 修复 Qt5 临时字节缓冲原生崩溃；统一使用 QImage 自有像素内存，新增像素所有权回归。
- 新增可选 NumPy 像素级圆角透镜采样，折射、局部镜面反射、边缘微色散与低模糊。
- 增加液态胶囊按钮、开关、滑动分段及显式光学容器，端点纹理预生成、控件交互不重复计算像素图。
- 新增 Liquid 深浅主题，保留原三主题和 Frost 回退；缩减动效及 resize 防抖。

## 1.2.0 · Frost 视觉候选
- 新增坐标对齐的磨砂光场、缓存模糊采样、柔和折射光与微颗粒，玻璃面板纹理按位置、尺寸和主题缓存。
- 去除切页亮线与侧栏竖线，改用浮动选中面和极轻页面显现；高负载时跳过页面显现。
- 减少控件描边，改进主次操作、进度条文本对比度、折叠旋转 chevron。候选演示为全色高清 MP4 而非低色数 GIF。
- 自定义动画预算降为6，保持真实状态即时更新；隐藏玻璃面板释放缓存。

## 1.1.0
- 统一项目名 Zgy_UI_Kit、Python 包名 zgy_ui、分发名 zgy-ui。
- 动效系统：局部可中断标量动画、缩减动效、12 动画并发预算、隐藏/禁用收敛。
- 组件：按钮悬停按压、导航选中及页面提示线、滑动开关、真实值进度、折叠面板、通知淡入淡出。
- 独立演示、版本化缓存安装与离线加载示例；持续集成兼容性与回归测试。
- 三套主题、配色与旧组件 API（GlassCard、SidebarPages、label/button/row 等）保留。

## 1.0.0
- 基础玻璃拟态卡片、响应式侧栏、黛青山深浅与国风主题。
- 从用户本地 Zgy_UI_Kit 项目导入基线。

### 许可说明（2026-12-29）
- 项目自有代码及资源采用 Apache-2.0；新发行包携带完整授权文本及 NOTICE。历史发布资产及版本号保持不变。
