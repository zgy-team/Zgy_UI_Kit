# -*- coding: utf-8 -*-
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import unittest
from unittest.mock import patch
from zgy_ui.qt import QtWidgets as w,QtCore as c,QtGui as g
from zgy_ui.theme import apply_theme,THEME_IDS
from zgy_ui.material import backdrop_for
from zgy_ui.liquid import (available,lens_map,render_lens,LiquidButton,LiquidSwitch,
                           LiquidSegments,set_liquid_backdrop,rgba_image)
from zgy_ui.motion import set_motion_scale,MotionValue
APP=w.QApplication.instance() or w.QApplication([])

def wait(ms=260):
    loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit)
    (getattr(loop,"exec",None) or loop.exec_)();APP.processEvents()

def stripes():
    image=g.QImage(760,440,g.QImage.Format_RGBA8888);image.fill(g.QColor("#102438"))
    p=g.QPainter(image)
    for x in range(0,760,26):
        p.fillRect(x,0,13,440,g.QColor("#85C4D9"))
    p.end();return image

class OpticsTests(unittest.TestCase):
    def setUp(self):
        self.root=w.QWidget();self.root.resize(760,440)
        self.layout=w.QVBoxLayout(self.root);apply_theme(self.root,"liquid-dark")
        set_liquid_backdrop(self.root,stripes())
        self.root.show();APP.processEvents()
    def tearDown(self):
        self.root.close();self.root.deleteLater();APP.processEvents()

    def test_theme_ids_stable_and_app_owned_background(self):
        self.assertEqual(THEME_IDS,("daiqing-dark","heritage","liquid-dark"))
        self.assertIsNotNone(backdrop_for(self.root)._content_image)
        self.assertEqual(APP.styleSheet(),"")

    @unittest.skipUnless(available(),"NumPy not installed")
    def test_rgba_image_owns_pixels_after_source_is_released(self):
        import numpy as np
        import gc
        for size in ((3,7),(64,37),(940,680)):
            width,height=size
            arr=np.zeros((height,width,4),dtype=np.uint8)
            arr[:]=[23,97,201,255]
            image=rgba_image(arr)
            arr[:]=0
            del arr
            gc.collect()
            self.assertEqual(image.pixelColor(width-1,height-1).getRgb(),(23,97,201,255))

    @unittest.skipUnless(available(),"NumPy not installed")
    def test_optical_displacement_and_rounded_mask(self):
        import numpy as np
        m=lens_map(360,120,36,360,120,21.)
        _,_,sdf,nx,ny,edge,displacement=m
        self.assertGreater(float(displacement[1,180]),10)
        self.assertLess(float(displacement[60,180]),.01)
        self.assertGreater(float(sdf[0,0]),0)
        self.assertLess(float(sdf[60,180]),0)
        self.assertTrue(np.isfinite(displacement).all())
        self.assertEqual(float(lens_map(360,120,36,360,120,0.)[-1].max()),0.)

    @unittest.skipUnless(available(),"NumPy not installed")
    def test_actual_pixels_are_refracted(self):
        b=backdrop_for(self.root);rect=c.QRectF(100,80,360,120)
        base=render_lens(b,rect,36,False,0).toImage()
        lens=render_lens(b,rect,36,False,21).toImage()
        self.assertEqual(lens.pixelColor(0,0).alpha(),0)
        diffs=[abs(base.pixelColor(x,y).red()-lens.pixelColor(x,y).red())
            for x in range(2,358,3) for y in (3,5,9,110,115) if lens.pixelColor(x,y).alpha()>200]
        self.assertGreater(max(diffs),60)
        self.assertEqual(base.pixelColor(180,60),lens.pixelColor(180,60))

    @unittest.skipUnless(available(),"NumPy not installed")
    def test_button_switch_segment_lenses_are_cached_and_logic_immediate(self):
        btn=LiquidButton("开始");sw=LiquidSwitch("后台")
        nav=LiquidSegments(["ABC","FBX","CSV"])
        for item in (btn,sw,nav):self.layout.addWidget(item)
        APP.processEvents();self.root.grab()
        counts=(btn._lens.build_count,sw._track.build_count,sw._left.build_count,sw._right.build_count,sum(x.build_count for x in nav._endpoint_caches))
        sw.setChecked(True);self.assertTrue(sw.isChecked())
        nav.setCurrentIndex(2);self.assertEqual(nav.currentIndex(),2)
        btn.click();wait()
        self.root.grab()
        self.assertEqual(counts,(btn._lens.build_count,sw._track.build_count,sw._left.build_count,sw._right.build_count,sum(x.build_count for x in nav._endpoint_caches)))
        self.assertFalse(any(m.running for m in self.root.findChildren(MotionValue)))
        set_motion_scale(self.root,0);nav.setCurrentIndex(1);sw.setChecked(False)
        self.assertEqual(nav.currentIndex(),1);self.assertFalse(sw.isChecked())
        self.assertFalse(any(m.running for m in self.root.findChildren(MotionValue)))

    @unittest.skipUnless(available(),"NumPy not installed")
    def test_resize_debounces_lens_rebuild(self):
        btn=LiquidButton("窗口缩放");self.layout.addWidget(btn)
        APP.processEvents();wait();self.root.grab()
        count=btn._lens.build_count
        self.root.resize(780,450);APP.processEvents();self.root.grab()
        self.assertTrue(backdrop_for(self.root).optical_resizing)
        self.assertEqual(btn._lens.build_count,count)
        wait(240);self.root.grab()
        self.assertFalse(backdrop_for(self.root).optical_resizing)
        self.assertGreater(btn._lens.build_count,count)

    def test_numpy_free_fallback_does_not_require_lens(self):
        with patch("zgy_ui.liquid.np",None):
            control=LiquidButton("无依赖回退");self.layout.addWidget(control)
            APP.processEvents();self.root.grab()
            self.assertIsNone(control._lens.pixmap)
            self.assertIsNone(render_lens(backdrop_for(self.root),c.QRectF(0,0,80,30)))

    def test_ambient_backdrop_provides_smooth_defocused_texture(self):
        from zgy_ui.liquid import ambient_backdrop
        img=ambient_backdrop(320,240)
        self.assertFalse(img.isNull())
        self.assertEqual((img.width(),img.height()),(320,240))
        # Ambient light pools create genuine tonal depth rather than a flat fill.
        samples={img.pixelColor(x,y).getRgb()[:3] for x in (20,160,280) for y in (20,120,210)}
        self.assertGreater(len(samples),2)
        set_liquid_backdrop(self.root,img)
        back=backdrop_for(self.root);back.ensure()
        self.assertGreater(back.background.width(),16)

if __name__=="__main__":unittest.main()
