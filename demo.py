# -*- coding: utf-8 -*-
"""Zgy UI Kit interactive gallery. Runs standalone, no Maya environment."""
from pathlib import Path
from zgy_ui.qt import QtCore as c, QtGui as g, QtWidgets as w
from zgy_ui import __version__
from zgy_ui.theme import THEME_IDS, THEMES, apply_theme
from zgy_ui.motion import set_motion_scale
from zgy_ui.performance import QUALITY_MODES, performance_snapshot, set_quality_tier
from zgy_ui.liquid import LiquidComboBox, ambient_backdrop, set_liquid_backdrop
from zgy_ui.controls import (
    SearchField, MotionSlider, EmptyState, Divider,
    GlassSplitter, FlowLayout, ElidedLabel, CompactItemDelegate, StatusBadge,
)
from zgy_ui.overlays import GlassMenu, GlassDialog, confirm_dialog, message_dialog, attach_tooltip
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
    block = w.QVBoxLayout()
    block.setSpacing(2)
    top = w.QHBoxLayout()
    top.setSpacing(8)
    title_lbl = label(title, "title", True)
    title_lbl.setMinimumWidth(0)
    top.addWidget(title_lbl, 1)
    if kicker:
        kicker_lbl = ElidedLabel(kicker, c.Qt.ElideRight, "kicker")
        kicker_lbl.setMaximumWidth(150)
        top.addWidget(kicker_lbl, 0, c.Qt.AlignVCenter)
    block.addLayout(top)
    sub_lbl = label(subtitle, "muted", True)
    sub_lbl.setMinimumWidth(0)
    block.addWidget(sub_lbl)
    layout.addLayout(block)


def _flow(layout, *widgets):
    flow = FlowLayout(h_spacing=7, v_spacing=7)
    for widget in widgets:
        flow.addWidget(widget)
    layout.addLayout(flow)
    return flow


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
    quality = LiquidComboBox()
    quality.setMinimumWidth(92)
    quality.setAccessibleName("渲染画质")
    quality_labels = {"auto": "画质·自动", "full": "画质·完整", "reduced": "画质·精简", "minimal": "画质·极简"}
    for mode in QUALITY_MODES:
        quality.addItem(quality_labels[mode], mode)
    attach_tooltip(quality, "按窗口切换光学与动效画质档位，默认自动按真实帧耗时降级与恢复。")
    settings_layout.addStretch(1)
    settings_layout.addWidget(theme, 0, c.Qt.AlignVCenter)
    settings_layout.addWidget(quality, 0, c.Qt.AlignVCenter)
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
    progress.setFixedHeight(8)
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
    options.addSpacing(8)
    for name, checked in (("标准采样", True), ("高精度", False)):
        radio = w.QRadioButton(name)
        radio.setChecked(checked)
        options.addWidget(radio)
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

    # --- data views, tabs, splitter & live empty state ----------------------
    page, col = scroll_page()
    _page_heading(col, "数据、标签页与分割器", "列表筛选、层级树、可排序表格与省略路径", "COLLECTIONS")
    data_tabs = w.QTabWidget()
    data_tabs.setAccessibleName("数据视图切换")

    list_tab = w.QWidget()
    list_layout = w.QVBoxLayout(list_tab)
    list_layout.setContentsMargins(0, 0, 0, 0)
    list_layout.setSpacing(8)
    filter_field = SearchField("搜索组件名称…")
    filter_field.setAccessibleName("筛选组件")
    list_layout.addWidget(filter_field)
    path_preview = ElidedLabel(
        "zgy_ui/overlays.py · GlassDialog / GlassMenu / attach_tooltip · 窄屏自动省略并显示完整 Tooltip",
        c.Qt.ElideMiddle,
        "muted",
    )
    list_layout.addWidget(path_preview)
    listing = w.QListWidget()
    listing.setAccessibleName("组件列表")
    listing.setMinimumHeight(180)
    for name in ("GlassCard", "SearchField", "MotionSlider", "EmptyState", "Divider",
                 "GlassSplitter", "ElidedLabel", "GlassMenu", "GlassDialog",
                 "LiquidComboBox", "AnimatedSwitch", "AnimatedProgressBar", "CollapsiblePanel", "ToastBar"):
        listing.addItem(name)
    list_layout.addWidget(listing)
    empty = EmptyState("没有匹配的组件", "换个关键词，或清空筛选查看全部组件。", "清空筛选",
                       lambda: (filter_field.clear(), filter_field.setFocus(c.Qt.OtherFocusReason)))
    empty.setVisible(False)
    list_layout.addWidget(empty)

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
    data_tabs.addTab(list_tab, "目录列表")

    split_tab = w.QWidget()
    split_layout = w.QVBoxLayout(split_tab)
    split_layout.setContentsMargins(0, 0, 0, 0)
    split_layout.setSpacing(8)
    splitter = GlassSplitter(c.Qt.Horizontal, stack_below=460)
    splitter.setAccessibleName("树与表格分割器")
    tree = w.QTreeWidget()
    tree.setHeaderLabels(["组件分类"])
    tree.setAccessibleName("组件分类树")
    tree.setMinimumHeight(210)
    tree.setItemDelegate(CompactItemDelegate(tree))
    for group_name, children in (
        ("表单与输入", ("SearchField", "MotionSlider", "LiquidComboBox")),
        ("数据与容器", ("GlassSplitter", "QTreeWidget", "QTableWidget")),
        ("弹层与反馈", ("GlassMenu", "GlassDialog", "ToastBar")),
    ):
        parent_item = w.QTreeWidgetItem(tree, [group_name])
        for child_name in children:
            child_item = w.QTreeWidgetItem(parent_item, [child_name])
            if child_name == "ToastBar":
                child_item.setFlags(child_item.flags() & ~c.Qt.ItemIsEnabled)
        parent_item.setExpanded(group_name != "弹层与反馈")
    tree.setCurrentItem(tree.topLevelItem(0).child(0))

    table = w.QTableWidget(5, 3)
    table.setHorizontalHeaderLabels(["组件", "类别", "状态"])
    table.setAccessibleName("组件状态表")
    table.setAlternatingRowColors(True)
    table.setSelectionBehavior(w.QAbstractItemView.SelectRows)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setStretchLastSection(True)
    rows_data = (
        ("GlassDialog", "弹窗", "可用"),
        ("GlassMenu", "菜单", "可用"),
        ("GlassSplitter", "分割器", "可用"),
        ("ElidedLabel", "文本省略", "可用"),
        ("MotionSlider", "表单", "可用"),
    )
    for row_idx, row_vals in enumerate(rows_data):
        for col_idx, val in enumerate(row_vals):
            table.setItem(row_idx, col_idx, w.QTableWidgetItem(val))
    table.setSortingEnabled(True)
    table.setItemDelegate(CompactItemDelegate(table))
    table.setColumnWidth(0, 140)
    table.setColumnWidth(1, 100)
    table.selectRow(0)
    splitter.addWidget(tree)
    splitter.addWidget(table)
    splitter.setSizes([210, 420])
    split_layout.addWidget(splitter)
    data_tabs.addTab(split_tab, "层级树与表格")

    disabled_tab = w.QWidget()
    data_tabs.addTab(disabled_tab, "只读归档")
    data_tabs.setTabEnabled(2, False)

    data_card = GlassCard("组件目录与结构视图")
    data_card.content.addWidget(data_tabs)
    col.addWidget(data_card)
    col.addStretch(1)
    nav.addTab(page, "数据", "csv")

    # --- task queue & overlays ----------------------------------------------
    page, col = scroll_page()
    _page_heading(col, "队列、菜单与弹窗", "状态展示、原生菜单、主题继承弹窗与 Tooltip", "STATES & OVERLAYS")
    states = GlassCard("任务状态")
    states.content.addWidget(label("按钮状态", "fieldLabel", False))
    disabled_button = button("已禁用", lambda: None, "primary")
    disabled_button.setEnabled(False)
    _flow(states.content, button("主要操作", lambda: None, "primary"), button("次要操作", lambda: None, "accentOutline"),
          button("幽灵操作", lambda: None, "ghost"), button("危险操作", lambda: None, "danger"), disabled_button)
    _flow(states.content, StatusBadge("中性", "neutral"), StatusBadge("信息", "info"),
          StatusBadge("已完成", "success"), StatusBadge("警告", "warning"), StatusBadge("失败", "danger"))
    states.content.addWidget(Divider())
    states.content.addWidget(label("进度状态", "fieldLabel", False))
    second = AnimatedProgressBar()
    second.setRange(0, 100)
    second.setValue(100)
    second.setTextVisible(False)
    states.content.addWidget(second)
    _flow(states.content, label("导出完成", "muted", False),
          button("发送通知", lambda: toast.show_message("导出完成，共 24 个文件", tone="success"), "accentOutline"))
    col.addWidget(states)

    overlays_card = GlassCard("菜单、弹窗与 Tooltip")
    menu_btn = button("打开操作菜单", lambda: None, "accentOutline")
    attach_tooltip(menu_btn, "演示本地主题继承、圆角原生裁切、可勾选与禁用项以及二级子菜单。")

    def show_menu():
        menu = GlassMenu(menu_btn)
        act_run = menu.addAction("立即校验")
        act_run.triggered.connect(lambda: toast.show_message("已触发菜单项：立即校验", tone="info"))
        act_pin = menu.addAction("固定到侧栏")
        act_pin.setCheckable(True)
        act_pin.setChecked(True)
        act_pin.triggered.connect(lambda checked: toast.show_message("固定状态：" + ("开" if checked else "关"), tone="info"))
        menu.addSeparator()
        sub = menu.addGlassMenu("更多主题选项")
        sub.addAction("同步父窗口动效").triggered.connect(lambda: toast.show_message("已同步父窗口动效策略", tone="success"))
        locked = menu.addAction("只读归档（已禁用）")
        locked.setEnabled(False)
        (getattr(menu, "exec", None) or menu.exec_)(menu_btn.mapToGlobal(c.QPoint(0, menu_btn.height() + 4)))

    menu_btn.clicked.disconnect()
    menu_btn.clicked.connect(show_menu)

    def open_confirm():
        dlg = confirm_dialog(
            root,
            "确认重置当前视图？",
            "弹窗自动继承父窗口主题与缩减动效策略；按 Esc 取消，按 Enter 确认，关闭后自动收敛动效。",
            confirm_text="确认重置",
            cancel_text="取消",
        )
        run_dlg = getattr(dlg, "exec", None) or dlg.exec_
        if run_dlg() == w.QDialog.Accepted:
            toast.show_message("已确认操作", tone="success")
        else:
            toast.show_message("已取消弹窗", tone="info")

    def open_info():
        dlg = message_dialog(
            root,
            "关于局部主题契约",
            "Zgy UI Kit 仅在目标窗口根节点设置样式表，不修改 QApplication 全局 QSS，也不会在宿主内创建额外事件循环。",
        )
        (getattr(dlg, "exec", None) or dlg.exec_)()

    confirm_btn = button("确认弹窗", open_confirm, "primary")
    info_btn = button("消息弹窗", open_info, "ghost")
    attach_tooltip(info_btn, "打开模态提示弹窗，验证 Esc / Enter 原生语义与主题同步。")
    _flow(overlays_card.content, menu_btn, confirm_btn, info_btn)
    overlays_card.content.addWidget(Divider())
    perf_status = ElidedLabel("", c.Qt.ElideRight, "status")

    def refresh_perf():
        snap = performance_snapshot(root)
        perf_status.setText(
            "画质：{} · 当前：{} · 采样 {} · p95 {:.1f}ms".format(
                snap["mode"], snap["tier"], snap["samples"], snap["p95_ms"],
            )
        )

    perf_row = row(overlays_card.content, perf_status, button("刷新", refresh_perf, "ghost"))
    perf_row.setStretch(0, 1)
    col.addWidget(overlays_card)
    col.addWidget(toast)
    col.addStretch(1)
    nav.addTab(page, "队列", "queue")

    def on_quality_changed(idx):
        mode = quality.itemData(idx) or "auto"
        set_quality_tier(root, mode)
        refresh_perf()

    ambient_tex = ambient_backdrop(960, 720)

    def on_theme_changed(idx):
        tid = THEME_IDS[idx]
        apply_theme(root, tid)
        set_liquid_backdrop(root, ambient_tex if tid == "liquid-dark" else None)

    quality.currentIndexChanged.connect(on_quality_changed)
    theme.currentIndexChanged.connect(on_theme_changed)
    default_idx = THEME_IDS.index("liquid-dark") if "liquid-dark" in THEME_IDS else 0
    theme.setCurrentIndex(default_idx)
    on_theme_changed(default_idx)
    refresh_perf()
    return root


if __name__ == "__main__":
    import sys
    app = w.QApplication.instance() or w.QApplication(sys.argv)
    window = build_demo()
    window.show()
    run = getattr(app, "exec", None) or app.exec_
    sys.exit(run())
