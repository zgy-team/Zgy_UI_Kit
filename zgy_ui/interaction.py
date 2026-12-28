# -*- coding: utf-8 -*-
"""Small, app-scoped optical feedback. Geometry and hit targets never move."""
from .qt import QtCore as c,QtGui as g,QtWidgets as w
from .motion import MotionValue


def _clamp(value):
    return max(0.,min(1.,float(value)))


class InteractionState(c.QObject):
    """Native input remains authoritative; two bounded presentation scalars."""
    def __init__(self,widget,changed=None):
        super().__init__(widget)
        self.widget=widget;self.point=c.QPointF(widget.rect().center())
        self._changed=changed or widget.update
        self.hover=MotionValue(widget,0.,lambda _:self._changed())
        self.press=MotionValue(widget,0.,lambda _:self._changed())
        self.press._anim.setEasingCurve(c.QEasingCurve.OutCubic)
        widget.setMouseTracking(True)
        widget.installEventFilter(self)
        if isinstance(widget,w.QAbstractButton):
            widget.pressed.connect(self.down);widget.released.connect(self.up)

    def down(self):
        if self.widget.isEnabled():
            self.press._anim.setEasingCurve(c.QEasingCurve.OutCubic)
            self.press.to(1.,95)

    def up(self):
        self.press._anim.setEasingCurve(c.QEasingCurve.OutBack)
        self.press.to(0.,190)

    def reset(self):
        self.hover.to(0.,immediate=True);self.press.to(0.,immediate=True)
        self.point=c.QPointF(self.widget.rect().center())

    def _point(self,event):
        if hasattr(event,"position"):point=event.position()
        elif hasattr(event,"pos"):point=c.QPointF(event.pos())
        else:return
        if (point-self.point).manhattanLength()>=.7:
            self.point=c.QPointF(point)
            if self.widget.isEnabled():self._changed()

    def eventFilter(self,watched,event):
        if watched is not self.widget:return False
        t=event.type()
        if t==c.QEvent.Enter and watched.isEnabled():
            self.point=c.QPointF(watched.rect().center());self._point(event)
            self.hover.to(1.,145)
        elif t==c.QEvent.MouseMove and watched.isEnabled():
            self._point(event)
            if self.hover.target==0.:self.hover.to(1.,145)
        elif t==c.QEvent.MouseButtonPress and event.button()==c.Qt.LeftButton:
            self._point(event)
            if not isinstance(watched,w.QAbstractButton):self.down()
        elif t==c.QEvent.MouseButtonRelease and event.button()==c.Qt.LeftButton:
            if not isinstance(watched,w.QAbstractButton):self.up()
        elif t==c.QEvent.Leave:
            self.hover.to(0.,175);self.up()
        elif t==c.QEvent.Hide or t==c.QEvent.WindowDeactivate or (t==c.QEvent.EnabledChange and not watched.isEnabled()):
            self.reset()
        return False


def surface_rect(rect,feedback):
    """Presentation-only 1–2 logical-pixel lift/compression, no layout changes."""
    press=_clamp(feedback.press.value)
    hover=_clamp(feedback.hover.value)*(1.-press)
    r=c.QRectF(rect)
    dx=min(2.0,r.width()*.019)*press
    dy=min(1.5,r.height()*.038)*press
    r.adjust(dx,dy,-dx,-dy)
    r.translate(0.,.85*press-.55*hover)
    return r


def paint_feedback(painter,rect,radius,feedback,primary=False,quiet=False):
    """A local moving highlight and inner pressure shading, clipped to glass."""
    if not feedback.widget.isEnabled():return
    hover=_clamp(feedback.hover.value);press=_clamp(feedback.press.value)
    if hover<=.001 and press<=.001:return
    r=c.QRectF(rect)
    if r.width()<2 or r.height()<2:return
    radius=max(1.,min(float(radius),r.width()/2,r.height()/2))
    point=feedback.point if r.contains(feedback.point) else r.center()
    # The light follows local pointer motion, not a captured frame or desktop.
    p=c.QPointF(max(r.left(),min(r.right(),point.x())),max(r.top(),min(r.bottom(),point.y())))
    path=g.QPainterPath();path.addRoundedRect(r,radius,radius)
    painter.save();painter.setClipPath(path)
    falloff=max(16.,min(r.width()*.65,r.height()*2.15))
    glint=g.QRadialGradient(p,falloff)
    peak=(29 if primary else 42)*hover+14*press
    if quiet:peak*=.65
    light=g.QColor(255,255,255,int(min(66,peak)))
    glint.setColorAt(0,light);light.setAlpha(int(light.alpha()*.36));glint.setColorAt(.45,light)
    light.setAlpha(0);glint.setColorAt(1,light)
    painter.fillRect(r,glint)
    if press>.001:
        shade=g.QLinearGradient(r.left(),r.top(),r.left(),r.bottom())
        darkness=g.QColor(0,8,16,int((18 if primary else 25)*press))
        shade.setColorAt(0,darkness);darkness.setAlpha(0);shade.setColorAt(.56,darkness)
        darkness.setAlpha(int(8*press));shade.setColorAt(1,darkness)
        painter.fillRect(r,shade)
    # Bright only in the immediate pointer neighborhood. A real edge glint,
    # not an always-on or glowing uniform outline.
    rim=g.QRadialGradient(p,max(14.,falloff*.85))
    edge=g.QColor(236,249,255,int((82 if not quiet else 48)*hover+28*press))
    rim.setColorAt(0,edge);edge.setAlpha(0);rim.setColorAt(1,edge)
    painter.setPen(g.QPen(g.QBrush(rim),1.0));painter.setBrush(c.Qt.NoBrush)
    painter.drawRoundedRect(r.adjusted(.6,.6,-.6,-.6),max(1.,radius-.6),max(1.,radius-.6))
    painter.restore()
