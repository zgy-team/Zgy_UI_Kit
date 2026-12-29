# 架构边界与跨平台设计系统契约

Zgy UI Kit 的核心架构原则是：**一套设计系统，两套原生渲染实现（One Design System, Two Native Renderers）**。严禁混入任何具体 DCC 插件（如 ABC、Workflow Studio）的导出逻辑、工作流编译、执行引擎、DCC 通信或本地配置。

```text
design-tokens/
  tokens.json             # 单一权威源：颜色、字体、字号、间距、圆角、控件高度、z-index、动效、主题别名
  icons/*.svg             # 27 个 16×16 几何 SVG 图标源
  sync_tokens.py          # 纯标准库同步生成器（支持 --check 漂移校验）
     │
     ├──► zgy_ui/resources/design_tokens.json   # Python/PySide 独立包内置令牌（零运行时外部依赖）
     │        └── zgy_ui/ (PySide2 / PySide6)   # Maya 与传统 Python 桌面工具渲染实现（保留 API 1）
     │
     └──► web/packages/tokens/                  # @zgy-ui/tokens（TS 类型、作用域 CSS 变量、图标表）
              └── web/packages/vue/             # @zgy-ui/vue（Vue 3 + TS 组件库与 ./graph 视觉原语）
                      └── web/apps/demo/        # @zgy-ui/demo（独立 Web/Tauri 交互演示站）
```

## 分层与依赖规则

- **Token 单向同步**：修改颜色、圆角、间距、字体、动效或图标时，只改 `design-tokens/`，随后运行 `python design-tokens/sync_tokens.py`，并由 CI 执行 `--check`。
- **零全局样式污染**：Python 端禁止 `QApplication` 全局 QSS；Web 端全部 CSS 变量与基础规则严格限定在 `.zgy-root` / `[data-zgy-theme]` / `[data-zgy-portal]` 作用域内，绝不污染宿主 `:root` 或 `body`。
- **两套原生渲染实现彼此独立**：独立桌面软件（Vue + Tauri）不依赖 Python/PySide；Python/PySide 发行包（`zgy_ui/`）不依赖 Node/Web，仍可按单目录 ZIP 独立发布。
- **材质与性能预算**：仅 `liquid-dark`（兼容别名 `frosted-dark`）启用磨砂玻璃/光学层次，其余主题（`daiqing-dark`、`heritage`）为克制扁平设计。Web 端 `backdrop-filter` 严格限定于卡片/侧栏/工具栏/弹层，高密度列表行禁止逐行模糊；交互动效优先 `transform`/`opacity` 并完整支持 `reduced`/`minimal` 画质档与 `prefers-reduced-motion`。
- **节点编辑器视觉边界**：`@zgy-ui/vue/graph` 仅提供节点、端口、连线、面包屑、命令搜索等纯视觉与交互原语；图编译、模块封装、DCC 通信与执行逻辑完全留在宿主应用内。

## Python `zgy_ui` 模块分层

依赖严格单向（下层不反向导入上层；无循环依赖；导入顶层 `zgy_ui` 不触发 PySide 加载）：

| 分层 | 模块 | 职责 |
| --- | --- | --- |
| **Core（Qt 兼容与生命周期）** | `_qt_binding.py`, `qt.py`, `performance.py` | 单 Qt 绑定检测（PySide2/PySide6，绝不混用 PyQt 或创建额外 `QApplication`）、窗口级自适应降级守卫 |
| **Tokens（主题与度量令牌）** | `tokens.py`, `theme.py`, `resources/` | 读取内置 `design_tokens.json`（由 `design-tokens/` 同步生成）、三套主题色板与局部根节点 `apply_theme()` |
| **Motion（动效与微交互）** | `motion.py`, `interaction.py` | 可取消/重定向 `MotionValue`、窗口级 `zgyMotionScale` 与并发预算、不改变命中区的悬停/按压状态 |
| **Materials（光学与缓存表面）** | `material.py`, `liquid.py` | 根画布缓存、滚动合并控制器、`GlassSurface`、可选 NumPy 光学折射 `render_lens` / `LensCache` 与液态控件 |
| **Components（通用控件）** | `widgets.py`, `components.py`, `controls.py`, `overlays.py` | 卡片/侧栏/按钮/复选框、开关/进度/折叠/通知、搜索/滑块/空状态/分割器/省略文本、菜单/弹窗/Tooltip |
| **Updates（独立更新通道）** | `update.py` | 纯标准库固定版本检查、SHA256 + AST 预检、原子缓存安装与离线回退 |

## API 1 兼容性契约（Python 1.x 不可破坏）

已部署的外部工具与独立启动器（见 [release-contract.md](release-contract.md) 与 `zgy_ui/update.py` 中的 `REQUIRED` 清单）在激活前会对 ZIP 包执行静态 AST 检查，要求以下顶层路径与导出符号在全部 1.x 版本中保持存在且兼容：

- `zgy_ui/__init__.py`（顶层常量 `__version__`；导入不依赖 Qt；通过惰性 `__getattr__` 提供统一公开导出）
- `zgy_ui/qt.py`、`theme.py`、`widgets.py`、`material.py`、`liquid.py`、`components.py`、`interaction.py`、`motion.py`
- `zgy_ui/resources/design_tokens.json`、`daiqing_palette.json`、`glass.qss`、`check-dark.svg`、`check-light.svg`、`arrow-dark.svg`、`arrow-light.svg`
- ZIP 内禁止文件与同名目录冲突（因此 1.x 内不建立与现有 `.py` 同名的 `tokens/`、`motion/`、`components/` 目录）
