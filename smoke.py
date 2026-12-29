"""Run with QT_QPA_PLATFORM=offscreen python smoke.py."""
from zgy_ui.qt import QtWidgets
from zgy_ui.theme import THEME_IDS, apply_theme
from zgy_ui.widgets import SidebarPages
from zgy_ui.controls import SearchField, EmptyState
from demo import build_demo

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
window = build_demo()
window.show()
nav = window.findChild(SidebarPages)
assert nav.count() == 4
for identifier in THEME_IDS:
    apply_theme(window, identifier)
    assert window.property("dqTheme") == identifier
    for width, mode in ((760, 2), (520, 1), (350, 0)):
        window.resize(width, 650)
        app.processEvents()
        assert nav._mode == mode
        for index in range(nav.count()):
            nav.setCurrentIndex(index)
            app.processEvents()
            assert nav.currentIndex() == index
            assert not window.grab().isNull()
        window.grab()
assert not app.styleSheet()

# Data page: live filter, recoverable empty state, clear action.
window.resize(880, 680)
app.processEvents()
nav.setCurrentIndex(2)
app.processEvents()
field = next(x for x in window.findChildren(SearchField) if x.accessibleName() == "筛选组件")
listing = window.findChild(QtWidgets.QListWidget)
empty = window.findChild(EmptyState)
assert listing.isVisible() and not empty.isVisible()
field.setText("slider")
app.processEvents()
shown = [listing.item(i).text() for i in range(listing.count()) if not listing.item(i).isHidden()]
assert shown == ["MotionSlider"], shown
assert not empty.isVisible()
field.setText("no-such-component")
app.processEvents()
assert not listing.isVisible() and empty.isVisible()
empty.actionButton().click()
app.processEvents()
assert field.text() == "" and listing.isVisible() and not empty.isVisible()
assert not window.grab().isNull()
print("Standalone UI kit, 3 themes x 3 responsive sizes, 4 tabs and empty-state filter PASS")
window.close()
