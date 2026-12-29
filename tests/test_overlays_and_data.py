# -*- coding: utf-8 -*-
"""Tests for tabs, tree, table, splitter, elided label, menu, dialog & tooltip."""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from importlib import import_module

from zgy_ui.qt import QtCore as c, QtGui as g, QtWidgets as w
from zgy_ui.theme import THEME_IDS, THEMES, apply_theme, stylesheet
from zgy_ui.tokens import CONTROL
from zgy_ui.motion import MotionValue, motion_scale, set_motion_scale
from zgy_ui.widgets import GlassCard
from zgy_ui.liquid import LiquidSwitch, LiquidSegments
from zgy_ui.controls import GlassSplitter, FlowLayout, ElidedLabel, CompactItemDelegate, StatusBadge
from zgy_ui.overlays import GlassMenu, GlassDialog, confirm_dialog, message_dialog, attach_tooltip

APP = w.QApplication.instance() or w.QApplication([])
QTest = import_module(w.__name__.split(".")[0] + ".QtTest").QTest


def wait(ms=180):
    loop = c.QEventLoop()
    c.QTimer.singleShot(ms, loop.quit)
    (getattr(loop, "exec", None) or loop.exec_)()
    APP.processEvents()


def rgb_dist(a, b):
    return sum(abs(x - y) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3]))


class OverlayAndDataTests(unittest.TestCase):
    def setUp(self):
        self.root = w.QWidget()
        self.root.resize(680, 560)
        self.box = w.QVBoxLayout(self.root)
        self.box.setContentsMargins(16, 16, 16, 16)
        self.box.setSpacing(10)
        apply_theme(self.root, "liquid-dark")
        self.root.show()
        APP.processEvents()

    def tearDown(self):
        set_motion_scale(self.root, 1.0)
        self.root.close()
        self.root.deleteLater()
        APP.processEvents()

    def test_qss_selectors_and_theme_invariant_metrics(self):
        required = (
            "QTabWidget::pane",
            "QTabBar::tab:hover",
            "QTabBar::tab:selected",
            "QTabBar::tab:disabled",
            "QSplitter::handle:horizontal",
            "QSplitter::handle:vertical",
            "QSplitter::handle:hover",
            "QTreeView::branch:hover",
            "QTreeView::branch:selected",
            "QTreeView::branch:open:has-children",
            "QHeaderView::section:hover",
            "QHeaderView::up-arrow",
            "QHeaderView::down-arrow",
            "QMenu::indicator:checked",
            "QMenu::right-arrow",
            "QToolTip",
            'QDialog[dqRole="dialog"]',
            "QRadioButton::indicator:checked",
            "QGroupBox::title",
            "QStatusBar",
            'QLabel[dqRole="badge"]',
        )
        for identifier in THEME_IDS:
            sheet = stylesheet(identifier)
            self.assertNotIn("{{", sheet)
            for selector in required:
                self.assertIn(selector, sheet, f"{selector} missing in {identifier}")

        tabs = w.QTabWidget()
        splitter = GlassSplitter(c.Qt.Horizontal)
        tree = w.QTreeWidget()
        tree.setHeaderLabels(["Node"])
        w.QTreeWidgetItem(tree, ["Root"])
        table = w.QTableWidget(2, 2)
        table.setHorizontalHeaderLabels(["A", "B"])
        splitter.addWidget(tree)
        splitter.addWidget(table)
        tabs.addTab(splitter, "Data")
        tabs.addTab(w.QWidget(), "More")
        self.box.addWidget(tabs)
        wait(60)
        baseline = (tabs.geometry(), splitter.geometry(), tree.geometry(), table.geometry())
        for identifier in THEME_IDS:
            apply_theme(self.root, identifier)
            wait(40)
            self.assertEqual(
                (tabs.geometry(), splitter.geometry(), tree.geometry(), table.geometry()),
                baseline,
                identifier,
            )
            self.assertFalse(self.root.grab().isNull())
        self.assertEqual(APP.styleSheet(), "")

    def test_glass_splitter_handles_hover_orientation_and_disabled(self):
        splitter = GlassSplitter(c.Qt.Horizontal)
        left = w.QLabel("Left")
        right = w.QLabel("Right")
        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setSizes([200, 400])
        self.box.addWidget(splitter, 1)
        wait(60)
        self.assertEqual(splitter.handleWidth(), CONTROL["splitter_handle"])
        handle = splitter.handle(1)
        geometry = c.QRect(handle.geometry())

        pt = handle.rect().center()
        APP.sendEvent(handle, g.QEnterEvent(c.QPointF(pt), c.QPointF(pt), c.QPointF(handle.mapToGlobal(pt))))
        wait(160)
        self.assertGreater(handle._feedback.hover.value, 0.8)
        self.assertEqual(handle.geometry(), geometry)
        self.assertFalse(splitter.grab().isNull())

        handle.setEnabled(False)
        APP.processEvents()
        self.assertFalse(handle._feedback.hover.running)
        self.assertEqual(handle._feedback.hover.value, 0.0)
        handle.setEnabled(True)

        vsplit = GlassSplitter(c.Qt.Vertical)
        vsplit.addWidget(w.QLabel("Top"))
        vsplit.addWidget(w.QLabel("Bottom"))
        self.box.addWidget(vsplit, 1)
        wait(60)
        self.assertFalse(vsplit.grab().isNull())

    def test_elided_label_truncation_tooltip_and_large_font(self):
        long_path = "T:/studio/projects/hero_character/caches/alembic/shot_042_v018_final_published_hair_curves.abc"
        elided = ElidedLabel(long_path, c.Qt.ElideMiddle)
        self.box.addWidget(elided)
        self.box.addStretch(1)
        self.root.resize(260, 320)
        wait(60)
        self.assertEqual(elided.fullText(), long_path)
        self.assertEqual(elided.accessibleName(), long_path)
        self.assertNotEqual(elided.text(), long_path)
        self.assertLessEqual(elided.width(), self.root.width())
        self.assertEqual(elided.toolTip(), long_path)

        # Expanding wide enough removes the auto-tooltip.
        elided.setText("Short label")
        wait(40)
        self.assertEqual(elided.text(), "Short label")
        self.assertEqual(elided.toolTip(), "")

        # Explicit user tooltip is never overwritten by auto-elision.
        elided.setToolTip("Custom help")
        elided.setText(long_path)
        wait(40)
        self.assertNotEqual(elided.text(), long_path)
        self.assertEqual(elided.toolTip(), "Custom help")

        # Large font still elides cleanly without overflowing narrow parent.
        big = g.QFont(elided.font())
        big.setPixelSize(24)
        elided.setFont(big)
        elided.setElideMode(c.Qt.ElideRight)
        wait(40)
        self.assertLessEqual(elided.width(), self.root.width())
        self.assertFalse(elided.grab().isNull())

    def test_glass_menu_theme_mask_submenu_and_keyboard(self):
        apply_theme(self.root, "heritage")
        menu = GlassMenu(self.root)
        triggered = []
        act1 = menu.addAction("Run")
        act1.triggered.connect(lambda: triggered.append("run"))
        act2 = menu.addAction("Pin")
        act2.setCheckable(True)
        act2.setChecked(True)
        menu.addSeparator()
        sub = menu.addGlassMenu("Submenu")
        sub.addAction("Nested")
        disabled = menu.addAction("Disabled")
        disabled.setEnabled(False)

        self.assertEqual(menu.property("dqTheme"), "heritage")
        self.assertEqual(sub.property("dqTheme"), "heritage")

        menu.popup(self.root.mapToGlobal(c.QPoint(40, 40)))
        wait(100)
        self.assertTrue(menu.isVisible())
        region = menu.mask()
        self.assertFalse(region.isEmpty())
        bounds = region.boundingRect()
        for corner in (bounds.topLeft(), bounds.topRight(), bounds.bottomLeft(), bounds.bottomRight()):
            self.assertFalse(region.contains(corner), corner)
        self.assertTrue(region.contains(bounds.center()))
        for act in (act1, act2, disabled):
            rect = menu.actionGeometry(act)
            self.assertTrue(region.contains(rect.center()), act.text())
        self.assertFalse(menu.grab().isNull())

        # Native keyboard navigation: Down selects first action, Return triggers it.
        QTest.keyClick(menu, c.Qt.Key_Down)
        QTest.keyClick(menu, c.Qt.Key_Return)
        APP.processEvents()
        self.assertEqual(triggered, ["run"])
        self.assertFalse(menu.isVisible())
        self.assertFalse(menu._resync.isActive())

        # Theme updates automatically on next show when parent switches theme.
        apply_theme(self.root, "liquid-dark")
        menu.popup(self.root.mapToGlobal(c.QPoint(40, 40)))
        wait(80)
        self.assertEqual(menu.property("dqTheme"), "liquid-dark")
        QTest.keyClick(menu, c.Qt.Key_Escape)
        APP.processEvents()
        self.assertFalse(menu.isVisible())
        self.assertEqual(APP.styleSheet(), "")

    def test_glass_dialog_inheritance_keyboard_and_clean_destroy(self):
        apply_theme(self.root, "heritage")
        set_motion_scale(self.root, 0.0)
        dlg = confirm_dialog(self.root, "Confirm reset", "Reset settings to defaults?", confirm_text="Reset")
        self.assertEqual(dlg.property("dqTheme"), "heritage")
        self.assertEqual(motion_scale(dlg), 0.0)
        self.assertEqual(APP.styleSheet(), "")

        dlg.show()
        wait(60)
        self.assertFalse(dlg.grab().isNull())
        QTest.keyClick(dlg, c.Qt.Key_Escape)
        APP.processEvents()
        self.assertEqual(dlg.result(), w.QDialog.Rejected)
        self.assertFalse(any(m.running for m in dlg.findChildren(MotionValue)))
        dlg.deleteLater()
        APP.processEvents()

        # Repeated open/accept/destroy cycles with motion enabled leave 0 running animations.
        set_motion_scale(self.root, 1.0)
        apply_theme(self.root, "liquid-dark")
        calls = []
        for idx in range(10):
            custom = GlassDialog("Dialog " + str(idx), "Subtitle " * 6, self.root)
            custom.body.addWidget(w.QLineEdit("value"))
            ok_btn = custom.add_action("OK", lambda i=idx: calls.append(i), kind="primary", accept=True, default=True)
            custom.resize(280, 220)
            custom.show()
            APP.processEvents()
            self.assertLessEqual(custom.title_label.width(), custom.width())
            ok_btn.click()
            APP.processEvents()
            self.assertEqual(custom.result(), w.QDialog.Accepted)
            self.assertFalse(any(m.running for m in custom.findChildren(MotionValue)))
            custom.deleteLater()
        APP.processEvents()
        self.assertEqual(calls, list(range(10)))

        info = message_dialog(self.root, "Notice", "Done.")
        info.show()
        APP.processEvents()
        info.action_buttons()[0].click()
        APP.processEvents()
        self.assertEqual(info.result(), w.QDialog.Accepted)
        info.deleteLater()
        APP.processEvents()

    def test_attach_tooltip_and_data_view_interactions(self):
        btn = w.QPushButton("Tip")
        attach_tooltip(btn, "Line 1 <tag> & detail\nLine 2")
        self.assertEqual(btn.toolTip(), "<qt>Line 1 &lt;tag&gt; &amp; detail<br/>Line 2</qt>")
        attach_tooltip(btn, "")
        self.assertEqual(btn.toolTip(), "")

        tree = w.QTreeWidget()
        tree.setHeaderLabels(["Item"])
        parent_item = w.QTreeWidgetItem(tree, ["Group"])
        c1 = w.QTreeWidgetItem(parent_item, ["Alpha"])
        c2 = w.QTreeWidgetItem(parent_item, ["Beta"])
        c2.setFlags(c2.flags() & ~c.Qt.ItemIsEnabled)
        parent_item.setExpanded(True)
        self.box.addWidget(tree)

        table = w.QTableWidget(3, 2)
        table.setHorizontalHeaderLabels(["Name", "Order"])
        for row_i, (name, order) in enumerate((("Charlie", "3"), ("Alpha", "1"), ("Bravo", "2"))):
            table.setItem(row_i, 0, w.QTableWidgetItem(name))
            table.setItem(row_i, 1, w.QTableWidgetItem(order))
        table.setSortingEnabled(True)
        self.box.addWidget(table)
        wait(60)

        tree.setCurrentItem(c1)
        self.assertIs(tree.currentItem(), c1)
        self.assertFalse(bool(c2.flags() & c.Qt.ItemIsEnabled))

        table.sortItems(0, c.Qt.AscendingOrder)
        self.assertEqual([table.item(r, 0).text() for r in range(3)], ["Alpha", "Bravo", "Charlie"])
        self.assertEqual([table.item(r, 1).text() for r in range(3)], ["1", "2", "3"])
        self.assertFalse(self.root.grab().isNull())
        self.assertEqual(APP.styleSheet(), "")

    def test_flat_theme_switch_and_segments_track_contrast(self):
        card = GlassCard("Flat contrast")
        sw_disabled = LiquidSwitch("Locked")
        sw_disabled.setChecked(True)
        sw_disabled.setEnabled(False)
        seg = LiquidSegments(["One", "Two", "Three"])
        card.content.addWidget(sw_disabled)
        card.content.addWidget(seg)
        self.box.addWidget(card)
        for identifier in ("daiqing-dark", "heritage"):
            apply_theme(self.root, identifier)
            wait(80)
            surface = g.QColor(THEMES[identifier]["surface"])
            # Left side of disabled switch track (empty side while thumb is right)
            sw_img = sw_disabled.grab().toImage()
            track_px = sw_img.pixelColor(12, sw_disabled.height() // 2)
            self.assertGreater(rgb_dist(track_px, surface), 12, identifier)
            # Unselected right segment track must be distinguishable from card surface
            seg_img = seg.grab().toImage()
            seg_px = seg_img.pixelColor(seg.width() - 16, seg.height() // 2)
            self.assertGreater(rgb_dist(seg_px, surface), 12, identifier)

    def test_compact_item_delegate_roles_editing_elided_tooltip_and_themes(self):
        table = w.QTableWidget(2, 2)
        table.setHorizontalHeaderLabels(["Path", "Status"])
        delegate = CompactItemDelegate(table, row_height=26)
        table.setItemDelegate(delegate)
        table.setColumnWidth(0, 90)
        table.setColumnWidth(1, 90)

        long_path = "T:/studio/projects/hero_asset/caches/alembic/very_long_asset_name_v018.abc"
        pm = g.QPixmap(16, 16)
        pm.fill(g.QColor("#78C2D4"))
        item0 = w.QTableWidgetItem(g.QIcon(pm), long_path)
        item0.setData(c.Qt.TextAlignmentRole, c.Qt.AlignVCenter | c.Qt.AlignLeft)
        item1 = w.QTableWidgetItem("Ready")
        item1.setForeground(g.QColor("#A8DCC7"))
        item2 = w.QTableWidgetItem("Locked")
        item2.setFlags(item2.flags() & ~c.Qt.ItemIsEnabled)
        item3 = w.QTableWidgetItem("Explicit tip")
        item3.setToolTip("Custom role tip")

        table.setItem(0, 0, item0)
        table.setItem(0, 1, item1)
        table.setItem(1, 0, item2)
        table.setItem(1, 1, item3)
        table.selectRow(0)
        self.box.addWidget(table)
        wait(60)

        # Theme invariance of sizeHint & cached color refresh across all themes.
        opt = w.QStyleOptionViewItem()
        opt.font = table.font()
        opt.fontMetrics = g.QFontMetrics(opt.font)
        idx0 = table.model().index(0, 0)
        hint0 = delegate.sizeHint(opt, idx0)
        self.assertGreaterEqual(hint0.height(), 26)
        grabs = []
        for identifier in THEME_IDS:
            apply_theme(self.root, identifier)
            wait(40)
            self.assertEqual(delegate.sizeHint(opt, idx0), hint0)
            img = table.grab().toImage()
            self.assertFalse(img.isNull())
            grabs.append(img)
        self.assertNotEqual(grabs[0], grabs[1])

        # Native inline editing remains intact via QStyledItemDelegate.
        editor = delegate.createEditor(table.viewport(), opt, idx0)
        self.assertIsNotNone(editor)
        editor.deleteLater()

        # helpEvent returns True and shows tooltip for elided text without explicit ToolTipRole.
        rect0 = table.visualRect(idx0)
        opt.rect = rect0
        ev = g.QHelpEvent(c.QEvent.ToolTip, rect0.center(), table.viewport().mapToGlobal(rect0.center()))
        self.assertTrue(delegate.helpEvent(ev, table, opt, idx0))

        # Explicit ToolTipRole delegates to Qt's standard handling without clobbering.
        idx3 = table.model().index(1, 1)
        rect3 = table.visualRect(idx3)
        opt.rect = rect3
        ev3 = g.QHelpEvent(c.QEvent.ToolTip, rect3.center(), table.viewport().mapToGlobal(rect3.center()))
        delegate.helpEvent(ev3, table, opt, idx3)
        w.QToolTip.hideText()
        self.assertEqual(APP.styleSheet(), "")

    def test_status_badge_radio_and_groupbox_across_themes(self):
        group = w.QGroupBox("Options")
        gl = w.QHBoxLayout(group)
        r1 = w.QRadioButton("Alpha")
        r1.setChecked(True)
        r2 = w.QRadioButton("Beta")
        r3 = w.QRadioButton("Locked")
        r3.setEnabled(False)
        badge = StatusBadge("Ready", "success")
        for item in (r1, r2, r3, badge):
            gl.addWidget(item)
        self.box.addWidget(group)
        wait(40)
        self.assertEqual(badge.tone(), "success")
        badge.setTone("warning")
        self.assertEqual(badge.tone(), "warning")
        badge.setTone("unknown")
        self.assertEqual(badge.tone(), "neutral")
        for identifier in THEME_IDS:
            apply_theme(self.root, identifier)
            wait(30)
            self.assertFalse(group.grab().isNull())
        self.assertEqual(APP.styleSheet(), "")

    def test_flow_layout_wraps_and_splitter_auto_stacks_when_narrow(self):
        container = w.QWidget()
        flow = FlowLayout(container, margin=4, h_spacing=6, v_spacing=6)
        buttons = []
        for i in range(6):
            b = w.QPushButton(f"Action {i}")
            b.setMinimumWidth(90)
            flow.addWidget(b)
            buttons.append(b)
        self.box.addWidget(container)

        splitter = GlassSplitter(c.Qt.Horizontal, stack_below=460)
        splitter.addWidget(w.QLabel("Left pane"))
        splitter.addWidget(w.QLabel("Right pane"))
        self.box.addWidget(splitter, 1)

        # Wide: single or few rows, horizontal splitter.
        self.root.resize(680, 520)
        wait(60)
        self.assertEqual(splitter.orientation(), c.Qt.Horizontal)
        wide_y_rows = {b.geometry().y() for b in buttons}

        # Narrow: buttons wrap cleanly inside container width (zero right overflow),
        # and splitter automatically stacks vertically.
        self.root.resize(320, 520)
        wait(60)
        self.assertEqual(splitter.orientation(), c.Qt.Vertical)
        narrow_y_rows = {b.geometry().y() for b in buttons}
        self.assertGreater(len(narrow_y_rows), len(wide_y_rows))
        for b in buttons:
            self.assertLessEqual(b.geometry().right(), container.width())

        # Widening restores horizontal orientation cleanly.
        self.root.resize(680, 520)
        wait(60)
        self.assertEqual(splitter.orientation(), c.Qt.Horizontal)


if __name__ == "__main__":
    unittest.main()
