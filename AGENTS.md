# Zgy UI Kit 开发协作指南

## 定位
跨平台通用设计系统（**一套视觉语言，两套原生渲染实现**）：共享 `design-tokens/` 权威设计令牌与 SVG 图标，同时提供独立的 **Vue 3 + TypeScript Web 组件库**（`web/packages/tokens`、`web/packages/vue`、`web/apps/demo`，优先服务 Tauri 等独立桌面软件）与 **Python / PySide 组件库**（`zgy_ui`，保留 API 1，兼容 Maya 与传统 Python 工具）。不承担任何 Maya 工具或 Workflow Studio 的导出、工作流编译、数据写入、DCC 通信或业务逻辑。保留 `zgy_ui` 公共导入路径，禁止把 Maya / 某个插件的模型和配置写入通用组件。

## 多平台与多设备
- Python 端兼容 Windows 与 Linux、Qt5/PySide2 与 Qt6/PySide6；优先宿主已选择的绑定，不创建额外 QApplication。
- Web 端独立于 Python / PySide，使用作用域 CSS（`.zgy-root` / `[data-zgy-theme]` / `[data-zgy-portal]`），禁止污染宿主 `:root` 或 `body`。
- 路径使用 `pathlib`，资源随包发布。不得把特定工作盘、用户名、令牌或本地配置写入源码。
- 多设备开发从 `main` 最新提交开始，保留协作者改动；禁止 force-push；功能提交及版本号、CHANGELOG 同步。
- 公开 GitHub Release 通过固定版本和 SHA256 清单同时提供 Python 组件 ZIP（`zgy_ui-X.Y.Z.zip` + `zgy-ui-manifest.json`）与 Web 发布包（`zgy-ui-tokens-X.Y.Z.tgz` + `zgy-ui-vue-X.Y.Z.tgz` + `zgy-ui-web-manifest.json`）；禁止运行时自动联网执行、覆盖正式资产或写入令牌。发布契约见 `docs/release-contract.md`。

## UI 与动效
- 主题与状态色来自 `design-tokens/tokens.json`（修改后运行 `python design-tokens/sync_tokens.py` 并通过 `--check`），局部根节点样式，禁止 `QApplication` 全局 QSS 与 Web 全局 CSS 污染。
- 逻辑状态和视觉状态分离。鼠标、键盘、禁用与焦点行为保持原生语义。
- 动效克制、可取消、重定向、隐藏后停止、缩减动效为零时立即生效；Python 每窗口预算最多 6 个自定义动画；Web 优先 `transform` / `opacity`，限制 `backdrop-filter`（禁止列表行逐行模糊）。
- Liquid 材质用应用提供的纹理，只在场景纹理/尺寸/主题更新时计算光学缓存；禁止逐帧全窗口 capture/refract。
- 玻璃光场只在主题和尺寸变化时更新，面板纹理必须缓存并在隐藏时释放。禁止在每帧调用全窗 `setStyleSheet`、刷新整个 Maya、实时模糊、全窗截图或忙等。
- 用统一布局和可访问控件；目录/配色/theme ID 维持兼容。新增可复用组件要有 demo 和测试。
- 运行 tests、smoke、benchmark；真实 Maya / Tauri / 物理多屏没有执行不可声称通过。报告具体平台、版本、测试次数及不通过项。
- README 面向普通用户；详细工程验证放 `docs/validation.md`；功能变更更新 CHANGELOG。

## 发版标准流程（完整链路）
每次完成实质迭代并准备发版时，默认按以下 6 步完整执行（不要跳过双端发布包上传与回校验）：
1. **同步令牌与升版**：如改动令牌则运行 `python design-tokens/sync_tokens.py` 与 `--check`；同步更新版本号（`zgy_ui/__init__.py`、`pyproject.toml`、`design-tokens/tokens.json`、`web/**/package.json`、`examples/tauri-starter/**`、版本断言测试、`README.md`、`CHANGELOG.md`、`docs/validation.md`）。
2. **全量顺序验证**：先运行 Web（`pnpm --dir web build && check:budgets && check:pack && typecheck && test && bench && e2e`），再顺序运行 Python（`unittest`、`smoke.py`、`zgy_ui/update.py host`），避免并发磁盘争用导致 Windows `os.rename` 瞬时抖动。
3. **提交与推送**：`git commit` 并推送 `origin/main`（禁止 force-push）。
4. **打附注 Tag 并推送**：`git tag -a vX.Y.Z -m "Zgy UI Kit vX.Y.Z"` → `git push origin vX.Y.Z`。
5. **构建并发布正式 GitHub Release（Python + Web 双端发布包）**：按 `docs/release-contract.md` 同时执行：
   - Python 包：`python tools/build_release.py --ref vX.Y.Z --output <临时目录>` 生成 `zgy_ui-X.Y.Z.zip` 与 `zgy-ui-manifest.json`。
   - Web 包：`pnpm --dir web pack:release -- --ref vX.Y.Z --output <临时目录>` 生成 `zgy-ui-tokens-X.Y.Z.tgz`、`zgy-ui-vue-X.Y.Z.tgz` 与 `zgy-ui-web-manifest.json`。
   - 通过 `gh release create vX.Y.Z --latest` 一并上传全部 5 个正式资产（附验证结果与未实测边界）。
6. **发布后回校验与清理**：`gh release download vX.Y.Z` 逐一校验 **Python**（`zgy_ui-X.Y.Z.zip` 对照 `zgy-ui-manifest.json`）与 **Web**（`zgy-ui-tokens-X.Y.Z.tgz`、`zgy-ui-vue-X.Y.Z.tgz` 对照 `zgy-ui-web-manifest.json`）全部资产的字节大小与小写 `SHA256` 完全一致，清理临时目录并确认工作区干净。
