# -*- coding: utf-8 -*-
"""Small, app-scoped optical feedback. Geometry and hit targets never move."""
from .qt import QtCore as c,QtGui as g,QtWidgets as w
from .motion import MotionValue
from .performance import quality_tier
from .theme import theme_for,is_liquid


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
    """Presentation-only 1–2 logical-pixel lift, elastic lean and compression.

    Geometry and native hit targets never move. Idle returns ``rect`` verbatim.
    """
    press=_clamp(feedback.press.value)
    hover=_clamp(feedback.hover.value)*(1.-press)
    r=c.QRectF(rect)
    dx=min(2.0,r.width()*.019)*press
    dy=min(1.5,r.height()*.038)*press
    r.adjust(dx,dy,-dx,-dy)
    # Subtle magnetic elasticity toward pointer on hover (liquid-glass-react style),
    # strictly bounded below 0.9px and zero at rest or during release rebound.
    pull_x=0.
    pull_y=0.
    if hover>.001 and r.width()>4 and r.height()>4:
        center=r.center()
        nx=max(-1.,min(1.,(feedback.point.x()-center.x())/(r.width()*.5)))
        ny=max(-1.,min(1.,(feedback.point.y()-center.y())/(r.height()*.5)))
        pull_x=.85*nx*hover
        pull_y=.40*ny*hover
    # OutBack may briefly cross zero on release. Preserve a tiny rebound
    # in translation instead of clipping it into a dead stop.
    rebound=max(0.,min(.12,-feedback.press.value))
    r.translate(pull_x,.85*press-.55*hover+pull_y-1.6*rebound)
    return r


def paint_feedback(painter,rect,radius,feedback,primary=False,quiet=False,point=None):
    """Pointer-tracking crystal specular, opposing caustic rim and press depth."""
    if not feedback.widget.isEnabled():return
    hover=_clamp(feedback.hover.value);press=_clamp(feedback.press.value)
    if hover<=.001 and press<=.001:return
    r=c.QRectF(rect)
    if r.width()<2 or r.height()<2:return
    radius=max(1.,min(float(radius),r.width()/2,r.height()/2))
    point=feedback.point if point is None else point
    point=point if r.contains(point) else r.center()
    tier=quality_tier(feedback.widget)
    if not is_liquid(feedback.widget) or tier=="minimal":
        # Flat themes and minimal-quality mode keep crisp semantic feedback without glints.
        painter.save();painter.setPen(c.Qt.NoPen)
        shade=g.QColor(theme_for(feedback.widget)["accent"]);shade.setAlpha(int(13*hover+18*press))
        painter.setBrush(shade);painter.drawRoundedRect(r,radius,radius);painter.restore();return
    # Local pointer coordinates only (never desktop/host capture).
    p=c.QPointF(max(r.left(),min(r.right(),point.x())),max(r.top(),min(r.bottom(),point.y())))
    center=r.center()
    # Diametrically opposite rim point catches refracted internal counter-bounce.
    opp=c.QPointF(max(r.left(),min(r.right(),2.*center.x()-p.x())),
                  max(r.top(),min(r.bottom(),2.*center.y()-p.y())))
    path=g.QPainterPath();path.addRoundedRect(r,radius,radius)
    painter.save();painter.setClipPath(path,c.Qt.IntersectClip)
    falloff=max(16.,min(r.width()*.60,r.height()*1.95))
    scale=.62 if quiet else 1.

    # 1. Pure achromatic crystal specular tracking the pointer.
    glint=g.QRadialGradient(p,falloff)
    peak=((20 if primary else 34)*hover+10*press)*scale
    light=g.QColor(255,255,255,int(min(54,peak)))
    glint.setColorAt(0,light);light.setAlpha(int(light.alpha()*.28));glint.setColorAt(.46,light)
    light.setAlpha(0);glint.setColorAt(1,light)
    painter.fillRect(r,glint)

    focal=g.QRadialGradient(p,max(8.,falloff*.36))
    bright=g.QColor(255,255,255,int((16 if primary else 26)*hover*scale))
    focal.setColorAt(0,bright);bright.setAlpha(0);focal.setColorAt(1,bright)
    painter.fillRect(r,focal)

    # 2. Internal press occlusion + crisp bottom rebound glow when depressed.
    if press>.001:
        shade=g.QLinearGradient(r.left(),r.top(),r.left(),r.bottom())
        darkness=g.QColor(0,0,0,int((24 if primary else 34)*press))
        shade.setColorAt(0,darkness);darkness.setAlpha(0);shade.setColorAt(.52,darkness)
        bounce=g.QColor(255,255,255,int(14*press))
        shade.setColorAt(1,bounce)
        painter.fillRect(r,shade)

    # 3. Direct pointer-side grazing Fresnel rim catchlight (pure crystal white).
    rim=g.QRadialGradient(p,max(16.,falloff*.90))
    edge=g.QColor(255,255,255,int((96 if not quiet else 52)*hover+32*press))
    rim.setColorAt(0,edge);edge.setAlpha(int(edge.alpha()*.25));rim.setColorAt(.55,edge)
    edge.setAlpha(0);rim.setColorAt(1,edge)
    painter.setPen(g.QPen(g.QBrush(rim),1.05));painter.setBrush(c.Qt.NoBrush)
    painter.drawRoundedRect(r.adjusted(.55,.55,-.55,-.55),max(1.,radius-.55),max(1.,radius-.55))

    # 4. Opposing-rim refracted counter-caustic & subtle prism tint (full tier).
    if tier=="full" and not quiet:
        opp_rim=g.QRadialGradient(opp,max(14.,falloff*.75))
        opp_c=g.QColor(195,235,255,int(46*hover+20*press))
        opp_rim.setColorAt(0,opp_c);opp_c.setAlpha(0);opp_rim.setColorAt(1,opp_c)
        painter.setPen(g.QPen(g.QBrush(opp_rim),.95))
        painter.drawRoundedRect(r.adjusted(1.1,1.1,-1.1,-1.1),max(1.,radius-1.1),max(1.,radius-1.1))
    painter.restore()
