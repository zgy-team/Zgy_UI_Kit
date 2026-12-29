# -*- coding: utf-8 -*-
import os,unittest
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from zgy_ui.qt import QtWidgets as w,QtCore as c,QtGui as g
from zgy_ui.theme import apply_theme
from zgy_ui.widgets import MotionButton,GlassCheckBox,SidebarPages,role
from zgy_ui.liquid import LiquidButton,LiquidComboBox,available
from zgy_ui.interaction import surface_rect
from zgy_ui.motion import MotionValue,set_motion_scale
from importlib import import_module
QTest=import_module(w.__name__.split('.')[0]+".QtTest").QTest
APP=w.QApplication.instance() or w.QApplication([])
def wait(ms=230):
    loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit)
    (getattr(loop,"exec",None) or loop.exec_)();APP.processEvents()

class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.root=w.QWidget();self.root.resize(480,650)
        self.layout=w.QVBoxLayout(self.root)
        self.btn=role(MotionButton("Export"),"primary");self.layout.addWidget(self.btn)
        self.check=role(GlassCheckBox("ABC"),"task");self.layout.addWidget(self.check)
        self.combo=LiquidComboBox();self.combo.addItems(["A","B","C"]);self.layout.addWidget(self.combo)
        self.nav=SidebarPages();self.layout.addWidget(self.nav,1)
        for i in range(4):self.nav.addTab(w.QLabel(str(i)),str(i))
        apply_theme(self.root,"liquid-dark");self.root.show();APP.processEvents();wait();self.root.grab()
    def tearDown(self):
        self.root.close();self.root.deleteLater();APP.processEvents()
    def enter(self,widget,point):
        APP.sendEvent(widget,g.QEnterEvent(c.QPointF(point),c.QPointF(point),c.QPointF(widget.mapToGlobal(point))))
        QTest.mouseMove(widget,point);wait(170)
    def test_hover_pointer_press_geometry_and_one_native_click(self):
        x=self.btn;clicks=[];x.clicked.connect(lambda checked=False:clicks.append(1))
        real=c.QRect(x.geometry());base=c.QRectF(x.rect()).adjusted(1.5,1.5,-1.5,-1.5)
        self.enter(x,c.QPoint(9,9))
        self.assertGreater(x._hover.value,.9)
        before=x._interaction.point
        pos=c.QPoint(x.width()-12,8)
        # Send the real Qt mouse-move event explicitly: offscreen QTest can coalesce a desktop cursor move.
        APP.sendEvent(x,g.QMouseEvent(c.QEvent.MouseMove,c.QPointF(pos),c.QPointF(x.mapToGlobal(pos)),c.Qt.NoButton,c.Qt.NoButton,c.Qt.NoModifier));APP.processEvents()
        self.assertNotEqual(x._interaction.point,before)
        builds=x._optics.build_count
        QTest.mousePress(x,c.Qt.LeftButton,c.Qt.NoModifier,x.rect().center());wait(105)
        self.assertGreater(x._press.value,.85)
        self.assertLess(surface_rect(base,x._interaction).width(),base.width())
        self.assertEqual(x.geometry(),real)
        self.root.grab()
        QTest.mouseRelease(x,c.Qt.LeftButton,c.Qt.NoModifier,x.rect().center());wait(260)
        self.assertEqual(clicks,[1]);self.assertEqual(x._press.value,0.)
        self.assertEqual(x.geometry(),real);self.assertEqual(x._optics.build_count,builds)
    def test_disable_and_hide_clear_interaction(self):
        x=self.check
        self.enter(x,c.QPoint(10,10));QTest.mousePress(x,c.Qt.LeftButton,c.Qt.NoModifier,x.rect().center());wait(60)
        x.setEnabled(False);APP.processEvents()
        self.assertEqual(x._press.value,0);self.assertEqual(x._hover.value,0)
        x.setEnabled(True);self.enter(x,c.QPoint(10,10));x.hide();APP.processEvents()
        self.assertFalse(x._hover.running);self.assertFalse(x._press.running)
    def test_checkbox_and_keyboard_native_state_once(self):
        x=self.check;changes=[];x.toggled.connect(changes.append)
        QTest.mouseClick(x,c.Qt.LeftButton,c.Qt.NoModifier,c.QPoint(10,x.height()//2));wait()
        self.assertTrue(x.isChecked());self.assertEqual(changes,[True])
        x.setFocus();QTest.keyClick(x,c.Qt.Key_Space);wait()
        self.assertFalse(x.isChecked());self.assertEqual(changes,[True,False])
    def test_selected_sidebar_press_visual_and_no_new_lens(self):
        self.nav.setCurrentIndex(1);wait()
        selected=self.nav._buttons[1];self.root.grab()
        old=self.nav.nav_host.indicatorRect();counts=[a.build_count for a in self.nav.nav_host._caches]
        self.enter(selected,selected.rect().center())
        QTest.mousePress(selected,c.Qt.LeftButton,c.Qt.NoModifier,selected.rect().center());wait(105)
        self.assertLess(self.nav.nav_host.indicatorRect().width(),old.width())
        self.root.grab()
        QTest.mouseRelease(selected,c.Qt.LeftButton,c.Qt.NoModifier,selected.rect().center());wait(260)
        self.assertEqual(self.nav.currentIndex(),1)
        self.assertEqual(self.nav.nav_host.indicatorRect(),self.nav.nav_host.bounds(1))
        self.assertEqual(counts,[a.build_count for a in self.nav.nav_host._caches])
    def test_reduced_motion_no_running_timer(self):
        set_motion_scale(self.root,0.)
        x=self.btn;self.enter(x,x.rect().center());QTest.mousePress(x,c.Qt.LeftButton,c.Qt.NoModifier,x.rect().center())
        self.assertEqual(x._press.value,1);self.assertFalse(x._press.running)
        QTest.mouseRelease(x,c.Qt.LeftButton,c.Qt.NoModifier,x.rect().center());APP.processEvents()
        self.root.hide();APP.processEvents()
        self.assertFalse(any(v.running for v in self.root.findChildren(MotionValue)))
    def test_combo_and_liquid_button_cleanup(self):
        x=self.combo;self.enter(x,x.rect().center());x.showPopup();APP.processEvents()
        self.assertTrue(x.view().isVisible());x.hidePopup();wait(260)
        self.assertEqual(x._press.value,0.)
        button=LiquidButton("Optical");self.layout.addWidget(button);APP.processEvents()
        QTest.mouseClick(button,c.Qt.LeftButton);wait()
        self.assertEqual(button._press.value,0.)
        self.assertFalse(APP.styleSheet())

    def test_pointer_tracking_specular_and_bounded_elastic_lean(self):
        from zgy_ui.performance import set_quality_tier
        button=LiquidButton("Crystal");self.layout.addWidget(button);wait(80)
        button.grab();builds=button._lens.build_count
        base=c.QRectF(button.rect()).adjusted(2,2,-2,-2)
        left_pt=c.QPoint(18,button.height()//2)
        right_pt=c.QPoint(button.width()-18,button.height()//2)
        self.enter(button,left_pt)
        left_rect=surface_rect(base,button._interaction)
        left_img=button.grab().toImage()
        APP.sendEvent(button,g.QMouseEvent(c.QEvent.MouseMove,c.QPointF(right_pt),
                      c.QPointF(button.mapToGlobal(right_pt)),c.Qt.NoButton,c.Qt.NoButton,c.Qt.NoModifier))
        APP.processEvents()
        right_rect=surface_rect(base,button._interaction)
        right_img=button.grab().toImage()
        # Pointer-side lean is strictly bounded (<= 1px) and tracks direction.
        self.assertLess(left_rect.x(),base.x())
        self.assertGreater(right_rect.x(),base.x())
        self.assertLessEqual(abs(left_rect.x()-base.x()),1.0)
        self.assertLessEqual(abs(right_rect.x()-base.x()),1.0)
        # Moving pointer updates dynamic specular/caustic pixels with zero lens rebuilds.
        self.assertNotEqual(left_img,right_img)
        self.assertEqual(button._lens.build_count,builds)
        # Minimal quality tier still paints hover feedback cleanly without optical gradients.
        set_quality_tier(self.root,"minimal")
        APP.processEvents()
        self.assertFalse(button.grab().isNull())
        set_quality_tier(self.root,"auto")

if __name__=="__main__":unittest.main()
