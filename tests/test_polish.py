# -*- coding:utf-8 -*-
"""Native state/optical tests for the component studio."""
import os,unittest
from unittest.mock import patch
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from importlib import import_module
from zgy_ui.qt import QtWidgets as w,QtCore as c,QtGui as g
from zgy_ui.theme import apply_theme
from zgy_ui.liquid import LiquidSwitch,LiquidComboBox,LiquidButton,LiquidSegments,available,render_lens
from zgy_ui.widgets import GlassCheckBox,MotionButton,role
from zgy_ui.motion import set_motion_scale,MotionValue
from zgy_ui.interaction import surface_rect
QTest=import_module(w.__name__.split('.')[0]+".QtTest").QTest
APP=w.QApplication.instance() or w.QApplication([])
def wait(ms=250):
    loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit)
    (getattr(loop,"exec",None) or loop.exec_)();APP.processEvents()
def hover(widget):
    point=c.QPoint(12,widget.height()//2)
    APP.sendEvent(widget,g.QEnterEvent(c.QPointF(point),c.QPointF(point),c.QPointF(widget.mapToGlobal(point))))
    APP.sendEvent(widget,g.QMouseEvent(c.QEvent.MouseMove,c.QPointF(point),c.QPointF(widget.mapToGlobal(point)),c.Qt.NoButton,c.Qt.NoButton,c.Qt.NoModifier))
    wait(160)
def rgb_dist(a,b):
    return sum(abs(x-y) for x,y in zip(a.getRgb()[:3],b.getRgb()[:3]))

class PolishTests(unittest.TestCase):
    def setUp(self):
        self.root=w.QWidget();self.root.resize(480,520)
        self.layout=w.QVBoxLayout(self.root)
        self.switch=LiquidSwitch("Render");self.layout.addWidget(self.switch)
        self.segments=LiquidSegments(["ABC","Hair","CSV"]);self.layout.addWidget(self.segments)
        self.check=GlassCheckBox("Exact");self.layout.addWidget(self.check)
        self.combo=LiquidComboBox();self.combo.addItems(["A","B","C"]);self.layout.addWidget(self.combo)
        self.button=LiquidButton("Export");self.layout.addWidget(self.button)
        self.normal=MotionButton("Choose");self.layout.addWidget(self.normal)
        apply_theme(self.root,"liquid-dark");self.root.show();wait();self.root.grab()
    def tearDown(self):
        self.root.close();self.root.deleteLater();APP.processEvents()

    def test_switch_hover_press_keyboard_and_rapid_retarget(self):
        sw=self.switch;changes=[];sw.toggled.connect(changes.append)
        geometry=c.QRect(sw.geometry());counts=(sw._track.build_count,sw._left.build_count,sw._right.build_count)
        hover(sw);self.assertGreater(sw._interaction.hover.value,.8)
        QTest.mousePress(sw,c.Qt.LeftButton,c.Qt.NoModifier,c.QPoint(20,sw.height()//2));wait(120)
        self.assertGreater(sw._interaction.press.value,.85);self.assertFalse(sw.isChecked())
        QTest.mouseRelease(sw,c.Qt.LeftButton,c.Qt.NoModifier,c.QPoint(20,sw.height()//2))
        self.assertEqual(changes,[True]);self.assertTrue(sw.isChecked())
        wait(45);self.assertGreater(sw._position.value,0.);self.assertLessEqual(sw._position.value,1.)
        QTest.keyClick(sw,c.Qt.Key_Space);self.assertFalse(sw.isChecked());wait()
        self.assertEqual(changes,[True,False]);self.assertEqual(sw._position.value,0.)
        self.assertEqual(sw.geometry(),geometry);self.root.grab()
        self.assertEqual(counts,(sw._track.build_count,sw._left.build_count,sw._right.build_count))
        sw.setTristate(True);sw.setCheckState(c.Qt.PartiallyChecked);wait()
        self.assertEqual(sw._position.value,.5)
        sw.setEnabled(False);APP.processEvents()
        self.assertFalse(sw._interaction.press.running);self.assertEqual(sw._interaction.hover.value,0.)

    def test_switch_state_colours_and_disabled_optics(self):
        set_motion_scale(self.root,0);sw=self.switch
        for theme in ("liquid-dark","heritage"):
            apply_theme(self.root,theme);sw.setEnabled(True);sw.setChecked(False);wait()
            off=sw.grab().toImage().pixelColor(31,sw.height()//2)
            sw.setChecked(True);APP.processEvents()
            on=sw.grab().toImage().pixelColor(31,sw.height()//2)
            self.assertGreater(rgb_dist(off,on),25,theme)
            before=(sw._track.build_count,sw._left.build_count,sw._right.build_count)
            sw.setEnabled(False);APP.processEvents()
            disabled=sw.grab().toImage().pixelColor(31,sw.height()//2)
            self.assertGreater(rgb_dist(on,disabled),18,theme)
            self.assertEqual(before,(sw._track.build_count,sw._left.build_count,sw._right.build_count))
        self.assertTrue(sw.isChecked())

    def test_segments_feedback_and_native_selection(self):
        s=self.segments;changes=[];s.currentChanged.connect(changes.append)
        b=s._buttons[1];bounds=c.QRect(b.geometry())
        all_builds=[cache.build_count for cache in s._endpoint_caches]
        hover(b);self.assertGreater(s._feedbacks[1].hover.value,.85)
        QTest.mousePress(b,c.Qt.LeftButton,c.Qt.NoModifier,b.rect().center());wait(120)
        self.assertGreater(s._feedbacks[1].press.value,.85)
        self.assertEqual(s.currentIndex(),0)
        QTest.mouseRelease(b,c.Qt.LeftButton,c.Qt.NoModifier,b.rect().center());wait()
        self.assertEqual(changes,[1]);self.assertEqual(s.currentIndex(),1)
        self.assertEqual(b.geometry(),bounds);self.assertEqual(all_builds,[cache.build_count for cache in s._endpoint_caches])
        set_motion_scale(self.root,0);s.setCurrentIndex(2);self.assertEqual(s.currentIndex(),2)
        self.root.hide();APP.processEvents()
        self.assertFalse(any(v.running for v in self.root.findChildren(MotionValue)))

    def test_checkbox_indicator_selection_is_semantic(self):
        x=self.check;states=[];x.stateChanged.connect(states.append)
        x.setTristate(True);x.setCheckState(c.Qt.PartiallyChecked)
        self.assertEqual(x.checkState(),c.Qt.PartiallyChecked);wait()
        self.assertEqual(x._selection.value,.5);x.setCheckState(c.Qt.Checked);wait()
        self.assertEqual(x._selection.value,1.);self.assertEqual(len(states),2)
        x.setEnabled(False);x.setCheckState(c.Qt.Unchecked)
        self.assertFalse(x._selection.running);self.assertEqual(x._selection.value,0.)

    @unittest.skipUnless(available(),"optional numpy")
    def test_disabled_controls_do_not_generate_new_optics(self):
        combo=self.combo;button=self.button
        combo.setEnabled(False);button.setEnabled(False);APP.processEvents()
        old=(combo._lens.build_count,button._lens.build_count)
        apply_theme(self.root,"heritage");wait();self.root.grab()
        apply_theme(self.root,"liquid-dark");self.root.resize(500,530);wait();self.root.grab()
        self.assertEqual(old,(combo._lens.build_count,button._lens.build_count))
        combo.setEnabled(True);button.setEnabled(True);APP.processEvents();self.root.grab()
        self.assertGreater(combo._lens.build_count,old[0]);self.assertGreater(button._lens.build_count,old[1])

    def test_default_canvas_is_solid_and_flat_cards_skip_optics(self):
        from zgy_ui.theme import THEME_IDS,THEMES,normalize_theme
        from zgy_ui.widgets import GlassCard
        card=GlassCard("Surface");self.layout.addWidget(card)
        self.root.resize(996,673)
        self.assertEqual(THEME_IDS,("daiqing-dark","heritage","liquid-dark"))
        self.assertEqual(normalize_theme("daiqing-light"),"daiqing-dark")
        self.assertEqual(normalize_theme("liquid-light"),"liquid-dark")
        for theme in THEME_IDS:
            apply_theme(self.root,theme);wait();self.root.grab()
            back=self.root._zgy_material_backdrop
            image=back.background.toImage();expected=g.QColor(THEMES[theme]["canvas"])
            self.assertEqual((image.width(),image.height()),(16,16))
            self.assertTrue(all(image.pixelColor(x,y)==expected for y in range(16) for x in range(16)))
            self.assertIsNone(back._grain)
            if theme!="liquid-dark":
                self.assertIsNone(card._material_pixmap)
                counts=(self.combo._lens.build_count,self.button._lens.build_count)
                self.root.grab();self.assertEqual(counts,(self.combo._lens.build_count,self.button._lens.build_count))
    def test_task_tile_full_hit_area_native_mark_and_cached_material(self):
        tile=role(GlassCheckBox("ABC"),"task");self.layout.addWidget(tile);wait()
        tile.setMinimumWidth(250);APP.processEvents();self.root.grab()
        clicks=[];tile.toggled.connect(clicks.append)
        at=c.QPoint(tile.width()-12,tile.height()//2)
        QTest.mouseClick(tile,c.Qt.LeftButton,c.Qt.NoModifier,at);wait()
        self.assertTrue(tile.isChecked());self.assertEqual(clicks,[True])
        geometry=c.QRect(tile.geometry());before=tile._task_optics.build_count
        tile.setFocus();QTest.keyClick(tile,c.Qt.Key_Space);wait();self.root.grab()
        self.assertFalse(tile.isChecked());self.assertEqual(clicks,[True,False])
        self.assertEqual(tile.geometry(),geometry);self.assertEqual(tile._task_optics.build_count,before)
        tile.setEnabled(False);apply_theme(self.root,"liquid-light");wait();self.root.grab()
        self.assertEqual(tile._task_optics.build_count,before)

    def test_numpy_free_components_keep_native_states(self):
        with patch("zgy_ui.liquid.np",None):
            self.switch._track.clear();self.switch._left.clear();self.switch._right.clear()
            self.switch.setChecked(True);self.segments.setCurrentIndex(2)
            self.combo.setCurrentIndex(1);wait();self.root.grab()
            self.assertTrue(self.switch.isChecked())
            self.assertEqual(self.segments.currentIndex(),2)
            self.assertEqual(self.combo.currentIndex(),1)
            self.assertIsNone(self.switch._track.pixmap)

    @unittest.skipUnless(available(),"optional numpy")
    def test_tiny_optics_supersampled_but_large_caches_bounded(self):
        back=self.root._zgy_material_backdrop
        tiny=render_lens(back,c.QRectF(40,40,24,22),11.)
        self.assertEqual((tiny.width(),tiny.height()),(36,33))
        large=render_lens(back,c.QRectF(0,0,1200,800),16.)
        self.assertLessEqual(max(large.width(),large.height()),720)
        self.assertLessEqual(large.width()*large.height(),171000)

    def test_rebound_is_bounded_and_presentation_only(self):
        x=self.normal;rect=c.QRectF(x.rect()).adjusted(2,2,-2,-2)
        x._interaction.reset();original=surface_rect(rect,x._interaction)
        x._press._set(-.08);rebound=surface_rect(rect,x._interaction)
        self.assertLess(rebound.y(),original.y());self.assertLess(original.y()-rebound.y(),.21)
        self.assertEqual(rebound.width(),original.width());self.assertEqual(rebound.height(),original.height())
        x._interaction.reset()

if __name__=="__main__":unittest.main()

