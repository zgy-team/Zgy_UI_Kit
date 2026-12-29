# -*- coding: utf-8 -*-
"""Scroll materials: preserve native scrolling, rebuild precise optics on idle."""
import os, unittest
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from zgy_ui.qt import QtWidgets as w,QtCore as c,QtGui as g
from zgy_ui.widgets import scroll_page,GlassCard,MotionButton
from zgy_ui.liquid import LiquidComboBox,LiquidSurface,available,set_liquid_backdrop
from zgy_ui.theme import apply_theme
APP=w.QApplication.instance() or w.QApplication([])

def wait(ms=220):
    loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit)
    (getattr(loop,"exec",None) or loop.exec_)();APP.processEvents()

class ScrollMaterialTests(unittest.TestCase):
    def setUp(self):
        self.root=w.QWidget();self.root.resize(640,480)
        layout=w.QVBoxLayout(self.root);self.scroll,rows=scroll_page();layout.addWidget(self.scroll)
        self.cards=[];self.buttons=[];self.combos=[]
        for i in range(12):
            card=GlassCard("Row %d"%i);card.setMinimumHeight(134)
            b=MotionButton("Choose");combo=LiquidComboBox();combo.addItems(["One","Two"])
            card.content.addWidget(b);card.content.addWidget(combo)
            rows.addWidget(card);self.cards.append(card);self.buttons.append(b);self.combos.append(combo)
        apply_theme(self.root,"liquid-dark");self.root.show();wait();self.root.grab()
    def tearDown(self):
        self.root.close();self.root.deleteLater();APP.processEvents()

    @unittest.skipUnless(available(),"optional numpy")
    def test_scroll_exact_lenses_only_on_idle(self):
        bar=self.scroll.verticalScrollBar();self.assertGreater(bar.maximum(),400)
        baseline=sum(x._optics.build_count for x in self.buttons)+sum(x._lens.build_count for x in self.combos)
        cards=sum(x.material_builds for x in self.cards)
        for i in range(1,21):
            bar.setValue(i*13);APP.processEvents();self.root.grab()
        self.assertTrue(self.scroll._zgy_scroll_material.timer.isActive())
        self.assertEqual(baseline,sum(x._optics.build_count for x in self.buttons)+sum(x._lens.build_count for x in self.combos))
        self.assertLessEqual(sum(x.material_builds for x in self.cards)-cards,4)
        wait(180);actual=self.root.grab().toImage()
        self.assertFalse(self.scroll._zgy_scroll_material.timer.isActive())
        # Compare idle material output against explicit cold, exact rebuild.
        for card in self.cards:card._material_key=None
        for b in self.buttons:b._optics.clear()
        for combo in self.combos:combo._lens.clear()
        expected=self.root.grab().toImage()
        self.assertEqual(actual,expected)
        self.assertEqual(bar.value(),260)
        self.assertTrue(all(x.currentIndex()==0 for x in self.combos))

    def test_scroll_theme_and_hidden_cleanup(self):
        self.scroll.verticalScrollBar().setValue(76);APP.processEvents()
        self.assertTrue(self.scroll._zgy_scroll_material.timer.isActive())
        apply_theme(self.root,"liquid-light");APP.processEvents();self.root.grab()
        wait();self.root.grab()
        self.assertFalse(self.scroll._zgy_scroll_material.timer.isActive())
        self.scroll.verticalScrollBar().setValue(125)
        self.root.hide();APP.processEvents()
        self.assertFalse(self.scroll._zgy_scroll_material.timer.isActive())
        self.root.show();wait();self.root.grab()
        self.assertEqual(self.scroll.verticalScrollBar().value(),125)

    def test_backdrop_explicit_refresh_supports_item_views(self):
        class IndexView(w.QListView):
            def update(self,index):raise AssertionError("native QWidget overload required")
        view=IndexView(self.root);view.resize(100,80);view.show();APP.processEvents()
        image=g.QImage(32,32,g.QImage.Format_RGB32);image.fill(g.QColor("#427b8c"))
        back=self.root._zgy_material_backdrop
        before=back.build_count
        set_liquid_backdrop(self.root,image);self.root.grab();APP.processEvents()
        self.assertGreater(back.build_count,before)
        self.assertFalse(self.combos[0].view().isVisible())

if __name__=="__main__":unittest.main()

