# -*- coding: utf-8 -*-
"""Zgy UI Kit interactive gallery. Runs standalone, no Maya environment."""
from pathlib import Path
from zgy_ui.qt import QtCore as c, QtGui as g, QtWidgets as w
from zgy_ui.theme import THEME_IDS, THEMES, apply_theme
from zgy_ui.motion import set_motion_scale
from zgy_ui.liquid import LiquidComboBox
from zgy_ui.widgets import SidebarPages, GlassCard, label, button, row, scroll_page, role
from zgy_ui.components import AnimatedSwitch, AnimatedProgressBar, CollapsiblePanel, ToastBar
from zgy_ui.material import GlassSurface



class ResponsiveHeader(w.QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.groups=w.QBoxLayout(w.QBoxLayout.LeftToRight,self)
        self.groups.setContentsMargins(0,0,0,0);self.groups.setSpacing(10)
        self.setSizePolicy(w.QSizePolicy.Ignored,w.QSizePolicy.Preferred)

    def minimumSizeHint(self):
        return c.QSize(0,48 if self.groups.direction()==w.QBoxLayout.LeftToRight else 74)

    def resizeEvent(self,event):
        direction=w.QBoxLayout.TopToBottom if event.size().width()<560 else w.QBoxLayout.LeftToRight
        if direction!=self.groups.direction():
            self.groups.setDirection(direction)
            self.updateGeometry()
        super().resizeEvent(event)

def build_demo():
    root=w.QWidget();root.setWindowTitle("Zgy UI Kit 1.2 · 组件工作台")
    root.resize(840,650)
    layout=w.QVBoxLayout(root);layout.setContentsMargins(20,18,20,18);layout.setSpacing(15)
    header=ResponsiveHeader()
    brand=w.QWidget();brand.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Preferred)
    brand_layout=w.QHBoxLayout(brand);brand_layout.setContentsMargins(0,0,0,0);brand_layout.setSpacing(10)
    settings=w.QWidget();settings_layout=w.QHBoxLayout(settings);settings_layout.setContentsMargins(0,0,0,0);settings_layout.setSpacing(10)
    emblem=w.QLabel();emblem.setFixedSize(45,45)
    icon=root.windowIcon()
    path=Path(__file__).resolve().parent/"docs"/"logo.svg"
    if path.is_file(): icon=g.QIcon(str(path));root.setWindowIcon(icon)
    emblem.setPixmap(icon.pixmap(45,45))
    brand_layout.addWidget(emblem)
    identity=w.QVBoxLayout();identity.setSpacing(0)
    identity.addWidget(label("Zgy UI Kit","title",False))
    identity.addWidget(label("INTERFACE STUDIO  ·  组件工作台","subtitle",False))
    brand_layout.addLayout(identity,1)
    header.groups.addWidget(brand,1)
    theme=LiquidComboBox();theme.setMinimumWidth(116);theme.setAccessibleName("界面主题")
    for x in THEME_IDS:theme.addItem(THEMES[x]["label"])
    settings_layout.addStretch(1);settings_layout.addWidget(theme,0,c.Qt.AlignVCenter)
    reduce=AnimatedSwitch("动效");reduce.setChecked(True)
    reduce.setToolTip("关闭后所有自定义动效立即完成")
    reduce.toggled.connect(lambda checked:set_motion_scale(root,1 if checked else 0))
    settings_layout.addWidget(reduce,0,c.Qt.AlignVCenter)
    header.groups.addWidget(settings)
    layout.addWidget(header)
    nav=SidebarPages();layout.addWidget(nav,1)
    page,col=scroll_page()
    heading=w.QHBoxLayout();heading.setSpacing(10)
    title=w.QVBoxLayout();title.setSpacing(1)
    title.addWidget(label("组件总览","title",False))
    title.addWidget(label("材质、状态与交互反馈","muted"))
    heading.addLayout(title,1)
    heading.addWidget(label("FROST  /  1.2","kicker",False),0,c.Qt.AlignVCenter)
    col.addLayout(heading)
    overview=GlassCard("基础控件")
    overview.content.addWidget(label("输出路径","fieldLabel",False))
    field=w.QLineEdit("D:/project/cache/shot_001.abc");overview.content.addWidget(field)
    switch=AnimatedSwitch("后台任务");switch.setChecked(True)
    overview.content.addWidget(switch)
    progress=AnimatedProgressBar();progress.setRange(0,100);progress.setValue(42)
    progress.setTextVisible(False)
    caption=label("42%","heading",False)
    row(overview.content,label("任务进度","fieldLabel",False),caption).setStretch(0,1)
    caption.setAlignment(c.Qt.AlignRight|c.Qt.AlignVCenter)
    progress.valueChanged.connect(lambda n:caption.setText("{}%".format(n)))
    overview.content.addWidget(progress)
    toast=ToastBar()
    def advance():
        progress.setValue(min(100,progress.value()+19))
        toast.show_message("进度已更新",tone="success")
    def reset():
        progress.setValue(0);toast.show_message("进度已重置",tone="info")
    row(overview.content,button("更新进度",advance,"primary"),button("重置",reset,"accentOutline")).setStretch(0,2)
    col.addWidget(overview)
    sub=w.QWidget();v=w.QVBoxLayout(sub);v.setContentsMargins(0,0,0,0)
    v.addWidget(label("收起后保留输入，展开时恢复配置。","muted"))
    v.addWidget(w.QLineEdit("可编辑的配置"))
    panel=CollapsiblePanel("高级设置",sub,expanded=True)
    col.addWidget(panel);col.addWidget(toast);col.addStretch(1)
    nav.addTab(page,"总览","overview")
    for title,icon,desc in [("组件","mesh","局部动效，不重绘整个窗口。"),
                            ("数据","csv","Qt5 / Qt6 同一套 API，复用宿主绑定。"),
                            ("队列","queue","任务状态即时更新，视觉进度柔和衔接。"),
                            ("结果","result","主题设置仅作用于工具本身。")]:
        p,v=scroll_page();card=GlassCard(title);card.content.addWidget(label(desc,"muted"))
        row(card.content,button("主要操作",lambda:None,"primary"),button("次要操作",lambda:None,"accentOutline"))
        v.addWidget(card);v.addStretch(1);nav.addTab(p,title,icon)
    theme.currentIndexChanged.connect(lambda value:apply_theme(root,THEME_IDS[value]))
    apply_theme(root,0)
    return root

if __name__=="__main__":
    import sys
    app=w.QApplication.instance() or w.QApplication(sys.argv)
    window=build_demo();window.show()
    run=getattr(app,"exec",None) or app.exec_
    sys.exit(run())
