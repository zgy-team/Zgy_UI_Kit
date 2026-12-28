# -*- coding: utf-8 -*-
"""Reusable glass cards, responsive sidebar and control primitives."""
from .qt import QtCore as c, QtGui as g, QtWidgets as w
from .theme import theme_for
from .motion import MotionValue, blend, active_motion_count, motion_scale
from .material import GlassSurface


def role(widget, value):
    widget.setProperty("dqRole", value)
    return widget


def label(text, kind=None, wrap=True):
    obj = w.QLabel(text)
    obj.setWordWrap(wrap)
    return role(obj, kind) if kind else obj


def button(text, callback, kind=None):
    obj = MotionButton(text)
    obj.setCursor(c.Qt.PointingHandCursor)
    obj.clicked.connect(lambda checked=False: callback())
    return role(obj, kind) if kind else obj


def row(layout, *widgets):
    r = w.QHBoxLayout()
    r.setSpacing(7)
    for widget in widgets:
        r.addWidget(widget)
    layout.addLayout(r)
    return r


class MotionButton(w.QPushButton):
    """Lightweight state transitions on the button itself, not the window."""
    def __init__(self, text="", parent=None):
        super().__init__(text,parent)
        self._hover = MotionValue(self,0.,lambda _:self.update())
        self._press = MotionValue(self,0.,lambda _:self.update())
        self.pressed.connect(lambda:self._press.to(1.,"press"))
        self.released.connect(lambda:self._press.to(0.,"hover"))

    def enterEvent(self,event):
        self._hover.to(1.,"hover")
        super().enterEvent(event)

    def leaveEvent(self,event):
        self._hover.to(0.,"hover")
        super().leaveEvent(event)

    def hideEvent(self,event):
        self._hover.to(0.,immediate=True);self._press.to(0.,immediate=True)
        super().hideEvent(event)

    def changeEvent(self,event):
        if event.type()==c.QEvent.EnabledChange and not self.isEnabled():
            self._hover.to(0.,immediate=True);self._press.to(0.,immediate=True)
        super().changeEvent(event)

    def paintEvent(self,event):
        super().paintEvent(event)
        intensity=max(self._hover.value*0.09,self._press.value*0.18)
        if not self.isEnabled() or intensity<=0:
            return
        t=theme_for(self)
        p=g.QPainter(self);p.setRenderHint(g.QPainter.Antialiasing, True)
        color=g.QColor(t["accent_text"] if self.property("dqRole")=="primary" else t["accent"])
        color.setAlphaF(intensity)
        rect=c.QRectF(self.rect()).adjusted(1.5,1.5,-1.5,-1.5)
        soft=g.QLinearGradient(rect.topLeft(),rect.bottomLeft())
        soft.setColorAt(0,color);fade=g.QColor(color);fade.setAlpha(0);soft.setColorAt(1,fade)
        p.setPen(c.Qt.NoPen);p.setBrush(soft)
        p.drawRoundedRect(rect,9,9)
        p.end()


class GlassCard(GlassSurface):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        role(self, "card")
        self.content = w.QVBoxLayout(self)
        self.content.setContentsMargins(16, 13, 16, 13)
        self.content.setSpacing(8)
        # Typography alone defines the group; no colored stripe or divider.
        self.content.addWidget(label(title, "heading", False))


def scroll_page():
    scroll = w.QScrollArea()
    scroll.setFrameShape(w.QFrame.NoFrame)
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(c.Qt.ScrollBarAlwaysOff)
    page = role(w.QWidget(), "page")
    layout = w.QVBoxLayout(page)
    layout.setContentsMargins(0, 0, 3, 3)
    layout.setSpacing(8)
    scroll.setWidget(page)
    return scroll, layout


def paint_icon(p, icon, rect, color):
    """Small hand-drawn vector glyphs, no emoji/assets or font dependencies."""
    p.save()
    p.translate(rect.x(), rect.y())
    p.scale(rect.width()/24.0, rect.height()/24.0)
    p.setRenderHint(g.QPainter.Antialiasing, True)
    p.setPen(g.QPen(g.QColor(color), 1.65, c.Qt.SolidLine, c.Qt.RoundCap, c.Qt.RoundJoin))
    p.setBrush(c.Qt.NoBrush)
    L = lambda x1,y1,x2,y2: p.drawLine(c.QPointF(x1,y1),c.QPointF(x2,y2))
    R = lambda x,y,a,b: p.drawRoundedRect(c.QRectF(x,y,a,b),1.7,1.7)
    E = lambda x,y,a,b: p.drawEllipse(c.QRectF(x,y,a,b))
    if icon == "overview":
        for x,y in ((3,3),(13,3),(3,13),(13,13)): R(x,y,8,8)
    elif icon == "mesh":
        path=g.QPainterPath(c.QPointF(12,2.5));path.lineTo(21,7.5);path.lineTo(21,17);path.lineTo(12,22);path.lineTo(3,17);path.lineTo(3,7.5);path.closeSubpath()
        p.drawPath(path); L(3,7.5,12,12.5);L(21,7.5,12,12.5);L(12,12.5,12,22)
    elif icon == "hair":
        for shift in (0,4,8):
            path=g.QPainterPath(c.QPointF(5+shift,20));path.cubicTo(3+shift,13,17+shift,12,10+shift,3);p.drawPath(path)
    elif icon == "csv":
        R(3,4,18,16);L(3,9,21,9);L(3,14,21,14);L(9,4,9,20);L(15,4,15,20)
    elif icon == "reference":
        L(3,8,19,8);L(16,5,19,8);L(16,11,19,8);L(21,16,5,16);L(8,13,5,16);L(8,19,5,16)
    elif icon == "queue":
        for y in (5,12,19):
            E(3,y-1.5,3,3);L(9,y,21,y)
    elif icon == "result":
        R(5,3,14,18);L(8,8,16,8);L(8,12,16,12);L(8,16,12,16)
    else:
        R(4,4,16,16);L(8,12,16,12)
    p.restore()


class NavButton(w.QAbstractButton):
    def __init__(self, text, icon, parent=None):
        super().__init__(parent)
        self.setText(text);self.icon_name=icon
        self.expanded=False
        self.setCheckable(True)
        self.setCursor(c.Qt.PointingHandCursor)
        self.setFocusPolicy(c.Qt.StrongFocus)
        self.setToolTip(text);self.setAccessibleName(text)
        self.setMouseTracking(True)
        self._hover=MotionValue(self,0.,lambda _:self.update())
        self._selection=MotionValue(self,0.,lambda _:self.update())
        self.toggled.connect(lambda checked:self._selection.to(1. if checked else 0.,"selection"))
        self.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Fixed)

    def enterEvent(self,event):
        self._hover.to(1.,"hover")
        super().enterEvent(event)

    def leaveEvent(self,event):
        self._hover.to(0.,"hover")
        super().leaveEvent(event)

    def hideEvent(self,event):
        self._hover.to(0.,immediate=True)
        super().hideEvent(event)

    def set_expanded(self, expanded):
        self.expanded=bool(expanded)
        self.setFixedHeight(40 if expanded else 44)
        self.updateGeometry();self.update()

    def sizeHint(self):
        return c.QSize(102 if self.expanded else 42,40 if self.expanded else 44)

    def paintEvent(self, event):
        t=theme_for(self)
        p=g.QPainter(self);p.setRenderHint(g.QPainter.Antialiasing,True)
        active=self.isChecked()
        r=c.QRectF(self.rect()).adjusted(1.5,1.5,-1.5,-1.5)
        level=max(self._hover.value*.48,self._selection.value)
        if level>0:
            fill=g.QColor(t["selected"])
            fill.setAlphaF(min(1.,level*.86))
            p.setBrush(fill);p.setPen(c.Qt.NoPen)
            p.drawRoundedRect(r,10,10)
            # A diffuse reflection across the upper half, no indicator stripe.
            top=g.QLinearGradient(r.topLeft(),r.bottomLeft())
            light=g.QColor(t["accent"]);light.setAlphaF(.10*level)
            top.setColorAt(0,light);light.setAlpha(0);top.setColorAt(1,light)
            p.setBrush(top);p.drawRoundedRect(r,10,10)
        if self.hasFocus():
            p.setBrush(c.Qt.NoBrush)
            edge=g.QColor(t["accent"]);edge.setAlphaF(.72)
            p.setPen(g.QPen(edge,1.1,c.Qt.DotLine));p.drawRoundedRect(r.adjusted(1,1,-1,-1),9,9)
        color=blend(t["muted"],t["text"],max(self._selection.value,0.6 if active else 0.))
        if not self.isEnabled():color=t["disabled"]
        if self.expanded:
            paint_icon(p,self.icon_name,c.QRectF(12,(self.height()-19)/2,19,19),color)
            text_rect=c.QRectF(40,0,max(1,self.width()-44),self.height())
            align=c.Qt.AlignLeft|c.Qt.AlignVCenter
        else:
            paint_icon(p,self.icon_name,c.QRectF((self.width()-20)/2,4,20,20),color)
            text_rect=c.QRectF(3,24,max(1,self.width()-6),16)
            align=c.Qt.AlignHCenter|c.Qt.AlignVCenter
        font=g.QFont(self.font());font.setPixelSize(13 if self.expanded else 10);font.setBold(active)
        p.setFont(font);p.setPen(g.QColor(color))
        shown=g.QFontMetrics(font).elidedText(self.text(),c.Qt.ElideRight,int(text_rect.width()))
        p.drawText(text_rect,align,shown)
        p.end()


class PageCue(w.QWidget):
    """Subtle page tint reveal, no line, screenshot, motion blur or scroll jumps."""
    def __init__(self,parent):
        super().__init__(parent)
        self.setAttribute(c.Qt.WA_TransparentForMouseEvents,True)
        self.setFocusPolicy(c.Qt.NoFocus)
        self._motion=MotionValue(self,0.,lambda _:self.update())
        self._motion.settled.connect(self._finish)
        parent.installEventFilter(self)
        self.setGeometry(parent.rect());self.hide()

    def eventFilter(self,watched,event):
        if watched is self.parentWidget() and event.type()==c.QEvent.Resize:
            self.setGeometry(watched.rect())
        return False

    def _finish(self,target):
        if target<=0:self.hide()

    def play(self):
        # A whole-page veil is optional, never competes with a batch of
        # control updates. Skip before showing, not after a paint is queued.
        if (not self.parentWidget().isVisible() or motion_scale(self)==0
                or active_motion_count(self)>2):
            self._motion.to(0.,immediate=True)
            return
        self.setGeometry(self.parentWidget().rect())
        self.show();self.raise_()
        self._motion.to(.12,immediate=True)
        self._motion.to(0.,"page")

    def paintEvent(self,event):
        if self._motion.value<=0:return
        t=theme_for(self);p=g.QPainter(self)
        color=g.QColor(t["canvas"]);color.setAlphaF(self._motion.value)
        p.fillRect(self.rect(),color);p.end()


class SidebarPages(w.QWidget):
    """QStackedWidget with left navigation. QTabWidget-like navigation API.

    Wide: labels + icons, medium: compact rail, very narrow: menu with page name.
    All pages retain their actual widget state; no rebuilding on theme or resize.
    """
    currentChanged=c.Signal(int)

    def __init__(self,parent=None):
        super().__init__(parent)
        self._names=[];self._buttons=[];self._actions=[]
        self._mode=None
        wrapper=w.QVBoxLayout(self)
        wrapper.setContentsMargins(0,0,0,0);wrapper.setSpacing(5)
        self.compact=role(GlassSurface(radius=13),"sidebar")
        compact_row=w.QHBoxLayout(self.compact);compact_row.setContentsMargins(6,3,6,3)
        self.menu_button=w.QToolButton();self.menu_button.setText("页面");self.menu_button.setPopupMode(w.QToolButton.InstantPopup)
        self.menu=w.QMenu(self.menu_button);self.menu_button.setMenu(self.menu)
        self.menu_button.setAccessibleName("打开页面导航")
        compact_row.addWidget(self.menu_button)
        self.compact_title=label("","heading",False);compact_row.addWidget(self.compact_title,1)
        wrapper.addWidget(self.compact)
        self.compact.hide()

        body=w.QHBoxLayout();body.setSpacing(13)
        wrapper.addLayout(body,1)
        self.rail=role(GlassSurface(radius=17),"sidebar")
        self.rail_layout=w.QVBoxLayout(self.rail);self.rail_layout.setContentsMargins(7,12,7,10);self.rail_layout.setSpacing(5)
        self.rail_heading=label("工作台","muted",False)
        self.rail_heading.setAlignment(c.Qt.AlignCenter)
        self.rail_layout.addWidget(self.rail_heading)
        self.rail_scroll=w.QScrollArea();self.rail_scroll.setFrameShape(w.QFrame.NoFrame);self.rail_scroll.setWidgetResizable(True)
        self.rail_scroll.setHorizontalScrollBarPolicy(c.Qt.ScrollBarAlwaysOff);self.rail_scroll.setVerticalScrollBarPolicy(c.Qt.ScrollBarAsNeeded)
        self.rail_scroll.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Ignored)
        self.nav_host=role(w.QWidget(),"block")
        self.nav_layout=w.QVBoxLayout(self.nav_host);self.nav_layout.setContentsMargins(0,0,0,0);self.nav_layout.setSpacing(5)
        self.nav_layout.addStretch(1)
        self.rail_scroll.setWidget(self.nav_host);self.rail_layout.addWidget(self.rail_scroll,1)
        self.brand=label("ZGY  /  UI","subtitle",False);self.brand.setAlignment(c.Qt.AlignCenter)
        self.rail_layout.addWidget(self.brand)
        body.addWidget(self.rail)
        self.stack=w.QStackedWidget();self.stack.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Expanding)
        self.stack.currentChanged.connect(self._selection)
        body.addWidget(self.stack,1)
        self.page_cue=PageCue(self.stack)
        self.group=w.QButtonGroup(self);self.group.setExclusive(True)
        self._set_mode(1)

    def addTab(self,widget,name,icon="overview"):
        index=len(self._names)
        self._names.append(name)
        b=NavButton(name,icon)
        self.group.addButton(b,index)
        b.clicked.connect(lambda _checked=False,i=index:self.setCurrentIndex(i))
        self.nav_layout.insertWidget(self.nav_layout.count()-1,b)
        self._buttons.append(b)
        b.set_expanded(self._mode==2)
        action=self.menu.addAction(name)
        action.setCheckable(True);action.triggered.connect(lambda _checked=False,i=index:self.setCurrentIndex(i))
        self._actions.append(action)
        self.stack.addWidget(widget)
        self._selection(self.stack.currentIndex(),emit=False)
        return index

    def _selection(self,index,emit=True):
        if 0 <= index < len(self._buttons):
            self._buttons[index].setChecked(True)
            for i, action in enumerate(self._actions):
                action.setChecked(i == index)
            self.compact_title.setText(self._names[index])
            if emit:
                self.page_cue.play()
                self.currentChanged.emit(index)

    def _set_mode(self, mode):
        if mode==self._mode:return
        self._mode=mode
        self.compact.setVisible(mode==0)
        self.rail.setVisible(mode!=0)
        self.rail.setFixedWidth(124 if mode==2 else 56)
        self.rail_heading.setVisible(mode==2)
        self.brand.setVisible(mode==2)
        for b in self._buttons:b.set_expanded(mode==2)

    def resizeEvent(self,event):
        width=event.size().width()
        self._set_mode(0 if width<418 else 2 if width>=660 else 1)
        super().resizeEvent(event)

    def count(self):return self.stack.count()
    def widget(self,index):return self.stack.widget(index)
    def tabText(self,index):return self._names[index] if 0<=index<len(self._names) else ""
    def currentIndex(self):return self.stack.currentIndex()
    def setCurrentIndex(self,index):self.stack.setCurrentIndex(index)
