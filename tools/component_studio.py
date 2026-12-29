# -*- coding: utf-8 -*-
"""Render the real Qt component studio used by README screenshots.

Usage: python tools/component_studio.py <output-dir>
The script only uses offscreen Qt, never captures the desktop, and writes the
three theme snapshots plus segment hover/press frames.
"""
import os, sys
from pathlib import Path
from importlib import import_module

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from zgy_ui.qt import QtWidgets as w, QtGui as g, QtCore as c
from zgy_ui.theme import apply_theme, THEME_IDS
from zgy_ui.widgets import GlassCard, MotionButton, GlassCheckBox, role
from zgy_ui.liquid import LiquidButton, LiquidSwitch, LiquidSegments, LiquidComboBox, ambient_backdrop, set_liquid_backdrop
from zgy_ui.components import AnimatedProgressBar
from zgy_ui.controls import (
    SearchField, MotionSlider, EmptyState, Divider,
    GlassSplitter, ElidedLabel, CompactItemDelegate, StatusBadge,
)
from zgy_ui.overlays import GlassMenu, confirm_dialog, attach_tooltip
from zgy_ui import __version__

app = w.QApplication([])
QTest = import_module(w.__name__.split(".")[0] + ".QtTest").QTest
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
font_id = g.QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
if font_id >= 0:
    app.setFont(g.QFont(g.QFontDatabase.applicationFontFamilies(font_id)[0], 10))


def wait(ms=240):
    loop = c.QEventLoop()
    c.QTimer.singleShot(ms, loop.quit)
    (getattr(loop, "exec", None) or loop.exec_)()
    app.processEvents()


root = w.QWidget(); root.resize(880, 740)
layout = w.QVBoxLayout(root)
layout.setContentsMargins(24, 20, 24, 20); layout.setSpacing(12)

heading = w.QHBoxLayout(); heading.setSpacing(10)
title = w.QLabel("Zgy UI Kit"); title.setProperty("dqRole", "title")
heading.addWidget(title, 0, c.Qt.AlignVCenter)
sub = w.QLabel("Component Studio"); sub.setProperty("dqRole", "muted")
heading.addWidget(sub, 1, c.Qt.AlignVCenter)
badge = w.QLabel("Design Tokens · v{}".format(__version__)); badge.setProperty("dqRole", "kicker")
heading.addWidget(badge, 0, c.Qt.AlignVCenter)
layout.addLayout(heading)

# --- actions and fields -----------------------------------------------------
card = GlassCard("Actions & inputs"); layout.addWidget(card)
buttons = w.QHBoxLayout(); buttons.setSpacing(8); card.content.addLayout(buttons)
for text, kind in (("Primary", "primary"), ("Secondary", None), ("Ghost", "ghost"), ("Danger", "danger"), ("Disabled", None)):
    button = MotionButton(text)
    if kind:
        role(button, kind)
    if text == "Disabled":
        button.setEnabled(False)
    buttons.addWidget(button)
buttons.addStretch(1)
for label_txt, tone in (("Ready", "success"), ("Beta", "info"), ("Warn", "warning"), ("Error", "danger")):
    buttons.addWidget(StatusBadge(label_txt, tone))

fields = w.QHBoxLayout(); fields.setSpacing(8); card.content.addLayout(fields)
fields.addWidget(LiquidButton("Clear action"))
combo = LiquidComboBox(); combo.addItems(["Render scene", "Export mesh", "Animation"]); fields.addWidget(combo)
disabled = LiquidComboBox(); disabled.addItem("Unavailable"); disabled.setEnabled(False); fields.addWidget(disabled)
spin = w.QSpinBox(); spin.setRange(0, 999); spin.setValue(64); spin.setMinimumWidth(82); spin.setAccessibleName("采样数")
fields.addWidget(spin); fields.addStretch(1)

search_row = w.QHBoxLayout(); search_row.setSpacing(10); card.content.addLayout(search_row)
search = SearchField("搜索组件、令牌或文档…", "slider"); search.setClearButtonEnabled(False)
search_row.addWidget(search, 1)
plain = w.QLineEdit("D:/project/cache/shot_001.abc"); plain.setMinimumWidth(230)
search_row.addWidget(plain, 0)

# --- selection and sliders --------------------------------------------------
card2 = GlassCard("Selection & sliders"); layout.addWidget(card2)
row = w.QHBoxLayout(); row.setSpacing(10); card2.content.addLayout(row)
switches = []
for name, on, enabled in (("Off", False, True), ("On", True, True), ("Disabled off", False, False), ("Disabled on", True, False)):
    switch = LiquidSwitch(name); switch.setChecked(on); switch.setEnabled(enabled)
    switch.setMinimumWidth(132); row.addWidget(switch); switches.append(switch)
row.addStretch(1)

row = w.QHBoxLayout(); row.setSpacing(12); card2.content.addLayout(row)
for name, on, enabled in (("Keep config", True, True), ("Exact meshes", False, True), ("Locked", True, False)):
    check = GlassCheckBox(name); check.setChecked(on); check.setEnabled(enabled); row.addWidget(check)
row.addSpacing(8)
for name, checked, enabled in (("Auto", True, True), ("Manual", False, True), ("Read-only", False, False)):
    radio = w.QRadioButton(name); radio.setChecked(checked); radio.setEnabled(enabled); row.addWidget(radio)
row.addStretch(1)

row = w.QHBoxLayout(); row.setSpacing(10); card2.content.addLayout(row)
segment = LiquidSegments(["Overview", "ABC", "Hair", "CSV"]); segment.setMinimumWidth(260)
row.addWidget(segment); row.addStretch(1)

row = w.QHBoxLayout(); row.setSpacing(10); card2.content.addLayout(row)
row.addWidget(w.QLabel("采样密度"))
slider = MotionSlider(); slider.setRange(0, 100); slider.setValue(68); slider.setAccessibleName("采样密度")
row.addWidget(slider, 1)
value = w.QLabel("68%"); value.setMinimumWidth(36); value.setAlignment(c.Qt.AlignRight | c.Qt.AlignVCenter)
value.setProperty("dqRole", "heading")
slider.valueChanged.connect(lambda n: value.setText("{}%".format(n)))
row.addWidget(value)

# --- lists and empty state --------------------------------------------------
card3 = GlassCard("Collections & feedback"); layout.addWidget(card3)
content_row = w.QHBoxLayout(); content_row.setSpacing(14); card3.content.addLayout(content_row)
left = w.QVBoxLayout(); left.setSpacing(8); content_row.addLayout(left, 1)
items = w.QListWidget()
items.addItems(["GlassCard", "SearchField", "MotionSlider", "EmptyState", "AnimatedProgressBar"])
items.setCurrentRow(2); items.setFixedHeight(124); items.setAccessibleName("组件列表")
left.addWidget(items)
progress = AnimatedProgressBar(); progress.setRange(0, 100); progress.setValue(68); progress.setTextVisible(False)
progress.setFixedHeight(8)
left.addWidget(progress)
left.addStretch(1)
empty = EmptyState("暂无收藏组件", "点击组件右侧的星标，常用项会固定在这里。", "浏览组件", lambda: None)
empty.setMinimumWidth(260)
content_row.addWidget(empty, 1)

layout.addStretch()
root.show(); wait(300)

def sync():
    slider.setValue(68)
    wait(260)
    search.setFocus(c.Qt.MouseFocusReason)
    search.deselect()
    search.end(False)

for theme in ("liquid-dark", "daiqing-dark", "heritage"):
    apply_theme(root, theme)
    if theme == "liquid-dark":
        set_liquid_backdrop(root, ambient_backdrop(880, 740))
    wait(260)
    sync()
    root.grab().save(str(out / (theme + ".png")))

# Capture the same real native interaction state at fixed intervals.
apply_theme(root, "liquid-dark")
set_liquid_backdrop(root, ambient_backdrop(880, 740))
wait(240); sync()
b = segment._buttons[0]; point = b.rect().center()


def shot(name):
    root.grab().save(str(out / (name + ".png")))


shot("rest")
APP = app
APP.sendEvent(b, g.QEnterEvent(c.QPointF(point), c.QPointF(point), c.QPointF(b.mapToGlobal(point))))
APP.sendEvent(b, g.QMouseEvent(c.QEvent.MouseMove, c.QPointF(point), c.QPointF(b.mapToGlobal(point)),
                               c.Qt.NoButton, c.Qt.NoButton, c.Qt.NoModifier))
wait(165); shot("hover")
QTest.mousePress(b, c.Qt.LeftButton, c.Qt.NoModifier, point); wait(105); shot("press")
QTest.mouseRelease(b, c.Qt.LeftButton, c.Qt.NoModifier, point); wait(90); shot("release")
wait(250); shot("settled")

# Build an annotated 4-state real-Qt interaction strip (Rest / Hover Left / Hover Right / Press).
strip_btn = root.findChild(LiquidButton)
if strip_btn is not None:
    strip_btn._interaction.reset(); wait(40)
    captures = []
    def grab_btn(label_text):
        pos = strip_btn.mapTo(root, c.QPoint(0, 0))
        crop = c.QRect(pos.x() - 6, pos.y() - 6, strip_btn.width() + 12, strip_btn.height() + 12)
        captures.append((label_text, root.grab(crop)))
    grab_btn("Rest")
    left_pt = c.QPoint(22, strip_btn.height() // 2)
    APP.sendEvent(strip_btn, g.QEnterEvent(c.QPointF(left_pt), c.QPointF(left_pt), c.QPointF(strip_btn.mapToGlobal(left_pt))))
    APP.sendEvent(strip_btn, g.QMouseEvent(c.QEvent.MouseMove, c.QPointF(left_pt), c.QPointF(strip_btn.mapToGlobal(left_pt)),
                                           c.Qt.NoButton, c.Qt.NoButton, c.Qt.NoModifier))
    wait(180); grab_btn("Hover · Left")
    right_pt = c.QPoint(strip_btn.width() - 22, strip_btn.height() // 2)
    APP.sendEvent(strip_btn, g.QMouseEvent(c.QEvent.MouseMove, c.QPointF(right_pt), c.QPointF(strip_btn.mapToGlobal(right_pt)),
                                           c.Qt.NoButton, c.Qt.NoButton, c.Qt.NoModifier))
    wait(40); grab_btn("Hover · Right")
    QTest.mousePress(strip_btn, c.Qt.LeftButton, c.Qt.NoModifier, strip_btn.rect().center())
    wait(110); grab_btn("Pressed")
    QTest.mouseRelease(strip_btn, c.Qt.LeftButton, c.Qt.NoModifier, strip_btn.rect().center())
    APP.sendEvent(strip_btn, c.QEvent(c.QEvent.Leave)); wait(240)

    cell_w = max(pm.width() for _, pm in captures) + 28
    cell_h = max(pm.height() for _, pm in captures) + 46
    sheet = g.QImage(cell_w * len(captures) + 24, cell_h + 24, g.QImage.Format_RGBA8888)
    sheet.fill(g.QColor("#090C12"))
    sp = g.QPainter(sheet); sp.setRenderHint(g.QPainter.Antialiasing, True)
    lbl_font = g.QFont(app.font()); lbl_font.setPixelSize(11); sp.setFont(lbl_font)
    sample_bg = captures[0][1].toImage().pixelColor(1, 1)
    for i, (caption, pm) in enumerate(captures):
        x0 = 12 + i * cell_w
        card_r = c.QRectF(x0 + 4, 12, cell_w - 8, cell_h)
        sp.setPen(g.QPen(g.QColor(255, 255, 255, 36), 1.0))
        sp.setBrush(sample_bg)
        sp.drawRoundedRect(card_r, 12, 12)
        sp.drawPixmap(int(x0 + (cell_w - pm.width()) / 2), 24, pm)
        sp.setPen(g.QColor("#B8C6DC"))
        sp.drawText(c.QRectF(x0, 28 + pm.height(), cell_w, 22), c.Qt.AlignCenter, caption)
    sp.end()
    sheet.save(str(out / "liquid-interaction.png"))
root.close()

# --- second studio sheet: tabs, splitter, tree, table, elided text, menu & dialog ---
data_root = w.QWidget(); data_root.resize(880, 680)
dl = w.QVBoxLayout(data_root)
dl.setContentsMargins(24, 20, 24, 20); dl.setSpacing(12)

dh = w.QHBoxLayout(); dh.setSpacing(10)
dt = w.QLabel("Zgy UI Kit"); dt.setProperty("dqRole", "title")
dh.addWidget(dt, 0, c.Qt.AlignVCenter)
ds = w.QLabel("Data & Overlays"); ds.setProperty("dqRole", "muted")
dh.addWidget(ds, 1, c.Qt.AlignVCenter)
db = w.QLabel("Tree · Table · Tabs · Splitter · Menu · Dialog"); db.setProperty("dqRole", "kicker")
dh.addWidget(db, 0, c.Qt.AlignVCenter)
dl.addLayout(dh)

tabs_card = GlassCard("Tabs, splitter, tree & table")
dl.addWidget(tabs_card, 1)

tabs = w.QTabWidget()
pane1 = w.QWidget(); p1l = w.QVBoxLayout(pane1); p1l.setContentsMargins(0, 0, 0, 0); p1l.setSpacing(8)
elided_row = w.QHBoxLayout(); elided_row.setSpacing(10)
elided_row.addWidget(w.QLabel("Active cache:"), 0)
elided = ElidedLabel(
    "T:/studio/projects/hero_asset_pipeline/shots/sq042/sh018/caches/alembic/hero_character_v018_final_published_hair_curves.abc",
    c.Qt.ElideMiddle,
    "muted",
)
elided.setMaximumWidth(460)
attach_tooltip(elided, elided.fullText())
elided_row.addWidget(elided, 1)
elided_row.addStretch(0)
p1l.addLayout(elided_row)

splitter = GlassSplitter(c.Qt.Horizontal)
tree = w.QTreeWidget(); tree.setHeaderLabels(["Scene hierarchy"])
tree.setItemDelegate(CompactItemDelegate(tree))
for grp, items_list in (
    ("Characters", ("hero_rig_v18", "groom_curves", "archived_proxy")),
    ("Cameras", ("shot_042_cam", "turntable_cam")),
    ("Lights", ("key_rim",)),
):
    top = w.QTreeWidgetItem(tree, [grp])
    for name in items_list:
        it = w.QTreeWidgetItem(top, [name])
        if name == "archived_proxy":
            it.setFlags(it.flags() & ~c.Qt.ItemIsEnabled)
    top.setExpanded(grp != "Lights")
tree.setCurrentItem(tree.topLevelItem(0).child(1))

table = w.QTableWidget(5, 3)
table.setHorizontalHeaderLabels(["Component", "Category", "State"])
table.setAlternatingRowColors(True)
table.setSelectionBehavior(w.QAbstractItemView.SelectRows)
table.verticalHeader().setVisible(False)
table.horizontalHeader().setStretchLastSection(True)
for r_i, vals in enumerate((
    ("GlassDialog", "Overlay", "Ready"),
    ("GlassMenu", "Overlay", "Ready"),
    ("GlassSplitter", "Layout", "Ready"),
    ("ElidedLabel", "Text", "Ready"),
    ("QTreeWidget", "Data", "Ready"),
)):
    for c_i, val in enumerate(vals):
        table.setItem(r_i, c_i, w.QTableWidgetItem(val))
table.setSortingEnabled(True)
table.setItemDelegate(CompactItemDelegate(table))
table.sortItems(0, c.Qt.AscendingOrder)
table.setColumnWidth(0, 155)
table.setColumnWidth(1, 115)
table.selectRow(1)
splitter.addWidget(tree); splitter.addWidget(table)
splitter.setSizes([250, 540])
p1l.addWidget(splitter, 1)
tabs.addTab(pane1, "Hierarchy && table")
tabs.addTab(w.QWidget(), "Metrics")
tabs.addTab(w.QWidget(), "Disabled")
tabs.setTabEnabled(2, False)
tabs_card.content.addWidget(tabs, 1)

# Bottom strip: live GlassDialog + GlassMenu rendered as real Qt widgets for inspection
bottom_row = w.QHBoxLayout(); bottom_row.setSpacing(14); dl.addLayout(bottom_row)
dlg_card = GlassCard("Overlays & tooltips")
dlg = confirm_dialog(
    data_root,
    "Reset workspace layout?",
    "Inherits theme & motion scale without global QSS. Esc cancels, Enter confirms.",
    confirm_text="Reset",
    cancel_text="Cancel",
    theme_id="liquid-dark",
)
tip_note = w.QLabel("GlassMenu & GlassDialog inherit local root theme with native rounded clip and Esc/Enter semantics.")
tip_note.setProperty("dqRole", "muted")
dlg_card.content.addWidget(tip_note)
bottom_row.addWidget(dlg_card, 1)

apply_theme(data_root, "liquid-dark")
set_liquid_backdrop(data_root, ambient_backdrop(880, 680))
data_root.show(); wait(260)
tree.setFocus(c.Qt.MouseFocusReason); wait(40)
data_root.grab().save(str(out / "overlays-data.png"))

dlg.show(); wait(220)
dlg.grab().save(str(out / "component-dialog.png"))
dlg.close()

menu = GlassMenu(data_root)
menu.addAction("Inspect token metrics")
chk = menu.addAction("Pin to sidebar"); chk.setCheckable(True); chk.setChecked(True)
menu.addSeparator()
sub = menu.addGlassMenu("Switch theme")
sub.addAction("Liquid Glass")
dis = menu.addAction("Locked action"); dis.setEnabled(False)
menu.popup(data_root.mapToGlobal(c.QPoint(40, 40)))
wait(160)
menu.setActiveAction(chk)
wait(60)
menu.grab().save(str(out / "component-menu.png"))
menu.close()
data_root.close()
