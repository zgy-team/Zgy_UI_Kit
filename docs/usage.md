# 接入指南

Zgy UI Kit 是基于 PySide2 / PySide6 的独立 Qt 组件库，不依赖 Maya API。可以在已有 Qt 应用中嵌入，或者独立运行。

## 安装

- 常规 Python：先安装与自身 Python 版本兼容的 PySide2 或 PySide6；建议使用固定 Git tag，避免运行时执行 main。
- 嵌入式工具：在 [Release](https://github.com/zgy-team/Zgy_UI_Kit/releases) 获取独立 ZIP 和 SHA256 清单，按 [更新契约](release-contract.md) 校验后解压到独立版本目录，再重启宿主激活。
- 无 pip：下载仓库的 `tools/cache_install.py`，在宿主外执行。例如：

```bash
python tools/cache_install.py --cache ./ui-cache --version 1.12.1
```

本地缓存目录为 `ui-cache/v1.12.1`。新的版本使用独立路径；不要在同一个进程中热切换模块或混用 Qt 绑定。旧版本可离线回退。

```python
import sys
sys.path.insert(0, r"./ui-cache/v1.12.1")
import zgy_ui
```

## 在线更新（通用）

从已确认的发布版本复制标准库启动器 `zgy_ui/update.py`，使用 CLI 或 Python API 显式查询、下载、校验、启用及回退，适用于不同宿主。不要在运行中的 GUI 热更新或未经确认执行安装。完整步骤与宿主边界见 [通用更新器](generic-updater.md)。

## 组件与主题

| 组件 | 用途 |
| --- | --- |
| `SidebarPages` | 响应式侧栏与页面容器 |
| `GlassCard` / `GlassSurface` | 缓存玻璃分组与材质 |
| `MotionButton` / `button()` / `GlassCheckBox` | 轻量悬停、按下、选中和键盘交互 |
| `AnimatedSwitch` / `AnimatedProgressBar` | 开关、进度 |
| `CollapsiblePanel` / `ToastBar` | 折叠、局部通知 |
| `SearchField` | 搜索输入：放大镜、清除按钮、`Esc` 清空；不改变 `sizeHint` |
| `MotionSlider` | 水平 / 垂直滑块：视觉游标缓动，保留原生键盘、滚轮与拖动语义 |
| `EmptyState` | 空状态：图标、标题、说明与可选动作按钮，窄屏自动换行 |
| `Divider` | 1px 水平 / 垂直分割线 |
| `GlassSplitter` | 水平 / 垂直分割器：居中握把条、原生拖动语义与可选 `stack_below` 窄屏自动堆叠 |
| `FlowLayout` | 响应式流式换行布局：按钮栏、徽章与标签在窄屏下自动换行不裁切 |
| `ElidedLabel` | 单行省略文本：窄屏自动省略并仅在截断时提供完整 Tooltip |
| `CompactItemDelegate` | 高密度树/表格/列表轻量委托：缓存主题色、自动省略并提示完整单元格文本、保留原生行内编辑 |
| `StatusBadge` | 语义胶囊徽章（`neutral` / `info` / `success` / `warning` / `danger`） |
| `GlassMenu` | 原生右键 / 下拉菜单：主题继承、圆角窗口裁切、子菜单与勾选状态 |
| `GlassDialog` / `confirm_dialog` / `message_dialog` | 模态 / 非模态弹窗：继承主题与动效策略，保留 `Esc` / `Enter` 语义 |
| `attach_tooltip()` | 安全转义并支持自动换行的 Tooltip 辅助函数 |
| `tokens.TOKENS` / `metrics_for()` | 设计令牌快照：主题无关的字体、字号、间距、圆角、控件高度与动效 |
| `LiquidSurface` / `LiquidButton` / `LiquidSwitch` / `LiquidSegments` / `LiquidComboBox` | 可选光学折射控件 |
| `MotionValue` / `set_motion_scale()` | 可取消动画和窗口级缩减动效 |
| `set_quality_tier()` / `quality_tier()` / `performance_snapshot()` | 窗口级自适应性能降级（`auto` / `full` / `reduced` / `minimal`），零后台空转定时器 |

```python
from zgy_ui.qt import QtWidgets
from zgy_ui.theme import apply_theme
from zgy_ui.motion import set_motion_scale
from zgy_ui.widgets import SidebarPages, GlassCard, button

app = QtWidgets.QApplication.instance()
owns_app = app is None
if owns_app:
    app = QtWidgets.QApplication([])
window = QtWidgets.QWidget()
layout = QtWidgets.QVBoxLayout(window)
pages = SidebarPages()
card = GlassCard("导出任务")
card.content.addWidget(button("开始", lambda: print("开始导出"), "primary"))
pages.addTab(card, "总览", "overview")
layout.addWidget(pages)
apply_theme(window, "liquid-dark")
set_motion_scale(window, 1.0)
window.resize(760, 600)
window.show()
if owns_app:
    (getattr(app, "exec", None) or app.exec_)()
```

主题 ID：`daiqing-dark`、`heritage`（扁平）、`liquid-dark`（Liquid Glass）。默认纯色画布；旧昼主题 ID 及旧整数索引自动映射到对应深色主题。新主题选择器应按 ID 而非下拉索引传参。`set_motion_scale(window, 0.0)` 关闭自定义动效，`0.5` 减短动效，`1.0` 标准。仅作用于指定根窗口。

### 搜索框、滑块、空状态与分割器

```python
from zgy_ui.controls import SearchField, MotionSlider, EmptyState, Divider
from zgy_ui.widgets import GlassCard

card = GlassCard("过滤")
search = SearchField("搜索名称…")
search.setAccessibleName("搜索组件")
search.textEdited.connect(lambda text: print("过滤：", text))  # 用户输入或点击清除 / Esc 时触发
card.content.addWidget(search)

slider = MotionSlider()
slider.setRange(0, 100)
slider.setValue(68)
slider.setAccessibleName("采样密度")
slider.valueChanged.connect(lambda value: print("密度：", value))
card.content.addWidget(slider)
card.content.addWidget(Divider())

empty = EmptyState("没有匹配项", "换个关键词后重试。", "清空筛选", search.clear_text)
card.content.addWidget(empty)
```

`SearchField.clear_text()` 清空文本、发出 `textEdited("")` 并把焦点还给输入框；`readOnly` 或禁用时清除按钮隐藏。
`MotionSlider` 的 `value()`、`valueChanged`、`sliderPressed` / `sliderReleased` 沿用 `QSlider`；拖动期间视觉游标与原生值一致，程序化 `setValue()` 使用 155ms 缓动，隐藏、禁用或 `set_motion_scale(root, 0)` 时立即收敛。
`EmptyState` 通过 `setTitle()` / `setDescription()` / `setAction(text, callback)` 更新，空说明或空动作会自动隐藏对应区域。

### 树、表格、标签页、分割器、菜单与弹窗

原生 `QTabWidget`、`QTreeWidget`、`QTableWidget` 与 `QToolTip` 直接共享主题令牌样式；`GlassSplitter`、`ElidedLabel`（`zgy_ui.controls`）及 `GlassMenu`、`GlassDialog`、`confirm_dialog`、`message_dialog`、`attach_tooltip`（`zgy_ui.overlays`）的完整状态矩阵与最小调用示例见 [组件与状态手册](components.md)。

### 设计令牌与主题契约

- `zgy_ui.tokens` 定义 `TYPE`（字体角色与字号）、`SPACING`、`RADIUS`、`CONTROL`（控件高度、内边距、搜索区、命中目标）、`STATES`、`STATE_COLORS` 与 `MOTION`。
- `theme.stylesheet(theme_id)` 只替换颜色和图标占位符；同一版本下，三套主题的布局属性（字号、圆角、最小高度、内边距）完全一致，切换主题不改变布局。
- `tokens.metrics_for()` 返回当前令牌快照。调用方自定义 QSS 时应引用 `qss_values()` 或令牌常量，避免新增硬编码尺寸。
- 状态覆盖 normal、hover、pressed、focus、selected、disabled；交互控件显示状态由 `InteractionState` 驱动，不改变几何尺寸和命中区域。

## 宿主兼容

- Maya 2024：使用宿主提供的 PySide2；Maya 2025+：PySide6。不要在 Maya 创建第二个 QApplication 或执行独立事件循环。参考 [Maya 本地引导](../examples/maya_bootstrap.py)。
- 独立应用：选择一个兼容的 Qt 绑定。启动独立 QApplication，并仅由其所有者退出。Linux 的最小系统镜像可能缺少 Qt 所需的 libEGL/OpenGL、字体等运行库，须先安装系统依赖；更新 CLI 本身不需要 Qt 运行库。
- Blender 与其他 DCC：Blender 原生 `bpy` 面板不是 Qt 控件，不能直接嵌入 `QWidget`。请使用独立进程伴生窗口与 JSON-lines 协议桥接，参见 [Blender 宿主适配说明](blender-host.md) 与 [examples/blender_companion.py](../examples/blender_companion.py)。

## 开发与验证

```bash
python -m unittest discover -s tests -v
python smoke.py
python -m tools.bench_motion
python -m tools.bench_data 5000
python -m tools.bench_large_model 20000
python examples/blender_companion.py --demo-pipe
python -m tools.component_studio docs   # 重新生成真实 Qt 截图
```

设置 `QT_QPA_PLATFORM=offscreen` 可进行隔离测试。执行 `python demo.py` 或 `python liquid_demo.py` 查看独立演示。

- [架构边界与 API 契约](architecture.md) · [组件与状态手册](components.md) · [Blender 适配](blender-host.md)
- [光学原理](liquid-optics.md) · [微交互](interaction.md) · [导航](navigation.md) · [下拉边缘](popup-window.md)
- [滚动性能](scroll-material.md) · [切页验收](page-transition.md) · [组件精修](component-polish.md)
- [测试与性能](validation.md) · [发布契约](release-contract.md) · [协作规范](../AGENTS.md)

液态玻璃为应用自有纹理中的折射模拟；不采集桌面或宿主视口，不使用 Apple 原生渲染 API。NumPy 缺失时保留普通玻璃材质；主题和回退不影响业务状态。
