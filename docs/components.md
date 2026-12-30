# 组件与状态手册

> 本文档覆盖 **Python / PySide（`zgy_ui`）** 组件；**Web / Vue 3 + Tauri（`@zgy-ui/vue`）** 的 5 套主题、47 个组件与 9 个节点画布原语请见 [Web 组件库指南](web-guide.md)。

Zgy UI Kit 所有通用组件均基于原生 PySide2 / PySide6 控件构建，保留宿主原有的焦点、键盘、禁用与辅助功能语义；主题只改变颜色与材质，不改变布局尺寸或命中区域。

## 状态覆盖矩阵

| 组件 | normal | hover | pressed | focus | selected / checked | disabled |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| `MotionButton` / `button()` / `LiquidButton` | ✓ | ✓ | ✓ | ✓ | ✓（checkable） | ✓ |
| `QLineEdit` / `QSpinBox` / `QDoubleSpinBox` / `SearchField` | ✓ | ✓ | ✓（微调按钮） | ✓ | ✓（文本选区） | ✓（含 read-only） |
| `LiquidComboBox` / `QComboBox` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `MotionSlider` | ✓ | ✓ | ✓ | ✓ | — | ✓ |
| `GlassCheckBox` / `QRadioButton` / `AnimatedSwitch` / `LiquidSwitch` | ✓ | ✓ | ✓ | ✓ | ✓（含三态） | ✓ |
| `SidebarPages` / `LiquidSegments` / `QTabWidget` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `GlassCard` / `GlassSurface` / `CollapsiblePanel` / `QGroupBox` | ✓ | ✓（折叠头） | ✓（折叠头） | ✓（折叠头） | ✓（展开态） | ✓ |
| `QListWidget` / `QTreeWidget` / `QTableWidget` / `CompactItemDelegate` | ✓ | ✓ | ✓（表头） | ✓ | ✓（含非活动选中） | ✓ |
| `GlassSplitter` / `QSplitter` | ✓ | ✓ | ✓ | — | — | ✓ |
| `GlassMenu` / `QMenu` | ✓ | ✓ | ✓ | ✓（键盘） | ✓（可勾选） | ✓ |
| `GlassDialog` / `confirm_dialog` / `message_dialog` | ✓ | ✓（按钮） | ✓（按钮） | ✓（Esc/Enter） | — | ✓ |
| `QToolTip` / `attach_tooltip` / `ElidedLabel` / `StatusBadge` / `QStatusBar` | ✓ | ✓（触发） | — | — | — | ✓ |
| `AnimatedProgressBar` / `ToastBar` / `EmptyState` / `Divider` | ✓ | ✓（动作按钮） | ✓（动作按钮） | ✓（动作按钮） | — | ✓ |

## 最小调用示例

### 标签页、分割器、树与表格

```python
from zgy_ui.qt import QtCore as c, QtWidgets as w
from zgy_ui.theme import apply_theme
from zgy_ui.controls import GlassSplitter, ElidedLabel

app = w.QApplication.instance() or w.QApplication([])
root = w.QWidget()
layout = w.QVBoxLayout(root)

path_label = ElidedLabel("T:/studio/projects/hero/caches/shot_042_v018.abc", c.Qt.ElideMiddle, "muted")
layout.addWidget(path_label)

tabs = w.QTabWidget()
splitter = GlassSplitter(c.Qt.Horizontal)

tree = w.QTreeWidget()
tree.setHeaderLabels(["层级"])
group = w.QTreeWidgetItem(tree, ["角色"])
w.QTreeWidgetItem(group, ["hero_rig"])
group.setExpanded(True)

table = w.QTableWidget(2, 2)
table.setHorizontalHeaderLabels(["名称", "状态"])
table.setAlternatingRowColors(True)
table.setSelectionBehavior(w.QAbstractItemView.SelectRows)
table.verticalHeader().setVisible(False)
table.setItem(0, 0, w.QTableWidgetItem("hero_rig"))
table.setItem(0, 1, w.QTableWidgetItem("就绪"))
table.setItem(1, 0, w.QTableWidgetItem("groom_curves"))
table.setItem(1, 1, w.QTableWidgetItem("就绪"))
table.setSortingEnabled(True)

splitter.addWidget(tree)
splitter.addWidget(table)
splitter.setSizes([200, 420])
tabs.addTab(splitter, "数据视图")
layout.addWidget(tabs, 1)

apply_theme(root, "liquid-dark")
root.resize(680, 420)
root.show()
```

- `GlassSplitter` 保持原生拖动与折叠语义，手柄居中绘制克制的握把条，悬停/按压不改变命中区域；传入 `stack_below=460` 可在窄屏停靠面板下自动切换为垂直堆叠。
- `FlowLayout` 用于窄屏易溢出的多按钮或徽章行，按容器宽度自动换行且不创建定时器。
- `ElidedLabel` 在窄容器内按 `ElideRight` / `ElideMiddle` / `ElideLeft` 自动省略，仅在文本确实被截断时把完整文本写入 `toolTip`，不覆盖调用方显式设置的提示。
- 高密度万级表格/树可调用 `view.setItemDelegate(CompactItemDelegate(view))` 跳过逐单元格 QSS 伪状态求值，保留原生行内编辑、图标、前景色、禁用态，并在单元格文本省略时自动显示完整 Tooltip。

### 菜单、弹窗与 Tooltip

```python
from zgy_ui.qt import QtCore as c, QtWidgets as w
from zgy_ui.theme import apply_theme
from zgy_ui.widgets import button
from zgy_ui.overlays import GlassMenu, confirm_dialog, attach_tooltip

app = w.QApplication.instance() or w.QApplication([])
root = w.QWidget()
layout = w.QHBoxLayout(root)

menu_btn = button("操作菜单", lambda: None, "accentOutline")
attach_tooltip(menu_btn, "自动继承父窗口主题并在 Windows 下裁切圆角，不设置全局 QSS。")

def open_menu():
    menu = GlassMenu(menu_btn)
    menu.addAction("刷新")
    pin = menu.addAction("固定到侧栏")
    pin.setCheckable(True)
    pin.setChecked(True)
    menu.addSeparator()
    sub = menu.addGlassMenu("更多")
    sub.addAction("同步主题")
    locked = menu.addAction("只读项")
    locked.setEnabled(False)
    (getattr(menu, "exec", None) or menu.exec_)(menu_btn.mapToGlobal(c.QPoint(0, menu_btn.height() + 4)))

menu_btn.clicked.disconnect()
menu_btn.clicked.connect(open_menu)

def open_confirm():
    dlg = confirm_dialog(root, "确认重置？", "按 Esc 取消，按 Enter 确认。")
    accepted = (getattr(dlg, "exec", None) or dlg.exec_)() == w.QDialog.Accepted
    print("confirmed:", accepted)

layout.addWidget(menu_btn)
layout.addWidget(button("确认弹窗", open_confirm, "primary"))
apply_theme(root, "liquid-dark")
root.show()
```

- `GlassMenu` 从父控件继承当前主题并设置圆角原生窗口遮罩（避免 Windows 圆角外矩形黑角）；通过 `addGlassMenu()` 创建的子菜单同样自动继承主题。
- `GlassDialog`、`confirm_dialog()`、`message_dialog()` 自动继承父窗口的主题与 `zgyMotionScale` 策略，保留原生 `Esc` 取消与默认按钮 `Enter` 确认，隐藏或关闭时立即收敛所有内部 `MotionValue` 动效，不留残留定时器。
- `attach_tooltip()` 对长纯文本自动 HTML 转义并启用 `<qt>` 换行，避免超长单行提示撑出屏幕。

## 键盘与可访问性要点

- **不改变命中区域**：悬停与按压仅作用于视觉渲染，所有原生点击、拖动、双击、右键菜单语义保持不变。
- **焦点清晰**：键盘 `Tab` 聚焦显示明显焦点描边；禁用控件不响应交互且停止自定义动效。
- **滚动与窄屏**：`SidebarPages` 在 `< 418px` 自动切换顶部紧凑标签栏；`EmptyState` 与 `GlassDialog` 标题/说明自动换行；`ElidedLabel` 在超长无空格路径下保持零水平溢出。
