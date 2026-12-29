"""Run with QT_QPA_PLATFORM=offscreen python smoke.py."""
from zgy_ui.qt import QtWidgets
from zgy_ui.theme import THEME_IDS, apply_theme
from zgy_ui.performance import quality_tier
from zgy_ui.widgets import SidebarPages
from zgy_ui.controls import SearchField, EmptyState, GlassSplitter, ElidedLabel
from zgy_ui.liquid import LiquidComboBox
from zgy_ui.overlays import GlassMenu, confirm_dialog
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

# Tabs, tree, table, splitter, elided label, menu & dialog smoke.
tabs = window.findChild(QtWidgets.QTabWidget)
assert tabs is not None and tabs.count() == 3 and not tabs.isTabEnabled(2)
tabs.setCurrentIndex(1)
app.processEvents()
splitter = window.findChild(GlassSplitter)
tree = window.findChild(QtWidgets.QTreeWidget)
table = window.findChild(QtWidgets.QTableWidget)
assert splitter is not None and tree is not None and table is not None
assert not window.grab().isNull()

elided = window.findChild(ElidedLabel)
assert elided is not None and elided.fullText()

menu = GlassMenu(window)
menu.addAction("检查")
menu.addSeparator()
menu.addGlassMenu("子菜单").addAction("条目")
menu.popup(window.mapToGlobal(window.rect().center()))
app.processEvents()
assert not menu.grab().isNull()
menu.close()

dlg = confirm_dialog(window, "确认", "验证主题继承与销毁。")
dlg.show()
app.processEvents()
assert dlg.property("dqTheme") == window.property("dqTheme")
assert not dlg.grab().isNull()
dlg.reject()
dlg.deleteLater()
app.processEvents()

# Quality-tier selector smoke (auto / full / reduced / minimal -> auto).
quality_box = next(x for x in window.findChildren(LiquidComboBox) if x.accessibleName() == "渲染画质")
for idx, expected in ((1, "full"), (2, "reduced"), (3, "minimal"), (0, "full")):
    quality_box.setCurrentIndex(idx)
    app.processEvents()
    assert quality_tier(window) == expected, (idx, quality_tier(window))
    assert not window.grab().isNull()

assert not app.styleSheet()
print("Standalone UI kit, 3 themes x 3 responsive sizes, 4 tabs, data views, overlays and quality tiers PASS")
window.close()
