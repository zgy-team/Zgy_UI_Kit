"""Pixel-level regression for page reveal under a host-specific black border."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import unittest
from zgy_ui.qt import QtWidgets as w,QtCore as c
from zgy_ui.theme import apply_theme
from zgy_ui.widgets import SidebarPages,scroll_page,GlassCard
from zgy_ui.motion import set_motion_scale
APP=w.QApplication.instance() or w.QApplication([])


def wait(ms):
    loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit)
    (getattr(loop,"exec",None) or loop.exec_)();APP.processEvents()


class PageTransitionTests(unittest.TestCase):
    def setUp(self):
        self.old_style=APP.styleSheet()
        # Local synthetic host fixture, not an assertion about Maya's exact QSS.
        APP.setStyleSheet("QStackedWidget{border:2px solid #000000;}"
                          "QWidget#qt_scrollarea_viewport{background:#000000;}")
        self.root=w.QWidget()
        self.root.resize(544,640);layout=w.QVBoxLayout(self.root)
        self.nav=SidebarPages();layout.addWidget(self.nav)
        self.entries=[]
        for i in range(3):
            page,pl=scroll_page()
            card=GlassCard("Page "+str(i))
            entry=w.QLineEdit("same layout");card.content.addWidget(entry)
            self.entries.append(entry);pl.addWidget(card);pl.addStretch(1)
            self.nav.addTab(page,str(i))
        apply_theme(self.root,"liquid-light")
        self.root.show();APP.processEvents();wait(180)
    def tearDown(self):
        self.root.close();self.root.deleteLater();APP.processEvents()
        APP.setStyleSheet(self.old_style)
    def pixels(self):
        nav=self.nav;pos=nav.stack.mapTo(self.root,c.QPoint(0,0))
        width=nav.stack.width();height=nav.stack.height()
        coords=[(1,height//2),(width-2,height//2),(width//2,height-2),
                (width//2,height//2),(0,0),(width//2,1),(width-2,1)]
        image=self.root.grab().toImage()
        return [image.pixelColor(pos.x()+x,pos.y()+y).getRgb()[:3] for x,y in coords]
    def test_no_black_border_and_no_full_page_flash(self):
        n=self.nav;frames=0
        for theme,width in (("liquid-dark",350),("liquid-light",544),("heritage",760)):
            self.root.resize(width,640);apply_theme(self.root,theme)
            APP.processEvents();wait(250)
            n.setCurrentIndex(0);wait(300)
            expected=self.pixels()
            self.assertEqual(n.stack.frameWidth(),0)
            self.assertTrue(all(max(rgb)>15 for rgb in expected),expected)
            self.entries[0].setText("persist")
            n.setCurrentIndex(1)
            self.assertLessEqual(n.page_cue.height(),28)
            self.assertEqual(n.currentIndex(),1)
            for delay in (0,16,16,32,70,160):
                if delay:wait(delay)
                observed=self.pixels();frames+=1
                # Entire side/bottom/central gutter remains at its settled
                # background color; top cue may add light, never black.
                self.assertEqual(observed[:4],expected[:4],(theme,width,observed,expected))
                self.assertTrue(all(min(a-b for a,b in zip(now,old))>=-1
                                    for now,old in zip(observed[4:],expected[4:])),
                                (theme,width,observed,expected))
            n.setCurrentIndex(2);wait(20);n.setCurrentIndex(0);wait(300)
            self.assertEqual(self.entries[0].text(),"persist")
            self.assertFalse(n.page_cue.isVisible())
            self.assertEqual(n.currentIndex(),0)
        self.assertEqual(frames,18)
    def test_reduced_motion_never_shows_page_cue(self):
        n=self.nav;set_motion_scale(self.root,0);n.setCurrentIndex(2)
        APP.processEvents()
        self.assertFalse(n.page_cue.isVisible())
        self.assertFalse(n.nav_host._motion.running)
        self.assertEqual(n.currentIndex(),2)
        self.assertEqual(n.stack.frameWidth(),0)


if __name__=="__main__":unittest.main()
