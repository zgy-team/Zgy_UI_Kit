# -*- coding: utf-8 -*-
"""Behavior regression tests reproducing audited Python & release-tooling bugs."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from zgy_ui.qt import QtCore as c, QtGui as g, QtWidgets as w
from zgy_ui.components import AnimatedProgressBar, CollapsiblePanel
from zgy_ui.controls import CompactItemDelegate, ElidedLabel, FlowLayout, MotionSlider
from zgy_ui.liquid import LiquidButton, LiquidSegments, ambient_backdrop, set_liquid_backdrop
from zgy_ui.motion import MotionValue, blend
from zgy_ui.overlays import GlassMenu
from zgy_ui.performance import (
    quality_tier,
    record_frame_time,
    reset_performance,
    set_quality_tier,
)
from zgy_ui.theme import THEMES, apply_theme, parse_color

APP = w.QApplication.instance() or w.QApplication([])
QTest = __import__(w.__name__.split(".")[0] + ".QtTest", fromlist=["QTest"]).QTest
ROOT = Path(__file__).resolve().parent.parent


class BugfixRegressionTests(unittest.TestCase):
    def setUp(self):
        self.root = w.QWidget()
        self.root.resize(400, 300)
        apply_theme(self.root, "liquid-dark")
        self.root.show()
        APP.processEvents()

    def tearDown(self):
        reset_performance(self.root)
        self.root.close()
        self.root.deleteLater()
        APP.processEvents()

    def test_motion_value_reentrant_minimal_degrade_keeps_target(self):
        set_quality_tier(self.root, "auto")
        for _ in range(4):
            record_frame_time(self.root, 40.0)
        self.assertEqual(quality_tier(self.root), "reduced")
        for _ in range(3):
            record_frame_time(self.root, 60.0)

        seen = []
        mv = MotionValue(self.root, 0.0, seen.append)
        mv.to(1.0, 120)
        self.assertTrue(mv.running)
        mv._last_tick = time.perf_counter() - 0.060  # 60ms tick triggers reduced -> minimal
        mv._set(0.42)
        self.assertEqual(quality_tier(self.root), "minimal")
        self.assertEqual(mv.value, 1.0)
        self.assertFalse(mv.running)

    def test_motion_slider_release_signal_matches_native_qslider(self):
        slider = MotionSlider(c.Qt.Horizontal, self.root)
        slider.setRange(0, 100)
        slider.setValue(50)
        slider.resize(200, 30)
        slider.show()
        APP.processEvents()

        pressed, released = [], []
        slider.sliderPressed.connect(lambda: pressed.append(1))
        slider.sliderReleased.connect(lambda: released.append(1))

        mid = c.QPoint(slider.width() // 2, slider.height() // 2)
        QTest.mousePress(slider, c.Qt.LeftButton, pos=mid)
        QTest.mouseRelease(slider, c.Qt.LeftButton, pos=mid)
        self.assertEqual(len(pressed), len(released))

        pressed.clear()
        released.clear()
        QTest.mouseClick(slider, c.Qt.LeftButton, pos=c.QPoint(10, slider.height() // 2))
        self.assertEqual(len(pressed), 0)
        self.assertEqual(len(released), 0)

    def test_parse_color_and_blend_support_css_float_and_int_rgba(self):
        half = parse_color("rgba(255, 255, 255, 0.5)")
        self.assertTrue(half.isValid())
        self.assertEqual(half.alpha(), 128)

        opaque = parse_color("rgba(17, 24, 33, 1)")
        self.assertTrue(opaque.isValid())
        self.assertEqual(opaque.alpha(), 255)

        mixed = blend(THEMES["liquid-dark"]["soft_border"], THEMES["liquid-dark"]["accent"], 0.0)
        self.assertEqual((mixed.red(), mixed.green(), mixed.blue(), mixed.alpha()), (255, 255, 255, 26))

    def test_liquid_segments_respects_flat_theme_and_skips_sampling_when_disabled(self):
        set_liquid_backdrop(self.root, ambient_backdrop())
        seg = LiquidSegments(["One", "Two"], self.root)
        seg.setGeometry(10, 10, 220, 36)
        seg.show()
        APP.processEvents()

        apply_theme(self.root, "heritage")
        APP.processEvents()
        img = seg.grab().toImage()
        # Sample pill interior above the centered text label "One".
        active_px = img.pixelColor(22, 10)
        # Heritage uses warm navy btn_top/btn_bottom (#262C3E / #1C2130), not neutral frosted grey.
        self.assertGreater(active_px.blue() - active_px.red(), 12)

        apply_theme(self.root, "liquid-dark")
        APP.processEvents()
        seg.setEnabled(False)
        before_builds = seg._track.build_count
        self.root.resize(460, 320)
        APP.processEvents()
        seg.grab()
        self.assertEqual(seg._track.build_count, before_builds)

    def test_glass_menu_preserves_sync_theme_on_show(self):
        heritage_root = w.QWidget()
        apply_theme(heritage_root, "heritage")
        menu = GlassMenu()
        menu.addAction("Item")
        menu.sync_theme(heritage_root)
        self.assertEqual(menu.property("dqTheme"), "heritage")
        menu.show()
        APP.processEvents()
        try:
            self.assertEqual(menu.property("dqTheme"), "heritage")
        finally:
            menu.close()
            heritage_root.deleteLater()

    def test_animated_progress_bar_inverted_sheen_and_clip_restoration(self):
        bar = AnimatedProgressBar(self.root)
        bar.setRange(0, 100)
        bar.setValue(30)
        bar.setInvertedAppearance(True)
        bar.setTextVisible(False)
        bar.setGeometry(10, 10, 200, 18)
        bar.show()
        APP.processEvents()

        img = bar.grab().toImage()
        empty_left = img.pixelColor(20, 2)
        filled_right = img.pixelColor(180, 2)
        # Sheen should brighten the filled right side, not the empty left side.
        self.assertGreater(filled_right.red(), empty_left.red())

    def test_collapsible_panel_reversal_preserves_child_focus(self):
        content = w.QWidget()
        lay = w.QVBoxLayout(content)
        edit = w.QLineEdit(content)
        lay.addWidget(edit)
        panel = CollapsiblePanel("Section", content=content, expanded=True, parent=self.root)
        panel.setGeometry(10, 10, 260, 160)
        panel.show()
        APP.processEvents()
        edit.setFocus()
        APP.processEvents()
        self.assertTrue(edit.hasFocus())

        # Start animated collapse (without waiting for completion), then immediately reverse.
        self.assertTrue(panel._expanded)
        panel.setExpanded(False)
        panel.setExpanded(True)
        APP.processEvents()
        self.assertTrue(panel.clip.isVisible())
        self.assertTrue(edit.hasFocus())

    def test_flow_layout_clamps_elided_label_width(self):
        box = w.QWidget(self.root)
        box.setFixedWidth(150)
        lay = FlowLayout(box, margin=4, h_spacing=4, v_spacing=4)
        lbl = ElidedLabel("/very/long/production/path/" + "segment/" * 15 + "asset.usd", parent=box)
        lay.addWidget(lbl)
        box.show()
        APP.processEvents()
        self.assertLessEqual(lbl.geometry().width(), 150)

    def test_compact_item_delegate_help_event_respects_font_role(self):
        table = w.QTableWidget(1, 1, self.root)
        table.setColumnWidth(0, 320)
        delegate = CompactItemDelegate(table)
        table.setItemDelegate(delegate)
        text = "Wide Bold Header Label"
        item = w.QTableWidgetItem(text)
        big = g.QFont(table.font())
        big.setPointSize(24)
        big.setBold(True)
        item.setFont(big)
        table.setItem(0, 0, item)
        table.show()
        APP.processEvents()

        opt = w.QStyleOptionViewItem()
        opt.rect = table.visualItemRect(item)
        opt.font = table.font()
        opt.fontMetrics = g.QFontMetrics(table.font())
        # Text fits in default font, overflows in 24pt bold font.
        self.assertLess(opt.fontMetrics.horizontalAdvance(text), opt.rect.width())
        self.assertGreater(g.QFontMetrics(big).horizontalAdvance(text), opt.rect.width())

        event = g.QHelpEvent(c.QEvent.ToolTip, opt.rect.center(), table.mapToGlobal(opt.rect.center()))
        shown = delegate.helpEvent(event, table, opt, table.model().index(0, 0))
        self.assertTrue(shown)

    def test_build_release_rejects_mismatched_tag_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "build_release.py"), "--ref", "v1.0.0", "--output", tmp],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)

    def test_performance_guard_probes_recovery_after_minimal_cooldown(self):
        import time as _t
        from zgy_ui.performance import _guard_for
        set_quality_tier(self.root, "auto")
        for _ in range(4):
            record_frame_time(self.root, 40.0)
        for _ in range(4):
            record_frame_time(self.root, 60.0)
        self.assertEqual(quality_tier(self.root), "minimal")

        _, guard = _guard_for(self.root, create=False)
        guard._minimal_since = _t.monotonic() - 10.0
        mv = MotionValue(self.root, 0.0, lambda _: None)
        mv.to(1.0, 120)
        self.assertTrue(mv.running)
        mv.settle()

    def test_flow_layout_del_tolerates_uninitialized_instance(self):
        lay = FlowLayout.__new__(FlowLayout)
        lay.__del__()

    def test_build_release_validate_archive_members_checks_py38_and_reserved_names(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_release", ROOT / "tools" / "build_release.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        validate = mod.validate_archive_members
        with self.assertRaises(ValueError):
            validate({"zgy_ui/bad.bak": b"x"})
        with self.assertRaises(ValueError):
            validate({"zgy_ui/CON.py": b"x = 1\n"})
        with self.assertRaises(ValueError):
            validate({"zgy_ui/py310.py": b"match 1:\n    case 1:\n        pass\n"})


if __name__ == "__main__":
    unittest.main()
