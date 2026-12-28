# -*- coding: utf-8 -*-
"""Liquid Glass optical showcase — real Qt pixel refraction, original art."""
from pathlib import Path
from zgy_ui.qt import QtCore as c,QtGui as g,QtWidgets as w
from zgy_ui.theme import apply_theme
from zgy_ui.material import GlassSurface
from zgy_ui.widgets import GlassCard,SidebarPages,label,row,scroll_page,button
from zgy_ui.liquid import LiquidButton,LiquidSwitch,LiquidSegments,available,set_liquid_backdrop,rgba_image
from zgy_ui.motion import set_motion_scale


def artwork(width=940,height=680,light=False):
    """Original abstract layered spheres, authored locally with Qt."""
    if available():
        # Original analytic satin ribbons: continuous normal shading, soft
        # overlap shadows and restrained specular falloff. No photo asset.
        import numpy as np
        y,x=np.mgrid[:height,:width].astype(np.float32)
        x=x/(width-1);y=y/(height-1)
        def rgb(code):return np.array([int(code[i:i+2],16) for i in (0,2,4)],np.float32)
        def mix(a,b,v):return a[None,None,:]*(1-v[...,None])+b[None,None,:]*v[...,None]
        base=mix(rgb("DAEAF3" if light else "0D1C2B"),rgb("CFDCEB" if light else "142A3D"),(x*.52+y*.48))
        layers=[
            (.84,.19,3.8,.35,.26,("A6C5DF","698DBD","44679B") if light else ("294E6A","466D91","243E66")),
            (.45,.24,4.0,-1.65,.20,("D9E9F3","9BC4D4","749DAF") if light else ("25485F","497486","214659")),
            (.78,.24,3.8,2.15,.20,("ABDBD4","61B8BF","477C98") if light else ("2A626C","398593","1B465C"))
        ]
        for center,amplitude,frequency,phase,half,colors in layers:
            curve=center+amplitude*np.sin(y*frequency+phase)
            width_mod=half*(.86+.14*np.cos(y*4.+phase))
            q=(x-curve)/width_mod
            shadow=np.exp(-np.square((x-curve+.023)/(width_mod*1.22)))*.15
            base*=1-shadow[...,None]
            mask=np.clip((1-np.abs(q))/.028,0,1)
            normal=np.sqrt(np.clip(1-q*q,0,1))
            surface=mix(rgb(colors[0]),rgb(colors[1]),np.clip((q+1)/2,0,1))
            surface=surface*(.52+.52*normal[...,None])
            sheen=np.exp(-np.square((q+.52+.16*np.sin(y*4+phase))/.27))
            tangent=np.exp(-np.square((y-.45)/.62))
            spec=(sheen*tangent*(.21 if light else .18))[...,None]
            surface=surface*(1-spec)+rgb("F5FCFF")[None,None,:]*spec
            inner=np.exp(-np.square((q-.91)/.095))[...,None]*(.12 if light else .10)
            surface=surface*(1-inner)+rgb(colors[2])[None,None,:]*inner
            base=base*(1-mask[...,None])+surface*mask[...,None]
        # Gentle film grain, one baked texture per theme.
        rng=np.random.default_rng(42);base+=rng.normal(0,.72,(height,width,1)).astype(np.float32)
        out=np.empty((height,width,4),dtype=np.uint8);out[:,:,:3]=np.clip(base,0,255).astype(np.uint8);out[:,:,3]=255
        return rgba_image(out)
    image=g.QImage(width,height,g.QImage.Format_RGBA8888)
    image.fill(g.QColor("#E8F0F7" if light else "#071326"))
    p=g.QPainter(image);p.setRenderHint(g.QPainter.Antialiasing,True)
    p.scale(width/940.,height/680.)
    base=g.QLinearGradient(0,0,940,680)
    if light:
        base.setColorAt(0,g.QColor("#DCEBF6"));base.setColorAt(.55,g.QColor("#B8D0EB"));base.setColorAt(1,g.QColor("#D7EAF0"))
    else:
        base.setColorAt(0,g.QColor("#0A1B2D"));base.setColorAt(.55,g.QColor("#182B48"));base.setColorAt(1,g.QColor("#0D242E"))
    p.fillRect(c.QRectF(0,0,940,680),base)
    # Two sweeping forms with coherent edges. Glass crossing them genuinely
    # distorts the sampled pixels rather than a gradient on its own surface.
    shapes=[
      (c.QPointF(760,164),315,("#BFE9F5","#6B90CC","#3A4B83") if light else ("#547A9B","#284961","#1D3159")),
      (c.QPointF(656,552),286,("#A6DFD3","#4EABB5","#538CB1") if light else ("#327C85","#215A6D","#224257")),
      (c.QPointF(130,538),224,("#C3CFEB","#9CAFD4","#7E8BBD") if light else ("#4D5F82","#32415D","#1B2947")),
    ]
    for center,r,colors in shapes:
        grad=g.QRadialGradient(center,r,c.QPointF(center.x()-r*.30,center.y()-r*.35))
        for i,color in enumerate(colors):grad.setColorAt((0.,.60,1.)[i],g.QColor(color))
        p.setPen(c.Qt.NoPen);p.setBrush(grad)
        p.drawEllipse(center,r,r)
    # Broad curved translucent layer, not a wireframe or decorative line.
    path=g.QPainterPath(c.QPointF(305,-40))
    path.cubicTo(290,100,520,165,635,312);path.cubicTo(770,470,696,635,480,755)
    path.lineTo(710,755);path.cubicTo(925,535,854,372,684,213);path.cubicTo(474,10,585,-44,630,-68);path.closeSubpath()
    grad=g.QLinearGradient(320,20,760,650)
    a=g.QColor("#F0FBFF" if light else "#93D8F0");a.setAlpha(85 if light else 50)
    b=g.QColor("#78B9B7" if light else "#4C9EB3");b.setAlpha(52 if light else 25)
    grad.setColorAt(0,a);grad.setColorAt(1,b);p.setBrush(grad);p.drawPath(path)
    p.end();return image


def build_liquid_demo():
    root=w.QWidget();root.resize(940,680);root.setFocusPolicy(c.Qt.StrongFocus);root.setWindowTitle("Zgy UI Kit · Optical Material")
    outer=w.QVBoxLayout(root);outer.setContentsMargins(22,18,22,20);outer.setSpacing(14)
    head=w.QHBoxLayout();head.setSpacing(13)
    emblem=w.QLabel();emblem.setFixedSize(45,45)
    logo=Path(__file__).resolve().parent/"docs"/"logo.svg"
    if logo.is_file():emblem.setPixmap(g.QIcon(str(logo)).pixmap(45,45))
    head.addWidget(emblem)
    ident=w.QVBoxLayout();ident.setSpacing(1);ident.addWidget(label("Zgy UI Kit","title",False))
    ident.addWidget(label("OPTICAL MATERIAL  /  跨平台液态玻璃","subtitle",False));head.addLayout(ident,1)
    theme=LiquidSegments(["深色","浅色"]);theme.setFixedWidth(150);head.addWidget(theme)
    motion=LiquidSwitch("动效");motion.setChecked(True);motion.setFixedWidth(110)
    motion.toggled.connect(lambda value:set_motion_scale(root,1 if value else 0));head.addWidget(motion)
    outer.addLayout(head)
    nav=SidebarPages();outer.addWidget(nav,1)
    page,col=scroll_page()
    hero=w.QHBoxLayout();hero.setSpacing(10)
    intro=w.QVBoxLayout();intro.setSpacing(2)
    intro.addWidget(label("Liquid Glass","title"))
    intro.addWidget(label("光学折射与轻量弹性反馈","subtitle"))
    hero.addLayout(intro,1)
    hero.addWidget(label("OPTICS  /  1.3","kicker",False),0,c.Qt.AlignVCenter)
    col.addLayout(hero)
    # Use Frost for forms; reserve the clear refractive layer for controls
    # floating directly over the visual content.
    card=GlassCard("输出配置")
    field=w.QLineEdit("D:/project/cache/shot_001.abc");card.content.addWidget(label("输出路径","fieldLabel"))
    card.content.addWidget(field)
    pane_row=w.QHBoxLayout();pane_row.addWidget(label("后台执行","muted"));pane_row.addStretch(1)
    pane_row.addWidget(label("项目级设置 · 已保存","subtitle"))
    card.content.addLayout(pane_row)
    col.addWidget(card)
    col.addSpacing(13)
    floating=w.QHBoxLayout();floating.setSpacing(12)
    mode=LiquidSegments(["ABC","FBX","CSV"]);mode.setMinimumWidth(230)
    floating.addWidget(mode,2)
    run_switch=LiquidSwitch("后台执行");run_switch.setChecked(True)
    floating.addWidget(run_switch,1)
    col.addLayout(floating)
    col.addStretch(1)
    # A group of floating controls, not full-width pill forms.
    status=label("就绪" if available() else "NumPy 不可用 · 已使用静态玻璃回退","subtitle")
    dock=w.QHBoxLayout();dock.setSpacing(10)
    dock.addWidget(status,1)
    inspect=LiquidSegments(["预览","队列","设置"]);inspect.setFixedWidth(225)
    dock.addWidget(inspect)
    start=LiquidButton("开始导出");start.setFixedWidth(146)
    start.clicked.connect(lambda:status.setText("已启动模拟任务"))
    inspect.currentChanged.connect(lambda i:status.setText(("查看预览","查看队列","打开设置")[i]))
    dock.addWidget(start)
    col.addLayout(dock)
    nav.addTab(page,"总览","overview")
    for title,icon in (("材质","mesh"),("数据","csv"),("队列","queue"),("结果","result")):
        p,v=scroll_page();card2=GlassCard(title);card2.content.addWidget(label("业务控件保持独立，浮动玻璃只负责视觉交互。","muted"))
        v.addWidget(card2);v.addStretch(1);nav.addTab(p,title,icon)
    textures={}
    def select(index):
        apply_theme(root,"liquid-light" if index else "liquid-dark")
        if index not in textures:textures[index]=artwork(light=bool(index))
        set_liquid_backdrop(root,textures[index])
    theme.currentChanged.connect(select);select(0)
    root.setFocus(c.Qt.OtherFocusReason)
    return root

if __name__=="__main__":
    import sys
    app=w.QApplication.instance() or w.QApplication(sys.argv)
    window=build_liquid_demo();window.show()
    (getattr(app,"exec",None) or app.exec_)()
