# -*- coding: utf-8 -*-
"""Zgy UI Kit interactive gallery. Runs standalone, no Maya environment."""
from pathlib import Path
from zgy_ui.qt import QtCore as c, QtGui as g, QtWidgets as w
from zgy_ui import __version__
from zgy_ui.theme import THEME_IDS, THEMES, apply_theme
from zgy_ui.motion import set_motion_scale
from zgy_ui.liquid import LiquidComboBox
from zgy_ui.controls import SearchField, MotionSlider, EmptyState, Divider
from zgy_ui.widgets import SidebarPages, GlassCard, GlassCheckBox, label, button, row, scroll_page
from zgy_ui.components import AnimatedSwitch, AnimatedProgressBar, CollapsiblePanel, ToastBar


class ResponsiveHeader(w.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.groups = w.QBoxLayout(w.QBoxLayout.LeftToRight, self)
        self.groups.setContentsMargins(0, 0, 0, 0)
        self.groups.setSpacing(10)
        self.setSizePolicy(w.QSizePolicy.Ignored, w.QSizePolicy.Preferred)

    def minimumSizeHint(self):
        return c.QSize(0, 48 if self.groups.direction() == w.QBoxLayout.LeftToRight else 74)

    def resizeEvent(self, event):
        direction = w.QBoxLayout.TopToBottom if event.size().width() < 560 else w.QBoxLayout.LeftToRight
        if direction != self.groups.direction():
            self.groups.setDirection(direction)
            self.updateGeometry()
        super().resizeEvent(event)


def _page_heading(layout, title, subtitle, kicker=None):
    heading = w.QHBoxLayout()
    heading.setSpacing(10)
    text = w.QVBoxLayout()
    text.setSpacing(1)
    text.addWidget(label(title, "title", False))
    text.addWidget(label(subtitle, "muted"))
    heading.addLayout(text, 1)
    if kicker:
        heading.addWidget(label(kicker, "kicker", False), 0, c.Qt.AlignVCenter)
    layout.addLayout(heading)


def build_demo():
    root = w.QWidget()
    root.setWindowTitle("Zgy UI Kit {} · 组件工作台".format(__version__))
    root.resize(880, 680)
    layout = w.QVBoxLayout(root)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(14)

    header = ResponsiveHeader()
    brand = w.QWidget()
    brand.setSizePolicy(w.QSizePolicy.Expanding, w.QSizePolicy.Preferred)
    brand_layout = w.QHBoxLayout(brand)
    brand_layout.setContentsMargins(0, 0, 0, 0)
    brand_layout.setSpacing(10)
    settings = w.QWidget()
    settings_layout = w.QHBoxLayout(settings)
    settings_layout.setContentsMargins(0, 0, 0, 0)
    settings_layout.setSpacing(10)
    emblem = w.QLabel()
    emblem.setFixedSize(45, 45)
    path = Path(__file__).resolve().parent / "docs" / "logo.svg"
    icon = g.QIcon(str(path)) if path.is_file() else root.windowIcon()
    root.setWindowIcon(icon)
    emblem.setPixmap(icon.pixmap(45, 45))
    brand_layout.addWidget(emblem)
    identity = w.QVBoxLayout()
    identity.setSpacing(0)
    identity.addWidget(label("Zgy UI Kit", "title", False))
    identity.addWidget(label("INTERFACE STUDIO  ·  组件工作台", "kicker", False))
    brand_layout.addLayout(identity, 1)
    header.groups.addWidget(brand, 1)

    theme = LiquidComboBox()
    theme.setMinimumWidth(128)
    theme.setAccessibleName("界面主题")
    for identifier in THEME_IDS:
        theme.addItem(THEMES[identifier]["label"])
    settings_layout.addStretch(1)
    settings_layout.addWidget(theme, 0, c.Qt.AlignVCenter)
    reduce = AnimatedSwitch("动效")
    reduce.setChecked(True)
    reduce.setToolTip("关闭后所有自定义动效立即完成")
    reduce.toggled.connect(lambda checked: set_motion_scale(root, 1 if checked else 0))
    settings_layout.addWidget(reduce, 0, c.Qt.AlignVCenter)
    header.groups.addWidget(settings)
    layout.addWidget(header)

    nav = SidebarPages()
    layout.addWidget(nav, 1)
    toast = ToastBar()

    # --- overview -----------------------------------------------------------
    page, col = scroll_page()
    _page_heading(col, "组件总览", "材质、状态与交互反馈", "VERSION  {}".format(__version__))
    overview = GlassCard("基础控件")
    overview.content.addWidget(label("输出路径", "fieldLabel", False))
    field = w.QLineEdit("D:/project/cache/shot_001.abc")
    overview.content.addWidget(field)
    overview.content.addWidget(Divider())
    switch = AnimatedSwitch("后台任务")
    switch.setChecked(True)
    overview.content.addWidget(switch)
    progress = AnimatedProgressBar()
    progress.setRange(0, 100)
    progress.setValue(42)
    progress.setTextVisible(False)
    caption = label("42%", "heading", False)
    row(overview.content, label("任务进度", "fieldLabel", False), caption).setStretch(0, 1)
    caption.setAlignment(c.Qt.AlignRight | c.Qt.AlignVCenter)
    progress.valueChanged.connect(lambda n: caption.setText("{}%".format(n)))
    overview.content.addWidget(progress)

    def advance():
        progress.setValue(min(100, progress.value() + 19))
        toast.show_message("进度已更新", tone="success")

    def reset():
        progress.setValue(0)
        toast.show_message("进度已重置", tone="info")

    actions = row(overview.content, button("更新进度", advance, "primary"), button("重置", reset, "accentOutline"))
    actions.addStretch(1)
    col.addWidget(overview)
    sub = w.QWidget()
    v = w.QVBoxLayout(sub)
    v.setContentsMargins(0, 0, 0, 0)
    v.addWidget(label("收起后保留输入，展开时恢复配置。", "muted"))
    v.addWidget(w.QLineEdit("可编辑的配置"))
    col.addWidget(CollapsiblePanel("高级设置", sub, expanded=True))
    col.addWidget(toast)
    col.addStretch(1)
    nav.addTab(page, "总览", "overview")

    # --- form inputs --------------------------------------------------------
    page, col = scroll_page()
    _page_heading(col, "表单与输入", "原生键盘语义、清晰焦点与克制动效", "FORM CONTROLS")
    form = GlassCard("输入与选择")
    form.content.addWidget(label("快速搜索", "fieldLabel", False))
    query_field = SearchField("输入组件名，例如 slider…")
    form.content.addWidget(query_field)
    spin = w.QSpinBox()
    spin.setRange(1, 256)
    spin.setValue(64)
    spin.setAccessibleName("采样数")
    combo = LiquidComboBox()
    combo.addItems(["平衡", "最高质量", "最快速度"])
    pair = w.QHBoxLayout()
    pair.setSpacing(12)
    left = w.QVBoxLayout(); left.setSpacing(4)
    left.addWidget(label("采样数", "fieldLabel", False)); left.addWidget(spin)
    right = w.QVBoxLayout(); right.setSpacing(4)
    right.addWidget(label("传输预设", "fieldLabel", False)); right.addWidget(combo)
    pair.addLayout(left, 1); pair.addLayout(right, 2)
    form.content.addLayout(pair)
    form.content.addWidget(Divider())
    density_caption = label("68%", "heading", False)
    density_caption.setAlignment(c.Qt.AlignRight | c.Qt.AlignVCenter)
    row(form.content, label("采样密度", "fieldLabel", False), density_caption).setStretch(0, 1)
    slider = MotionSlider()
    slider.setRange(0, 100)
    slider.setValue(68)
    slider.setAccessibleName("采样密度")
    slider.valueChanged.connect(lambda n: density_caption.setText("{}%".format(n)))
    form.content.addWidget(slider)
    scale_row = w.QHBoxLayout()
    scale_row.addWidget(label("0", "caption", False))
    scale_row.addStretch(1)
    scale_row.addWidget(label("100", "caption", False))
    form.content.addLayout(scale_row)
    options = w.QHBoxLayout()
    options.setSpacing(12)
    for name, checked in (("保留配置", True), ("精确网格", False)):
        check = GlassCheckBox(name)
        check.setChecked(checked)
        options.addWidget(check)
    options.addStretch(1)
    form.content.addLayout(options)

    def reset_form():
        query_field.clear()
        spin.setValue(64)
        slider.setValue(68)
        combo.setCurrentIndex(0)
        toast.show_message("表单已恢复默认值", tone="info")

    form.content.addWidget(Divider())
    form_actions = row(form.content, button("恢复默认", reset_form, "accentOutline"))
    form_actions.addStretch(1)
    col.addWidget(form)
    col.addWidget(label("滑块支持方向键、PageUp/PageDown 与拖动；点击滑轨沿用 Qt 原生步进。", "muted"))
    col.addStretch(1)
    nav.addTab(page, "表单", "mesh")

    # --- data list with live empty state -----------------------------------
    page, col = scroll_page()
    _page_heading(col, "数据与空状态", "输入即筛选；无结果时展示可恢复的空状态", "COLLECTIONS")
    data_card = GlassCard("组件目录")
    filter_field = SearchField("搜索组件名称…")
    filter_field.setAccessibleName("筛选组件")
    data_card.content.addWidget(filter_field)
    data_card.content.addWidget(label("点击列表项可选中；清空搜索恢复全部组件。", "muted"))
    listing = w.QListWidget()
    listing.setAccessibleName("组件列表")
    listing.setMinimumHeight(190)
    for name in ("GlassCard", "SearchField", "MotionSlider", "EmptyState", "Divider",
                 "LiquidComboBox", "AnimatedSwitch", "AnimatedProgressBar", "CollapsiblePanel", "ToastBar"):
        listing.addItem(name)
    data_card.content.addWidget(listing)
    empty = EmptyState("没有匹配的组件", "换个关键词，或清空筛选查看全部组件。", "清空筛选",
                       lambda: (filter_field.clear(), filter_field.setFocus(c.Qt.OtherFocusReason)))
    empty.setVisible(False)
    data_card.content.addWidget(empty)

    def apply_filter(text):
        needle = (text or "").strip().lower()
        shown = 0
        for index in range(listing.count()):
            item = listing.item(index)
            hidden = bool(needle) and needle not in item.text().lower()
            item.setHidden(hidden)
            shown += 0 if hidden else 1
        listing.setVisible(shown > 0)
        empty.setVisible(shown == 0)

    filter_field.textChanged.connect(apply_filter)
    col.addWidget(data_card)
    col.addStretch(1)
    nav.addTab(page, "数据", "csv")

    # --- task queue ---------------------------------------------------------
    page, col = scroll_page()
    _page_heading(col, "队列与反馈", "禁用、选中与通知状态的静态展示", "STATES")
    states = GlassCard("任务状态")
    states.content.addWidget(label("按钮状态", "fieldLabel", False))
    disabled_button = button("已禁用", lambda: None, "primary")
    disabled_button.setEnabled(False)
    state_row = row(states.content, button("主要操作", lambda: None, "primary"), button("次要操作", lambda: None, "accentOutline"),
                    button("幽灵操作", lambda: None, "ghost"), disabled_button)
    state_row.addStretch(1)
    states.content.addWidget(Divider())
    states.content.addWidget(label("进度状态", "fieldLabel", False))
    second = AnimatedProgressBar()
    second.setRange(0, 100)
    second.setValue(100)
    second.setTextVisible(False)
    states.content.addWidget(second)
    row(states.content, label("导出完成", "muted", False),
        button("发送通知", lambda: toast.show_message("导出完成，共 24 个文件", tone="success"), "accentOutline")).setStretch(0, 1)
    col.addWidget(states)
    col.addWidget(toast)
    col.addStretch(1)
    nav.addTab(page, "队列", "queue")

    theme.currentIndexChanged.connect(lambda value: apply_theme(root, THEME_IDS[value]))
    apply_theme(root, THEME_IDS[0])
    return root


if __name__ == "__main__":
    import sys
    app = w.QApplication.instance() or w.QApplication(sys.argv)
    window = build_demo()
    window.show()
    run = getattr(app, "exec", None) or app.exec_
    sys.exit(run())
