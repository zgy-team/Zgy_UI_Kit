# 接入指南

Zgy UI Kit 是基于 PySide2 / PySide6 的独立 Qt 组件库，不依赖 Maya API。可以在已有 Qt 应用中嵌入，或者独立运行。

## 安装

- 常规 Python：先安装与自身 Python 版本兼容的 PySide2 或 PySide6；建议使用固定 Git tag，避免运行时执行 main。
- 嵌入式工具：在 [Release](https://github.com/zgy-team/Zgy_UI_Kit/releases) 获取独立 ZIP 和 SHA256 清单，按 [更新契约](release-contract.md) 校验后解压到独立版本目录，再重启宿主激活。
- 无 pip：下载仓库的 `tools/cache_install.py`，在宿主外执行。例如：

```bash
python tools/cache_install.py --cache ./ui-cache --version 1.6.1
```

本地缓存目录为 `ui-cache/v1.6.1`。新的版本使用独立路径；不要在同一个进程中热切换模块或混用 Qt 绑定。旧版本可离线回退。

```python
import sys
sys.path.insert(0, r"./ui-cache/v1.6.1")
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
| `LiquidSurface` / `LiquidButton` / `LiquidSwitch` / `LiquidSegments` / `LiquidComboBox` | 可选光学折射控件 |
| `MotionValue` / `set_motion_scale()` | 可取消动画和窗口级缩减动效 |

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

## 宿主兼容

- Maya 2024：使用宿主提供的 PySide2；Maya 2025+：PySide6。不要在 Maya 创建第二个 QApplication 或执行独立事件循环。参考 [Maya 本地引导](../examples/maya_bootstrap.py)。
- 独立应用：选择一个兼容的 Qt 绑定。启动独立 QApplication，并仅由其所有者退出。Linux 的最小系统镜像可能缺少 Qt 所需的 libEGL/OpenGL、字体等运行库，须先安装系统依赖；更新 CLI 本身不需要 Qt 运行库。
- Blender 与其他 DCC：若宿主具备兼容 PySide 及事件循环，可在经验证的独立 Qt 窗口使用。Blender 的 bpy 原生面板不是 Qt 控件，不能直接替换；后续提供适配示例。

## 开发与验证

```bash
python -m unittest discover -s tests -v
python smoke.py
python -m tools.bench_motion
```

设置 `QT_QPA_PLATFORM=offscreen` 可进行隔离测试。执行 `python demo.py` 或 `python liquid_demo.py` 查看独立演示。

- [光学原理](liquid-optics.md) · [微交互](interaction.md) · [导航](navigation.md) · [下拉边缘](popup-window.md)
- [滚动性能](scroll-material.md) · [切页验收](page-transition.md) · [组件精修](component-polish.md)
- [测试与性能](validation.md) · [发布契约](release-contract.md) · [协作规范](../AGENTS.md)

液态玻璃为应用自有纹理中的折射模拟；不采集桌面或宿主视口，不使用 Apple 原生渲染 API。NumPy 缺失时保留普通玻璃材质；主题和回退不影响业务状态。
