# 1.19.2 修复 `mayapy` 空 `maya.cmds` 崩溃、Demo `favicon` 404 与全栈真机实测验证

环境：Windows 11（`win32`）· 双物理屏（`2560×1440` + `1920×1080` @ `96 DPI`, `dpr=1.0`）· NVIDIA GeForce RTX 3060 Ti（D3D11）· Rust `1.101.0`（`stable-x86_64-pc-windows-msvc`）· Node.js v24.21.0 · pnpm 11.7.0 · Playwright `1.66.1`（Chromium `161` + Firefox `162.0.1` + WebKit `27.2`）· `.venv` Python `3.13.15` / PySide6 `6.8.3` · 真实本机 Maya `2024`–`2027`。

## 缺陷修复

- **`tools/maya_gui_verify.py`**：未执行 `maya.standalone.initialize()` 的 `mayapy` 中 `import maya.cmds` 返回空模块，修复 `maya_cmds.about(version=True)` `AttributeError` 崩溃（增加 `hasattr(_cmds, "about")` 并捕获 `(ImportError, AttributeError)`），新增回归单测 `test_maya_gui_verify_handles_uninitialized_maya_cmds_stub`（修前 `ERROR`，修后 `PASS`）。
- **`web/apps/demo/index.html`**：内联 SVG `data:image/svg+xml` `<link rel="icon">`，消除有头浏览器 `/favicon.ico` `404 Not Found`。

## 自动化与真机实测结果

- **Web**：`design-tokens/sync_tokens.py --check` **PASS** · `build` / `check:budgets` **3 / 3 PASS**（`index.js` `48.88/60.00 kB`、`zgy-ui.css` `27.90/35.00 kB`、`graph/index.js` `0.29/25.00 kB` gzip）· `check:pack` **5 / 5 PASS（0 `DEP0190`）** · `typecheck` **3 / 3 PASS** · Vitest **114 / 114 PASS** · Playwright 三引擎 E2E **12 / 12 PASS**（1.2m，0 错误）。
- **有头 Chromium 0 报错验证**：`HEADED_CHROMIUM_CHECK={"errors":[],"badRes":[]}`（`/favicon.ico` 404 已消除）。
- **RTX 3060 Ti 硬件 GPU 帧率实测（`v1.19.1` 同一渲染核心，有头 Chromium `liquid-dark / full`）**：20k `ZVirtualGrid` 滚动 `avg=20.02ms` / `p95=23.4ms` / **`50.0 FPS`**（`domCount=42`）；20k `ZList` 滚动 `avg=16.57ms` / `p95=17.1ms` / **`60.4 FPS`**（`domCount=20`）；`ZGraphNode` 拖拽 `avg=18.03ms` / `p95=19.7ms` / **`55.4 FPS`**。
- **Python `.venv`（offscreen）**：`unittest` **145 / 145 PASS**（57.889s）· `smoke.py` **PASS** · `zgy_ui/update.py host` **PASS** · `tools/maya_gui_verify.py --standalone-check` **PASS**。
- **真实 Maya `2024–2027` 实测（非 `offscreen`）**：
  - Maya `2024`（Python `3.10.8` / `PySide2 5.15.2`）：`maya_gui_verify.py` **PASS** · `unittest` **145 / 145 PASS**（51.725s）· 交互式 GUI `workspaceControl` 停靠 **PASS**（`v1.19.1` 同面板代码，`Zero global QSS pollution: PASS`）。
  - Maya `2025`（Python `3.11.4` / `PySide6 6.5.3`）：`maya_gui_verify.py` **PASS** · `unittest` **145 / 145 PASS**（52.904s）。
  - Maya `2026`（Python `3.11.9` / `PySide6 6.5.3`）：`maya_gui_verify.py` **PASS** · `unittest` **145 / 145 PASS**（61.073s）。
  - Maya `2027`（Python `3.13.9` / `PySide6 6.8.3`）：`maya_gui_verify.py` **PASS** · `test_performance_and_hosts.py` **5 / 5 PASS**（3.130s；注：自带 `PySide6` 未打包 `QtTest` 仅影响 7 个依赖 `QtTest` 的测试模块）· 交互式 GUI `workspaceControl` 停靠 **PASS**（`Zero global QSS pollution: PASS`）。

---

# 1.19.1 `poteto-mode` 全量缺陷审计、先复现后修复验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · Playwright `1.66.1`（Chromium `161` + Firefox `162.0.1` + WebKit `27.2`）。

## 审计与根因修复摘要

- **先复现后修复**：新增 `web/packages/vue/src/__tests__/poteto-audit-1191.spec.ts`（修复前 13/15 失败命中目标缺陷）与 4 项 Python 复现单测（`tests/test_release_updater.py`、`tests/test_bugfix_regressions.py`，修复前全部按预期失败）。
- **Web 组合式 API 与交互组件**：`useFocusTrap` LIFO 焦点栈；`ZDrawer`/`ZDialog` 点击背景 `hasActiveOverlay()` LIFO；`ZVirtualGrid` 多选反选与无 `selectedKey` 键盘导航（并修正 Shift 范围锚点）；`ZMultiSelect` 嵌套删除/清空按钮不劫持按键与 `Space` 切换；`ZSegmentedControl`/`ZAccordion` 稳定 key `Map` 引用；`ZColorPicker`/`ZRangeSlider`/`ZTable` 丢捕获清理、禁用中止、步进/最小间距对齐、`pointerType === "mouse"` 守卫与 `[max, max]` 高位让位；`ZMenu`/`ZSplitButton`/`ZContextMenu` `disabled` 自动收起；`useShortcuts` 忽略 `defaultPrevented` 与支持 `mod++`/`mod+plus`；`ZTagInput`、`ZDropZone`、`ZLiquidGlass`、`ZInspector`、`ZPagination`、`ZCodeBlock`、`ZTitleBar`（`data-tauri-drag-region`）、`ZToastContainer`/`ZButton`/`ZSlider` 缩减动效与最小档零过渡。
- **节点画布、CSS 层叠、令牌与 Demo**：`ZGraphCanvas`（`safeZoom`、中键拖移不吞左键 `canvas-click`、`disabled`/`defaultPrevented`）；`ZGraphNode`/`ZGraphGroup`/`ZGraphPort`/`ZGraphMinimap`（`pointerId`、守卫 `releasePointerCapture`、右键过滤与复用 `computeViewportRect`）；`sync_tokens.py` `minimal` 不透明覆盖令牌（`--zgy-overlay-bg`、`--zgy-status-bar-bg`、`--zgy-glass-brightness: 1`）；`materials.css` 修复 `.zgy-check`/`.zgy-radio`/`.zgy-alert`/液态 `ZGraphNode`/`ZGraphGroup`/`ZTagInput`/`ZMultiSelect`/死选择器 `.zgy-cmd__kbd`/`reduced` `.zgy-btn--ghost:hover`/嵌套扁平重置与 Toast 语义边框；Demo `App.vue` 修复 Shift+框选持久化、高倍率慢拖冻结与 `drillIntoSubgraph`。
- **Python、发布工具链与 Tauri Starter**：`tools/verify_release_assets.py` 严格校验 `schema`/`version`/`commit`/`sha256`/规范文件名并防路径遍历与符号链接；`tools/maya_gui_verify.py` 保留宿主全局 QSS 并在 `ptr is None` 时 `show()`；`web/scripts/build-web-release.mjs` 强制 `--ref === HEAD`、干净工作区与提交版本一致性；`zgy_ui/widgets.py` & `zgy_ui/liquid.py` 修复无 NumPy `MotionButton` `ensure()` 及全量 `LensCache` 释放；`examples/tauri-starter/` 补齐 `beforeDevCommand`/`beforeBuildCommand` 与 `npx @tauri-apps/cli dev` 文档。

## 自动化验证结果

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build` & `check:budgets`：**3 / 3 PASS**（`index.js` `48.88 / 60.00 kB`、`zgy-ui.css` `27.90 / 35.00 kB`、`graph/index.js` `0.29 / 25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**5 / 5 PASS（0 `DEP0190` 告警）**。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**114 / 114 PASS**（12 个测试文件，4.72s，含全部 15 项 `poteto-audit-1191.spec.ts`）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `134.95 ms` / 切主题 `29.61 ms`；20k `ZList` 滚动 p95 `0.11 ms`（`maxDomRows=22`）；10k `ZLogView` 过滤 p95 `16.58 ms`；100n/150e 拖拽 p95 `2.59 ms`；10k `ZTable` 滚动 p95 `0.03 ms`（`maxDomRows=20`）；20k `ZVirtualGrid` 挂载 `5.25 ms` / 滚动 p95 `0.05 ms`（`maxDomCards=21`）。
- **Playwright 三引擎 E2E（`pnpm --dir web e2e`）**：**12 / 12 PASS（55.0s，0 错误）** — Chromium（10/10，含 120 项 Issue #1 矩阵与 5 标签页 ARIA 审计）、Firefox `162.0.1`（1/1）、WebKit `27.2`（1/1）。
- Python 回归（顺序执行）：`unittest` **144 / 144 PASS**（52.348s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**，`tools/maya_gui_verify.py --standalone-check` **PASS**（9 组合零全局 QSS 污染）。

---

# 1.19.0 `ZSegmentedControl`、`ZAccordion`、画布精度修复与 CI 双端发布门禁（M7）验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · Playwright `1.66.1`（Chromium `161` + Firefox `162.0.1` + WebKit `27.2`）。

## 变更与修复摘要

- **新增 2 个纯 UI 桌面组件（共 57 个组件）**：`ZSegmentedControl`（`role="radiogroup"` 弹簧滑动高亮块、`sm`/`md`、`fullWidth`、`ArrowLeft`/`ArrowRight`/`Home`/`End` 跳禁用项）与 `ZAccordion`（受控/非受控、单开/多开、`dense`、具名插槽、`ArrowDown`/`ArrowUp`/`Home`/`End` 焦点切换、关闭态 `inert` + `aria-hidden`）。两者 `<style scoped>` 严格零 `backdrop-filter`，液态主题样式收口于 `materials.css` 液态作用域下（位于末尾 `reduced`/`minimal` 覆写块之前）。
- **修复 2 项真实画布交互 Bug 并扩展几何原语**：`ZGraphMinimap` 修复 SVG `preserveAspectRatio="xMidYMid meet"` 留白点击坐标偏移；`ZGraphCanvas` 忽略 `deltaY === 0` 横向滚轮误缩放、补齐 `isContentEditable` 过滤、新增 `+`/`=`/`-` 键盘缩放与 `centerOn`；`geometry.ts` 新增 `snapToGrid`、`snapPointToGrid`、`computeViewportRect`。
- **CI 双端发布门禁与文档**：`.github/workflows/ci.yml` 的 `web` 任务升级为构建并联合校验全部 5 个双端资产（`build_release.py` + `pack:release` + `verify_release_assets.py`）；同步更新 `README.md`、`docs/web-guide.md`、`web/scripts/check-pack.mjs` 与 `web/apps/demo/`。

## 自动化验证结果

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build` & `check:budgets`：**3 / 3 PASS**（`index.js` `47.38 / 60.00 kB`、`zgy-ui.css` `27.46 / 35.00 kB`、`graph/index.js` `0.29 / 25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**5 / 5 PASS（0 `DEP0190` 告警）**。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**99 / 99 PASS**（11 个测试文件，4.02s，含新增 `m7-primitives.spec.ts` 5 项与无 scoped `backdrop-filter` 回归）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `116.8 ms` / 切主题 `34.67 ms`；20k `ZList` 滚动 p95 `0.08 ms`（`maxDomRows=22`）；10k `ZLogView` 过滤 p95 `12.4 ms`；100n/150e 拖拽 p95 `2.03 ms`；10k `ZTable` 滚动 p95 `0.03 ms`（`maxDomRows=20`）；20k `ZVirtualGrid` 挂载 `4.88 ms` / 滚动 p95 `0.04 ms`（`maxDomCards=21`）。
- **Playwright 三引擎 E2E（`pnpm --dir web e2e`）**：**12 / 12 PASS（54.4s，0 错误）** — Chromium（10/10，新增 M7 `ZSegmentedControl`/`ZAccordion` 交互、含 120 项 Issue #1 矩阵与 5 标签页 ARIA 审计）、Firefox `162.0.1`（1/1）、WebKit `27.2`（1/1）。
- Python 回归（顺序执行）：`unittest` **140 / 140 PASS**（48.781s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**，`tools/maya_gui_verify.py --standalone-check` **PASS**（9 组合零全局 QSS 污染）。

---

# 1.18.2 修复扁平主题在 `reduced` 与画布组件中意外开启实时 `backdrop-filter`（Fixes #1）验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · Playwright `1.66.1`（Chromium `161.0.8219.4` + Firefox `162.0.1` + WebKit `27.2`）。

## 根因与修复

- **Issue #1（`materials.css` 全主题 `reduced` 覆写泄漏）**：将末尾统一 `reduced` 覆写严格限定到 `:is([data-zgy-theme="liquid-dark"], [data-zgy-theme="frosted-dark"], [data-zgy-theme="liquid-light"])[data-zgy-quality="reduced"]`，并在 `minimal` 禁用块补齐 `.zgy-overlay-surface::before`。
- **额外发现并修复的画布组件 `<style scoped>` 泄漏**：移除 `ZGraphCanvas.vue`（`.zgy-gcanvas__hud`）、`ZGraphGroup.vue`（`.zgy-ggroup`）与 `ZGraphMinimap.vue`（`.zgy-gminimap`）中的无条件 `backdrop-filter`，移入 `materials.css` 液态主题作用域下，确保扁平主题在 `full` / `reduced` / `minimal` 全部为 `none`。
- **CI 稳定性**：`playwright.config.ts` 将 `timeout` 提升至 `60_000` 并限制 `workers: process.env.CI ? 2 : undefined`。

## 自动化验证结果

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build` & `check:budgets`：**3 / 3 PASS**（`index.js` `46.00/60.00 kB`、`zgy-ui.css` `26.71/35.00 kB`、`graph/index.js` `0.26/25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**5 / 5 PASS（0 `DEP0190` 告警）**。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**94 / 94 PASS**（10 个测试文件，4.43s）。
- Web DOM 基准（`happy-dom`）：20k `ZList` 滚动 p95 `0.12 ms`（`maxDomRows=22`）；100n/150e 拖拽 p95 `2.44 ms`；10k `ZTable` 滚动 p95 `0.05 ms`（`maxDomRows=20`）；20k `ZVirtualGrid` 挂载 `5.08 ms` / 滚动 p95 `0.05 ms`（`maxDomCards=21`）。
- **Playwright 三引擎 E2E（`pnpm --dir web e2e`）**：**11 / 11 PASS（57.3s，0 错误）** — 新增 Issue #1 `5 主题 × 3 画质档 × 8 元素`（`.zgy-gnode`、`.zgy-ggroup`、`.zgy-gcanvas__hud`、`.zgy-gminimap`、`.zgy-statusbar`、`.zgy-btn`、`.zgy-table__header`、`.zgy-select__popover::before`）共 120 项 `getComputedStyle` 真浏览器校验全部通过：扁平主题（`daiqing-dark`、`daiqing-light`、`heritage`）三档全为 `none`，液态主题（`liquid-dark`、`liquid-light`）按档正确降级。
- Python 回归（顺序执行）：`unittest` **140 / 140 PASS**（52.467s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**，`tools/maya_gui_verify.py --standalone-check` **PASS**。

---

# 1.18.1 修复节点画布放大字体模糊与长类型标签挤压端口名验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · Playwright `1.66.1`（Chromium `161.0.8219.4` + Firefox `162.0.1` + WebKit `27.2`）。

## 根因与修复

- **根因（已在真实 Chromium 复现并截屏对比证实）**：`ZGraphCanvas`（`.zgy-gcanvas__stage`）、`ZGraphNode`（`.zgy-gnode`）与 `ZGraphGroup` 常驻 `will-change: transform` 与 3D `translate3d(...)`，导致 Chromium / Edge WebView2 合成器按 `1×` 固定位图纹理缓存节点层；动态放大（`scale(zoom > 1)`）时执行双线性拉伸而非矢量重光栅化，造成字体明显发虚。
- **修复**：移除 `.zgy-gcanvas__stage` 与 `.zgy-gnode` 上常驻 `will-change: transform`，并将 `ZGraphCanvas`、`ZGraphNode`、`ZGraphGroup` 统一改为 2D `translate(...)`；保留 `backdrop-filter` 开启下实测 `249%` 放大文字仍保持锐利矢量边缘。
- **端口标签防挤压**：`ZGraphPort` 为 `.zgy-gport__label` 与 `.zgy-gport__type` 补齐 `title` 悬停提示，限制 `.zgy-gport__type` `max-width: 96px` / `flex-shrink: 1` 并提升 `.zgy-gport__label` 保留优先级。

## 自动化验证结果

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build` & `check:budgets`：**3 / 3 PASS**（`index.js` `46.00 / 60.00 kB`、`zgy-ui.css` `26.69 / 35.00 kB`、`graph/index.js` `0.26 / 25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**5 / 5 PASS（0 `DEP0190` 告警）**。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**94 / 94 PASS**（10 个测试文件，6.90s，含 2D `translate` / 禁 `will-change: transform` 回归与 5 套主题 WCAG AA 门禁）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `279.68 ms` / 切主题 `85.18 ms`；20k `ZList` 滚动 p95 `0.98 ms`（`maxDomRows=22`）；100n/150e 拖拽 p95 `6.12 ms`；10k `ZTable` 滚动 p95 `0.08 ms`（`maxDomRows=20`）；20k `ZVirtualGrid` 挂载 `9.6 ms` / 滚动 p95 `0.11 ms`（`maxDomCards=21`）。
- **Playwright 三引擎 E2E（`pnpm --dir web e2e`）**：**10 / 10 PASS（49.2s，0 错误）** — Chromium `161`（8/8，新增放大后 `willChange === "auto"` 与无 `matrix3d` 断言）、Firefox `162.0.1`（1/1）、WebKit `27.2`（1/1）。
- Python 回归（顺序执行）：`unittest` **140 / 140 PASS**（57.665s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**，`tools/maya_gui_verify.py --standalone-check` **PASS**。
- 真机视觉验收：Chromium 实测 live Demo `Node Graph` 放大至 `249%` 截图确认文字、端口名与玻璃边缘清晰无发虚。

---

# 1.18.0 `ZMultiSelect`、`ZRangeSlider`、主题持久化、零告警打包脚本与全站 ARIA 审计（M6）验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · Playwright `1.66.1`（Chromium `161.0.8219.4` + Firefox `162.0.1` + WebKit `27.2`）。

## 交付内容（里程碑 M6）

- **新增 2 个工作室高频控件（`@zgy-ui/vue`，共 55 个组件）**：`ZMultiSelect`（搜索过滤、多选勾选、`+N` 溢出徽章、芯片移除、清空按钮及禁用项跳过）与 `ZRangeSlider`（双滑块区间、`minGap` 最小间距约束、拖动与 `Arrow`/`Shift`/`Home`/`End` 键盘控制）。
- **`ZThemeProvider` 可选持久化（`storageKey`）**：自动保存并恢复校验后的 `theme` 与 `quality` 至 `localStorage`，安全忽略损坏 JSON 与受限环境异常。
- **消除打包脚本 Node `DEP0190` 告警**：`web/scripts/build-web-release.mjs` 与 `web/scripts/check-pack.mjs` 在 Windows 下通过 `cmd.exe /d /s /c pnpm.cmd`（`shell: false`）执行 `pnpm`。
- **全站 ARIA 可访问名称审计 & 离线消费文档**：`web/e2e/zgy-ui.spec.ts` 遍历全部 5 个演示标签页校验可见交互控件的可访问名称；`docs/web-guide.md` 补充 GitHub Release `.tgz` 离线下载、SHA256 核验与安装命令。

## 自动化验证结果

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `210.23 kB` / `dist/zgy-ui.css` `195.62 kB` / `dist/graph/index.js` `0.44 kB`；`@zgy-ui/demo` `315.19 kB` / `index-B8Tz01ra.js` / `index-Dgx5KDKW.css` `205.30 kB`）。
- `pnpm --dir web check:budgets`：**3 / 3 PASS**（`index.js` `46.00 / 60.00 kB` gzip、`zgy-ui.css` `26.67 / 35.00 kB` gzip、`graph/index.js` `0.26 / 25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**5 / 5 PASS（0 `DEP0190` 告警）**。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**93 / 93 PASS**（10 个测试文件，4.74s，含 5 套主题 WCAG AA >= 4.5:1）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `134.45 ms` / 切主题 `29.54 ms`；20k `ZList` 挂载 `10.55 ms` / 滚动 p95 `0.09 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `44 ms` / 过滤 p95 `13.89 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `0.74 ms`；100n/150e 挂载 `147.67 ms` / 拖拽 p95 `2.79 ms`；10k `ZTable` 挂载 `10.02 ms` / 排序 `9.2 ms` / 滚动 p95 `0.08 ms`（`maxDomRows=20`）；20k `ZVirtualGrid` 挂载 `5.07 ms` / 滚动 p95 `0.04 ms`（`maxDomCards=21`）。
- **Playwright 三引擎 E2E（`pnpm --dir web e2e`）**：**10 / 10 PASS（35.8s，0 错误）** — Chromium `161`（8/8，含全部 5 标签页 ARIA 可访问名称 **0 违规**）、Firefox `162.0.1`（1/1）、WebKit `27.2`（1/1）。
- Python 回归（顺序执行）：`unittest` **140 / 140 PASS**（54.173s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**，`tools/maya_gui_verify.py --standalone-check` **PASS**（9/9 组合，零全局 QSS 污染）。
- 未实测边界：本机无 Maya 2024–2027 与物理多屏 100/125/150% DPI（待目标机运行 `tools/maya_gui_verify.py` 回填）；长时间 GPU 帧率采样与 Tauri 打包桌面窗口实机交互未实测。

---

# 1.17.0 修复 Tauri v2 CI（双平台）、WebKit 三引擎 E2E、WCAG AA 门禁与桌面组件补完（M5）验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · Playwright `1.66.1`（Chromium `161.0.8219.4` + Firefox `162.0.1` + WebKit `27.2`）。

## 根因修复与交付内容（里程碑 M5）

- **修复 `v1.16.0` GitHub Actions `tauri-starter` 双平台失败**：
  - Ubuntu 失败根因：`tauri::generate_context!()` 找不到 `examples/tauri-starter/src-tauri/icons/icon.png` → 已生成 `icon.png`（128×128）与 `icon.ico`（32×32 PNG-in-ICO）并写入 `tauri.conf.json` `bundle.icon`。
  - Windows 失败根因：GNU `tar -xzf D:\...` 将盘符冒号误解析为远程主机 → 已在 `web/scripts/build-web-release.mjs` 与 `web/scripts/check-pack.mjs` 改为 `cwd: dirname(tgzPath)` + `basename(tgzPath)`。
- **新增 3 个纯 UI 桌面组件（`@zgy-ui/vue`，共 53 个组件）**：`ZCodeBlock`（行号、安全文本渲染、一键复制）、`ZStepper`（步骤状态推导、可点击与禁用跳过）、`ZPagination`（页码窗口、省略号、边界禁用与范围文案）。
- **三浏览器引擎 E2E 与 WCAG AA 对比度门禁**：新增 Playwright WebKit `27.2` 项目，`cross-engine.spec.ts` 兼容 `-webkit-backdrop-filter`；`m5-polish.spec.ts` 自动校验全部 5 套主题 `text` vs `canvas/surface/panel >= 4.5:1`。
- **双端发布资产校验器**：新增 `tools/verify_release_assets.py`（一次校验 Python + Web 全部 5 个资产的版本/提交一致、字节数与小写 SHA256），`tests/test_release_updater.py` 补齐单测。

## 自动化验证结果

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `195.26 kB` / `dist/zgy-ui.css` `189.25 kB` / `dist/graph/index.js` `0.44 kB`；`@zgy-ui/demo` `304.83 kB` / `index-EXv56XrT.js` / `index-BBVy8puy.css` `198.92 kB`）。
- `pnpm --dir web check:budgets`：**3 / 3 PASS**（`index.js` `43.37 / 60.00 kB` gzip、`zgy-ui.css` `25.98 / 35.00 kB` gzip、`graph/index.js` `0.26 / 25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**5 / 5 PASS**（含 `ZCodeBlock`、`ZStepper`、`ZPagination` 及 `examples/tauri-starter/src/App.vue` 离线 `vue-tsc`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**89 / 89 PASS**（9 个测试文件，3.78s，含 5 套主题 WCAG AA >= 4.5:1）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `175.65 ms` / 切主题 `39.31 ms`；20k `ZList` 挂载 `14.09 ms` / 滚动 p95 `0.08 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `61.08 ms` / 过滤 p95 `25.81 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `1.03 ms`；100n/150e 挂载 `248.35 ms` / 拖拽 p95 `3.38 ms`；10k `ZTable` 挂载 `14.92 ms` / 排序 `10.9 ms` / 滚动 p95 `0.1 ms`（`maxDomRows=20`）；20k `ZVirtualGrid` 挂载 `6.19 ms` / 滚动 p95 `0.07 ms`（`maxDomCards=21`）。
- **Playwright 三引擎 E2E（`pnpm --dir web e2e`）**：**9 / 9 PASS（31.5s，0 错误）** — Chromium `161`（7/7）、Firefox `162.0.1`（1/1）、WebKit `27.2`（1/1）。
- Python 回归（顺序执行）：`unittest` **140 / 140 PASS**（47.794s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**，`tools/maya_gui_verify.py --standalone-check` **PASS**（9/9 组合，零全局 QSS 污染）。
- 未实测边界：本机无 Rust/MSVC 与 Maya 2024–2027（Tauri 原生 `cargo check` 见 GitHub Actions `tauri-starter` 任务；Maya 实机与物理多屏 DPI 待目标机执行 `tools/maya_gui_verify.py` 回填）；长时间 GPU 帧率采样未实测。

---

# 1.16.0 双端发布包链路、可编译 Tauri v2 模板、桌面原语、Firefox 跨引擎 E2E 与 Maya 自检脚本（M4）验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · Playwright `1.66.1`（Chromium `161.0.8219.4` + Firefox `162.0.1`）。

## 交付内容（里程碑 M4）

- **双端发布包链路（`AGENTS.md` + `docs/release-contract.md`）**：新增 `web/scripts/build-web-release.mjs`（`pnpm --dir web pack:release`），每次正式 Release 一并发布并回校验 Python（`zgy_ui-X.Y.Z.zip` + `zgy-ui-manifest.json`）与 Web（`zgy-ui-tokens-X.Y.Z.tgz`、`zgy-ui-vue-X.Y.Z.tgz`、`zgy-ui-web-manifest.json`）共 5 个不可变正式资产；`test_release_updater.py` 新增 `test_check_release_ignores_sibling_web_packages`。
- **可编译 Tauri v2 模板与 CI**：补齐 `examples/tauri-starter/` 完整前端与 Rust Tauri v2 骨架（`index.html`、`vite.config.ts`、`src/main.ts`、`src-tauri/Cargo.toml`、`build.rs`、`src/lib.rs`、`src/main.rs`、`capabilities/default.json`），并在 `.github/workflows/ci.yml` 增加 `ubuntu-latest` / `windows-latest` `tauri-starter` 任务（消费打包 `.tgz` 执行前端构建与 `cargo check`）。
- **高频桌面原语与快捷键底座（`@zgy-ui/vue`）**：新增 `useShortcuts` / `matchesShortcut`、`ZKbd`、`ZSplitButton`、`ZConfirmPopover`；同步接入 Demo、`check-pack.mjs` 及 `materials.css`（保持在统一 `reduced`/`minimal` 层叠块之前）。
- **真实浏览器发现并修复的 2 处问题**：
  - 移除 `ZSplitButton.vue` 中向 `ZMenu` 传入的多余 `:disabled` 属性（消除 Vue 非 prop 警告）。
  - 修复真实 `380px` 窄屏下 `.demo-body` 未响应媒体查询及 `.zgy-sidebar--horizontal` 缺 `box-sizing: border-box` 导致的 `238px` 横向溢出（`sw: 618 -> 380`）。
- **Maya 2024–2027 实机自检脚本**：新增 `tools/maya_gui_verify.py`（支持真实 Maya `workspaceControl` 停靠窗口及 `--standalone-check` 离屏自检）。

## 自动化验证结果

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `186.76 kB` / `dist/zgy-ui.css` `182.35 kB` / `dist/graph/index.js` `0.44 kB`；`@zgy-ui/demo` `298.40 kB` / `index-BjFqxakK.js` / `index-B-3RQwnz.css` `192.02 kB`）。
- `pnpm --dir web check:budgets`：**3 / 3 PASS**（`index.js` `41.62 / 60.00 kB` gzip、`zgy-ui.css` `25.14 / 35.00 kB` gzip、`graph/index.js` `0.26 / 25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**5 / 5 PASS**（含 `ZKbd`、`ZSplitButton`、`ZConfirmPopover`、`useShortcuts`、`matchesShortcut` 及 `examples/tauri-starter/src/App.vue` 离线 `vue-tsc`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**85 / 85 PASS**（8 个测试文件，4.46s，0 警告）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `148.27 ms` / 切主题 `46.41 ms`；20k `ZList` 挂载 `15.02 ms` / 滚动 p95 `0.13 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `85.5 ms` / 过滤 p95 `24.7 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `0.91 ms`；100n/150e 挂载 `159.13 ms` / 拖拽 p95 `2.73 ms`；10k `ZTable` 挂载 `13.62 ms` / 排序 `10.1 ms` / 滚动 p95 `0.03 ms`（`maxDomRows=20`）；**20k `ZVirtualGrid` 挂载 `6.07 ms` / 滚动 p95 `0.07 ms`（`maxDomCards=21`）**。
- **Playwright 真浏览器跨引擎 E2E（`pnpm --dir web e2e`）**：**7 / 7 PASS（32.0s，0 错误）**：
  - **Chromium 161**（6/6 PASS）：`Reduced` `8px` / `Minimal` `none` / 行与网格零模糊、5 主题切换、桌面抽屉/菜单/性能守卫、M3 控件/20k 虚拟网格/列显隐/`Fit`、M4 `ZSplitButton`/`ZConfirmPopover`/`ZKbd`/`useShortcuts`/`rAF` 滚动、`380px` & `740px` 零横向溢出。
  - **Firefox 162.0.1**（1/1 PASS）：5 主题切换、优雅降级及 `Reduced` `blur(8px)` / `Minimal` `none`。
- Python 回归（顺序执行）：`unittest` **139 / 139 PASS**（含 `test_check_release_ignores_sibling_web_packages` 与 `test_maya_gui_verify_standalone_smoke`），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**，`tools/maya_gui_verify.py --standalone-check` **PASS**（9/9 主题×画质组合，零全局 QSS 污染）。
- 未实测边界：本机未安装 Rust/`cargo` 与 MSVC `cl`/`cmake`（Tauri 原生 `cargo check` 将在 GitHub Actions `tauri-starter` 任务实测）、本机未安装 Maya 2024–2027（需在装有 Maya 的机器运行 `tools/maya_gui_verify.py` 回填实测报告）、物理多屏 100/125/150% DPI、WebKit/Safari 与长时间 GPU 帧率采样。

---

# 1.15.0 虚拟网格 `ZVirtualGrid`、工具参数控件、表格列工具与节点画布交互升级（M3）验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · Playwright `1.66.1`（Chrome for Testing `161.0.8219.4`）。

## 交付内容（里程碑 M3）

- **高密度资产与表格工具**：新增 `ZVirtualGrid`（20k 项二维虚拟化网格、rAF 合并 `ResizeObserver`、单选/Ctrl/Shift 多选、方向键/Home/End/Enter 导航，严格保证 `.zgy-vgrid__card` 零 `backdrop-filter`）；增强 `ZTable` 支持 `resizableColumns` 列宽拖拽与 `columnToggle` / `v-model:hiddenColumns` 列显隐（保持 `<button role="columnheader">` 原生语义并阻止隐藏最后一列）。
- **纯 UI 工具参数控件**：新增 `ZColorPicker`（HSV 色盘/色相滑杆/HEX/RGB/预设色板）、`ZTagInput`（`Enter`/分隔符添加、去重、`maxTags`、`Backspace`/`×` 移除）与 `ZDropZone`（拖放计数防闪烁、键盘 `Enter`/`Space` 选择，零文件读写）。
- **节点画布纯几何与交互**：新增 `web/packages/vue/src/graph/geometry.ts`（`normalizeRect`、`rectsIntersect`、`selectIdsInRect`、`computeItemsBounds`）；`ZGraphCanvas` 新增 `fitToBounds()`、`F` / `Ctrl+0` 快捷键与 HUD `Fit` 按钮；`ZGraphPort` 新增 `hover-start`/`hover-end`；`ZGraphEdge` 新增 `highlighted`。
- **演示站与样式**：`web/apps/demo/` 接入全部 M3 新组件、多栏工作区示范、`Fit`/框选多选与端口悬停高亮；`materials.css` 补充 `liquid-dark` 与 `liquid-light` 样式且严格保持在统一 `reduced` (`blur(8px)`) / `minimal` (`none`) 层叠块之前。

## 自动化验证结果

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `180.71 kB` / `dist/zgy-ui.css` `180.63 kB` / `dist/graph/index.js` `0.44 kB`；`@zgy-ui/demo` `293.80 kB` / `index-Ccq7-j9t.css` `190.24 kB`）。
- `pnpm --dir web check:budgets`：**3 / 3 PASS**（`index.js` `40.18 / 60.00 kB` gzip、`zgy-ui.css` `24.85 / 35.00 kB` gzip、`graph/index.js` `0.26 / 25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**5 / 5 PASS**（含 4 个新组件、图几何辅助函数与 `examples/tauri-starter/src/App.vue` 离线 `vue-tsc` 校验）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**80 / 80 PASS**（7 个测试文件，4.17s，含新增 `m3-primitives.spec.ts` 12 条）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `211.38 ms` / 切主题 `49.52 ms`；20k `ZList` 挂载 `17.81 ms` / 滚动 p95 `0.13 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `64.89 ms` / 过滤 p95 `21.03 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `1.06 ms`；100n/150e 挂载 `177.25 ms` / 拖拽 p95 `3.01 ms`；10k `ZTable` 挂载 `10.93 ms` / 排序 `11.8 ms` / 滚动 p95 `0.08 ms`（`maxDomRows=20`）。
- **Playwright 真 Chromium E2E（`pnpm --dir web e2e`）**：**4 / 4 PASS（18.2s，0 控制台/页面错误）** — 新增用例实测 `ZColorPicker` 选色、`ZTagInput` 添加/退格删除、`ZVirtualGrid`（20k 项仅渲染 35 张卡片且 `backdropFilter === "none"`）、`ZTable` `Columns` 显隐切换与 `ZGraphCanvas` `Fit view` 按钮。
- Python 回归（单独顺序执行）：`unittest` **137 / 137 PASS**（51.806s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。
- 未实测边界：真实 Tauri 原生 Rust 编译/打包窗口（本机未安装 Rust/`cargo` 与 MSVC `cl`/`cmake`）、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口（本机未安装 Maya 2024–2027）及物理多屏高 DPI。

---

# 1.14.3 修复 `Reduced` 画质 `blur(12px)` 层叠覆盖 & 接入 Playwright 真 Chromium E2E（M2）验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · Playwright `1.66.1`（Chrome for Testing `161.0.8219.4`）。

## 根因与交付

- **修复 `Reduced` 画质模糊未降至 `8px` 的 CSS 层叠缺陷**（`materials.css`）：原早期 `[data-zgy-quality="reduced"]` 规则被文件后部同权重的 `:not([data-zgy-quality="minimal"])` `12px`/`14px`/`18px` 规则覆盖；现将 `reduced` 与 `minimal` 覆写统一合并并置于全部 `liquid-dark` 与 `liquid-light` 规则之后，`regressions.spec.ts` 增加顺序回归断言。
- **Playwright 真 Chromium E2E（M2）**：新增 `web/playwright.config.ts` 与 `web/e2e/zgy-ui.spec.ts`，实测计算样式 `getComputedStyle(...).backdropFilter`。
- **`examples/tauri-starter/` 离线类型检查与 CI 升级**：`web/scripts/check-pack.mjs` 新增对 `examples/tauri-starter/src/App.vue` 的离线 `vue-tsc` 校验（基于打包 `.tgz` 与 Tauri stub）；`.github/workflows/ci.yml` 增加 Playwright Chromium 安装与 `pnpm --dir web e2e`；`.gitignore` 忽略 `web/test-results/` 与 `web/playwright-report/`。

## 自动化验证结果

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `152.64 kB` / `dist/zgy-ui.css` `167.87 kB`；`@zgy-ui/demo` `269.01 kB` / `index-CSTcoWBe.css` `176.38 kB`）。
- `pnpm --dir web check:budgets`：**3 / 3 PASS**（`index.js` `33.58 / 60.00 kB` gzip、`zgy-ui.css` `23.35 / 35.00 kB` gzip、`graph/index.js` `0.20 / 25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**5 / 5 PASS**（含 `examples/tauri-starter/src/App.vue` 离线 `vue-tsc` 校验）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**68 / 68 PASS**（6 个测试文件，5.29s）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `220.65 ms` / 切主题 `51.56 ms`；20k `ZList` 挂载 `18.91 ms` / 滚动 p95 `0.17 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `67.63 ms` / 过滤 p95 `25.2 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `1.42 ms`；100n/150e 挂载 `267.85 ms` / 拖拽 p95 `4.96 ms`；10k `ZTable` 挂载 `18.33 ms` / 排序 `13.7 ms` / 滚动 p95 `0.09 ms`（`maxDomRows=20`）。
- **Playwright 真 Chromium E2E（`pnpm --dir web e2e`）**：**3 / 3 PASS（16.7s，0 控制台/页面错误）**：
  - `Reduced` 档下 `liquid-dark` 与 `liquid-light` 的 `.zgy-table__header`、`.zgy-log__jump`、`.zgy-statusbar` 计算样式均为 `blur(8px)`；`Minimal` 档均为 `none`；`Full` 档数据行（`.zgy-list__row`/`.zgy-table__row`/`.zgy-tree__row`/`.zgy-log__row`）均为 `none`。
  - 5 套主题切换正常，`Liquid Light` 下 `ZLiquidGlass` 激活且 `::before` `filter === "none"`，扁平主题 `[data-zgy-refract="on"]` 为 `0`。
  - `Adaptive Performance Guard` 迟滞升降级与 `ZDrawer` / `ZContextMenu` `Escape` 关闭正常。
- Python 回归（单独顺序执行）：`unittest` **137 / 137 PASS**（52.337s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。（注：上一轮与 Chromium 下载解压并发时 `test_cache_install.py` 出现瞬时 WinError 5，单独顺序重跑即通过。）
- 未实测边界：真实 Tauri 原生 Rust 编译/打包窗口（本机未安装 Rust/`cargo` 与 MSVC `cl`/`cmake`）、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口（本机未安装 Maya 2024–2027）及物理多屏高 DPI。

---

# 1.14.2 Web 文档与预览图同步、CI 体积预算与外部消费端打包冒烟验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom`。

## 交付内容（里程碑 M1）

- **真实 Web 预览图与 README**：将 `v1.14.1` Chromium 实机高清截图收入 `docs/`（`web-liquid-dark.png`、`web-liquid-light.png`、`web-node-graph.png`）并接入 `README.md` 预览区块。
- **文档对齐**：将 `docs/web-guide.md` 同步至 5 套 Web 主题（`liquid-dark`/`frosted-dark`、`liquid-light`、`daiqing-dark`、`daiqing-light`、`heritage`）、43 个组件、9 个节点画布原语、`followSystem`、`180ms` 切换过渡、`check:budgets`、`check:pack` 与 `examples/tauri-starter/`；在 `docs/components.md` 增加双端交叉链接。
- **离线消费端打包冒烟与 CI 门禁**：新增 `web/scripts/check-pack.mjs`（`pnpm pack` 后解压检查无 `workspace:` 协议残留、`sideEffects` 声明、`exports` 文件齐全、独立 `tsc --noEmit` 与 `@zgy-ui/tokens` ESM 导入），并在 `.github/workflows/ci.yml` 的 `web` 任务加入 `pnpm --dir web check:budgets` 与 `pnpm --dir web check:pack`。

## 自动化验证

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `152.64 kB` / `dist/zgy-ui.css` `168.55 kB`；`@zgy-ui/demo` `269.01 kB` / CSS `177.07 kB`）。
- `pnpm --dir web check:budgets`：**3 / 3 PASS**（`index.js` `33.58 / 60.00 kB` gzip、`zgy-ui.css` `23.41 / 35.00 kB` gzip、`graph/index.js` `0.20 / 25.00 kB` gzip）。
- `pnpm --dir web check:pack`：**4 / 4 PASS**（`@zgy-ui/tokens` 与 `@zgy-ui/vue` `.tgz` 元数据/导出、消费端 TS 类型检查、消费端 ESM 运行时 5 主题校验）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**68 / 68 PASS**（6 个测试文件，6.64s）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `239.11 ms` / 切主题 `56.4 ms`；20k `ZList` 挂载 `20.47 ms` / 滚动 p95 `0.24 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `91.73 ms` / 过滤 p95 `23.22 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `1.41 ms`；100n/150e 挂载 `263.55 ms` / 拖拽 p95 `4.74 ms`；10k `ZTable` 挂载 `18.16 ms` / 排序 `17.4 ms` / 滚动 p95 `0.08 ms`（`maxDomRows=20`）。
- Python 回归（顺序执行）：`unittest` **137 / 137 PASS**（60.591s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。
- 未实测边界：Playwright 自动 E2E 回归（将在 M2 `v1.14.3` 接入）、真实 Tauri 原生 Rust 编译/打包窗口、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）复跑及物理多屏高 DPI。

---

# 1.14.1 `Liquid Light` 透镜与控件修复 & Node Graph 玻璃质感统一验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 问题根因与修复

- **`ZLiquidGlass` 在 `liquid-light` 下失效变扁平**：`isLiquidActive` 原仅判断 `liquid-dark`；改用 `isLiquidTheme()` 并补齐亮色阴影、内厚度与透光层；同时在 Chromium 实机复核中发现 SVG `feDisplacementMap` 在 `liquid-light` 透镜下同样被合成为灰底，仅对 `liquid-light` 关闭 SVG 位移滤镜（保留原生 `backdrop-filter`、弹性弹簧与高光斜边）。
- **Node Graph 视觉割裂与功能缺陷**：
  - `ZGraphGroup` 新增 `scale` 属性，修复缩放画布下拖移/调整大小偏移。
  - `ZGraphCanvas` 将 `Space` 平移键限定在画布聚焦范围内，并在 `window.blur` 时清理 `spaceHeld`。
  - `ZGraphNode` 将顶部色带内收为圆角胶囊线，避免直角裁切。
  - `materials.css` 修复失效选择器 `.zgy-gport__dot -> .zgy-gport:not(.zgy-gport--connected) .zgy-gport__socket`，并在 `liquid-dark` 与 `liquid-light` 下统一 `ZGraphCanvas`、`ZGraphGroup`、`ZGraphNode`、`ZGraphPort` 类型标签、HUD 与小地图的通透玻璃材质。
- **`Liquid Light` 控件与 Demo 状态一致性**：补齐 `liquid-light` 开关轨道/滑块与 `reduced` 画质降级规则，增强滑块轨槽对比度；修正 Demo `perfGuard` 初始模式为 `"full"`、`glassBlur` 默认值 `12`、折叠节点连线高度与节点间距，为 `.demo-canvas__svg` 增加 `overflow: visible`。

## 自动化验证、体积预算与 Chromium 实机巡检

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `152.64 kB` / `dist/zgy-ui.css` `168.55 kB` / `ZCommandSearch` chunk `55.63 kB`；`@zgy-ui/demo` `index-Denu4UTy.js` `269.01 kB` / `index-DWBquK6u.css` `177.07 kB`）。
- `node web/scripts/check-budgets.mjs`：**3 / 3 PASS**（`index.js` `33.58 / 60.00 kB` gzip、`zgy-ui.css` `23.41 / 35.00 kB` gzip、`graph/index.js` `0.20 / 25.00 kB` gzip）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**68 / 68 PASS**（6 个测试文件，4.56s；含新增 `v1.14.1` 回归测试）。
- Web DOM 基准（`happy-dom`，首轮 `v1.14.1` 构建）：500 `ZButton` 挂载 `147.13 ms` / 切主题 `33.01 ms`；20k `ZList` 挂载 `24.52 ms` / 滚动 p95 `0.08 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `51.48 ms` / 过滤 p95 `15.57 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `0.63 ms`；100n/150e 挂载 `137.79 ms` / 拖拽 p95 `2.36 ms`；10k `ZTable` 挂载 `10.09 ms` / 排序 `8.1 ms` / 滚动 p95 `0.03 ms`（`maxDomRows=20`）。
- 真实 Chromium 实机（`1200×860`，**0 控制台错误与警告**）：
  - `Liquid Glass`（暗色，`index-CwlpUxAC.css`）：`Overview`（`mode: full` 与 `Full` 一致）与 `Node Graph`（透底烟熏玻璃画布、分组、节点圆角内收色带、磨砂 `any` 标签、HUD、小地图与宽松连线）。
  - `Liquid Light`（`index-DWBquK6u.css` / `index-Denu4UTy.js`）：`Refractive Lens`、`Elastic Pill`、`Center Lens` 均呈通透奶白折光玻璃且 `LIVE` 徽标清晰；`Reduce Motion` 与 `Live rAF Monitor` 开关轨道及 4 条滑块轨槽清晰；`Node Graph` 呈通透亮色玻璃。
- Python 回归（顺序执行）：`unittest` **137 / 137 PASS**（54.265s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。
- 未实测边界：真实 Tauri 原生 Rust 编译/打包窗口（含 `examples/tauri-starter/`）、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）复跑及物理多屏高 DPI。

---

# 1.14.0 日光浅色主题、桌面/Tauri 与节点画布原语、Liquid Glass 全面收口验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 交付范围（方向 A–F）

- **A｜Liquid Glass 最后 10% 收口**：`materials.css` 统一 `ZSearchField`/`ZMenu`/`ZCommandSearch` 键帽、`ZSkeleton`、禁用/只读输入与开关槽位、`ZSelect` 搜索与高亮选项、`ZToastContainer` 动作按钮、`ZSlider` 数值气泡、端口/连线标签背景、圆角玻璃滚动条与双层 `:focus-visible` 光环。
- **B｜桌面 / Tauri 纯 UI 原语**：新增 `useModalStack.ts`、`ZContextMenu`、`ZTitleBar`、`ZDrawer`、`ZInspector`、`ZPropertyRow`（并更新 `ZMenu` / `ZDialog` / `useFocusTrap`）。
- **C｜节点画布视觉原语第二阶段**：`@zgy-ui/vue/graph` 新增 `ZGraphCanvas`、`ZGraphMarquee`、`ZGraphGroup`、`ZGraphMinimap`，并为 `ZGraphEdge` 增加 `animated` 属性。
- **D｜真正浅色主题（Web）**：`design-tokens/tokens.json` 新增 `web_theme_ids` 与 `web_themes`（`liquid-light` 日光磨砂白玻璃、`daiqing-light` 宣纸浅青扁平），保留 Python `THEME_IDS = ("daiqing-dark", "heritage", "liquid-dark")` 与 API 1 不变；`ZThemeProvider` 新增 `followSystem`。
- **E｜动效与性能守护**：`ZThemeProvider` `180ms` 短时 `data-zgy-switching` 过渡、`ZDrawer` 滑入/滑出过渡、`ZSwitch` 缩减动效拉伸保护；Demo 集成默认关闭 rAF 的 `Adaptive Performance Guard` 面板。
- **F｜工程化与两端同步**：`zgy_ui/liquid.py` 微调无图深色晶面 `veil`；`@zgy-ui/tokens` 与 `@zgy-ui/vue` 增加 `"sideEffects": ["**/*.css"]`；新增 `web/scripts/check-budgets.mjs` 与独立参考模板 `examples/tauri-starter/`。

## 自动化验证、体积预算与基准

- `design-tokens/sync_tokens.py --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `152.53 kB` / `dist/zgy-ui.css` `163.83 kB` / `ZCommandSearch` chunk `55.14 kB`；`@zgy-ui/demo` `268.51 kB` / `index-C1FBfGqB.css` `172.33 kB`）。
- `node web/scripts/check-budgets.mjs`：**3 / 3 PASS**（`index.js` `33.54 / 60.00 kB` gzip、`zgy-ui.css` `22.83 / 35.00 kB` gzip、`graph/index.js` `0.20 / 25.00 kB` gzip）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**67 / 67 PASS**（6 个测试文件，2.58s；含新增 `desktop-and-canvas.spec.ts` 7 项测试）。
- Web DOM 基准（`happy-dom`，首轮全量构建后实测）：500 `ZButton` 挂载 `130.39 ms` / 切主题 `29.83 ms`；20k `ZList` 挂载 `19.85 ms` / 滚动 p95 `0.07 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `43.87 ms` / 过滤 p95 `12.4 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `0.6 ms`；100n/150e 挂载 `141.2 ms` / 拖拽 p95 `1.95 ms`；10k `ZTable` 挂载 `7.75 ms` / 排序 `7.4 ms` / 滚动 p95 `0.03 ms`（`maxDomRows=20`）。
- Python 回归（顺序执行）：`unittest` **137 / 137 PASS**（47.746s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。

## 真实 Chromium 实机巡检与修复

- 首轮（`1200×860`，`index-CyqOjyRz.css`，**0 控制台错误与警告**）：
  - `Liquid Glass`（暗色）：`Overview` / `Adaptive Performance Guard`、`Controls`（`⌘K` 键帽与禁用态）、`Layout & Overlays`（`ZTitleBar`、`ZInspector`、`ZPropertyRow`、`ZDrawer` 滑出与 `Escape` 关闭）、`Node Graph`（`ZGraphCanvas`、`ZGraphGroup`、`ZGraphMinimap`）均正常。
  - `Adaptive Performance Guard` 状态机实测：`full -> reduced -> minimal -> reduced -> full`。
  - `Daiqing Light`：`Overview` 干净通透、零玻璃泄漏。
  - **发现并修复 `Liquid Light` 缺陷**：大面积 `.zgy-surface::before` 叠加 SVG `feDisplacementMap` 时，Chromium 将其合成到深色兜底画布上导致卡片呈中灰色；移除 `liquid-light` 的大面积 `.zgy-surface::before` SVG 滤镜（保留原生 `backdrop-filter` 与 `ZLiquidGlass` 透镜折射），同时调亮白玻璃透明度、强化 `LIVE` 徽标与禁用标签对比度。
- 复核（`1200×860`，`./assets/index-C1FBfGqB.css`，**0 控制台错误与警告**）：
  - `Liquid Light` 的 `Overview`、`Controls`、`Data & Console`、`Node Graph` 全部卡片、侧栏与工具栏恢复通透奶白玻璃，`LIVE` 徽标与禁用标签清晰可读。
- 未实测边界：真实 Tauri 原生 Rust 编译/打包窗口（含 `examples/tauri-starter/`）、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）复跑及物理多屏高 DPI。

---

# 1.13.13 Liquid Glass 子栏、表头、徽章与输入槽位去黑化验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 根因与改动

- **根因**：`materials.css` 此前仅覆盖了外层容器与 `.zgy-btn` / `.zgy-surface` / `.zgy-overlay-surface`，未覆盖 `ZLogView` 工具栏 / 底栏 / 筛选标签 / 跳底胶囊、`ZTable` 吸顶表头与行状态、`ZList`/`ZTree` 行状态、`ZSidebar`/`ZTree`/`ZBadge` 徽章、`ZNumberInput` 前缀标签、`ZCheckbox` 任务行与复选框、`ZRadioGroup` 单选环及 `ZProgress`/`ZSlider` 轨道，导致这些组件回落至扁平暗色不透明令牌（`#1E2024` / `#26282E` / `#2E323A` / `#15171A`），在暖金暮色通透玻璃卡片上形成高对比黑条。
- **改动**：
  - 在 `materials.css` 中统一以 `[data-zgy-theme="liquid-dark"]:not([data-zgy-quality="minimal"])` 与 `[data-zgy-theme="frosted-dark"]:not([data-zgy-quality="minimal"])` 作用域替换为通透磨砂乳白/烟熏玻璃表面，并将数据容器与输入槽位底色分别柔化至 `rgba(14, 24, 38, 0.22)` / `0.24`，日志工具栏搜索框柔化至 `rgba(255, 255, 255, 0.10)`。
  - 严格遵守零逐行模糊规范：仅单个吸顶 `.zgy-table__header` 与单个悬浮 `.zgy-log__jump` 使用轻量 `backdrop-filter: blur(12px)`（在 `reduced` 降至 `blur(8px)`，在 `minimal` 彻底归零为 `none`）；`.zgy-list__row` / `.zgy-table__row` / `.zgy-tree__row` / `.zgy-log__row` 保持零 `backdrop-filter`。
  - `daiqing-dark`、`heritage`、`quality="minimal"` 与 Python API 1 零变动。
  - 新增 `regressions.spec.ts` 回归测试，断言上述选择器存在及数据行零 `backdrop-filter`。

## 自动化验证、基准与 Chromium 实机巡检

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `136.61 kB` / `dist/zgy-ui.css` `123.26 kB` / graph chunk `41.95 kB`；`@zgy-ui/demo` `236.66 kB` / `index-7-XCuzpg.css` `129.93 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**60 / 60 PASS**（5 个测试文件，3.60s）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `111.85 ms` / 切主题 `24.05 ms`；20k `ZList` 挂载 `11.87 ms` / 滚动 p95 `0.12 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `47.27 ms` / 过滤 p95 `19.26 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `0.71 ms`；100n/150e 挂载 `131.39 ms` / 拖拽 p95 `2.06 ms`；10k `ZTable` 挂载 `7.97 ms` / 排序 `6.8 ms` / 滚动 p95 `0.05 ms`（`maxDomRows=20`）。
- 真实 Chromium 实机巡检（`1200×860`，`./assets/index-7-XCuzpg.css`，**0 控制台错误与警告**）：
  - `Data & Console`（顶部）：`ZLogView` 工具栏（`linear-gradient(180deg,#ffffff24,#ffffff0f)`）、筛选标签、搜索框、底栏与 `ZList` 行呈现通透磨砂玻璃，原深灰横条已消除。
  - `Data & Console`（底部）：`ZTable` 吸顶表头（`blur(12px) saturate(170%)`）及条纹/选中行、`ZTree` 行及 `2` 徽章通透融合，数据行保持零 `backdrop-filter`。
  - `Controls` 与 `Overview`：`Frame Rate` 前缀、已选任务行、复选/单选框、滑块/进度轨道、`20k` 侧栏徽章与语义色徽章均融合通透（注：`ZSearch` 右侧 `⌘K` 快捷键徽章保持原有深色键帽样式）。
  - `Minimal` 与 `Daiqing Flat`：`.zgy-table__header` 与 `.zgy-log__jump` 在 `minimal` 下归零 `backdrop-filter: none`；切换至 `Daiqing Flat` 保持干净扁平深色无玻璃泄漏。
- Python 回归（顺序执行）：`unittest` **137 / 137 PASS**（49.656s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。
- 未实测边界：真实 Tauri 原生桌面打包窗口、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）复跑及物理多屏高 DPI。

---

# 1.13.12 `poteto-mode` 全量缺陷审计、先复现后根因修复验证（23 项）

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 先复现后修复证据（两阶段提交）

- 提交 1 `cf343dc`（仅新增复现测试，未改源码）：
  - `web/packages/vue/src/__tests__/regressions.spec.ts`：**9 failed | 16 passed (25)**（`W1` 退场 Teleport `data-zgy-refract` 与 `applyWebTheme`、`W2/W3/W4/W7` 自属性 `.zgy-overlay-surface` / `minimal` 隔离 / CSS 导入顺序 / `ZInput` 校验色 / `ZGraphNode` 旧规则 / `.zgy-specular:active`、`W5` `ZTable` 表头回车排序、`W6/W13a` `ZGraphNode` 子控件键盘与 `pointercancel`、`W8` `ZDialog` LIFO `Escape` 与 `useFocusTrap` microtask、`W9` `ZSlider`/`ZNumberInput` 拖曳提交与 `Enter+blur` 去重、`W10/W12` `ZSidebar` 横滚 `min-width: 0` 与 `ZTabs` 首帧跳滚、`W11` `ZLogView` 首帧置底与 `ZList` 锚点重置、`W13b` `ZCommandSearch`/`ZTree`/`useId`）。
  - `tests/test_bugfix_regressions.py`：**Ran 23 tests in 0.431s — FAILED (failures=7, errors=3)**（`MotionValue` 冷却误消耗、`LiquidSegments` 不等宽偏移、`SearchField` 只读 Escape、`GlassMenu` 已删源防护与显式主题保持、`CompactItemDelegate` 非 `QWidget` 父对象、`_draw_frosted_bg` 与 `minimal` 泄漏、`MotionSlider` 方向/反转/隐藏清理、`LensCache`/`GlassCheckBox` 切扁平清理、`sync_tokens.py` `liquid-light` 别名与 `build_release.py` 校验对齐）。
- 提交 2（23 项根因修复与升版 `1.13.12`）：
  - `regressions.spec.ts`：**25 / 25 PASS**（326ms）；`test_bugfix_regressions.py`：**23 / 23 OK**（0.661s）。

## 全量自动化验证、基准与 Chromium 实机巡检

- `design-tokens/sync_tokens.py && --check`：**PASS**（补齐 `[data-zgy-theme="liquid-light"][data-zgy-quality="reduced"]`）。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `136.61 kB` / `dist/zgy-ui.css` `115.17 kB` / graph chunk `41.95 kB`；`@zgy-ui/demo` `236.66 kB` / CSS `121.84 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**59 / 59 PASS**（5 个测试文件，1.28s）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `124.42 ms` / 切主题 `28.93 ms`；20k `ZList` 挂载 `12.51 ms` / 滚动 p95 `0.08 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `42.4 ms` / 过滤 p95 `12.71 ms`（`domRows=21`）；`ZSlider` + `ZSplitPane` p95 `0.51 ms`；100n/150e 挂载 `136.35 ms` / 拖拽 p95 `1.53 ms`；10k `ZTable` 挂载 `8.45 ms` / 排序 `7.8 ms` / 滚动 p95 `0.05 ms`（`maxDomRows=20`）。
- 真实 Chromium 实机巡检（`1200×860`，`index-r5iHr0Ak.css`，**0 控制台错误与警告**）：
  - 自属性弹层：`ZSelect`、`ZPopover`、`Actions Menu`（含 `Export Preset` 子菜单）均呈真实磨砂液态玻璃厚度与亮棱，文字清晰可读。
  - 退场清理：通过 `ZSelect` 从 `Liquid Glass` 切换至 `Daiqing Flat`，`[data-zgy-refract="on"]` 立即为 `0`（300ms 后仍为 `0`）。
  - `Minimal` 零模糊：`Overview` 与 `Layout & Overlays`（`Clean Pane Separation`）彻底降级为纯扁平零模糊卡片与按钮。
  - `380` 窄屏横滚：横向侧边栏滚至 `Node Graph` 时外层玻璃框（`380×47`）连续完整无截断。
  - `Data & Console`：`Studio Log Console` 首帧置底显示 `#4999`；聚焦 `ZTable` 的 `Component` 列头按 `Enter` 两次，排序按 `none -> ascending -> descending`（`998 / ZTree_998`）正常切换。
- Python 回归（顺序执行）：`unittest` **137 / 137 PASS**（47.552s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。
- 未实测边界与暂缓项：
  - 未实测环境：真实 Tauri 原生桌面打包窗口、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）复跑及物理多屏高 DPI。
  - 按兼容性原则继续暂缓 3 项 API 1 发现：Python `normalize_theme()` 回退保留 `"daiqing-dark"`；`zgy_ui/tokens.py` `TOKENS` 导出键不变；启用态 `LensCache.sample()` 保留。

---

# 1.13.11 通透高光 Liquid Glass（大圆角晶面卡片、全圆胶囊按钮、暖金暮色光场）验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 视觉升级与根因修复

- 令牌与材质（`design-tokens/tokens.json`、`materials.css`、`ZLiquidGlass.vue`、`web/apps/demo/src/style.css`）：`liquid-dark.web` 升级为 `glass_blur: 18px`、`glass_saturate: 195%`、`glass_brightness: 1.12`、`glass_surface: rgba(255,255,255,0.10)`、`overlay_bg: rgba(18,24,34,0.72)`；离线暖金暮色与深青光场替换原暗灰底板；卡片（`20–22px`）与按钮/状态栏/滑块（`999px`）改为真实 `backdrop-filter` 透底提亮 + 柔光乳白内厚度 + 清晰发光外棱，移除全部暗黑外框与 `mix-blend-mode: overlay`；`daiqing-dark`、`heritage` 与 Python `colors` 零改动。
- 实机排查修复（`materials.css`）：首轮截图发现 Vue `<style scoped>`（含 `[data-v-xxx]`）晚于 `materials.css` 输出，导致 `ZCard`、`ZButton`、`ZSidebar`、`ZTabs`、`ZRadioGroup` 与 `ZEmptyState` 回落至深灰实心底；通过增加 `[data-zgy-quality]` 属性权重（兼容 Teleport 弹层）彻底修复，并局部覆盖 `--zgy-disabled: rgba(255,255,255,0.56)` 修复暖金光场下的禁用文字对比度，强化 `Danger` 宝石红晶面与 `Disabled`/`Loading` 磨砂玻璃。

## 自动化验证、基准与 Chromium 实机巡检

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `134.99 kB` / `dist/zgy-ui.css` `109.59 kB` / graph chunk `41.35 kB`；`@zgy-ui/demo` `235.33 kB` / CSS `116.26 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**50 / 50 PASS**（5 个测试文件，1.17s）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `168.8 ms` / 切主题 `38.64 ms`；20k `ZList` 挂载 `13.28 ms` / 滚动 p95 `0.09 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `49.21 ms` / 过滤 p95 `19.8 ms`；`ZSlider` + `ZSplitPane` p95 `0.53 ms`；100n/150e 挂载 `148.53 ms` / 拖拽 p95 `2.36 ms`；10k `ZTable` 挂载 `10.48 ms` / 排序 `8.6 ms` / 滚动 p95 `0.04 ms`（`maxDomRows=20`）。
- 真实 Chromium 实机截图巡检（`1200×860`，`index-BnPZEldw.css`，**0 控制台错误与警告**）：
  - `Overview`：`Active Renderer`、`Material Mode`、`Virtual List` 统计卡、`Overview` 侧边栏胶囊、`Full` 与 `Shader` 激活胶囊均为通透高光磨砂晶面；`Refractive Lens`、`Elastic Pill`、`Center Lens` 无黑边裁切（注：`Refractive Lens` 副标题位于极亮奶油金天空处时对比度略柔和）。
  - `Controls`：`Primary`、`Secondary`、`Outline`、`Danger`（宝石红）、`Disabled` / `Loading`（半透明磨砂）与所有禁用标签（`Locked`、`Disabled checked`、`System Native`）均清晰可读；`Daiqing Flat` 与 `Heritage Flat` 保持锐利扁平零泄漏。
  - `Layout & Overlays`：`Day` 分段滑块（`47×26`）、`Clean Pane Separation` 空状态卡、`Target Host` 面板、`Popover`/`Trigger Toast`/`Actions Menu` 与 `Disabled` 标签均通透清晰。
  - `Data & Console`：烟晶半透明数据槽内 `20k ZList`、`5k ZLogView`、`1k ZTable` 与 `ZTree` 清晰易读，行内零逐行模糊。
- Python 回归（顺序执行）：`unittest` **127 / 127 PASS**（49.567s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。
- 未实测边界：真实 Tauri 原生桌面打包窗口、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）复跑及物理多屏高 DPI。

---

# 1.13.10 Liquid Glass 按钮与胶囊方向性菲涅耳斜边精修及嵌套 `ZTabs` 修复验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 根因定位与修复

- `materials.css`：将 Liquid Glass 按钮、侧边栏指示块、分段滑块、单选卡片、日志激活标签与玻璃表面的均匀白色描边（`rgba(255,255,255,0.24–0.56)`）和硬 `inset 0 1px 0` 亮线替换为暗色物理接触外框、`mask-composite: exclude` 方向性 1px 菲涅耳渐变斜边及柔和内体积阴影；`daiqing-dark`、`heritage` 与 `quality="minimal"` 保持零泄漏。
- `ZLiquidGlass.vue`：移除 `.zgy-liquid__rim` 上双层叠加的 `inset 0 0 0 0.5px rgba(255, 255, 255, 0.42)` 均匀白环，补充暗色外接触阴影。
- `ZTabs.vue` & `materials.css`：Chromium 实机排查发现 `Layout & Overlays` 嵌套在 `line` 变体 `ZTabs` 内的 `Day | Week | Month` 分段滑块因后代选择器 `.zgy-tabs--line .zgy-tabs__thumb` 泄漏 `height: 2px` 被压扁成顶部 `47 × 2 px` 亮条；改为直接子元素 `>` 选择器并补充 `height: auto`。

## 自动化验证、基准与 Chromium 实机巡检

- `design-tokens/sync_tokens.py && --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `134.99 kB` / `dist/zgy-ui.css` `107.35 kB` / graph chunk `41.35 kB`；`@zgy-ui/demo` `235.32 kB` / CSS `112.73 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**50 / 50 PASS**（5 个测试文件，1.97s，新增方向性菲涅耳斜边、移除均匀白环与 `ZTabs` 直接子选择器回归断言）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `169.12 ms` / 切主题 `48.1 ms`；20k `ZList` 挂载 `31.01 ms` / 滚动 p95 `0.11 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `73.48 ms` / 过滤 p95 `29.46 ms`；`ZSlider` + `ZSplitPane` p95 `1.09 ms`；100n/150e 挂载 `221.05 ms` / 拖拽 p95 `3.99 ms`；10k `ZTable` 挂载 `19.69 ms` / 排序 `18.6 ms` / 滚动 p95 `0.22 ms`（`maxDomRows=20`）。
- 真实 Chromium 实机截图巡检（`1200×860`，强刷 `index-q_zC_GlN.css`，**0 控制台错误与警告**）：
  - `Overview`：`Full`、`Overview` 侧边栏胶囊、`Shader`、`Refractive Lens`、`Elastic Pill`、`Center Lens` 均为平滑角落渐隐斜边，无均匀硬白边或平直白顶线。
  - `Controls`：`Primary`、`Secondary`、`Outline`、`Danger`、`Disabled`、`Loading` 与选中单选卡片 `Liquid Glass` 质感层次自然；切换 `Daiqing Flat` 与 `Heritage Flat` 确认零液态玻璃伪元素泄漏（`[data-zgy-refract="on"]` 为 `0`）。
  - `Layout & Overlays`：`Day` 与 `Week` 分段滑块恢复完整 `26px` 高度（`Day` `47×26`、`Week` `58×26`），点击切换滑动平滑且无平直亮白顶线。
- Python 回归（顺序执行）：`unittest` **127 / 127 PASS**（54.802s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。
- 未实测边界：真实 Tauri 原生桌面打包窗口、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）复跑及物理多屏高 DPI。

---

# 1.13.9 剩余缺口收口验证（材质令牌、Tooltip/Toast、树与节点、ResizeObserver、Maya/Qt 兼容）

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 先复现后修复证据（两阶段提交）

- 提交 1 `d514d91`（仅新增复现测试，未改源码）：
  - `web/packages/vue/src/__tests__/regressions.spec.ts`：**6 failed | 9 passed (15)**（`ZButton` 禁用高光残留、`ZTabs` 动态标签滑块失步、`ZTooltip` 弹层层级与视口钳位、`ZToastContainer` 末条退场与暂停计时、`ZSplitPane` 范围钳位、`ZTree` 过滤空箭头与 `ZGraphNode` 无位移拖曳成对事件）。
  - `tests/test_bugfix_regressions.py`：**Ran 13 tests in 0.345s — FAILED (failures=1, errors=2)**（`validate_archive_members` 缺失、`FlowLayout.__del__` 未初始化属性异常、`PerformanceGuard` `minimal` 冷却恢复探测缺失）。
- 提交 2（根因修复与升版 `1.13.9`）：
  - `regressions.spec.ts`：**15 / 15 PASS**（254ms）；`test_bugfix_regressions.py`：**13 / 13 OK**（0.361s）。

## 全量自动化验证、基准与 Chromium 实机巡检

- `design-tokens/sync_tokens.py --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `134.99 kB` / `dist/zgy-ui.css` `100.58 kB` / graph chunk `41.35 kB`；`@zgy-ui/demo` `235.32 kB` / CSS `105.96 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**49 / 49 PASS**（5 个测试文件，914ms）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `115.23 ms` / 切主题 `25 ms`；20k `ZList` 挂载 `9.32 ms` / 滚动 p95 `0.06 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `31.69 ms` / 过滤 p95 `11.76 ms`；`ZSlider` + `ZSplitPane` p95 `0.5 ms`；100n/150e 挂载 `114.89 ms` / 拖拽 p95 `1.62 ms`；10k `ZTable` 挂载 `7.52 ms` / 排序 `7.1 ms` / 滚动 p95 `0.02 ms`（`maxDomRows=20`）。
- 真实 Chromium 巡检（`vite preview` `http://localhost:4173/`，强刷后测试 `1000×806` 与 `380` 窄屏）：
  - `Full -> 380 -> Full` 切换：**0 console errors**、**0 `ResizeObserver loop completed` 警告**。
  - `Layout & Overlays`：`Hover Tooltip` 视口右边缘钳位准确（`x = 779.94`, `width = 220.06`, right edge `1000.0`）且磨砂可读；`ZTabs` 下划线与胶囊指示块居中对齐。
  - `Data & Console`：`Scene Hierarchy Tree` 输入 `"Hero"` 可正常折展；输入 `"Main Camera"` 无多余空展开箭头。
  - `Node Graph`：`Asset Input` 节点平滑拖曳 `(+45px, +95px)`，虚线贝塞尔连线与箭头同步更新，**0 console errors**。
- Python 回归（顺序执行）：`unittest` **127 / 127 PASS**（50.835s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`, `rendering_supported: true`）。
- 尚未实测边界与暂缓项：
  - 未实测环境：真实 Tauri 原生桌面打包窗口、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）复跑及物理多屏高 DPI。
  - 按兼容性原则暂缓的 3 项审计发现（涉及 API 1 / 既有测试约定）：Python `normalize_theme()` 保持 `"daiqing-dark"` 回退（Web 保持 `"liquid-dark"`）；`zgy_ui/tokens.py` `TOKENS` 暂不新增导出键；`zgy_ui/liquid.py` 启用态 `LensCache.sample()` 暂保留以兼容既有测试。

---

# 1.13.8 `poteto-mode` 全量缺陷审计、先复现后根因修复验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom`。

## 先复现后修复证据（两阶段提交）

- 提交 1 `cfbe319`（仅新增复现测试，未改源码）：
  - `web/packages/vue/src/__tests__/regressions.spec.ts`：**9 failed / 9**（弹层层级、只读 props setter、子菜单 `Escape` 与嵌套弹层、虚拟化缩数据白屏、`ZCommandSearch` 分组乱序、`ZGraphNode` 双发、`ZSelect` 嵌套 `<button>`、`ZDialog` 背景后 `Escape`、`useSpring` `NaN` 死循环）。
  - `tests/test_bugfix_regressions.py`：**7 failed, 1 error**（`AnimatedProgressBar` 反转液面、`CollapsiblePanel` 反转丢焦点、`GlassMenu` 主题被覆写、`LiquidSegments` 扁平漏玻璃、`MotionSlider` 释放信号双发、`MotionValue` 重入覆写 `target`、`parse_color` 浮点透明失败、`FlowLayout` 未钳位宽度 `2030 > 150`）。
- 提交 2（根因修复与升版 `1.13.8`）：
  - `regressions.spec.ts`：**9 / 9 PASS**；`test_bugfix_regressions.py`：**10 / 10 PASS**（0.346s）。

## 全量自动化验证与基准

- `design-tokens/sync_tokens.py --check`：**PASS**（`[data-zgy-quality="reduced"]` 模糊令牌已限定至 `liquid-dark` / `frosted-dark`）。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `132.15 kB` / `dist/zgy-ui.css` `100.52 kB` / graph chunk `41.27 kB`；`@zgy-ui/demo` `233.37 kB` / CSS `105.91 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**43 / 43 PASS**（5 个测试文件，1.27s）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `104.77 ms` / 切主题 `27.35 ms`；20k `ZList` 挂载 `9.7 ms` / 60 步滚动 med `0.01 ms` p95 `0.11 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `36.08 ms` / 过滤 p95 `13.02 ms`；`ZSlider` + `ZSplitPane` 100 次更新 med `0.3 ms` p95 `0.47 ms`；100n/150e 挂载 `147.68 ms` / 60 帧拖拽 med `1.05 ms` p95 `2.18 ms`；10k `ZTable` 挂载 `9 ms` / 排序 `7.8 ms` / 60 步滚动 med `0.01 ms` p95 `0.04 ms`（`maxDomRows=20`）。
- Python 回归（顺序执行）：`unittest` **124 / 124 PASS**（50.274s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`）。
- 尚未实测边界与暂缓项：
  - 未实测环境：真实 Tauri 原生桌面打包窗口、长时间 GPU 帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）复跑及物理多屏高 DPI。
  - 按兼容性原则暂缓的 3 项审计发现（涉及 API 1 / 测试约定变更）：Python `normalize_theme()` 保持 `"daiqing-dark"` 回退（Web 保持 `"liquid-dark"`）；`zgy_ui/tokens.py` `TOKENS` 暂不新增导出键；`zgy_ui/liquid.py` 启用态 `LensCache.sample()` 暂保留以兼容既有测试，待下轮专项清理。

---

# 1.13.7 全库 `liquid-dark` 主题统一升级为真实光学液态玻璃验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 自动化验证与基准

- `design-tokens/sync_tokens.py --check`：**PASS**（`liquid-dark.web` 升级为 `glass_blur: 11px`、`glass_saturate: 185%`、`glass_brightness: 1.10`、`glass_surface: rgba(20, 26, 38, 0.24)`、`glass_surface_strong: rgba(18, 24, 36, 0.44)`、`overlay_bg: rgba(14, 18, 28, 0.88)`、`status_bar_bg: rgba(18, 24, 36, 0.28)`）。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `127.90 kB` / `dist/zgy-ui.css` `100.25 kB` / graph chunk `40.19 kB`；`@zgy-ui/demo` `229.73 kB` / CSS `105.63 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**34 / 34 PASS**（4 个测试文件，902ms；新增 `ZThemeProvider` 向 Teleport `ZPopover` 传播 `data-zgy-refract` 属性断言）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `150.39 ms` / 切主题 `37.65 ms`；20k `ZList` 挂载 `13.01 ms` / 60 步滚动 med `0.01 ms` p95 `0.08 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `41.68 ms` / 过滤 p95 `17.5 ms`；`ZSlider` + `ZSplitPane` 100 次更新 med `0.51 ms` p95 `0.91 ms`；100n/150e 挂载 `145.67 ms` / 60 帧拖拽 med `1.37 ms` p95 `3.39 ms`；10k `ZTable` 挂载 `12.47 ms` / 排序 `11.4 ms` / 60 步滚动 med `0.03 ms` p95 `0.08 ms`（`maxDomRows=20`）。
- Python 回归（顺序执行）：`unittest` **114 / 114 PASS**（50.978s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`）。

## 真实 Chromium 视觉巡检与当轮精修

- 在 `vite preview`（`http://localhost:4173`）全量巡检全部 5 个页面（`Overview` / `Controls` / `Layout & Overlays` / `Data & Console` / `Node Graph`）及 3 套主题，**0 未捕获 JS 异常**；确认 `data-zgy-refract="on"` 在 `Liquid Glass` 下正常挂载与合成（无黑边裁切），且在 `Daiqing Flat` / `Heritage Flat` 下为 `0` 零泄漏。
- 当轮完成 3 项实景视觉精修：
  1. `Actions Menu` / `Popover` 在 `rgba(16, 20, 30, 0.76)` 下存在背景文字透出 → 提升至 `overlay_bg: rgba(14, 18, 28, 0.88)` + `blur(22px)`，保持厚玻璃光边同时恢复清晰可读性。
  2. 激活态按钮（`Shader` / `Full` 等）、选中单选卡片与过滤标签的生硬蓝色线框 → 替换为通透发光的晶面玻璃胶囊（`inset 0 1px 0 rgba(255,255,255,0.52)` 与低对比柔边），并同步柔和化输入框焦点边框。
  3. 调整 `Overview` 光学舞台 `Refractive Lens` 默认坐标（`x: 148, y: 20`），避免默认压住 `Optical Liquid Glass` 大标题。
- 尚未实测边界：真实 Tauri 原生桌面打包窗口、长时间 GPU 合成帧率采样、Firefox / Safari 实际回退效果、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）下 `1.13.x` 复跑及物理 100 / 125 / 150% 多显示器。

---

# 1.13.6 真实光学 `ZLiquidGlass` 折射引擎与可打断弹簧物理动效验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 自动化验证与基准

- `design-tokens/sync_tokens.py --check`：**PASS**（新增 `css_curves.spring` / `css_curves.smooth`；`liquid-dark.web` 升级 `glass_blur: 22px`、`glass_saturate: 168%`、`glass_brightness: 1.08`、`overlay_bg: rgba(18, 20, 26, 0.94)`）。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `125.00 kB` / `dist/zgy-ui.css` `93.08 kB` / graph chunk `36.46 kB`；`@zgy-ui/demo` `226.41 kB` / CSS `98.27 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**33 / 33 PASS**（4 个测试文件，598ms；覆盖 `useSpring`、`ZLiquidGlass` 主题/画质门控与 SDF 位移图分桶缓存、`ZMenu` 悬停子菜单定位）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `151.85 ms` / 切主题 `29.75 ms`；20k `ZList` 挂载 `11.08 ms` / 60 步滚动 med `0.01 ms` p95 `0.14 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `39.81 ms` / 过滤 p95 `14.39 ms`；`ZSlider` + `ZSplitPane` 100 次更新 med `0.34 ms` p95 `0.58 ms`；100n/150e 挂载 `134.12 ms` / 60 帧拖拽 med `1.42 ms` p95 `2.58 ms`；10k `ZTable` 挂载 `9.48 ms` / 排序 `12.0 ms` / 60 步滚动 med `0.02 ms` p95 `0.08 ms`（`maxDomRows=20`）。
- Python 回归（顺序执行）：`unittest` **114 / 114 PASS**（50.035s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`）。

## 真实 Chromium 视觉巡检与当轮修复

- 在 `vite preview`（`http://localhost:4173`）完成多轮实景巡检，**0 未捕获 JS 异常**（仅尺寸从 `380` 切回 `Full` 时产生 1 条常规 Chromium `ResizeObserver loop completed` 提示），并当轮修复全部发现项：
  1. `ZTable` 窄屏表头与行宽度失步 → 统一共享横向滚动容器、粘性表头与最小列宽，并在演示站中整宽展示（Full 与 `380` 横向滚动均对齐）。
  2. `Actions Menu` / `Popover` 轻微透字 → `overlay_bg` 提升至 `rgba(18, 20, 26, 0.94)`，保持玻璃光边与清晰可读性。
  3. `ZStatusBar` 在 `380` 窄屏下文字重叠 → 支持 `flex-wrap` 与安全截断，整齐换行无碰撞。
  4. `ZMenu` 子菜单悬停首帧定位 → 在 `openSubmenuFor` 中同步计算 `(left, top)`，悬停 `Export Preset` 时子菜单准确贴合弹出。
  5. `ZLiquidGlass` 首版 `EDGE_MASK` 有符号 alpha 裁切导致透镜内单侧暗斑 → 改为对称无裁切三通道 R/G/B `feDisplacementMap` 合成（中心 SDF 为中性 `0.5`），透镜内部纯净均匀透亮、四边圆角棱边弯曲自然无黑边；同时修正演示舞台单行参数宽度与 `Elastic Pill` 间距。
  6. 确认切换至 `Daiqing Flat` 时 `ZLiquidGlass` 干净退回无模糊、无折射、无发光的纯扁平表面。
- 交互式 `generative_ui` 实验室：已升级独立 HTML Artifact `zgy-liquid-glass-motion-lab.html`（对称 SDF 位移图 + 三通道 RGB `feDisplacementMap` + 双层 `screen`/`overlay` 光边 + 实时阻尼弹簧调参）。
- 尚未实测边界：真实 Tauri 原生桌面打包窗口、长时间 GPU 合成帧率采样、Firefox / Safari 实际渲染回退、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）下 `1.13.x` 复跑及物理 100 / 125 / 150% 多显示器。

---

# 1.13.5 补全 7 个高频 Web 组件缺口（33 组件）与主题语义令牌完善验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom`。

- `design-tokens/sync_tokens.py --check`：**PASS**（新增 `overlay_bg` / `table_stripe` / `tree_guide` / `status_bar_bg` / `focus_ring` 5 个 Web 语义令牌）。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `108.39 kB` / `dist/zgy-ui.css` `87.40 kB` / graph chunk `36.25 kB`；`@zgy-ui/demo` `209.17 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**31 / 31 PASS**（4 个测试文件，704ms；新增 `extended.spec.ts` 5 项全覆盖 `ZRadioGroup` / `ZTable` / `ZTree` / `ZPopover` / `ZAlert` / `ZSkeleton` / `ZStatusBar`）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `212.41 ms` / 切主题 `49.6 ms`；20k `ZList` 挂载 `26.18 ms` / 60 步滚动 med `0.01 ms` p95 `0.1 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `45.52 ms` / 过滤 p95 `19.22 ms`；`ZSlider` + `ZSplitPane` 100 次更新 p95 `0.75 ms`；100n/150e 挂载 `141.56 ms` / 60 帧拖拽 p95 `2.69 ms`；**10k `ZTable` 挂载 `8.85 ms` / 排序 `11.7 ms` / 60 步滚动 med `0.01 ms` p95 `0.04 ms`（`maxDomRows=21`）**。
- Python 回归（顺序执行）：`unittest` **114 / 114 PASS**（56.033s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`）。
- 交互式 `generative_ui` 工作室：已生成独立 HTML Artifact `zgy-design-system-studio.html`（覆盖 3 套主题、画质档位、令牌矩阵、表单、浮层、排序表、层级树与节点图预览）。
- 尚未实测边界：真实 Tauri 原生桌面打包窗口、长时间 GPU 帧率采样、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）下 `1.13.x` 复跑及物理 100 / 125 / 150% 多显示器。

---

# 1.13.4 精致光学手感、弹性微动效、自适应性能守卫与真实浏览器巡检验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom` · 内置 Chromium 实时预览（`http://localhost:4173`）。

## 自动化验证与基准

- `design-tokens/sync_tokens.py --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `85.55 kB` / `dist/zgy-ui.css` `75.72 kB` / graph chunk `36.25 kB`；`@zgy-ui/demo` `190.39 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**26 / 26 PASS**（700ms；新增 `usePerformanceGuard` 迟滞升降级、`ZToast` 动作按钮、`ZSlider` 浮动数值气泡与 `ZCard` 折叠状态断言）。
- Web DOM 基准（`happy-dom`）：500 `ZButton` 挂载 `141.45 ms` / 切主题 `34.14 ms`；20k `ZList` 挂载 `12.77 ms` / 60 步滚动（前缘 rAF 合并）med `0.03 ms` p95 `0.14 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `41.47 ms` / 过滤 p95 `18.88 ms`；`ZSlider` + `ZSplitPane` 100 次更新 p95 `0.74 ms`；100n/150e 挂载 `133.88 ms` / 60 帧拖拽 p95 `3.26 ms`。
- Python 回归（顺序执行）：`unittest` **114 / 114 PASS**（50.008s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**（`PySide6`, `Python 3.13`）。

## 真实 Chromium 视觉巡检与当轮修复

- 在 `vite preview`（`http://localhost:4173`）巡检全部 5 个页面、3 套主题（`Liquid Glass` / `Daiqing Flat` / `Heritage Flat`）与 `380px` 窄屏模式，零未捕获 JS 异常；发现并当轮修复 6 项真实视觉细节：
  1. `glass_surface_strong` 透明度过高导致菜单透字 → 提升至 `rgba(24, 26, 31, 0.92)`（明显改善，仍保留极轻磨砂透感）。
  2. `ZMenu` 子菜单自动左翻时箭头仍指向右 → 新增 `submenuFlippedLeft` 动态切换为 `chevron-left`。
  3. `380px` 横向侧栏出现原生滚动条与白色角块 → 隐藏横向侧栏滚动条并在 `base.css` 统一 `::-webkit-scrollbar-corner { background: transparent }`。
  4. `Controls` 演示文本域第 3 行被裁切 → 调整为 `:rows="3"`。
  5. `Layout & Overlays` 分割面板右侧空状态出现滚动条 → 调整容器为 `min-height: 224px`。
  6. `Data & Console` 日志行词中截断 & `Node Graph` 标题列被挤压 → 日志消息改用 `text-overflow: ellipsis` + `title` 全文提示；`ZCard` 标题栏/操作栏支持 `flex-wrap: wrap`。
- 尚未实测边界：真实 Tauri 原生桌面打包窗口、长时间 GPU 帧率采样、交互式 `maya.exe` GUI 停靠窗口、`mayapy`（Maya 2024–2027）下 `1.13.x` 复跑及物理 100 / 125 / 150% 多显示器。

---

# 1.13.3 节点编辑器原语精修、模糊命令搜索与交互演示站验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom`。

- `design-tokens/sync_tokens.py --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `81.60 kB` / `dist/zgy-ui.css` `70.49 kB` / graph chunk `36.13 kB`；`@zgy-ui/demo` `187.30 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**25 / 25 PASS**（436ms）。
- Web DOM 基准：500 `ZButton` 挂载 `120.84 ms` / 切主题 `27.12 ms`；20k `ZList` 挂载 `10.23 ms` / 60 步滚动 med `2.14 ms` p95 `13.49 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `44.62 ms` / 过滤 p95 `15.11 ms`；`ZSlider` + `ZSplitPane` 100 次更新 p95 `0.53 ms`；100n/150e 挂载 `99.29 ms` / 60 帧拖拽 p95 `2.06 ms`。
- Python 回归（顺序执行）：`unittest` **114 / 114 PASS**（47.882s），`smoke.py` **PASS**，`zgy_ui/update.py host` **PASS**。
- 尚未实测边界：真实浏览器 / Tauri WebView GPU 合成帧率、交互式 Maya GUI 及物理多屏高 DPI。

---

# 1.13.2 桌面级交互深度打磨验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom`。

- `design-tokens/sync_tokens.py --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `93.78 kB` / `dist/zgy-ui.css` `69.72 kB`；`@zgy-ui/demo` `181.23 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**25 / 25 PASS**（416ms）。
- Web DOM 基准：500 `ZButton` 挂载 `126.12 ms` / 切主题 `26.75 ms`；20k `ZList` 挂载 `10.17 ms` / 60 步滚动 med `2.08 ms` p95 `4.14 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `79.19 ms` / 过滤 p95 `12.43 ms`；`ZSlider` + `ZSplitPane` 100 次更新 p95 `0.45 ms`；100n/150e 挂载 `89.47 ms` / 60 帧拖拽 p95 `1.76 ms`。
- Python 回归（顺序执行）：`unittest` **114 / 114 PASS**（47.596s），`smoke.py` **PASS**。
- 尚未实测边界：真实浏览器 / Tauri WebView GPU 合成帧率、交互式 Maya GUI 及物理多屏高 DPI。

---

# 1.13.1 Liquid Glass 定向折射发丝边与可打断 GPU 过渡验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom`。

- `design-tokens/sync_tokens.py --check`：**PASS**。
- `pnpm --dir web build`：**PASS**（`@zgy-ui/vue` `dist/index.js` `76.31 kB` / `dist/zgy-ui.css` `67.23 kB`；`@zgy-ui/demo` `170.03 kB`）。
- `pnpm --dir web typecheck`：**3 / 3 PASS**；Vitest：**25 / 25 PASS**（515ms）。
- Web DOM 基准：500 `ZButton` 挂载 `120.04 ms` / 切主题 `28.8 ms`；20k `ZList` 挂载 `9.57 ms` / 60 步滚动 med `2.02 ms` p95 `4.96 ms`（`maxDomRows=22`）；10k `ZLogView` 挂载 `85.29 ms` / 过滤 p95 `14.88 ms`；`ZSlider` + `ZSplitPane` 100 次更新 p95 `0.49 ms`；100n/150e 挂载 `95.72 ms` / 60 帧拖拽 p95 `2.44 ms`。
- Python 回归（顺序执行）：`unittest` **114 / 114 PASS**（46.355s），`smoke.py` **PASS**。
- 尚未实测边界：真实浏览器 / Tauri WebView GPU 合成帧率、交互式 Maya GUI 及物理多屏高 DPI。

---

# 1.13.0 跨平台通用设计系统（共享令牌 + Vue 3 / Tauri Web 组件库 + PySide API 1 兼容）验证

环境：Windows（win32）· Python 3.13.15（PySide6 6.8.3，`QT_QPA_PLATFORM=offscreen`）· Node.js v24.21.0 · pnpm 11.7.0 · Vue 3.5 · Vite 6.4.6 · Vitest 3.2.7 · `happy-dom`。

## 跨平台令牌同步与 Python 回归验证

- `design-tokens/sync_tokens.py --check`：**PASS**（`zgy_ui/resources/design_tokens.json`、`web/packages/tokens/styles/tokens.css`、`src/generated.ts`、`src/icons.ts` 全部与权威源 `design-tokens/tokens.json` 及 27 个 SVG 图标一致）。
- Python 单元测试：`.\.venv\Scripts\python.exe -m unittest discover -s tests -q` → **114 / 114 PASS**（49.592s；含新增 5 项跨平台令牌一致性与作用域 CSS 检查；未设置 `QApplication` 全局 QSS）。注：首次与 Web 构建/测试并发执行时出现 1 例已知 Windows `os.rename` 瞬时 `WinError 5`（`test_cache_atomic_stage_then_activate_rollback`），改为顺序执行后一次通过。
- `smoke.py`：**PASS**（3 主题 × 3 响应式宽度 × 4 页面、数据视图、弹层与画质档位）。
- `zgy_ui/update.py host`：**PASS**（`qt: PySide6`, `python: 3.13`, `rendering_supported: true`）。

## Web 组件库与交互演示站验证（`@zgy-ui/tokens`、`@zgy-ui/vue`、`@zgy-ui/demo`）

- `pnpm --dir web build`：**PASS**
  - `@zgy-ui/vue`：`dist/index.js` `74.62 kB`（gzip `17.21 kB`）、`dist/zgy-ui.css` `63.61 kB`（gzip `10.92 kB`）、`dist/graph/index.js` + 共享 chunk `17.43 kB`（gzip `5.00 kB`）、TypeScript 声明文件生成成功。
  - `@zgy-ui/demo`：`dist/index.html` `0.43 kB`、`dist/assets/index-*.css` `66.01 kB`（gzip `11.42 kB`）、`dist/assets/index-*.js` `160.13 kB`（gzip `55.08 kB`）。
- `pnpm --dir web typecheck`（`tokens` / `vue` / `demo` 全部 3 包）：**PASS**
- `pnpm --dir web test`：**25 / 25 PASS**（3 个测试文件：`core.spec.ts` 11、`layout-overlays-data.spec.ts` 9、`graph.spec.ts` 5；总执行 320ms）。

## Web DOM 性能基准（`happy-dom`，Node v24.21.0）

| 场景 | 实测结果 | 说明 |
| --- | ---: | --- |
| 500 `ZButton` 首次挂载 | `142.36 ms` | 初始渲染 + 挂载 |
| 500 `ZButton` 三主题切换 | `27.13 ms` | 最大耗时 |
| 20,000 行 `ZList` 首次挂载 | `11 ms` | 仅挂载 `domRows=22` |
| 20,000 行 `ZList` 60 步滚动 | med `2.52 ms` / p95 `4.58 ms` | `maxDomRows=22`，零逐行模糊 |
| 10,000 行 `ZLogView` 首次挂载 | `98.13 ms` | 仅挂载 `domRows=29` |
| 10,000 行 `ZLogView` 过滤（4 次查询） | p95 `15.9 ms` | 关键词过滤 |
| `ZSlider` + `ZSplitPane`（100 帧更新） | med `0.36 ms` / p95 `0.76 ms` | 连续拖拽状态更新 |
| 100 `ZGraphNode` + 150 `ZGraphEdge` 挂载 | `133.52 ms` | 节点画布初始渲染 |
| 节点拖拽（60 帧，100n / 150e） | med `2.15 ms` / p95 `2.68 ms` | `translate3d` 位置更新 |

注：`happy-dom` 衡量 Vue 响应式与 DOM 协调开销，不等同于真实浏览器 / WebView GPU 合成帧率。

## 尚未实测的边界

- 真实 Tauri 原生桌面窗口打包、WebView2 / WebKitGPU 合成帧率与真实浏览器视觉验收。
- 本轮未在 `mayapy`（Maya 2024 PySide2 / Maya 2025–2027 PySide6）下重复运行 1.13.0，也未验收交互式 `maya.exe` GUI `workspaceControl` 停靠窗口与物理 100 / 125 / 150% 多显示器。

---

# 1.12.6 现代磨砂玻璃（Frosted Glass）材质转型与多运行时验证

环境：Windows 11（win32）· `QT_QPA_PLATFORM=offscreen`，覆盖 4 套真实 Qt 运行时（顺序执行，全部一次通过）：

| 运行时 | 单元测试 | `smoke.py` | 备注 |
| --- | --- | --- | --- |
| 独立 Python 3.13.15 · PySide6 6.8.3 | **109 / 109**（49.197s） | PASS | 含 `blender_companion --probe`（`1.12.6`） |
| Maya 2024 `mayapy`（Python 3.10.8 · **PySide2 5.15.2.1**） | **109 / 109**（47.827s） | PASS | 零失败 |
| Maya 2025 `mayapy`（Python 3.11.4 · **PySide6 6.5.3**） | **109 / 109**（48.875s） | PASS | 零失败 |
| Maya 2026 `mayapy`（Python 3.11.9 · **PySide6 6.5.3**） | **109 / 109**（49.857s） | PASS | 零失败 |

4 套运行时均未设置 `QApplication` 全局 QSS。

## 性能回归基准（PySide6 6.8.3）

- `bench_motion`（压力）：136 ticks / 28 retarget，median 16.00ms，p95 19.94ms，max 23.75ms，>25ms **0 次**，idle 0。
- `bench_liquid`：首次渲染 714.8ms，148 ticks / 11 retarget，median 15.99ms，p95 17.16ms，max 20.11ms，>25ms **0 次**，缓存 `1/1/1/1/1/3`，idle 0。
- `bench_navigation 330`：148 ticks / 15 次切换，p95 17.38ms，max 19.60ms，>25ms **0 次**，缓存 `7 → 7`，idle 0。
- `bench_scroll`：40 步滚动 median 25.47ms，p95 28.8ms，滚动构建 4 次，停稳后 21 次。
- `bench_large_model 20000`（1.0×）：加载 136.9ms，默认滚动 med 13.52ms / p95 18.59ms，轻量委托 med 17.62ms / p95 20.55ms，筛选 max 322.72ms，主题切换 max 42.12ms，RSS 38.2 → 51.6 → 54.9 MiB，idle 0。

## 目视检查

- 逐张复核 `docs/component-studio.png`、`docs/component-overlays-data.png`、`docs/liquid-interaction.png` 与 `docs/liquid-dark.png`：
  - 彻底消除亮白边框与边缘折射畸变，卡片与按钮统一为平滑中性深磨砂面 + `2.5%` 喷砂微颗粒肌理 + 极细 `1px` 发丝边；
  - `liquid-interaction.png` 四态（`Rest / Hover · Left / Hover · Right / Pressed`）无底框接缝，悬停哑光微光克制自然；
  - `liquid-dark.png` 彩色背景图上磨砂卡片、分段器、开关与按钮层次沉稳清晰，零塑料反光感。
- 尚未实测边界：完整交互式 `maya.exe` GUI `workspaceControl` 停靠窗口、真实 Blender Operator 拉起、物理多屏高 DPI 及 Linux X11 / Wayland 桌面。

---

# 1.12.5 石墨灰 Liquid Glass 折射边重构与低饱和护眼配色验证

环境：Windows 11（win32）· `QT_QPA_PLATFORM=offscreen`，覆盖 4 套真实 Qt 运行时：

| 运行时 | 单元测试 | `smoke.py` | 备注 |
| --- | --- | --- | --- |
| 独立 Python 3.13.15 · PySide6 6.8.3 | **109 / 109**（50.117s） | PASS | 含 `blender_companion --probe`（`1.12.5`） |
| Maya 2024 `mayapy`（Python 3.10.8 · **PySide2 5.15.2.1**） | **109 / 109**（76.435s） | PASS | 零失败 |
| Maya 2025 `mayapy`（Python 3.11.4 · **PySide6 6.5.3**） | **109 / 109**（65.817s） | PASS | 零失败 |
| Maya 2026 `mayapy`（Python 3.11.9 · **PySide6 6.5.3**） | **109 / 109**（57.206s） | PASS | 零失败 |

注：首次 4 进程并行执行时出现 2 例并发争用抖动（`test_cache_atomic_stage_then_activate_rollback` Windows `os.rename` WinError 5 及 `test_navigation_has_no_permanent_overlay` CPU 饱和超时），改为顺序重跑后全部 109/109 一次通过；4 套运行时均未设置 `QApplication` 全局 QSS。

## 性能回归基准（PySide6 6.8.3）

- `bench_motion`（压力）：136 ticks / 28 retarget，median 15.85ms，p95 22.07ms，max 23.41ms，>25ms **0 次**，idle 0。
- `bench_liquid`：148 ticks / 11 retarget，median 15.82ms，p95 17.39ms，max 19.20ms，>25ms **0 次**，缓存 `1/1/1/1/1/3`，idle 0。
- `bench_navigation 330`：149 ticks / 15 次切换，p95 17.32ms，max 19.21ms，>25ms **0 次**，缓存 `7 → 7`，idle 0。
- `bench_scroll`：40 步滚动 median 22.41ms，p95 29.74ms，滚动构建 4 次，停稳后 21 次。
- `bench_large_model 20000`（1.0×）：加载 97.5ms，默认滚动 med 13.12ms / p95 18.25ms，轻量委托 med 16.77ms / p95 18.57ms，筛选 max 336.90ms，主题切换 max 50.07ms，RSS 37.6 → 51.5 → 55.0 MiB，idle 0。

## 目视检查

- 逐张复核 `docs/component-studio.png`、`docs/component-overlays-data.png`、`docs/liquid-interaction.png`、`docs/liquid-dark.png`、`docs/component-flat.png` 与 `docs/component-heritage.png`：
  - 中性石墨灰背景零蓝紫偏色，柔和球体与斜向缎带轮廓清晰可辨；
  - 卡片 12px 折射边通过 5 环无重叠羽化无缝过渡至磨砂内部，斜向缎带在边缘明显弯曲且中心文字零畸变；
  - 全部三套主题强调色与语义色均已降饱和，柔和不刺眼；`Secondary` / `Clear action` 为清透中性玻璃。
- 尚未实测边界：完整交互式 `maya.exe` GUI `workspaceControl` 停靠窗口、真实 Blender Operator 拉起、物理多屏高 DPI 及 Linux X11 / Wayland 桌面。

---

# 1.12.4 模糊环境光场与晶莹剔透 Liquid Glass 控件材质验证

环境：Windows 11（win32）· `QT_QPA_PLATFORM=offscreen`，覆盖 3 套真实 Qt 运行时：
- **独立 Python 3.13.15 · PySide6 6.8.3**：**109 / 109** 单元测试通过（45.769s，新增 `test_ambient_backdrop_provides_smooth_defocused_texture`），`smoke.py` 与 `blender_companion --probe` 通过；`bench_motion` max 22.81ms（>25ms 0 次）；`bench_liquid` p95 17.00ms（>25ms 0 次，缓存 `1/1/1/1/1/3`）；`bench_navigation 330` p95 16.75ms（>25ms 0 次，缓存 `7 → 7`）；`bench_large_model 20000` 默认滚动 p95 14.09ms / 轻量委托 p95 16.43ms / RSS 55.1 MiB / idle 0。
- **本机 Maya 2024 `mayapy`（Python 3.10.8 · PySide2 5.15.2.1）**：**109 / 109** 单元测试通过（45.752s），`smoke.py` PASS。
- **本机 Maya 2025 `mayapy`（Python 3.11.4 · PySide6 6.5.3）**：**109 / 109** 单元测试通过（46.641s），`smoke.py` PASS。
- 目视复核 `docs/component-studio.png`、`docs/liquid-interaction.png`、`docs/component-overlays-data.png`、`docs/liquid-dark.png` 与 `docs/component-flat.png`：柔和散景背景使 Liquid Glass 卡片与按钮呈现晶莹通透质感，主/次/危险/晶透按钮层次清晰，四态展板无裁切接缝，扁平主题自动保持纯色无背景图。
- 尚未实测边界：完整交互式 `maya.exe` GUI 停靠窗口、真实 Blender Operator 拉起、物理多屏高 DPI 与 Linux 桌面。

---

# 1.12.3 暗色背景 Liquid Glass 光学透射与半透层次修正验证

环境：Windows 11（win32）· `QT_QPA_PLATFORM=offscreen`，验证两套核心运行时：
- 独立 Python 3.13.15 · PySide6 6.8.3：**108 / 108** 单元测试通过（46.257s），`smoke.py` PASS；`bench_liquid` median 16.03ms / p95 16.70ms / max 17.93ms / >25ms **0 次** / 缓存 `1/1/1/1/1/3`；`bench_navigation 330` p95 17.25ms / max 19.31ms / >25ms **0 次** / 缓存 `7 → 7`。
- 本机 Maya 2024 `mayapy`（Python 3.10.8 · **PySide2 5.15.2.1**）：**108 / 108** 单元测试通过（45.904s），`smoke.py` PASS。
- 目视复核 `docs/liquid-dark.png` 与 `docs/liquid-refraction.png`：暗色背景图下玻璃内部不再发暗发灰，缎带色彩透射通透、无双边框重叠、输入框与卡片自然半透融合，纯色暗底 `docs/component-studio.png` 保持零退化。
- 尚未实测边界：完整交互式 `maya.exe` GUI 停靠窗口、真实 Blender Operator 拉起、物理多屏高 DPI 与 Linux 桌面。

---

# 1.12.2 美学与按钮质感全面重制及 Maya 2024–2027 实测验证

环境：Windows 11（win32）· `QT_QPA_PLATFORM=offscreen`，覆盖 5 套真实 Qt 运行时：
1. 独立 Python 3.13.15 · PySide6 6.8.3
2. 本机 Maya 2024 `mayapy`（Python 3.10.8 · **PySide2 5.15.2.1** · NumPy 2.2.6）
3. 本机 Maya 2025 `mayapy`（Python 3.11.4 · **PySide6 6.5.3** · NumPy 1.24.4）
4. 本机 Maya 2026 `mayapy`（Python 3.11.9 · **PySide6 6.5.3** · NumPy 1.26.4）
5. 本机 Maya 2027 `mayapy`（Python 3.13.9 · **PySide6 6.8.3** · NumPy 2.3.5）

## 自动化跨运行时验证结果

| 运行时 | 单元测试 | `smoke.py` | 备注 |
| --- | --- | --- | --- |
| 独立 Python 3.13.15 · PySide6 6.8.3 | **108 / 108**（45.638s） | PASS | 含 `blender_companion --probe / --demo-pipe` |
| Maya 2024 `mayapy` · PySide2 5.15.2.1 | **108 / 108**（45.725s） | PASS | 零失败，验证 Qt5/PySide2 全量兼容 |
| Maya 2025 `mayapy` · PySide6 6.5.3 | **108 / 108**（46.650s） | PASS | 零失败 |
| Maya 2026 `mayapy` · PySide6 6.5.3 | **108 / 108**（46.947s） | PASS | 零失败 |
| Maya 2027 `mayapy` · PySide6 6.8.3 | 53 非 QtTest 项通过 | PASS | Maya 2027 内置 PySide6 裁剪了 `PySide6.QtTest`，不影响 `zgy_ui` 运行时 |

注：上述 5 套运行均未设置 `QApplication` 全局 QSS。另确认在 `maya.standalone.initialize()` 无头批处理模式下，Maya 创建的是 `QGuiApplication`（非 `QApplication`），故 GUI 回归在 `mayapy` 下直接验证。

## 性能回归基准

- **独立 Python 3.13.15 · PySide6 6.8.3**：
  - `bench_motion`（压力）：136 ticks / 28 retarget，median 16.01ms，p95 19.19ms，max 23.10ms，>25ms **0 次**，idle 0。
  - `bench_liquid`：148 ticks / 11 retarget，median 16.02ms，p95 16.96ms，max 18.31ms，>25ms **0 次**，缓存 `1/1/1/1/1/3`，idle 0。
  - `bench_navigation 330`：149 ticks / 15 次切换，p95 17.52ms，max 18.97ms，>25ms **0 次**，缓存 `7 → 7`，idle 0。
  - `bench_scroll`：40 步滚动 median 19.49ms，p95 22.25ms，滚动构建 4 次，停稳后 21 次。
  - `bench_large_model 20000`（1.0×）：加载 88.0ms，默认滚动 med 10.72ms / p95 11.25ms，轻量委托 med 14.77ms / p95 15.68ms，筛选 max 293.47ms，主题切换 max 39.94ms，RSS 37.9 → 51.5 → 55.0 MiB，idle 0。
- **Maya 2024 `mayapy` · PySide2 5.15.2.1**：
  - `bench_liquid`：148 ticks / 11 retarget，median 16.05ms，p95 16.76ms，max 18.66ms，>25ms **0 次**，缓存 `1/1/1/1/1/3`，idle 0。
  - `bench_large_model 20000`（1.0×）：加载 51.8ms，默认滚动 med 5.09ms / p95 7.86ms，轻量委托 med 5.54ms / p95 6.47ms，筛选 max 94.04ms，主题切换 max 17.35ms，RSS 47.1 → 59.6 → 60.3 MiB，idle 0。

## 目视检查

- 逐张复核重绘后的 `docs/component-studio.png`、`component-flat.png`、`component-heritage.png`、`component-overlays-data.png`、`component-dialog.png`、`liquid-interaction.png`、`liquid-dark.png` 与 `liquid-refraction.png`：
  - 修复 `min-height:{{h_button}}px` → `25pxpx` 失效缺陷后，所有主/次/危险/禁用/`LiquidButton`/下拉框/数字框严格对齐 `33px` 高度，字符下伸部零裁切；
  - 消除卡片灰雾与模糊角光斑，三套主题均具备清晰表面层级、宝石质感主按钮、顶光键帽次按钮与纯白珠感开关；
  - `liquid-interaction.png` 四态（`Rest / Hover · Left / Hover · Right / Pressed`）按压自然内收，悬停高光仅在锐利边缘平滑追踪，无糊白斑块。

## 尚未实测的边界

- 完整交互式 `maya.exe` GUI 进程内嵌入 `workspaceControl` 停靠窗格、与 Maya 视口共享主窗口时的窗口焦点与关闭销毁（本轮仅在 `mayapy` 进程验证了 Maya 2024–2027 同款 Qt/PySide 运行时）。
- 真实 Blender 安装环境内由 `bpy` Operator 拉起/退出伴生进程。
- 真实物理 100 / 125 / 150% 多显示器及 Linux X11 / Wayland 下的 GPU 帧率与圆角遮罩。

---

# 1.12.1 窄屏响应式流式布局、自动堆叠分割器与边角精修验证

环境：Windows（win32）· Python 3.13.15 · PySide6 6.8.3 · `QT_QPA_PLATFORM=offscreen`。真实 Maya / PySide2、真实 Blender 进程及物理多屏显示器本轮未执行。

## 自动化与目视检查

- `python -m unittest discover -s tests -v`：108 项全部通过（45.199s），零警告；新增 `test_flow_layout_wraps_and_splitter_auto_stacks_when_narrow` 覆盖 `FlowLayout` 窄屏自动折行、`heightForWidth()` 增长及 `GlassSplitter(stack_below=...)` 水平/垂直无抖动切换。
- `python smoke.py` 与 `examples/blender_companion.py --probe / --demo-pipe` 全部通过（报告版本 `1.12.1`）；`QApplication.styleSheet()` 为空。
- 真实 Qt 离屏多宽度目视检查：验证 `demo.py` 350×650 窄停靠面板与 880×680 标准窗口，确认按钮组与状态徽章自动折行零右边缘裁切、`GlassSplitter` 在 `< 460px` 时自动切换垂直上下堆叠、失焦选中 `QTreeView` 分支区无背景接缝、紧凑玻璃条角部高光克制清晰；并同步刷新 `docs/component-studio.png`、`component-flat.png`、`component-heritage.png`、`component-overlays-data.png`。

## 性能回归基准

- `python -m tools.bench_motion`（压力）：136 ticks / 28 retarget，median 16.05ms，p95 18.49ms，max 21.40ms，>25ms 0 次，idle_running 0。
- `python -m tools.bench_liquid`：149 ticks / 11 retarget，median 16.03ms，p95 16.77ms，max 19.98ms，>25ms 0 次，缓存 `1/1/1/1/1/3`，idle_running 0。
- `python -m tools.bench_navigation 330`：148 ticks / 15 次切换，p95 16.91ms，max 17.93ms，>25ms 0 次，缓存 `7 → 7`，idle 0。
- `python -m tools.bench_scroll`：40 步滚动 median 16.88ms，p95 18.62ms，滚动构建 4 次，停稳后 21 次。
- `python -m tools.bench_large_model 20000`（1.0×）：加载 86.9ms，默认滚动 med 10.64ms / p95 11.76ms，轻量委托 med 14.56ms / p95 15.45ms，筛选 max 294.58ms，主题切换 max 38.76ms，RSS 38.1 → 51.5 → 54.9 MiB，idle 0。

## 尚未实测的边界

- 真实 Maya 2024（PySide2 / Qt5）与 Maya 2025（PySide6）宿主内的窄停靠面板折行、分割器拖拽与窗口销毁。
- 真实 Blender 安装环境内由 `bpy` Operator 启动/退出外部伴生进程的交互体验。
- 真实物理 100 / 125 / 150% 显示器及 Linux X11 / Wayland 下的 GPU 帧率与原生圆角窗口遮罩。

---

# 1.12.0 动态指针追踪高光、对侧内折射焦散与微弹性交互验证

环境：Windows（win32）· Python 3.13.15 · PySide6 6.8.3 · `QT_QPA_PLATFORM=offscreen`。真实 Maya / PySide2、真实 Blender 进程及物理多屏显示器本轮未执行。

## 自动化与目视检查

- `python -m unittest discover -s tests -v`：107 项全部通过（46.489s），新增 `test_pointer_tracking_specular_and_bounded_elastic_lean`（验证左右指针移动实时驱动动态像素变化、微弹性倾斜严格限制在 `<= 1.0px`、零光学透镜重建、`minimal` 画质档安全回退）。
- `python smoke.py` 与 `examples/blender_companion.py --probe / --demo-pipe` 全部通过；`QApplication.styleSheet()` 为空。
- 目视检查 `docs/liquid-interaction.png`（真实 Qt 合成裁剪 `Rest / Hover · Left / Hover · Right / Pressed` 四态）：悬停左右移动时同侧纯白高光与对侧冰蓝内折射焦散平滑跟随，按压自然内收且无多余鼠标点击虚线焦点框。

## 性能回归基准

- `python -m tools.bench_motion`（压力）：136 ticks / 28 retarget，median 16.01ms，p95 20.01ms，max 28.69ms，>25ms 1 次，idle_running 0。
- `python -m tools.bench_liquid`：149 ticks / 11 retarget，median 15.98ms，p95 16.81ms，max 18.14ms，>25ms 0 次，缓存 `1/1/1/1/1/3`，idle_running 0。
- `python -m tools.bench_navigation 330`：149 ticks / 15 次切换，p95 16.78ms，max 18.93ms，>25ms 0 次，缓存 `7 → 7`，idle 0。
- `python -m tools.bench_scroll`：40 步滚动 median 17.66ms，p95 19.08ms，滚动构建 4 次，停稳后 21 次。
- `python -m tools.bench_large_model 20000`（1.0×）：加载 86.5ms，默认滚动 med 10.74ms / p95 11.46ms，轻量委托 med 15.16ms / p95 16.86ms，RSS 37.8 → 51.5 → 55.0 MiB，idle 0。

## 尚未实测的边界

- 真实 Maya 2024（PySide2 / Qt5）与 Maya 2025（PySide6）宿主内的窗口嵌入、动态悬停按压手感与关闭销毁。
- 真实 Blender 安装环境内由 `bpy` Operator 启动/退出外部伴生进程的交互体验。
- 真实物理 100 / 125 / 150% 显示器及 Linux X11 / Wayland 下的 GPU 帧率与原生圆角窗口遮罩。

---

# 1.11.0 Liquid Glass 物理晶体光学重构验证

环境：Windows（win32）· Python 3.13.15 · PySide6 6.8.3 · `QT_QPA_PLATFORM=offscreen`。真实 Maya / PySide2、真实 Blender 进程及物理多屏显示器本轮未执行。

## 光学重构与目视验收

- 彻底移除 v1.10.0 中的蓝色浑浊渐变底色与顶部模糊光斑；改用中性黑曜石烟晶底色（`#090C11`）、凸超椭圆斯涅尔定律弯边折射（`n=1.68`，中心位移严格为 `0.0`）、1.5–3px 内全反射（TIR）暗边厚度与 135°/315° 对角双菲涅耳锐利高光。
- 同步生成并逐张目视检查：`docs/component-studio.png`、`docs/liquid-refraction.png`（有/无折射同图对照，弯边弯曲与色散清晰可见且中心零畸变）、`docs/liquid-dark.png`（显式背景图实景悬浮折射）、`docs/component-overlays-data.png`、`docs/component-flat.png`、`docs/component-heritage.png`、`docs/component-menu.png`、`docs/component-dialog.png`。

## 自动化与性能基准

- `python -m unittest discover -s tests -v`：106 项全部通过（44.717s），零警告。
- `python smoke.py` 与 `examples/blender_companion.py --probe / --demo-pipe` 全部通过；`QApplication.styleSheet()` 为空。
- `python -m tools.bench_motion`（压力）：136 ticks / 28 retarget，median 15.97ms，p95 20.17ms，max 22.58ms，>25ms 0 次，idle_running 0。
- `python -m tools.bench_liquid`：148 ticks / 11 retarget，median 15.93ms，p95 16.81ms，首次软件渲染 758.7ms，各透镜缓存 `1/1/1/1/1/3`，idle_running 0。
- `python -m tools.bench_navigation 330`：148 ticks / 15 次切换，p95 16.96ms，max 19.17ms，>25ms 0 次，idle 0，缓存 7 → 7。
- `python -m tools.bench_scroll`：40 步滚动 median 18.07ms，p95 22.36ms，滚动构建 4 次，停稳后 21 次。
- `python -m tools.bench_large_model 20000`（100% / 125% / 150% `QT_SCALE_FACTOR`）：

| 缩放 | 加载耗时 | 默认滚动 med / p95 | 轻量委托 med / p95 | 筛选 max | 主题切换 max | 初始 → 加载 → 结束 RSS | 残留动画 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.00 | 85.9ms | 10.74 / 11.41ms | 14.67 / 15.69ms | 290.62ms | 39.28ms | 38.1 → 51.9 → 55.2 MiB | 0 |
| 1.25 | 86.0ms | 10.09 / 10.96ms | 13.74 / 15.07ms | 278.35ms | 36.58ms | 37.9 → 53.0 → 56.3 MiB | 0 |
| 1.50 | 87.5ms | 10.51 / 10.99ms | 14.36 / 16.13ms | 284.99ms | 42.38ms | 37.9 → 54.6 → 57.8 MiB | 0 |

## 尚未实测的边界

- 真实 Maya 2024（PySide2 / Qt5）与 Maya 2025（PySide6）宿主内的窗口嵌入、右键菜单定位与销毁。
- 真实 Blender 安装环境内由 `bpy` Operator 启动/退出外部伴生进程的交互体验。
- 真实物理 100 / 125 / 150% 显示器及 Linux X11 / Wayland 下的 GPU 帧率与原生圆角遮罩。

---

# 1.10.0 Liquid Glass 光学升级、现代扁平重调与零缺口组件验证

环境：Windows（win32）· Python 3.13.15 · PySide6 6.8.3 · `QT_QPA_PLATFORM=offscreen`。真实 Maya / PySide2、真实 Blender 进程及物理多屏显示器本轮未执行。

## 自动化与目视检查

- `python -m unittest discover -s tests -v`：106 项全部通过（46.917s），含新增 `CompactItemDelegate`（多角色绘制、主题色缓存、`createEditor` 原生行内编辑、省略单元格 `helpEvent` 自动 Tooltip）与 `StatusBadge` / `QRadioButton` / `QGroupBox` 回归；零警告。
- `python smoke.py`：3 套主题 × 3 种响应式宽度 × 4 个页面、搜索筛选/空状态、树/表格/标签页/分割器/省略文本、圆角菜单、弹窗继承/销毁及 4 档画质切换（`auto / full / reduced / minimal`）全部通过；`QApplication.styleSheet()` 为空。
- `python examples/blender_companion.py --probe` 与 `--demo-pipe` 全部通过。
- 真实 Qt 离屏多轮截图目视检查（`docs/component-studio.png`、`component-flat.png`、`component-heritage.png`、`component-overlays-data.png`、`component-menu.png`、`component-dialog.png`），期间发现并当轮修复了 4 项真实视觉缺陷：
  1. `QColor("rgba(...)")` 在 Qt 中解析为无效黑色导致 `CompactItemDelegate` 选中行黑底 → 新增 `theme.parse_color()` 并在委托与降级卡片统一使用。
  2. `QLabel[dqRole="badge"]` 设置 `border-radius: 999px` 超出控件半高导致 Qt 退化为方角 → 调整为令牌 `{{r_lg}}`（8px）呈现标准圆角胶囊。
  3. 扁平主题下 `"Danger"` 按钮字母 `g` 下伸部紧贴底部 → 调整按钮垂直内边距配比（总高与 `h_button=25px` 不变）消除裁切。
  4. 扁平主题 `LiquidSwitch` 关闭态滑块过亮 → 调整为中性柔和滑块，开启态使用高亮白滑块 + 强调色轨道。

## 20,000 行虚拟模型真实滚动、委托对比与 RSS 基准

`python -m tools.bench_large_model 20000`（已移除离屏重复 `grab()` 的双绘干扰，直接测量 `scroll + processEvents` 真实渲染）：

| 缩放 | 加载耗时 | 默认滚动 med / p95 | 轻量委托 med / p95 | 筛选 max | 主题切换 max | 初始 → 加载 → 结束 RSS | 残留动画 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.00 | 115.8ms | 13.82 / 20.46ms | 16.52 / 18.69ms | 330.43ms | 73.35ms | 37.8 → 51.6 → 55.1 MiB | 0 |
| 1.25 | 126.7ms | 14.74 / 20.52ms | 22.85 / 29.34ms | 386.05ms | 72.76ms | 37.7 → 52.8 → 56.2 MiB | 0 |
| 1.50 | 140.6ms | 14.55 / 18.32ms | 19.10 / 30.38ms | 338.89ms | 46.06ms | 38.3 → 54.7 → 58.0 MiB | 0 |

注：在高 DPR（1.25× / 1.50×）下，纯 C++ 默认 `QStyledItemDelegate` 在纯文本滚动场景仍略快于 Python 侧 `CompactItemDelegate.paint()`（因每单元格跨 PySide6 桥接调用）；`CompactItemDelegate` 适合需要自动省略 Tooltip、统一令牌状态与图标/前景色的中大型视图。

## 光学、导航与事件循环回归基准

- `python -m tools.bench_motion`（压力）：136 ticks / 28 retarget，median 15.86ms，p95 21.00ms，max 26.53ms，>25ms 2 次，idle_running 0。
- `python -m tools.bench_liquid`：149 ticks / 11 retarget，median 15.82ms，p95 17.44ms，max 25.42ms，idle_running 0；backdrop / track / 左滑块 / 右滑块 / 按钮均为 1 次构建，选区 3 次。
- `python -m tools.bench_navigation 330`：148 ticks / 15 次切换，p95 17.30ms，max 19.64ms，>25ms 0 次，idle 0，缓存 7 → 7。
- `python -m tools.bench_scroll`：40 步滚动 median 20.16ms，p95 28.40ms，滚动构建 4 次，停稳后 21 次。

## 尚未实测的边界

- 真实 Maya 2024（PySide2 / Qt5）与 Maya 2025（PySide6）宿主内的窗口嵌入、自适应降级触发与销毁。
- 真实 Blender 安装环境内由 `bpy` Operator 启动/退出外部伴生进程的权限与交互体验。
- 真实物理 100 / 125 / 150% 显示器及 Linux X11 / Wayland 下的 GPU 帧率与原生圆角窗口遮罩。

---

# 1.9.0 性能自适应降级、Blender 伴生适配与架构边界验证

环境：Windows（win32）· Python 3.13.15 · PySide6 6.8.3 · `QT_QPA_PLATFORM=offscreen`。真实 Maya / PySide2、真实 Blender 进程及物理多屏显示器本轮未执行。

## 自动化

- `python -m unittest discover -s tests -v`：104 项全部通过（含新增 `tests/test_performance_and_hosts.py` 4 项）。
- 新增回归覆盖：`PerformanceGuard` 迟滞升降级（单/双帧抖动不振荡、持续超时降级 `full → reduced → minimal`、持续恢复 `minimal → reduced → full`、窗口隔离不串扰）、`reduced` 档动画预算减半与低分辨率透镜缓存复用、`minimal` 档跳过 NumPy 光学并即时收敛动效同时保留原生控件状态、`GlassDialog` 继承父窗画质模式、独立子进程 `import zgy_ui` 零 Qt 加载验证、以及 `examples/blender_companion.py` 纯标准库宿主侧导入与真实子进程 JSON-lines 协议往返（`ready → ping/pong → set_items → set_theme → select_current → quit`）。
- 调优记录：初版降级把 `tier` 放进缓存键导致 `full → reduced` 触发导航缓存重建（7 → 14）且 24ms 阈值低于 Windows 2×15.6ms 定时器量化间隔；修正为保留已缓存透镜（仅新建缓存按 `reduced` 降分辨率）并将阈值校准至 34ms p95 / 36ms 连续后，导航与光学基准均恢复零多余重建。
- `python smoke.py` 与 `python examples/blender_companion.py --probe / --demo-pipe` 全部通过；无 `ResourceWarning`，`QApplication.styleSheet()` 为空。

## 20,000 行虚拟模型、过滤、主题切换与 RSS 基准

`python -m tools.bench_large_model 20000`（`QAbstractTableModel` + `QSortFilterProxyModel` + `QTableView` + `SearchField`，60 步离屏软件滚动 + 实时筛选 + 三套主题切换 + 降级验证）：

| 缩放 | 加载耗时 | 滚动 median | 滚动 p95 | 实时筛选 max | 三主题切换 max | 初始 → 加载 → 结束 RSS | 残留动画 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.00 | 139.3ms | 30.92ms | 37.51ms | 392.71ms | 42.81ms | 37.5 → 51.3 → 53.8 MiB | 0 |
| 1.25 | 132.8ms | 28.86ms | 37.64ms | 483.92ms | 48.69ms | 37.3 → 52.7 → 55.1 MiB | 0 |
| 1.50 | 113.6ms | 24.75ms | 31.25ms | 368.29ms | 34.31ms | 37.6 → 54.6 → 57.0 MiB | 0 |

注：对照实测（同 20,000 行 4 列离屏软件 `grab()`）中，无任何 QSS 的原生 `QTableView` + Python `QAbstractTableModel` 滚动 median 为 19.73ms / p95 24.18ms，启用主题 QSS 后为 27.41ms / p95 30.67ms；主要耗时来自 Python 模型 `data()` 桥接与软件渲染整视口抓图，内存增量仅约 14–17 MiB。

## 光学、导航与事件循环回归基准

- `python -m tools.bench_motion`（压力模式）：131 ticks / 28 retarget，median 15.77ms，p95 27.98ms，max 42.27ms，idle_running 0。
- `python -m tools.bench_liquid`：149 ticks / 11 retarget，median 16.00ms，p95 17.07ms，max 18.75ms，>25ms 0 次，idle_running 0；backdrop / track / 左滑块 / 右滑块 / 按钮均为 1 次构建，选区 3 次。
- `python -m tools.bench_navigation 330`：149 ticks / 15 次切换，p95 16.68ms，max 18.58ms，>25ms 0 次，idle 0，缓存 7 → 7。
- `python -m tools.bench_scroll`：40 步滚动 median 22.46ms，p95 28.06ms，滚动构建 4 次，停稳后 21 次。

## 尚未实测的边界

- 真实 Maya 2024（PySide2 / Qt5）与 Maya 2025（PySide6）宿主内的窗口嵌入、自适应降级触发与销毁表现。
- 真实 Blender 安装环境内由 `bpy` Operator 启动与关闭外部伴生进程的体验与权限边界。
- 真实物理 100 / 125 / 150% 显示器与 Linux X11 / Wayland 下的实际 GPU 帧率与窗口遮罩。

---

# 1.8.0 数据视图、标签页、分割器与弹层组件验证

环境：Windows（win32）· Python 3.13.15 · PySide6 6.8.3 · `QT_QPA_PLATFORM=offscreen`。真实 Maya / PySide2 宿主及物理多屏显示器本轮未执行。

## 自动化

- `python -m unittest discover -s tests -v`：100 项全部通过（53.954s）；其中新增 `tests/test_overlays_and_data.py` 7 项。
- 新增回归覆盖：`QTabWidget` / `QTabBar`、`GlassSplitter`（水平/垂直握把、悬停不跳动、禁用收敛）、`QTreeWidget`（分支图标、禁用子节点、无缝行选中）、`QTableWidget`（排序与多列同步）、`ElidedLabel`（长无空格路径中段/右端省略、自动 Tooltip、不覆盖显式 Tooltip、24px 大字号零溢出）、`GlassMenu`（父窗口主题继承、圆角原生遮罩排除四角黑边、子菜单与键盘触发）、`GlassDialog` / `confirm_dialog` / `message_dialog`（主题与 `zgyMotionScale` 继承、`Esc`/`Enter` 语义、10 轮连续销毁零残留动效）、`attach_tooltip()` HTML 安全转义，以及扁平主题禁用 `LiquidSwitch` 与 `LiquidSegments` 轨道对比度回归。
- `python smoke.py`：3 套主题 × 3 种响应式宽度（760 / 520 / 350）、4 个页面、搜索筛选与空状态恢复、标签页 / 分割器 / 树 / 表格 / 省略文本、圆角菜单与弹窗主题继承/销毁全部通过；`QApplication.styleSheet()` 为空。
- API 1 更新包预检：`zgy_ui/update.py` 针对 Python 3.8 语法及全部 `REQUIRED` 导出符号校验通过（24 个包内文件，ZIP 221,036 字节）；`python -B zgy_ui/update.py host` 输出正常。

## 真实 Qt 截图目视检查

- `python -m tools.component_studio` 生成并目视核验：`docs/component-studio.png`（Liquid Glass）、`docs/component-flat.png`（黛青扁平）、`docs/component-heritage.png`（藏青扁平）、`docs/component-overlays-data.png`（标签页 / 省略路径 / 分割器 / 树 / 表格）、`docs/component-menu.png`（圆角原生菜单、勾选、子菜单箭头与禁用项）、`docs/component-dialog.png`（确认弹窗与动作栏）。
- 目视检查中发现并当轮修复了 4 项真实缺陷：扁平主题禁用开关与分段器轨道与卡片底色同色导致隐身、表格先启用排序后填单元格导致的错行空值、标签页 `&` 助记符下划线、以及树/表格单元格圆角在整行选中处产生的接缝。

## 5,000 行数据视图、弹窗销毁与 DPI / RSS 基准

通过 `QT_SCALE_FACTOR` 在离屏进程下分别运行 `python -m tools.bench_data 5000`（60 步表格滚动 + 60 步列表滚动 + 20 轮确认弹窗创建/渲染/销毁，含真实 Windows `WorkingSetSize` RSS 采样）：

| 缩放 | 表格滚动 p95 | 列表滚动 p95 | 弹窗周期 p95 | 初始 RSS | 滚动后 RSS | 20 轮弹窗前后 RSS | 残留动画 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.00 | 10.31ms | 4.93ms | 12.52ms | 37.6 MiB | 58.3 MiB | 73.2 → 74.7 MiB | 0 |
| 1.25 | 6.62ms | 5.49ms | 13.75ms | 37.8 MiB | 59.7 MiB | 74.9 → 76.2 MiB | 0 |
| 1.50 | 8.27ms | 6.29ms | 13.89ms | 37.6 MiB | 61.2 MiB | 76.9 → 76.7 MiB | 0 |

另对 40 轮连续弹窗创建/销毁做独立 RSS 检查：首次渲染后 58.32 MiB → 第 10 轮 58.22 MiB → 第 20 轮 59.56 MiB → 第 40 轮 58.85 MiB，残余子弹窗 0 个。

## 事件循环与材质基准

- `python -m tools.bench_motion`（压力模式）：135 ticks / 28 retarget，median 16.03ms，p95 19.56ms，max 27.26ms，>25ms 1 次，idle_running 0。
- `python -m tools.bench_liquid`：148 ticks / 11 retarget，median 16.00ms，p95 17.43ms，max 20.88ms，>25ms 0 次，idle_running 0；首次离屏软件渲染 692.5ms；各静态透镜缓存 1 次、选区 3 次。
- `python -m tools.bench_navigation 330`：149 ticks / 15 次切换，p95 17.19ms，max 21.38ms，>25ms 0 次，idle 0，缓存 7 → 7。
- `python -m tools.bench_scroll`：40 步滚动 median 16.01ms，p95 18.14ms，滚动构建 4 次，停稳后 21 次。

## 尚未实测的边界

- 真实 Maya 2024（PySide2 / Qt5）与 Maya 2025（PySide6）宿主内的窗口嵌入、右键菜单定位、模态弹窗焦点归还与关闭销毁。
- 真实物理 100 / 125 / 150% 显示器、跨屏拖放 DPI 切换、以及 Linux X11 / Wayland 下的 `GlassMenu` 窗口遮罩与圆角边缘。
- 超大数据集（万级以上动态模型）的自动降级与性能自适应策略；Blender 独立伴生窗口适配示例留待下一轮。

---

# 1.7.0 设计令牌与表单控件验证

环境：Windows（win32）· Python 3.13.15 · PySide6 6.8.3 · `QT_QPA_PLATFORM=offscreen`。真实 Maya / PySide2 宿主本轮未执行。

## 自动化

- `python -m unittest discover -s tests -v`：93 项全部通过（42.176s）；其中新增 `tests/test_tokens.py` 8 项（2.144s）。
- 令牌测试：三套主题样式表移除颜色字面量（`#hex` / `rgba()`）后逐字符一致；`metrics_for()` 跨主题相等；`font-size` / `border-radius` / `min-height` 模板无硬编码像素；按钮、输入框、数字输入、下拉框、复选框、列表 / 表格 / 树、表头、菜单、Tooltip、进度条、滚动条的所需状态选择器存在。
- 控件测试：`SearchField` 清除按钮、`Esc` 清空、只读 / 禁用隐藏、`sizeHint` 稳定；`MotionSlider` 程序化缓动、方向键 / PageUp、从旋钮真实左键拖动逐值贴合、点击滑轨后收敛、隐藏 / 禁用 / 动效归零立即停止、垂直方向、悬停不改变几何；`EmptyState` 动作触发与切换、无说明 / 无动作隐藏、窄屏换行；`Divider` 1px 尺寸。
- `python smoke.py`：3 套主题 × 3 种响应式宽度（760 / 520 / 350）、4 个页面、无全局 QSS、数据页筛选 `slider` → 仅 `MotionSlider`、输入 `no-such-component` → 列表隐藏且空状态显示、点击空状态动作 → 清空搜索并恢复列表，全部通过。

## 真实 Qt 截图与交互检查

- `python tools/component_studio.py <out>` 生成 `docs/component-studio.png`、`docs/component-flat.png`、`docs/component-heritage.png`（880×740，真实 Qt 离屏渲染，加载微软雅黑）。逐张目视检查：三主题布局一致、无黑边；搜索框放大镜 / 清除按钮、数字输入上下箭头、禁用开关 / 下拉框 / 按钮、滑块（68%）、列表选中与滚动条、进度条（68%）与空状态均清晰可辨。
- 独立演示 `demo.py` 四页（总览 / 表单 / 数据 / 队列）逐一抓图目视检查；`880×680` 时三栏卡片层次正常，`350×650` 时切换为底部标签栏、长说明自动换行、搜索框与列表无水平溢出。

## DPI 与快速交互

通过 `QT_SCALE_FACTOR` 在同一离屏进程配置下分别运行 3 轮（100 / 125 / 150%）：

| 缩放 | 设备像素比 | 逻辑窗口 | `grab()` 像素 | 最大整窗抓图耗时 |
| --- | ---: | --- | --- | ---: |
| 1.00 | 1.00 | 880×680 | 880×680 | 11.85ms |
| 1.25 | 1.25 | 880×680 | 1100×850 | 10.41ms |
| 1.50 | 1.50 | 880×680 | 1320×1020 | 11.08ms |

- 三档缩放下按钮高度均为 primary / accentOutline / ghost 25px、disclosure 27px，滑块 30px，搜索框 25px；逻辑尺寸一致，`grab()` 像素按 DPR 正确放大。
- 每档缩放执行 40 轮无间隔按钮悬停 / 按压 / 释放与滑块点击，再等待 450ms：残留活动动画均为 0，滑块视觉值与原生值一致，`QApplication.styleSheet()` 为空。
- 1.25× 下 `350×650` 逻辑宽度截图（438×850 像素）目视检查：文字清晰、无裁切与黑边。

## 事件循环基准

- `python -m tools.bench_motion`（压力模式，16 开关 + 4 进度条 + 6 页，65ms 重定向）：136 ticks / 28 retarget，median 16.00ms，p95 19.79ms，max 26.86ms，>25ms 1 次，停止后活动动画 0；`backdrop_builds=1`、`rail_material_builds=0`。
- `python -m tools.bench_liquid`：149 ticks / 11 retarget，median 15.94ms，p95 17.37ms，max 18.03ms，>25ms 0 次，停止后活动动画 0；首次软件渲染 1178.9ms（离屏无 GPU，含首次光学缓存构建）；backdrop / track / 左滑块 / 右滑块 / 按钮均为 1 次构建，选区 3 次。
- `python tools/bench_scroll.py`：40 步滚动 median 16.95ms，p95 21.56ms；滚动期间材质构建 4 次，停稳后 21 次。
- 以上为事件循环定时器间隔与抓图耗时，不等同于真实显示器的视口 FPS 或 GPU 呈现延迟。

## 尚未实测的边界

- 真实 Maya 2024（PySide2 / Qt5）与 Maya 2025（PySide6）宿主内的窗口嵌入、焦点、关闭销毁与截图。
- 真实物理 100 / 125 / 150% 显示器、跨屏 DPI 变化及 Linux X11 / Wayland 下的窗口遮罩、弹窗圆角与黑边。
- 万级长列表、树 / 表格大数据量滚动与快速切换页面的 p95 帧耗时；本轮未采集进程内存（RSS）数据。
- 树、表格、菜单、弹窗、Tooltip 的新样式只完成样式表选择器与既有回归，尚未逐项建立独立演示页、状态矩阵与可访问性说明；下一轮补齐。
- 真实字体缺失、超大字号与超长无空格文本下的省略 / Tooltip 行为。

---

# 1.6.1 主题收敛验证

- Windows Maya 2024 Qt5 与 Maya 2025 Qt6：各 85 项完整单测通过。
- 默认背景 16×16 纯色缓存逐像素验证；无装饰丝带、光斑或噪点。两种扁平主题卡片不构建材质纹理。
- 保留显式应用自有图像折射测试、原生下拉框区域裁切、缩放、微交互和减少动效。
- Workflow Studio 真实双 Qt 隔离工作台：3 套主题、单主窗口、日志折叠、草稿保存恢复、拖放和精确模型选择验证。未操作用户生产 Maya 窗口。

---

# 验证记录

## 1.1.0

### 独立 Qt 验证

基线为组织仓库初始提交 79016b1。Linux / Python 3.12 / PySide6 6.8.3，Qt offscreen；无生产 Maya 场景。

- 13 项单元与组件测试 × 3 轮全部通过（39 次）。包含重定向、隐藏与禁用停止、缩减动效、真实进度、开关键盘、折叠状态保留、通知关闭、重复导航、点击一次、动画预算与固定版本缓存的离线复用。
- 独立 demo 3 套主题 × 3 种尺寸，连续 3 轮通过。
- 通用 wheel 构建成功（没有绑定 PySide 或 Maya 到包必需依赖）。
- 预览：真实 Qt 截图及 80 帧录制动效，不是设计稿或模拟 UI。

### 性能基准

tools/bench_motion.py：780 × 650 窗口内 16 个开关、4 个进度条与 6 页导航，每 65ms 同时改变状态，16ms PreciseTimer 观察事件循环。总运行约 2.2 秒，停止后等待 300ms。以下是事件循环定时器间隔，而不是视口 FPS 或逐帧绘制耗时。

| 轮次 | 预算前 p95 | 12 动画预算后 p95 | 预算后 median | 预算后 >25ms |
| --- | ---: | ---: | ---: | ---: |
| 1 | 23.69ms | 16.76ms | 16.04ms | 0 |
| 2 | 26.16ms | 17.36ms | 16.03ms | 0 |
| 3 | 25.17ms | 16.76ms | 15.98ms | 1 |

所有轮次停止后活动动画数量为 0。超出动画预算的状态即时生效，不丢弃业务值或延迟真实进度。

### 边界

Windows Maya 真实窗口、生产项目加载、用户实际显卡/视口负载不使用以上数据代替实测。代码兼容目标为 PySide2/PySide6；CI 三平台配置独立验证。此记录不声称生产 Maya 场景已经验收。

### Windows / Maya 2024 actual PySide2 verification
- Runtime: installed Maya 2024 mayapy, Python 3.10.8, Qt 5.15.2 PySide2, offscreen. No production scene or Maya main-window interaction.
- 13 runtime/cache tests x 3 passes (3.945s / 4.032s / 3.959s). Initial test-harness compatibility corrections: Qt5 QEventLoop in place of unavailable QTest.qWait; rename the temporary Git fixture rather than deleting read-only object files on Windows.
- Standalone demo smoke: passed. Stress benchmark (same 20-control + navigation workload): p95 16.81 / 17.97 / 18.39 ms; max 21.05 / 20.50 / 20.27 ms; zero intervals above 25ms, zero animations left running after completion in all three runs.
- This is real installed PySide2, isolated from production Maya scenes. Full host UI integration remains a separate check.

## 1.2.0 Frost 视觉候选（未发布）

- 旧 1.1.0 的均匀轮廓线、侧栏选中竖线与切页细线移除。统一光场由程序生成，根节点缓存原图和低分辨率模糊图，面板按自身坐标采样。材质反射、磨砂颗粒与弱边缘只生成在面板静态纹理；不捕获桌面或 Maya 视口。
- 16 项 Linux Python 3.12 / PySide6 6.8.3 离屏测试连续 3 轮全部通过，含缓存复用、不同位置共享同一光场、主题/尺寸失效、隐藏释放、页面显现层收敛。独立 demo 三主题×三窗宽，三轮通过。
- 正常交互基准（每180ms 单个开关/进度变化，隔三次切页），16ms 事件循环定时器 p95 16.75 / 16.76 / 16.76ms，最大间隔 17.54 / 22.60 / 18.33ms，三轮 >25ms 均为 0；根光场及侧栏材质各生成一次，停止后活动动画为零。
- 极端同时更新 16 开关、4 进度条和切页（每65ms）三轮 p95 16.84 / 17.17 / 27.59ms，第三轮有抖动，不能宣称极端负载恒定60fps。预算6、过载即跳过全页显现。
- 视觉素材为真实 Qt 840×650、30fps、5.8秒无声 H.264 MP4 以及原生 PNG；不使用 GIF 调色板模拟。实际 Maya PySide2 1.2 版生产界面仍待验证，当前发布版保持 1.1.0。


### Windows / Maya 2024 verification for Frost v1.2.0
- Installed Maya 2024 mayapy Python 3.10.8 / Qt 5.15.2 PySide2, offscreen, no production scene. 16 tests x 3 rounds passed (5.075s / 5.048s / 5.192s); 3 themes x 3 window sizes demo passed all three rounds.
- Normal interaction workload p95 16.71 / 16.71 / 16.70 ms, max intervals 18.62 / 17.27 / 19.09 ms. Stress workload p95 18.21 ms, max 20.87 ms, zero intervals >25 ms, idle_running=0. Backdrop and rail material each built once during each run.
- These measurements are real installed PySide2 in a standalone offscreen test, not production scene or Maya viewport FPS.

## 1.3.0 Liquid optical preview
- Original Linux / Python 3.12 / PySide6 6.8.3 / NumPy 2.3.5 candidate: 22 tests x 3 passed; five themes x three sizes passed three rounds. See liquid-optics.md for original benchmark and capture details.
- Windows Maya 2024 mayapy Python 3.10.8 / PySide2 5.15.2.1 / NumPy 2.2.6: initial 22 tests and smoke passed, but cold demo benchmark intermittently crashed with native access violation at QImage wrapping a temporary bytes buffer (liquid_demo.py:48). Replaced both artwork and lens render with Qt-owned RGBA storage via writable bits; tested pixel independence after source mutation/deletion.
- Corrected revision: 23 tests x 3 = 69 passes (6.100s / 6.068s / 6.291s); five themes x three dimensions smoke passed three rounds. Ten independent cold processes rendered both dark/light artwork, 10/10 exit 0. Liquid benchmark p95 16.77 / 16.96 / 16.89 ms; max 17.39 / 19.37 / 20.75 ms; zero intervals >25ms and zero idle animations. Initial complete demo 623.7 / 637.9 / 660.9 ms. No repeated lens regeneration on 11 retargets (one backdrop, track, each switch endpoint and button; three segment endpoints).
- Scope: real installed Qt5 in standalone offscreen process, not production Maya main window, viewport or export scene. GitHub CI result pending. No runtime network access required.

## 1.4.0 动态导航与玻璃选择器
完整实测见 [导航验收](navigation.md)。Maya2024 Qt5 30项×3通过，Maya2025 Qt6 30项通过；ABC Qt5 194项×3与适配器通过，Qt6适配器与布局通过。330/544/760px导航基准p95 16.82/16.80/16.74ms，缓存7→7，零空闲动效。真实Maya主窗口/停靠及生产场景未验。

## 1.5.0 光学材质与微交互
详见 [微交互验收](interaction.md)。Qt5 36项×3，Qt6 36项；ABC Qt5 194项×3与Qt6适配及布局通过。实际ABC鼠标与按压3轮p95约16.9ms，缓存7→7，空闲动效0。真实主窗口与生产场景未验。
