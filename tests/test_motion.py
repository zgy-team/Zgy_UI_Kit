# -*- coding: utf-8 -*-
"""Runtime Qt tests, no host/Maya scene or network."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import time
import unittest
from zgy_ui.qt import QtCore as c, QtWidgets as w
try:
    from PySide2.QtTest import QTest
    if w.__name__.startswith("PySide6."):
        from PySide6.QtTest import QTest
except ImportError:
    from PySide6.QtTest import QTest
from zgy_ui.motion import MotionValue,set_motion_scale,motion_scale
from zgy_ui.theme import apply_theme,THEME_IDS
from zgy_ui.widgets import MotionButton,SidebarPages
from zgy_ui.components import AnimatedProgressBar,AnimatedSwitch,CollapsiblePanel,ToastBar

APP=w.QApplication.instance() or w.QApplication([])


def wait(ms=240):
    loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit)
    (getattr(loop,"exec",None) or loop.exec_)();APP.processEvents()


class MotionTests(unittest.TestCase):
    def setUp(self):
        self.root=w.QWidget();self.root.resize(760,650)
        self.layout=w.QVBoxLayout(self.root)
        apply_theme(self.root,THEME_IDS[0])
        self.root.show();APP.processEvents()
    def tearDown(self):
        self.root.close();self.root.deleteLater();APP.processEvents()
    def add(self,obj):
        self.layout.addWidget(obj);obj.show();APP.processEvents();return obj
    def test_retarget_mid_animation_no_stale_finish(self):
        obj=self.add(w.QWidget());changes=[]
        v=MotionValue(obj,0,changes.append)
        v.to(1,"selection");wait(35)
        self.assertGreater(v.value,0)
        v.to(0,"hover");wait()
        self.assertEqual(v.value,0);self.assertFalse(v.running)
        self.assertTrue(any(0<x<1 for x in changes))
    def test_hidden_and_disabled_cancel_running(self):
        obj=self.add(w.QWidget())
        v=MotionValue(obj,0,lambda _:None)
        v.to(1);obj.hide();APP.processEvents()
        self.assertFalse(v.running);self.assertEqual(v.value,1)
        obj.show();APP.processEvents();v.to(0);obj.setEnabled(False)
        self.assertFalse(v.running);self.assertEqual(v.value,0)
    def test_policy_is_scoped_and_settles(self):
        obj=self.add(w.QWidget());v=MotionValue(obj,0,lambda _:None)
        other=w.QWidget();other.show()
        v.to(1);set_motion_scale(self.root,0)
        self.assertEqual(v.value,1);self.assertFalse(v.running)
        self.assertEqual(motion_scale(other),1)
        v.to(0);self.assertEqual(v.value,0);self.assertFalse(v.running)
        other.close()
    def test_progress_actual_value_signals_and_no_overshoot(self):
        p=self.add(AnimatedProgressBar());p.setRange(0,100);p.setValue(0)
        actual=[];p.valueChanged.connect(actual.append)
        p.setValue(60);self.assertEqual(p.value(),60);self.assertEqual(actual,[60])
        self.assertLessEqual(p._visual.value,60)
        wait();self.assertEqual(p._visual.value,60)
        p.setValue(100);self.assertEqual(p._visual.value,100)
        p.setValue(0);self.assertEqual(p._visual.value,0)
        p.setRange(0,0);set_motion_scale(self.root,0);p.grab()
    def test_switch_keyboard_and_rapid_toggle(self):
        x=self.add(AnimatedSwitch("开关"));x.setFocus()
        QTest.keyClick(x,c.Qt.Key_Space);self.assertTrue(x.isChecked())
        x.setChecked(False);x.setChecked(True);wait()
        self.assertEqual(x._thumb.value,1);self.assertFalse(x._thumb.running)
        x.setChecked(False);wait();self.assertEqual(x._thumb.value,0)
    def test_panel_reversal_preserves_child(self):
        child=w.QLineEdit("保留")
        panel=self.add(CollapsiblePanel("高级",child,expanded=True))
        panel.setExpanded(False);wait(30);panel.setExpanded(True);wait(260)
        self.assertTrue(panel.isExpanded());self.assertTrue(child.isVisible())
        self.assertEqual(child.text(),"保留");self.assertEqual(panel.clip.maximumHeight(),16777215)
        panel.setExpanded(False);wait(260);self.assertFalse(child.isVisible())
        set_motion_scale(self.root,0);panel.setExpanded(True)
        self.assertTrue(child.isVisible())
    def test_toast_repeated_message_timer_and_hidden_cleanup(self):
        toast=self.add(ToastBar());toast.dismiss()
        toast.show_message("A",80);wait(20);toast.show_message("B",100)
        self.assertEqual(toast.message.text(),"B");wait(340);self.assertFalse(toast.isVisible())
        self.assertFalse(toast._timer.isActive());self.assertFalse(toast._opacity.running)
        toast.show_message("C",1000);self.root.hide();wait(30)
        self.assertFalse(toast._timer.isActive());self.assertFalse(toast._opacity.running)
    def test_navigation_repeated_switch_and_scope(self):
        nav=self.add(SidebarPages())
        for i in range(6):nav.addTab(w.QLabel(str(i)),str(i))
        for i in range(36):nav.setCurrentIndex(i%6)
        wait(250)
        self.assertEqual(nav.currentIndex(),5)
        self.assertTrue(nav._buttons[5].isChecked())
        self.assertTrue(all(not x.running for x in nav.findChildren(MotionValue)))
        self.assertEqual(sum(b.isChecked() for b in nav._buttons),1)
        self.assertEqual(APP.styleSheet(),"")
    def test_button_click_keyboard_does_not_duplicate_callback(self):
        btn=self.add(MotionButton("运行"));count=[];btn.clicked.connect(lambda:count.append(1))
        QTest.mouseClick(btn,c.Qt.LeftButton);self.assertEqual(len(count),1)
        btn.setFocus();QTest.keyClick(btn,c.Qt.Key_Space);self.assertEqual(len(count),2)
        wait();self.assertEqual(btn._press.value,0.)
    def test_burst_budget_limits_animations_and_preserves_values(self):
        switches=[self.add(AnimatedSwitch(str(i))) for i in range(24)]
        for sw in switches:sw.setChecked(True)
        self.assertEqual(sum(sw.isChecked() for sw in switches),24)
        self.assertLessEqual(sum(x.running for x in self.root.findChildren(MotionValue)),12)
        wait(250)
        self.assertTrue(all(sw._thumb.value==1 for sw in switches))
        self.assertTrue(all(not x.running for x in self.root.findChildren(MotionValue)))

    def test_idle_animation_quiescence_and_no_global_style(self):
        btn=self.add(MotionButton("test"));sw=self.add(AnimatedSwitch("开关"))
        p=self.add(AnimatedProgressBar());p.setRange(0,100)
        for i in range(100):sw.setChecked(bool(i%2));p.setValue(i%100)
        wait(280)
        self.assertTrue(all(not x.running for x in self.root.findChildren(MotionValue)))
        for theme in THEME_IDS:apply_theme(self.root,theme);self.root.grab()
        self.assertEqual(APP.styleSheet(),"")
        self.assertTrue(sw.isChecked())

if __name__=="__main__":unittest.main()
