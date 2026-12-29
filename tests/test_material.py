# -*- coding: utf-8 -*-
"""Prove frosted surfaces sample the same cached backdrop, not per-frame blur."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import unittest
from zgy_ui.qt import QtWidgets as w, QtCore as c, QtGui as g
from zgy_ui.theme import apply_theme
from zgy_ui.material import GlassSurface, MaterialBackdrop, backdrop_for
from zgy_ui.widgets import GlassCard, SidebarPages
from zgy_ui.components import AnimatedSwitch

APP=w.QApplication.instance() or w.QApplication([])


def wait(ms=240):
    loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit)
    (getattr(loop,"exec",None) or loop.exec_)();APP.processEvents()


class MaterialTests(unittest.TestCase):
    def setUp(self):
        self.root=w.QWidget();self.root.resize(820,520)
        self.layout=w.QVBoxLayout(self.root)
        self.layout.setContentsMargins(12,12,12,12)
        apply_theme(self.root,"liquid-dark")
        self.root.show();APP.processEvents()
    def tearDown(self):
        self.root.close();self.root.deleteLater();APP.processEvents()

    def test_blurred_material_shared_once_across_panes_and_animation(self):
        from zgy_ui.liquid import set_liquid_backdrop
        image=g.QImage(128,128,g.QImage.Format_RGB32);image.fill(g.QColor("#0a1928"))
        painter=g.QPainter(image);painter.fillRect(0,0,64,128,g.QColor("#98cada"));painter.end()
        set_liquid_backdrop(self.root,image)
        row=w.QHBoxLayout();self.layout.addLayout(row)
        a=GlassCard("第一块");b=GlassCard("第二块")
        switch=AnimatedSwitch("开关");a.content.addWidget(switch)
        b.content.addWidget(w.QLabel("另一个区域"))
        row.addWidget(a);row.addWidget(b)
        APP.processEvents();self.root.grab()
        back=self.root._zgy_material_backdrop
        self.assertIs(backdrop_for(a),back);self.assertIs(backdrop_for(b),back)
        self.assertEqual(len(self.root.findChildren(MaterialBackdrop)),1)
        raw=back.background.toImage();frost=back.blurred.toImage()
        samples=[abs(raw.pixelColor(x,y).red()-frost.pixelColor(x,y).red())
                 for x in range(3,raw.width(),13) for y in range(3,raw.height(),13)]
        self.assertGreater(max(samples),1)
        before=(back.build_count,a.material_builds,b.material_builds)
        # Own paint cache is reused; control motion is not a material rebuild.
        for i in range(8):
            switch.setChecked(bool(i%2));wait(26)
        wait();self.root.grab()
        self.assertEqual((back.build_count,a.material_builds,b.material_builds),before)
        self.assertLessEqual(max(a._material_pixmap.width(),a._material_pixmap.height()),768)

    def test_theme_resize_invalidates_only_local_material(self):
        a=GlassSurface();self.layout.addWidget(a);a.setMinimumHeight(100)
        APP.processEvents();self.root.grab()
        back=self.root._zgy_material_backdrop
        before=back.build_count
        apply_theme(self.root,"heritage");APP.processEvents();self.root.grab()
        self.assertIs(self.root._zgy_material_backdrop,back)
        self.assertGreater(back.build_count,before)
        before=back.build_count
        self.root.resize(720,460);APP.processEvents();self.root.grab()
        self.assertGreater(back.build_count,before)
        self.assertEqual(APP.styleSheet(),"")
        a.hide();APP.processEvents()
        self.assertIsNone(a._material_pixmap)

    def test_resize_settle_handles_itemview_update_overloads(self):
        from zgy_ui.liquid import LiquidComboBox
        combo=LiquidComboBox();combo.addItems(["One","Two"])
        self.layout.addWidget(combo)
        class IndexView(w.QListView):
            def update(self,index):
                raise AssertionError("item update(index) must not be dispatched")
        view=IndexView();self.layout.addWidget(view)
        APP.processEvents()
        self.assertTrue(view.isVisible())
        back=self.root._zgy_material_backdrop
        apply_theme(self.root,"liquid-dark");self.root.grab()
        self.root.resize(740,480);APP.processEvents()
        back._resize_settled()
        wait(160);self.root.grab()
        self.assertFalse(back.optical_resizing)
        self.assertFalse(combo.view().isVisible())

    def test_navigation_has_no_permanent_overlay(self):
        nav=SidebarPages()
        self.layout.addWidget(nav)
        for i in range(3):nav.addTab(w.QLabel(str(i)),str(i))
        APP.processEvents();nav.setCurrentIndex(2);wait(270)
        self.assertEqual(nav.currentIndex(),2)
        self.assertFalse(nav.page_cue.isVisible())
        self.assertFalse(nav.page_cue._motion.running)

if __name__=="__main__":unittest.main()
