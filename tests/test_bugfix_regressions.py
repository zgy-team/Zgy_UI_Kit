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

    def test_motion_value_noop_does_not_burn_minimal_recovery_cooldown(self):
        from zgy_ui.performance import _guard_for
        set_quality_tier(self.root, "auto")
        for _ in range(4):
            record_frame_time(self.root, 40.0)
        for _ in range(4):
            record_frame_time(self.root, 60.0)
        self.assertEqual(quality_tier(self.root), "minimal")

        _, guard = _guard_for(self.root, create=False)
        guard._minimal_since = time.monotonic() - 10.0
        noop = MotionValue(self.root, 0.0, lambda _: None)
        noop.to(0.0, 120)
        real = MotionValue(self.root, 0.0, lambda _: None)
        real.to(1.0, 120)
        self.assertTrue(real.running)
        real.settle()

    def test_liquid_segments_pill_aligns_with_unequal_width_buttons(self):
        seg = LiquidSegments(["A", "Very Long Production Segment Label Here", "B"], self.root)
        seg.setGeometry(10, 10, 320, 36)
        seg.show()
        APP.processEvents()
        seg.setCurrentIndex(1)
        seg._offset.settle()
        expected = c.QRectF(seg._buttons[1].geometry()).adjusted(1, 1, -1, -1)
        actual = seg._segment_rect(1.0)
        self.assertAlmostEqual(actual.x(), expected.x(), delta=1.0)
        self.assertAlmostEqual(actual.width(), expected.width(), delta=1.0)

    def test_search_field_readonly_ignores_escape(self):
        from zgy_ui.controls import SearchField
        sf = SearchField(text="readonly-text", parent=self.root)
        sf.setReadOnly(True)
        sf.show()
        APP.processEvents()
        edited = []
        sf.textEdited.connect(edited.append)
        QTest.keyClick(sf, c.Qt.Key_Escape)
        self.assertEqual(sf.text(), "readonly-text")
        self.assertEqual(edited, [])

    def test_glass_menu_survives_deleted_theme_source_and_preserves_explicit_sync(self):
        holder = w.QWidget()
        apply_theme(holder, "heritage")
        child_src = w.QWidget(holder)
        menu = GlassMenu(self.root)
        menu.addAction("Item")
        menu.sync_theme(child_src)
        self.assertEqual(menu.property("dqTheme"), "heritage")
        menu.show()
        APP.processEvents()
        try:
            self.assertEqual(menu.property("dqTheme"), "heritage")
        finally:
            menu.close()

        holder.deleteLater()
        APP.processEvents()
        try:
            shiboken = __import__("shiboken6")
            if shiboken.isValid(holder):
                shiboken.delete(holder)
        except Exception:
            pass
        menu.sync_theme()

    def test_compact_item_delegate_handles_non_widget_qobject_parent(self):
        parent_obj = c.QObject(self.root)
        delegate = CompactItemDelegate(parent_obj)
        model = g.QStandardItemModel(1, 1)
        model.setItem(0, 0, g.QStandardItem("Row"))
        img = g.QImage(120, 32, g.QImage.Format_ARGB32_Premultiplied)
        img.fill(0)
        painter = g.QPainter(img)
        opt = w.QStyleOptionViewItem()
        opt.rect = c.QRect(0, 0, 120, 28)
        opt.widget = None
        try:
            delegate.paint(painter, opt, model.index(0, 0))
        finally:
            painter.end()

    def test_frosted_bg_ensures_blur_and_minimal_disables_button_backdrop(self):
        import zgy_ui.liquid as liquid_mod
        from zgy_ui.liquid import LiquidComboBox, _draw_frosted_bg
        from zgy_ui.material import backdrop_for
        from zgy_ui.widgets import MotionButton

        red = g.QImage(200, 120, g.QImage.Format_ARGB32_Premultiplied)
        red.fill(g.QColor(255, 0, 0))
        set_liquid_backdrop(self.root, red)
        backdrop = backdrop_for(self.root)
        orig_np = liquid_mod.np
        try:
            liquid_mod.np = None
            btn = LiquidButton("Go", self.root)
            btn.setGeometry(10, 10, 100, 34)
            btn.show()
            APP.processEvents()
            img = g.QImage(100, 34, g.QImage.Format_ARGB32_Premultiplied)
            img.fill(0)
            p = g.QPainter(img)
            try:
                ok = _draw_frosted_bg(p, btn, c.QRectF(0, 0, 100, 34), 8.0, backdrop)
            finally:
                p.end()
            self.assertTrue(ok)
            self.assertIsNotNone(backdrop.blurred)
        finally:
            liquid_mod.np = orig_np

        set_quality_tier(self.root, "minimal")
        for widget in (
            LiquidButton("Go", self.root),
            MotionButton("Go", self.root),
            LiquidComboBox(self.root),
        ):
            widget.setGeometry(10, 10, 100, 34)
            widget.show()
            APP.processEvents()
            px = widget.grab().toImage().pixelColor(12, 8)
            self.assertLess(px.red() - px.blue(), 60, msg=f"{type(widget).__name__} leaked red backdrop in minimal tier")

    def test_motion_slider_orientation_inverted_and_hide_clears_drag(self):
        slider = MotionSlider(c.Qt.Horizontal, self.root)
        slider.setRange(0, 100)
        slider.setValue(10)
        slider.setInvertedAppearance(True)
        slider.resize(200, 30)
        slider.show()
        APP.processEvents()
        img = slider.grab().toImage()
        left_px = img.pixelColor(28, slider.height() // 2)
        right_px = img.pixelColor(172, slider.height() // 2)
        self.assertGreater(right_px.red(), left_px.red() + 40)

        slider.setOrientation(c.Qt.Vertical)
        self.assertFalse(slider._horizontal)
        self.assertLess(slider.sizeHint().width(), slider.sizeHint().height())

        slider.setOrientation(c.Qt.Horizontal)
        slider.resize(200, 30)
        APP.processEvents()
        QTest.mousePress(slider, c.Qt.LeftButton, pos=c.QPoint(100, 15))
        self.assertTrue(slider._dragging)
        slider.hide()
        slider.show()
        self.assertFalse(slider._dragging)

    def test_lens_cache_and_glass_checkbox_clear_on_flat_theme_switch(self):
        from zgy_ui.widgets import GlassCheckBox
        set_liquid_backdrop(self.root, ambient_backdrop())
        btn = LiquidButton("Go", self.root)
        btn.setGeometry(10, 10, 100, 34)
        chk = GlassCheckBox("Task", self.root)
        chk.setProperty("dqRole", "task")
        chk.setGeometry(10, 56, 160, 34)
        btn.show()
        chk.show()
        APP.processEvents()
        self.root.grab()
        self.assertIsNotNone(btn._lens.pixmap)
        self.assertIsNotNone(chk._task_optics.pixmap)

        apply_theme(self.root, "heritage")
        APP.processEvents()
        self.root.grab()
        self.assertIsNone(btn._lens.pixmap)
        self.assertIsNone(chk._task_optics.pixmap)

    def test_sync_tokens_includes_liquid_light_in_reduced_quality_css(self):
        css = (ROOT / "web" / "packages" / "tokens" / "styles" / "tokens.css").read_text(encoding="utf-8")
        self.assertIn('[data-zgy-theme="liquid-light"][data-zgy-quality="reduced"]', css)

    def test_build_release_validator_matches_updater_rules_and_refs_tags(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_release", ROOT / "tools" / "build_release.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        validate = mod.validate_archive_members
        with self.assertRaises(ValueError):
            validate({"zgy_ui/Resources/a.svg": b"<svg/>", "zgy_ui/resources/b.svg": b"<svg/>"})
        with self.assertRaises(ValueError):
            validate({"zgy_ui/dir./a.py": b"x = 1\n"})
        with self.assertRaises(ValueError):
            validate({"zgy_ui/has space.py": b"x = 1\n"})
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "build_release.py"), "--ref", "refs/tags/v1.0.0", "--output", tmp],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc.returncode, 0)


    def test_maya_gui_verify_preserves_preexisting_host_qss(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("maya_gui_verify", ROOT / "tools" / "maya_gui_verify.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        prev = APP.styleSheet()
        try:
            APP.setStyleSheet("QWidget { color: #eeeeee; }")
            checked, ok = mod._verify_matrix(self.root)
            self.assertEqual(len(checked), 9)
            self.assertTrue(ok)
        finally:
            APP.setStyleSheet(prev)

    def test_motion_button_frosted_fallback_without_numpy_ensures_backdrop(self):
        import zgy_ui.liquid as liq
        from zgy_ui.material import backdrop_for
        from zgy_ui.widgets import MotionButton
        orig_np = liq.np
        try:
            liq.np = None
            img = g.QImage(120, 80, g.QImage.Format_ARGB32)
            img.fill(g.QColor(220, 40, 40))
            set_liquid_backdrop(self.root, img)
            btn = MotionButton("Go", self.root)
            btn.setGeometry(10, 10, 90, 34)
            btn.show()
            backdrop = backdrop_for(self.root)
            self.assertIsNotNone(backdrop)
            backdrop.blurred = None
            btn.grab()
            self.assertIsNotNone(backdrop.blurred)
        finally:
            liq.np = orig_np

    def test_all_lens_caches_clear_on_flat_minimal_or_disabled(self):
        from zgy_ui.liquid import LiquidComboBox, LiquidSegments, LiquidSwitch
        from zgy_ui.widgets import MotionButton
        set_liquid_backdrop(self.root, ambient_backdrop())
        mb = MotionButton("Run", self.root)
        mb.setGeometry(10, 10, 100, 34)
        lb = LiquidButton("Go", self.root)
        lb.setGeometry(120, 10, 100, 34)
        sw = LiquidSwitch("Enable", self.root)
        sw.setGeometry(10, 56, 56, 28)
        sg = LiquidSegments(["A", "B"], self.root)
        sg.setGeometry(80, 56, 160, 34)
        cb = LiquidComboBox(self.root)
        cb.addItems(["One", "Two"])
        cb.setGeometry(10, 100, 140, 34)
        for wdg in (mb, lb, sw, sg, cb):
            wdg.show()
        APP.processEvents()
        self.root.grab()
        self.assertIsNotNone(mb._optics.pixmap)
        self.assertIsNotNone(lb._lens.pixmap)
        self.assertIsNotNone(sw._track.pixmap)
        self.assertIsNotNone(sg._track.pixmap)
        self.assertIsNotNone(cb._lens.pixmap)

        lb.setEnabled(False)
        apply_theme(self.root, "heritage")
        APP.processEvents()
        self.root.grab()
        self.assertIsNone(mb._optics.pixmap)
        self.assertIsNone(lb._lens.pixmap)
        self.assertIsNone(sw._track.pixmap)
        self.assertIsNone(sg._track.pixmap)
        self.assertIsNone(cb._lens.pixmap)


    def test_maya_gui_verify_handles_uninitialized_maya_cmds_stub(self):
        import importlib.util
        import types
        spec = importlib.util.spec_from_file_location("maya_gui_verify", ROOT / "tools" / "maya_gui_verify.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        fake_maya = types.ModuleType("maya")
        fake_cmds = types.ModuleType("maya.cmds")
        fake_maya.cmds = fake_cmds
        saved_maya = sys.modules.get("maya")
        saved_cmds = sys.modules.get("maya.cmds")
        try:
            sys.modules["maya"] = fake_maya
            sys.modules["maya.cmds"] = fake_cmds
            report = mod.run(dock=False)
            self.assertIn("Zero global QSS pollution: `PASS`", report)
            self.assertIn("Maya: `none`", report)
        finally:
            if saved_maya is None:
                sys.modules.pop("maya", None)
            else:
                sys.modules["maya"] = saved_maya
            if saved_cmds is None:
                sys.modules.pop("maya.cmds", None)
            else:
                sys.modules["maya.cmds"] = saved_cmds


if __name__ == "__main__":
    unittest.main()
