# -*- coding: utf-8 -*-
"""Adaptive performance degradation, zero-Qt import & Blender companion tests."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from zgy_ui.qt import QtCore as c, QtGui as g, QtWidgets as w
from zgy_ui.theme import apply_theme
from zgy_ui.performance import (
    QUALITY_TIERS,
    quality_tier,
    quality_mode,
    set_quality_tier,
    record_frame_time,
    performance_snapshot,
    reset_performance,
)
from zgy_ui.motion import MotionValue, active_motion_count
from zgy_ui.liquid import LiquidButton, LiquidComboBox, available, render_lens, set_liquid_backdrop
from zgy_ui.widgets import GlassCard, SidebarPages
from zgy_ui.controls import MotionSlider
from zgy_ui.overlays import GlassDialog

APP = w.QApplication.instance() or w.QApplication([])
ROOT_DIR = Path(__file__).resolve().parent.parent


def wait(ms=120):
    loop = c.QEventLoop()
    c.QTimer.singleShot(ms, loop.quit)
    (getattr(loop, "exec", None) or loop.exec_)()
    APP.processEvents()


class PerformanceAndHostTests(unittest.TestCase):
    def setUp(self):
        self.root = w.QWidget()
        self.root.resize(620, 480)
        self.box = w.QVBoxLayout(self.root)
        apply_theme(self.root, "liquid-dark")
        self.root.show()
        APP.processEvents()

    def tearDown(self):
        reset_performance(self.root)
        self.root.close()
        self.root.deleteLater()
        APP.processEvents()

    def test_hysteresis_degrade_recover_and_window_scope(self):
        other = w.QWidget()
        other.resize(300, 200)
        apply_theme(other, "liquid-dark")
        other.show()
        APP.processEvents()
        try:
            self.assertEqual(quality_tier(self.root), "full")
            self.assertEqual(quality_mode(self.root), "auto")
            self.assertEqual(QUALITY_TIERS, ("full", "reduced", "minimal"))

            # Single or double spikes do not oscillate quality.
            for ms in (40.0, 12.0, 40.0, 12.0):
                record_frame_time(self.root, ms)
            self.assertEqual(quality_tier(self.root), "full")

            # Sustained slow frames degrade full -> reduced, scoped to self.root only.
            for _ in range(4):
                record_frame_time(self.root, 38.0)
            self.assertEqual(quality_tier(self.root), "reduced")
            self.assertEqual(quality_tier(other), "full")

            # Further severe pressure degrades reduced -> minimal.
            for _ in range(4):
                record_frame_time(self.root, 58.0)
            self.assertEqual(quality_tier(self.root), "minimal")
            self.assertEqual(quality_tier(other), "full")

            # Sustained fast frames recover step by step: minimal -> reduced -> full.
            for _ in range(8):
                record_frame_time(self.root, 12.0)
            self.assertEqual(quality_tier(self.root), "reduced")
            for _ in range(8):
                record_frame_time(self.root, 10.0)
            self.assertEqual(quality_tier(self.root), "full")

            snap = performance_snapshot(self.root)
            self.assertEqual(snap["degrade_count"], 2)
            self.assertEqual(snap["recover_count"], 2)
            self.assertEqual(snap["tier"], "full")

            # Non-finite or absurd pause glitches are ignored safely.
            record_frame_time(self.root, float("nan"))
            record_frame_time(self.root, 5000.0)
            self.assertEqual(quality_tier(self.root), "full")

            with self.assertRaises(ValueError):
                set_quality_tier(self.root, "ultra")
        finally:
            other.close()
            other.deleteLater()
            APP.processEvents()

    def test_degraded_motion_budget_optical_fallback_and_dialog_inheritance(self):
        card = GlassCard("Adaptive")
        btn = LiquidButton("Action")
        combo = LiquidComboBox()
        combo.addItems(["A", "B"])
        slider = MotionSlider()
        slider.setRange(0, 100)
        slider.setValue(10)
        nav = SidebarPages()
        nav.addTab(w.QLabel("P0"), "P0")
        nav.addTab(w.QLabel("P1"), "P1")
        for item in (btn, combo, slider):
            card.content.addWidget(item)
        self.box.addWidget(card)
        self.box.addWidget(nav)
        wait(120)
        self.root.grab()

        # Reduced tier halves animation budget (6 -> 3) and shrinks lens resolution.
        set_quality_tier(self.root, "reduced")
        self.assertEqual(quality_tier(self.root), "reduced")
        motions = [MotionValue(self.root, 0.0, lambda _v: None) for _ in range(6)]
        for m in motions:
            m.to(1.0, 300)
        self.assertLessEqual(active_motion_count(self.root), 3)
        for m in motions:
            m.settle()

        if available():
            image = g.QImage(200, 120, g.QImage.Format_RGB32)
            image.fill(g.QColor("#204060"))
            set_liquid_backdrop(self.root, image)
            back = self.root._zgy_material_backdrop
            full_pm = render_lens(back, c.QRectF(10, 10, 300, 80), 16.0, quality="full")
            reduced_pm = render_lens(back, c.QRectF(10, 10, 300, 80), 16.0, quality="reduced")
            minimal_pm = render_lens(back, c.QRectF(10, 10, 300, 80), 16.0, quality="minimal")
            self.assertIsNotNone(full_pm)
            self.assertIsNotNone(reduced_pm)
            self.assertLess(reduced_pm.width(), full_pm.width())
            self.assertIsNone(minimal_pm)

        # Minimal tier skips optical caches and snaps transitions while keeping logic intact.
        set_quality_tier(self.root, "minimal")
        APP.processEvents()
        self.root.grab()
        self.assertIsNone(btn._lens.pixmap)
        self.assertIsNone(card._material_pixmap)
        slider.setValue(75)
        self.assertEqual(slider.value(), 75)
        self.assertFalse(slider._visual.running)
        self.assertAlmostEqual(slider._visual.value, 0.75, places=3)
        nav.setCurrentIndex(1)
        self.assertEqual(nav.currentIndex(), 1)
        self.assertFalse(nav.page_cue.isVisible())

        # Dialog inherits parent quality mode.
        dlg = GlassDialog("Quality", "", self.root)
        self.assertEqual(quality_mode(dlg), "minimal")
        self.assertEqual(quality_tier(dlg), "minimal")
        dlg.close()
        dlg.deleteLater()
        APP.processEvents()

        # Restoring auto returns full quality cleanly.
        set_quality_tier(self.root, "auto")
        self.assertEqual(quality_tier(self.root), "full")
        self.assertEqual(APP.styleSheet(), "")

    def test_top_level_import_does_not_load_qt_and_lazy_exports_work(self):
        code = (
            "import sys, zgy_ui; "
            "assert 'PySide6' not in sys.modules and 'PySide2' not in sys.modules; "
            "assert zgy_ui.__version__ == '1.18.0'; "
            "assert 'liquid-dark' in zgy_ui.THEME_IDS; "
            "assert zgy_ui.TOKENS['schema'] == 1; "
            "print('NO_QT_IMPORT_OK')"
        )
        out = subprocess.check_output(
            [sys.executable, "-B", "-c", code],
            cwd=str(ROOT_DIR),
            text=True,
        )
        self.assertIn("NO_QT_IMPORT_OK", out)

        import zgy_ui
        for name in ("GlassDialog", "GlassMenu", "GlassSplitter", "FlowLayout", "ElidedLabel", "CompactItemDelegate", "StatusBadge", "SearchField", "MotionSlider", "ambient_backdrop"):
            self.assertIsNotNone(getattr(zgy_ui, name), name)
        with self.assertRaises(AttributeError):
            getattr(zgy_ui, "NoSuchWidget")

    def test_blender_companion_stdlib_import_and_roundtrip_pipe(self):
        # Importing blender_companion from a host without Qt never imports PySide.
        code = (
            "import sys; sys.path.insert(0, 'examples'); "
            "import blender_companion; "
            "assert 'PySide6' not in sys.modules and 'PySide2' not in sys.modules; "
            "print('BLENDER_CLIENT_STDLIB_OK')"
        )
        out = subprocess.check_output(
            [sys.executable, "-B", "-c", code],
            cwd=str(ROOT_DIR),
            text=True,
        )
        self.assertIn("BLENDER_CLIENT_STDLIB_OK", out)

        # Full subprocess JSON-lines pipe round-trip against offscreen Qt companion.
        from examples.blender_companion import run_demo_pipe
        result = run_demo_pipe(sys.executable)
        self.assertEqual(result["ready"]["event"], "ready")
        self.assertEqual(result["pong"]["version"], "1.18.0")
        self.assertEqual(result["updated"]["count"], 3)
        self.assertEqual(result["themed"]["theme"], "heritage")
        self.assertEqual(result["selected"]["name"], "Camera")

    def test_maya_gui_verify_standalone_smoke(self):
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen")
        res = subprocess.run(
            [sys.executable, str(ROOT_DIR / "tools" / "maya_gui_verify.py"), "--standalone-check"],
            cwd=str(ROOT_DIR),
            env=env,
            text=True,
            capture_output=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("MAYA_GUI_VERIFY_PASS", res.stdout)


if __name__ == "__main__":
    unittest.main()
