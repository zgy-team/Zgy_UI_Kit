# -*- coding: utf-8 -*-
"""Design tokens, theme-independent metrics and new form controls."""
import os, re, unittest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from importlib import import_module
from pathlib import Path
from zgy_ui.qt import QtWidgets as w, QtCore as c, QtGui as g
from zgy_ui.theme import apply_theme, stylesheet, THEME_IDS
from zgy_ui.tokens import TOKENS, metrics_for, qss_values
from zgy_ui.motion import DURATION, DEFAULT_BUDGET, set_motion_scale
from zgy_ui.controls import SearchField, MotionSlider, EmptyState, Divider

APP = w.QApplication.instance() or w.QApplication([])
QTest = import_module(w.__name__.split(".")[0] + ".QtTest").QTest
ROOT = Path(__file__).resolve().parent.parent
QSS_TEMPLATE = (ROOT / "zgy_ui" / "resources" / "glass.qss").read_text(encoding="utf-8")


def wait(ms=220):
    loop = c.QEventLoop()
    c.QTimer.singleShot(ms, loop.quit)
    (getattr(loop, "exec", None) or loop.exec_)()
    APP.processEvents()


def enter(widget):
    point = c.QPoint(widget.width() // 2, widget.height() // 2)
    APP.sendEvent(widget, g.QEnterEvent(c.QPointF(point), c.QPointF(point), c.QPointF(widget.mapToGlobal(point))))
    APP.sendEvent(widget, g.QMouseEvent(c.QEvent.MouseMove, c.QPointF(point), c.QPointF(widget.mapToGlobal(point)),
                                        c.Qt.NoButton, c.Qt.NoButton, c.Qt.NoModifier))
    APP.processEvents()


class TokenTests(unittest.TestCase):
    def test_tokens_schema_and_single_motion_source(self):
        self.assertEqual(TOKENS["schema"], 1)
        self.assertEqual(TOKENS["states"], ("normal", "hover", "pressed", "focus", "selected", "disabled"))
        self.assertEqual(DURATION, TOKENS["motion"]["durations"])
        self.assertEqual(DEFAULT_BUDGET, TOKENS["motion"]["budget"])
        self.assertLessEqual(DEFAULT_BUDGET, 6)
        values = qss_values()
        self.assertEqual(values["h_field"], "24px")
        self.assertEqual(values["h_button"], "25px")
        self.assertEqual(values["h_button_primary"], "30px")
        self.assertEqual(values["fs_body"], "13px")

    def test_themes_change_color_only_not_layout_metrics(self):
        stripped = []
        for identifier in THEME_IDS:
            sheet = stylesheet(identifier)
            self.assertNotIn("{{", sheet)
            bare = re.sub(r"rgba?\([^)]*\)", "<color>", sheet)
            bare = re.sub(r"#[0-9A-Fa-f]{3,8}", "<color>", bare)
            stripped.append(bare)
        self.assertEqual(len(set(stripped)), 1)
        self.assertEqual(metrics_for("liquid-dark"), metrics_for("daiqing-dark"))
        self.assertEqual(metrics_for("heritage"), metrics_for("liquid-dark"))

    def test_qss_uses_tokens_and_covers_core_states(self):
        for prop in ("font-size", "border-radius", "min-height"):
            self.assertIsNone(re.search(prop + r"\s*:\s*\d", QSS_TEMPLATE),
                              prop + " must use a design token")
        sheet = stylesheet("liquid-dark")
        required = (
            "QPushButton:hover", "QPushButton:pressed", "QPushButton:focus", "QPushButton:disabled",
            "QLineEdit:hover", "QLineEdit:focus", "QLineEdit:disabled",
            "QComboBox:hover", "QComboBox:focus", "QSpinBox:hover", "QSpinBox:focus",
            "QCheckBox::indicator:hover", "QCheckBox::indicator:checked",
            "QCheckBox::indicator:disabled", "QTableWidget::item:selected",
            "QTreeWidget::item:hover", "QHeaderView::section", "QMenu::item:selected",
            "QProgressBar::chunk", "QScrollBar::handle:hover", "QLineEdit[dqRole=\"search\"]",
        )
        for selector in required:
            self.assertIn(selector, sheet)


class ControlTests(unittest.TestCase):
    def setUp(self):
        self.root = w.QWidget()
        self.root.resize(560, 620)
        self.box = w.QVBoxLayout(self.root)
        self.box.setContentsMargins(16, 16, 16, 16)
        self.box.setSpacing(8)
        apply_theme(self.root, "liquid-dark")
        self.root.show()
        APP.processEvents()

    def tearDown(self):
        set_motion_scale(self.root, 1.0)
        self.root.close()
        self.root.deleteLater()
        APP.processEvents()

    def test_search_field_clear_escape_disabled_and_size_stability(self):
        field = SearchField("搜索场景", "camera")
        self.box.addWidget(field)
        self.box.addStretch(1)
        wait(60)
        clear = field.findChild(w.QAbstractButton)
        self.assertIsNotNone(clear)
        self.assertEqual(field.property("dqRole"), "search")
        self.assertEqual(field.placeholderText(), "搜索场景")
        self.assertEqual(field.accessibleName(), "搜索")
        self.assertFalse(clear.isHidden())
        hint = field.sizeHint()
        self.assertTrue(field.rect().contains(clear.geometry()))
        edited = []
        field.textEdited.connect(edited.append)

        field.setFocus(c.Qt.TabFocusReason)
        QTest.keyClick(field, c.Qt.Key_Escape)
        self.assertEqual(field.text(), "")
        self.assertEqual(edited, [""])
        self.assertTrue(clear.isHidden())
        self.assertEqual(field.sizeHint(), hint)
        self.assertTrue(field.hasFocus())

        # Escape on an empty field falls through to native QLineEdit handling.
        QTest.keyClick(field, c.Qt.Key_Escape)
        self.assertEqual(field.text(), "")

        QTest.keyClicks(field, "shot")
        self.assertFalse(clear.isHidden())
        QTest.mouseClick(clear, c.Qt.LeftButton, c.Qt.NoModifier, clear.rect().center())
        self.assertEqual(field.text(), "")
        self.assertEqual(edited[-1], "")
        self.assertTrue(field.hasFocus())

        field.setText("abc")
        field.setReadOnly(True)
        self.assertTrue(clear.isHidden())
        field.setReadOnly(False)
        self.assertFalse(clear.isHidden())
        field.setEnabled(False)
        self.assertTrue(clear.isHidden())
        field.setEnabled(True)
        self.assertFalse(clear.isHidden())
        self.assertEqual(field.sizeHint(), hint)

    def test_slider_programmatic_keyboard_drag_and_paint(self):
        slider = MotionSlider()
        slider.setRange(0, 100)
        slider.setValue(20)
        self.box.addWidget(slider)
        wait(220)
        self.assertAlmostEqual(slider._visual.value, 0.2, places=3)
        geometry = c.QRect(slider.geometry())

        slider.setValue(80)
        self.assertTrue(slider._visual.running)
        wait(40)
        self.assertGreater(slider._visual.value, 0.2)
        self.assertLess(slider._visual.value, 0.8)
        wait(220)
        self.assertAlmostEqual(slider._visual.value, 0.8, places=3)

        slider.setFocus(c.Qt.TabFocusReason)
        APP.processEvents()
        self.assertTrue(slider._keyboard_focus)
        QTest.keyClick(slider, c.Qt.Key_Right)
        self.assertEqual(slider.value(), 81)
        wait(220)
        self.assertAlmostEqual(slider._visual.value, 0.81, places=3)
        QTest.keyClick(slider, c.Qt.Key_PageUp)
        self.assertEqual(slider.value(), 91)
        wait(220)
        self.assertAlmostEqual(slider._visual.value, 0.91, places=3)

        # Real left-button drag from the knob: snap exact during the drag, no geometry shift.
        span = slider.width() - 20
        handle = c.QPoint(round(10 + span * slider._visual.value), slider.height() // 2)
        QTest.mousePress(slider, c.Qt.LeftButton, c.Qt.NoModifier, handle)
        self.assertTrue(slider.isSliderDown())
        target = c.QPoint(round(10 + span * 0.5), slider.height() // 2)
        moved = g.QMouseEvent(c.QEvent.MouseMove, c.QPointF(target), c.QPointF(slider.mapToGlobal(target)),
                              c.Qt.NoButton, c.Qt.LeftButton, c.Qt.NoModifier)
        APP.sendEvent(slider, moved)
        APP.processEvents()
        self.assertFalse(slider._visual.running)
        self.assertAlmostEqual(slider._visual.value, slider.value() / 100.0, places=2)
        self.assertAlmostEqual(slider.value(), 50, delta=3)
        QTest.mouseRelease(slider, c.Qt.LeftButton, c.Qt.NoModifier, target)
        APP.processEvents()
        self.assertFalse(slider.isSliderDown())
        self.assertFalse(slider._visual.running)
        self.assertEqual(slider.geometry(), geometry)

        # Native groove click keeps Qt's style-dependent jump semantics and never hangs mid-animation.
        groove = c.QPoint(round(10 + span * 0.25), slider.height() // 2)
        QTest.mouseClick(slider, c.Qt.LeftButton, c.Qt.NoModifier, groove)
        wait(220)
        self.assertFalse(slider.isSliderDown())
        self.assertFalse(slider._visual.running)
        self.assertLess(slider.value(), 50)
        self.assertAlmostEqual(slider._visual.value, slider.value() / 100.0, places=3)

        image = slider.grab().toImage()
        x = round(10 + (slider.width() - 20) * slider._visual.value)
        knob = image.pixelColor(min(image.width() - 1, x), slider.height() // 2)
        self.assertGreater(max(knob.red(), knob.green(), knob.blue()), 150)

    def test_slider_states_hidden_disabled_reduced_motion_and_themes(self):
        slider = MotionSlider()
        slider.setRange(0, 10)
        slider.setValue(2)
        self.box.addWidget(slider)
        wait(60)
        geometry = c.QRect(slider.geometry())

        enter(slider)
        wait(170)
        self.assertGreater(slider._feedback.hover.value, 0.9)
        self.assertEqual(slider.geometry(), geometry)

        slider.hide()
        APP.processEvents()
        self.assertEqual(slider._feedback.hover.value, 0)
        self.assertFalse(slider._feedback.hover.running)

        slider.show()
        APP.processEvents()
        slider.setValue(5)
        self.assertTrue(slider._visual.running)
        slider.hide()
        APP.processEvents()
        self.assertFalse(slider._visual.running)
        self.assertAlmostEqual(slider._visual.value, 0.5, places=3)
        slider.show()
        APP.processEvents()

        slider.setEnabled(False)
        slider.setValue(9)
        APP.processEvents()
        self.assertFalse(slider._visual.running)
        self.assertAlmostEqual(slider._visual.value, 0.9, places=3)
        slider.setEnabled(True)

        set_motion_scale(self.root, 0)
        slider.setValue(1)
        self.assertFalse(slider._visual.running)
        self.assertAlmostEqual(slider._visual.value, 0.1, places=3)
        set_motion_scale(self.root, 1)

        apply_theme(self.root, "liquid-dark")
        wait(40)
        liquid = slider.grab().toImage()
        apply_theme(self.root, "heritage")
        wait(40)
        heritage = slider.grab().toImage()
        self.assertEqual(liquid.size(), heritage.size())
        self.assertNotEqual(liquid, heritage)
        self.assertEqual(slider.geometry(), geometry)

        vertical = MotionSlider(c.Qt.Vertical)
        vertical.setRange(0, 10)
        vertical.setValue(5)
        self.box.addWidget(vertical, 0, c.Qt.AlignHCenter)
        vertical.setFixedHeight(120)
        wait(220)
        self.assertAlmostEqual(vertical._visual.value, 0.5, places=3)
        self.assertFalse(vertical.grab().toImage().isNull())

    def test_empty_state_action_wrap_and_visibility(self):
        calls = []
        empty = EmptyState("暂无导出任务", "完成一次配置后，结果会列在这里。", "新建任务", lambda: calls.append(1))
        self.box.addWidget(empty)
        wait(60)
        self.assertEqual(empty.actionButton().property("dqRole"), "primary")
        self.assertFalse(empty.actionButton().isHidden())
        QTest.mouseClick(empty.actionButton(), c.Qt.LeftButton, c.Qt.NoModifier,
                         empty.actionButton().rect().center())
        self.assertEqual(calls, [1])

        empty.setDescription("")
        self.assertTrue(empty.descriptionLabel().isHidden())
        empty.setDescription("说明文字")
        self.assertFalse(empty.descriptionLabel().isHidden())
        empty.setAction("")
        self.assertTrue(empty.actionButton().isHidden())
        empty.setAction("重试", lambda: calls.append(2))
        self.assertFalse(empty.actionButton().isHidden())
        QTest.mouseClick(empty.actionButton(), c.Qt.LeftButton, c.Qt.NoModifier,
                         empty.actionButton().rect().center())
        self.assertEqual(calls, [1, 2])

        empty.setTitle("很长的空状态标题" * 8)
        empty.setDescription("这是一段用于验证窄屏换行的较长说明文字，不应产生水平溢出。" * 4)
        self.root.resize(300, 560)
        wait(80)
        self.assertTrue(empty.descriptionLabel().wordWrap())
        self.assertTrue(empty.titleLabel().wordWrap())
        single = empty.descriptionLabel().fontMetrics().height()
        self.assertGreater(empty.descriptionLabel().height(), single)
        self.assertLessEqual(empty.width(), self.root.width())
        self.assertFalse(empty.grab().toImage().isNull())

    def test_divider_geometry_and_startup_version(self):
        horizontal = Divider()
        vertical = Divider(c.Qt.Vertical)
        self.box.addWidget(horizontal)
        self.box.addWidget(vertical)
        wait(40)
        self.assertEqual(horizontal.height(), 1)
        self.assertEqual(vertical.width(), 1)
        self.assertEqual(horizontal.property("dqRole"), "divider")
        import zgy_ui
        self.assertEqual(zgy_ui.__version__, "1.13.11")


if __name__ == "__main__":
    unittest.main()
