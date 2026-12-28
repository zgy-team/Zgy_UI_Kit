# -*- coding: utf-8 -*-
"""Zgy UI Kit interactive component gallery (no Maya required)."""
from zgy_ui.qt import QtWidgets as w
from zgy_ui.theme import THEME_IDS, THEMES, apply_theme
from zgy_ui.motion import set_motion_scale
from zgy_ui.widgets import SidebarPages, GlassCard, label, button, row, scroll_page, role
from zgy_ui.components import AnimatedSwitch, AnimatedProgressBar, CollapsiblePanel, ToastBar


def build_demo():
    root=w.QWidget();root.setWindowTitle("Zgy UI Kit 1.1 · 组件工作台")
    root.resize(800,710)
    layout=w.QVBoxLayout(root);layout.setContentsMargins(14,12,14,12);layout.setSpacing(9)
    theme=w.QComboBox();theme.setFixedWidth(140)
    for x in THEME_IDS:theme.addItem(THEMES[x]["label"])
    h=row(layout,label("Zgy UI Kit","title"),theme);h.setStretch(0,1)
    h2=row(layout,label("DESKTOP INTERFACE SYSTEM / 动效与主题","subtitle"),role(button("关闭动效",lambda:None),"ghost"))
    reduce=h2.itemAt(1).widget();reduce.setCheckable(True)
    reduce.setToolTip("关闭后所有自定义动效即时完成")
    reduce.toggled.connect(lambda checked:(set_motion_scale(root,0 if checked else 1),
        reduce.setText("开启动效" if checked else "关闭动效")))
    nav=SidebarPages();layout.addWidget(nav,1)
    page,col=scroll_page()
    overview=GlassCard("交互反馈")
    overview.content.addWidget(label("轻量玻璃卡片 · 点击、悬停、焦点与按下反馈","muted"))
    field=w.QLineEdit("D:/project/cache/shot_001.abc");overview.content.addWidget(field)
    switch=AnimatedSwitch("启用后台任务");switch.setChecked(True);overview.content.addWidget(switch)
    progress=AnimatedProgressBar();progress.setRange(0,100);progress.setValue(42)
    overview.content.addWidget(progress)
    toast=ToastBar()
    def advance():
        progress.setValue(min(100,progress.value()+19))
        toast.show_message("任务进度已更新",tone="success")
    def reset():
        progress.setValue(0);toast.show_message("进度已重置",tone="warning")
    row(overview.content,button("更新进度",advance,"primary"),button("重置",reset,"danger"))
    col.addWidget(overview)
    sub=w.QWidget();v=w.QVBoxLayout(sub);v.setContentsMargins(0,0,0,0)
    v.addWidget(label("折叠内容保留真实控件和输入值；动画仅限当前区域。","muted"))
    v.addWidget(w.QLineEdit("可编辑的配置"))
    panel=CollapsiblePanel("高级设置 / 点击展开收起",sub,expanded=True)
    col.addWidget(panel);col.addWidget(toast);col.addStretch(1)
    nav.addTab(page,"总览","overview")
    for title,icon,desc in [("组件","mesh","动画只影响当前控件，不刷新整个窗口。"),
                            ("数据","csv","Qt5 / Qt6 同一套 API，只复用宿主已有绑定。"),
                            ("队列","queue","逻辑进度与视觉进度分离，任务状态不会因动画改变。"),
                            ("结果","result","主题或缩减动效设置由业务项目自行存储。")]:
        p,v=scroll_page();card=GlassCard(title);card.content.addWidget(label(desc,"muted"))
        row(card.content,button("主要操作",lambda:None,"primary"),button("次要操作",lambda:None,"accentOutline"))
        v.addWidget(card);v.addStretch(1);nav.addTab(p,title,icon)
    theme.currentIndexChanged.connect(lambda value:apply_theme(root,value))
    apply_theme(root,0)
    return root

if __name__=="__main__":
    import sys
    app=w.QApplication.instance() or w.QApplication(sys.argv)
    window=build_demo();window.show()
    run=getattr(app,"exec",None) or app.exec_
    sys.exit(run())
