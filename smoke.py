"""Run with QT_QPA_PLATFORM=offscreen python smoke.py."""
from zgy_ui.qt import QtWidgets
from zgy_ui.theme import THEME_IDS,apply_theme
from zgy_ui.widgets import SidebarPages
from demo import build_demo
app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
window=build_demo();window.show()
nav=window.findChild(SidebarPages)
assert nav.count()==5
for i,identifier in enumerate(THEME_IDS):
    apply_theme(window,identifier)
    assert window.property("dqTheme")==identifier
    for width,mode in ((760,2),(520,1),(350,0)):
        window.resize(width,650);app.processEvents()
        assert nav._mode==mode
        nav.setCurrentIndex(1);app.processEvents()
        assert nav.currentIndex()==1
        window.grab()
assert not app.styleSheet()
print("Standalone UI kit, 5 themes × 3 responsive sizes PASS")
