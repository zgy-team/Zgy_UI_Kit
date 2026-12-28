# DaiQing UI Kit · 黛青山
**v1.0.0 | 面向 Maya / PySide 工具的独立设计系统**

源色：用户提供的「黛青山-cdr.xml」，50–950 共 11 档 RGB 色阶精确保留在 `daiqing_ui/resources/daiqing_palette.json`。兼容已有国风色板。

## 特性
- 深色黛青山、浅色黛青山与国风藏青。主题 ID 稳定，业务项目自行持久化 ID 或索引。
- 玻璃拟态卡片、轻量渐变、透明边框、统一状态语义、输入与按钮；不使用实时背景模糊或 GPU 捕获。
- 自适应左侧导航：宽屏图标+文字，中等窗口紧凑图标栏，极窄窗口页面菜单。保留页面实例与控件状态。
- Qt5/PySide2、Qt6/PySide6 适配，优先使用宿主已加载的 Qt 绑定；不自己创建 QApplication、不依赖 Maya、不改全局主题。

## 目录
```
daiqing_ui/
  qt.py                  # 宿主 Qt 绑定选择
  theme.py               # 主题 tokens、作用域样式、语义状态
  widgets.py             # SidebarPages、GlassCard、通用按钮与布局
  resources/             # 色板、QSS、SVG
demo.py                  # 独立演示（不启动 Maya）
pyproject.toml           # 可选 Python 包构建
```

## 接入
将 `daiqing_ui/` 完整放入业务项目可导入的目录。Maya 2024 已含 PySide2，无需安装额外 Qt，不要在 Maya 内混装另一套 Qt。独立 Python 环境可选择 `pip install .[qt6]` 后运行 `python demo.py`。

```python
from daiqing_ui.qt import QtWidgets
from daiqing_ui.theme import apply_theme
from daiqing_ui.widgets import SidebarPages, GlassCard

root = QtWidgets.QWidget()
layout = QtWidgets.QVBoxLayout(root)
pages = SidebarPages()
page = QtWidgets.QWidget()
page_layout = QtWidgets.QVBoxLayout(page)
card = GlassCard("任务")
card.content.addWidget(QtWidgets.QLabel("就绪"))
page_layout.addWidget(card)
pages.addTab(page, "总览", "overview")
layout.addWidget(pages)
apply_theme(root, "daiqing-dark")
```

`SidebarPages` 提供 `addTab(widget, name, icon)`、`setCurrentIndex`、`widget`、`tabText`、`currentIndex`、`currentChanged`。可选图标：overview、mesh、hair、csv、reference、queue、result。没有指定时使用默认图标。

`apply_theme(root, id)` 仅设置目标 root 的局部样式与调色板；不要对 QApplication 使用。主题索引 0/1/2 固定，未知值回退到深色。业务项目负责配置保存和业务 callbacks。ABC Hair Exporter V1.9.14 使用这一固定版本，随业务包携带相同目录，离线即可使用。
