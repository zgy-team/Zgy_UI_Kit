# -*- coding: utf-8 -*-
"""DaiQing UI standalone demo; no Maya needed."""
from daiqing_ui.qt import QtWidgets as w
from daiqing_ui.theme import THEME_IDS, THEMES, apply_theme
from daiqing_ui.widgets import SidebarPages, GlassCard, label, button, row, scroll_page, role


def build_demo():
    root=w.QWidget();root.setWindowTitle("DaiQing UI Kit 1.0 · 组件预览")
    root.resize(760,650)
    layout=w.QVBoxLayout(root);layout.setContentsMargins(14,12,14,12);layout.setSpacing(9)
    theme=w.QComboBox();theme.setFixedWidth(130)
    for x in THEME_IDS:theme.addItem(THEMES[x]["label"])
    header=row(layout,label("DaiQing UI / 黛青山","title"),theme);header.setStretch(0,1)
    nav=SidebarPages();layout.addWidget(nav,1)
    page,col=scroll_page()
    overview=GlassCard("组件预览")
    overview.content.addWidget(label("独立 Qt 设计系统 · 轻量玻璃质感","muted"))
    text=w.QLineEdit("D:/project/cache/shot_001.abc");overview.content.addWidget(text)
    check=w.QCheckBox("启用后台任务");check.setChecked(True);overview.content.addWidget(check)
    bar=w.QProgressBar();bar.setValue(64);role(bar,"activeProgress");overview.content.addWidget(bar)
    row(overview.content,button("主要操作",lambda:bar.setValue(100),"primary"),
        button("清除",lambda:bar.setValue(0),"danger"))
    col.addWidget(overview);col.addStretch(1);nav.addTab(page,"总览","overview")
    for title,icon in [("数据","csv"),("队列","queue"),("结果","result")]:
        p,v=scroll_page();card=GlassCard(title);card.content.addWidget(w.QLabel("这里可接入任意业务控件"));v.addWidget(card);v.addStretch(1);nav.addTab(p,title,icon)
    theme.currentIndexChanged.connect(lambda value:apply_theme(root,value))
    apply_theme(root,0)
    return root

if __name__=="__main__":
    import sys
    app=w.QApplication.instance() or w.QApplication(sys.argv)
    window=build_demo();window.show()
    run=getattr(app,"exec",None) or app.exec_
    sys.exit(run())
