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
from zgy_ui.liquid import LiquidButton, LiquidSwitch, LiquidSegments, LiquidComboBox
from zgy_ui.components import AnimatedProgressBar
from zgy_ui.controls import SearchField, MotionSlider, EmptyState, Divider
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
title = w.QLabel("ZGY UI KIT  /  COMPONENT STUDIO"); title.setProperty("dqRole", "title")
heading.addWidget(title, 1)
badge = w.QLabel("DESIGN TOKENS  ·  v{}".format(__version__)); badge.setProperty("dqRole", "kicker")
heading.addWidget(badge, 0, c.Qt.AlignVCenter)
layout.addLayout(heading)

# --- actions and fields -----------------------------------------------------
card = GlassCard("Actions & inputs"); layout.addWidget(card)
buttons = w.QHBoxLayout(); buttons.setSpacing(8); card.content.addLayout(buttons)
for text, kind in (("Primary", "primary"), ("Secondary", None), ("Ghost", "ghost"), ("Disabled", None)):
    button = MotionButton(text)
    if kind:
        role(button, kind)
    if text == "Disabled":
        button.setEnabled(False)
    buttons.addWidget(button)
buttons.addStretch(1)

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
    apply_theme(root, theme); wait(260)
    sync()
    root.grab().save(str(out / (theme + ".png")))

# Capture the same real native interaction state at fixed intervals.
apply_theme(root, "liquid-dark"); wait(240); sync()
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
root.close()
