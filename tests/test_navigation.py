# -*- coding: utf-8 -*-
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import unittest
from unittest.mock import patch
from zgy_ui.qt import QtWidgets as w,QtCore as c,QtGui as g
from zgy_ui.theme import apply_theme,THEME_IDS
from zgy_ui.widgets import SidebarPages
from zgy_ui.liquid import LiquidComboBox,available
from zgy_ui.motion import MotionValue,set_motion_scale
APP=w.QApplication.instance() or w.QApplication([])
from importlib import import_module
QTest=import_module(w.__name__.split('.')[0]+".QtTest").QTest

def wait(ms=280):
    loop=c.QEventLoop()
    c.QTimer.singleShot(ms,loop.quit)
    (getattr(loop,"exec",None) or loop.exec_)()
    APP.processEvents()

class NavigationTests(unittest.TestCase):
    def setUp(self):
        self.root=w.QWidget();self.root.resize(544,812)
        self.layout=w.QVBoxLayout(self.root);self.layout.setContentsMargins(12,8,12,8)
        self.nav=SidebarPages();self.layout.addWidget(self.nav,1)
        self.inputs=[]
        labels=['Overview','ABC','Hair','CSV','Ref','Queue','Result']
        icons=['overview','mesh','hair','csv','reference','queue','result']
        for label,icon in zip(labels,icons):
            page=w.QWidget();lay=w.QVBoxLayout(page);entry=w.QLineEdit(label);lay.addWidget(entry);lay.addStretch(1)
            self.inputs.append(entry);self.nav.addTab(page,label,icon)
        apply_theme(self.root,"liquid-dark");self.root.show();APP.processEvents();wait(180);self.root.grab()
    def tearDown(self):
        self.root.close();self.root.deleteLater();APP.processEvents()
    def resize_nav(self,width):
        self.root.resize(width+24,812);APP.processEvents();wait(180);self.root.grab()
        self.assertEqual(self.nav.width(),width)
    def test_repeat_width_330_544_417_418_659_660(self):
        self.nav.setCurrentIndex(5);self.inputs[5].setText("persist")
        for width,mode in ((306,0),(330,0),(417,0),(418,1),(520,1),(659,1),(660,2),(306,0)):
            self.resize_nav(width)
            self.assertEqual(self.nav._mode,mode)
            self.assertEqual(self.nav.currentIndex(),5)
            self.assertEqual(self.inputs[5].text(),"persist")
            self.assertEqual(sum(b.isChecked() for b in self.nav._buttons),1)
            self.assertTrue(all(b.isVisible() for b in self.nav._buttons))
            self.assertFalse(self.nav.findChildren(w.QMenu))
            if mode==0:
                viewport=self.nav.rail_scroll.viewport()
                self.assertLessEqual(self.nav._buttons[-1].mapTo(viewport,self.nav._buttons[-1].rect().bottomRight()).x(),viewport.width())
                self.assertLessEqual(self.nav.rail_scroll.horizontalScrollBar().maximum(),1)
    def test_indicator_moves_and_retargets_while_running(self):
        for mode_width in (520,306,720):
            self.resize_nav(mode_width)
            self.nav.setCurrentIndex(0);wait()
            old=self.nav.nav_host.indicatorRect()
            self.nav.setCurrentIndex(5)
            self.assertEqual(self.nav.currentIndex(),5)
            self.assertTrue(self.nav.nav_host._motion.running)
            wait(90);mid=self.nav.nav_host.indicatorRect();target=self.nav.nav_host.bounds(5)
            self.assertNotEqual(mid,old);self.assertNotEqual(mid,target)
            self.nav.setCurrentIndex(2);self.assertEqual(self.nav.nav_host._from,mid)
            wait(340);self.assertEqual(self.nav.nav_host.indicatorRect(),self.nav.nav_host.bounds(2))
            self.assertFalse(self.nav.nav_host._motion.running)
    @unittest.skipUnless(available(),"NumPy unavailable")
    def test_optical_selection_cached_during_switches(self):
        self.resize_nav(306);self.root.grab()
        initial=[x.build_count for x in self.nav.nav_host._caches]
        self.assertTrue(all(x>0 for x in initial),initial)
        for i in (5,2,4,1,0):
            self.nav.setCurrentIndex(i);wait(80);self.root.grab()
        wait(300);self.root.grab()
        self.assertEqual(initial,[x.build_count for x in self.nav.nav_host._caches])
    def test_overflow_selected_tab_revealed_and_keyboard(self):
        self.resize_nav(306)
        for i in range(12):self.nav.addTab(w.QLabel(str(i)),str(i))
        APP.processEvents();wait(80)
        self.assertGreater(self.nav.rail_scroll.horizontalScrollBar().maximum(),0)
        self.nav.setCurrentIndex(self.nav.count()-1);wait()
        viewport=self.nav.rail_scroll.viewport();last=self.nav._buttons[-1]
        self.assertLessEqual(last.mapTo(viewport,last.rect().bottomRight()).x(),viewport.width())
        last.setFocus();QTest.keyClick(last,c.Qt.Key_Home);wait()
        self.assertEqual(self.nav.currentIndex(),0)
        set_motion_scale(self.root,0);self.nav.setCurrentIndex(4)
        self.assertFalse(self.nav.nav_host._motion.running)
        self.assertEqual(self.nav.nav_host.indicatorRect(),self.nav.nav_host.bounds(4))
    def test_hidden_and_theme_change_settle_without_loss(self):
        self.nav.setCurrentIndex(6)
        self.root.hide();wait(100)
        self.assertFalse(any(x.running for x in self.root.findChildren(MotionValue)))
        self.root.show();APP.processEvents()
        for ident in THEME_IDS:apply_theme(self.root,ident);self.root.grab();self.assertEqual(self.nav.currentIndex(),6)
        self.assertFalse(APP.styleSheet())

class ComboTests(unittest.TestCase):
    def setUp(self):
        self.root=w.QWidget();self.root.resize(330,500);self.layout=w.QVBoxLayout(self.root)
        self.combo=LiquidComboBox();self.combo.addItems(["ABC","FBX","CSV"]);self.layout.addWidget(self.combo)
        apply_theme(self.root,"liquid-dark");self.root.show();APP.processEvents();wait(180)
    def tearDown(self):
        self.combo.hidePopup();self.root.close();self.root.deleteLater();APP.processEvents()
    def test_click_popup_and_keyboard_no_duplicate(self):
        x=self.combo;events=[];x.currentIndexChanged.connect(events.append)
        QTest.mouseClick(x,c.Qt.LeftButton);APP.processEvents();wait(100)
        self.assertTrue(x.view().isVisible())
        index=x.model().index(1,0);r=x.view().visualRect(index)
        QTest.mouseMove(x.view().viewport(),r.center());APP.processEvents()
        QTest.mouseClick(x.view().viewport(),c.Qt.LeftButton,c.Qt.NoModifier,r.center())
        APP.processEvents();wait()
        self.assertEqual(x.currentIndex(),1);self.assertEqual(events,[1]);self.assertFalse(x.view().isVisible())
        x.setFocus();QTest.keyClick(x,c.Qt.Key_Down);APP.processEvents()
        self.assertEqual(x.currentIndex(),2)
        x.showPopup();APP.processEvents();QTest.keyClick(x.view(),c.Qt.Key_Escape);APP.processEvents()
        self.assertFalse(x.view().isVisible());self.assertEqual(events,[1,2])
    def test_popup_native_silhouette_removes_rectangular_corners(self):
        x=self.combo
        x.addItems(["Choice "+str(i) for i in range(21)])
        x.setMaxVisibleItems(6)
        for theme,width in (("liquid-dark",120),("liquid-light",184),("heritage",140),("liquid-dark",120)):
            apply_theme(self.root,theme)
            x.setFixedWidth(width)
            x.showPopup();APP.processEvents();wait(80)
            popup=x.view().window();region=popup.mask()
            self.assertFalse(region.isEmpty())
            bounds=region.boundingRect()
            # NoDropShadow is a best-effort hint (Qt6 offscreen drops it).
            # The required guarantee is the shaped native region itself.
            for point in (bounds.topLeft(),bounds.topRight(),bounds.bottomLeft(),bounds.bottomRight()):
                self.assertFalse(region.contains(point),point)
            self.assertTrue(region.contains(bounds.center()))
            # Every visible item centre remains within Qt's native hit region.
            view=x.view();vp=view.viewport()
            for i in range(x.count()):
                r=view.visualRect(x.model().index(i,0))
                if vp.rect().contains(r.center()):
                    self.assertTrue(region.contains(vp.mapTo(popup,r.center())),i)
            x.hidePopup();APP.processEvents()
        x.showPopup();APP.processEvents();wait(80)
        QTest.keyClick(x.view(),c.Qt.Key_End);QTest.keyClick(x.view(),c.Qt.Key_Return)
        APP.processEvents()
        self.assertEqual(x.currentIndex(),x.count()-1)
        self.assertFalse(x.view().isVisible())

    def test_popup_clip_released_for_custom_view(self):
        x=self.combo;x.showPopup();APP.processEvents();wait(60)
        self.assertFalse(x.view().window().mask().isEmpty())
        x.hidePopup();APP.processEvents()
        custom=w.QListView()
        x.setView(custom)
        APP.processEvents();wait(30)
        x.showPopup();APP.processEvents();wait(60)
        self.assertTrue(custom.window().mask().isEmpty())
        self.assertIsNone(x._popup_clip.container)
        x.hidePopup()

    @unittest.skipUnless(available(),"NumPy unavailable")
    def test_popup_cache_theme_and_fallback(self):
        x=self.combo;x.showPopup();APP.processEvents();wait(200);x.view().grab()
        count=x._glass_view.material_builds;self.assertGreater(count,0)
        for _ in range(20):x.view().grab()
        self.assertEqual(count,x._glass_view.material_builds)
        x.hidePopup();self.assertIsNone(x._glass_view._material)
        apply_theme(self.root,"liquid-light");x.showPopup();APP.processEvents();wait(200);x.view().grab()
        self.assertGreater(x._glass_view.material_builds,count)
        x.hidePopup()
        with patch("zgy_ui.liquid.np",None):
            x.showPopup();APP.processEvents();x.view().grab()
            self.assertIsNone(x._glass_view._material)
            x.hidePopup()
        self.assertEqual(x.currentIndex(),0);self.assertFalse(APP.styleSheet())
if __name__=="__main__":unittest.main()
