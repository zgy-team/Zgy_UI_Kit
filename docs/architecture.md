# 架构边界与公开 API 契约

Zgy UI Kit 保持 `zgy_ui` 作为唯一公开包入口，严禁混入任何具体 DCC 插件（如 ABC、Workflow Studio）的导出逻辑、业务模型或本地配置。

## 模块分层与依赖方向

依赖严格单向（下层不反向导入上层；无循环依赖；导入顶层 `zgy_ui` 不触发 PySide 加载）：

| 分层 | 模块 | 职责 |
| --- | --- | --- |
| **Core（Qt 兼容与生命周期）** | `_qt_binding.py`, `qt.py`, `performance.py` | 单 Qt 绑定检测（PySide2/PySide6，绝不混用 PyQt 或创建额外 `QApplication`）、窗口级自适应降级守卫 |
| **Tokens（主题与度量令牌）** | `tokens.py`, `theme.py`, `resources/` | 单一设计令牌源（字号/间距/圆角/高度/动效）、三套主题色板与局部根节点 `apply_theme()` |
| **Motion（动效与微交互）** | `motion.py`, `interaction.py` | 可取消/重定向 `MotionValue`、窗口级 `zgyMotionScale` 与并发预算、不改变命中区的悬停/按压状态 |
| **Materials（光学与缓存表面）** | `material.py`, `liquid.py` | 根画布缓存、滚动合并控制器、`GlassSurface`、可选 NumPy 光学折射 `render_lens` / `LensCache` 与液态控件 |
| **Components（通用控件）** | `widgets.py`, `components.py`, `controls.py`, `overlays.py` | 卡片/侧栏/按钮/复选框、开关/进度/折叠/通知、搜索/滑块/空状态/分割器/省略文本、菜单/弹窗/Tooltip |
| **Updates（独立更新通道）** | `update.py` | 纯标准库固定版本检查、SHA256 + AST 预检、原子缓存安装与离线回退 |

## API 1 兼容性契约（1.x 不可破坏）

已部署的外部工具与独立启动器（见 [release-contract.md](release-contract.md) 与 `zgy_ui/update.py` 中的 `REQUIRED` 清单）在激活前会对 ZIP 包执行静态 AST 检查，要求以下顶层路径与导出符号在全部 1.x 版本中保持存在且兼容：

- `zgy_ui/__init__.py`（顶层常量 `__version__`；导入不依赖 Qt；通过惰性 `__getattr__` 提供统一公开导出）
- `zgy_ui/qt.py`、`theme.py`、`widgets.py`、`material.py`、`liquid.py`、`components.py`、`interaction.py`、`motion.py`
- `zgy_ui/resources/daiqing_palette.json`、`glass.qss`、`check-dark.svg`、`check-light.svg`、`arrow-dark.svg`、`arrow-light.svg`（其中 `*-light.svg` 为 API 1 预检兼容保留，昼主题本身已移除）
- ZIP 内禁止文件与同名目录冲突（因此 1.x 内不建立与现有 `.py` 同名的 `tokens/`、`motion/`、`components/` 目录）

## API 2 目录规划（未来主版本）

若后续升级至不兼容的 **API 2（v2.0.0）** 并发布新的更新器清单 schema，将按领域拆分为清晰子包：

```text
zgy_ui/
  core/        # qt binding, lifecycle, performance guard
  tokens/      # metrics, theme palettes, qss renderer
  materials/   # frosted backdrop, liquid optics, scroll coalescing
  motion/      # MotionValue, budget, InteractionState
  components/  # buttons, inputs, data, navigation, overlays
  resources/   # svg, palette json, qss template
  updates/     # standalone stdlib release updater
```

在 1.x 周期内继续以清晰的单文件模块边界演进，并通过 `zgy_ui` 统一公开入口与 [release-contract.md](release-contract.md) 保障所有现有调用方零破坏升级。
