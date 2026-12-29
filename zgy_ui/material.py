# -*- coding: utf-8 -*-
"""Cached, coordinate-aligned frosted material — not a desktop capture.

A single procedural backdrop belongs to each tool root. Blur is baked from a
small image only when the theme/size changes. Glass panels sample that same
blurred image; they never blur the window or allocate a full-size offscreen
buffer per frame. No QGraphicsBlurEffect, native acrylic or host screenshot.
"""
from .qt import QtCore as c, QtGui as g, QtWidgets as w
from .performance import quality_tier

# Material parameters for the active Liquid Glass theme and flat fallbacks.
ENVIRONMENTS={
    "daiqing-dark": {
        "tint":(39,68,83,34),"frost":(192,228,244,43),"rim":(202,235,249,78),
        "shadow":(0,6,12,55),
    },
    "heritage": {
        "tint":(65,69,77,33),"frost":(242,232,213,34),"rim":(242,232,213,69),
        "shadow":(0,4,9,53),
    },
    "liquid-dark": {
        "tint":(27,44,61,100),"frost":(206,235,250,52),"rim":(222,245,255,50),
        "shadow":(0,8,18,69),
    },
}


def environment(name):
    return ENVIRONMENTS.get(name,ENVIRONMENTS["daiqing-dark"]) if isinstance(name,str) else ENVIRONMENTS["daiqing-dark"]


def _alpha(color,a):
    color=g.QColor(color);color.setAlphaF(max(0.,min(1.,a)));return color


class MaterialBackdrop(w.QWidget):
    """Passive underlay; one cache per root, no timers and no input handling."""
    def __init__(self,root):
        super().__init__(root)
        self.root=root
        self.identifier="daiqing-dark"
        self.background=None;self.blurred=None
        self._key=None;self.build_count=0
        self._grain=None
        self._content_image=None
        self._optical_source=None
        self.optical_resizing=False
        self._resize_timer=c.QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(120)
        self._resize_timer.timeout.connect(self._resize_settled)
        self.setAttribute(c.Qt.WA_TransparentForMouseEvents,True)
        self.setAttribute(c.Qt.WA_OpaquePaintEvent,True)
        self.setFocusPolicy(c.Qt.NoFocus)
        self.setGeometry(root.rect());self.lower();self.show()
        root.installEventFilter(self)

    def set_theme(self,identifier):
        if identifier!=self.identifier:
            self.identifier=identifier;self._key=None
            self.optical_resizing=False;self._resize_timer.stop()
        self.setGeometry(self.root.rect());self.lower();self.update()

    def set_content_texture(self,image):
        # App-owned image only. The caller explicitly supplies a QImage.
        self._content_image=image.copy() if image is not None and not image.isNull() else None
        self._key=None;self._optical_source=None
        self.optical_resizing=False;self._resize_timer.stop();self.update()

    def _resize_settled(self):
        self.optical_resizing=False
        # PySide6 item views expose update(index), which can shadow
        # QWidget.update(). Use the native base overload and repaint only
        # visible descendants; hidden pages rebuild on their next show.
        w.QWidget.update(self.root)
        for widget in self.root.findChildren(w.QWidget):
            if widget.isVisible():w.QWidget.update(widget)

    def eventFilter(self,watched,event):
        if watched is self.root and event.type()==c.QEvent.Resize:
            self.setGeometry(self.root.rect())
            self._key=None
            if self.identifier.startswith("liquid-") and self.background is not None and self.root.isVisible():
                self.optical_resizing=True;self._resize_timer.start()
            self.update()
        elif watched is self.root and event.type()==c.QEvent.Hide:
            self._resize_timer.stop();self.optical_resizing=False
        elif watched is self.root and event.type()==c.QEvent.Show:
            self.lower()
        return False

    def ensure(self):
        from .theme import theme
        width=max(1,self.root.width());height=max(1,self.root.height())
        key=(width,height,self.identifier)
        if self._key==key and self.background is not None:return
        # No decorative field or ribbon. Only an explicitly supplied,
        # app-owned liquid texture can introduce actual refracted content.
        explicit=self.identifier=="liquid-dark" and self._content_image is not None
        ratio=min(1.,960./max(width,height))
        iw,ih=(max(16,int(width*ratio)),max(16,int(height*ratio))) if explicit else (16,16)
        im=g.QImage(iw,ih,g.QImage.Format_ARGB32_Premultiplied)
        im.fill(g.QColor(theme(self.identifier)["canvas"]))
        if explicit:
            p=g.QPainter(im);p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
            p.drawImage(c.QRectF(0,0,iw,ih),self._content_image);p.end()
            blur=im.scaled(max(6,iw//16),max(6,ih//16),c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation)
            blur=blur.scaled(iw,ih,c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation)
        else:
            blur=im
        self.background=g.QPixmap.fromImage(im);self.blurred=g.QPixmap.fromImage(blur)
        self._grain=None;self._optical_source=None
        self._key=key;self.build_count+=1

    def paintEvent(self,event):
        self.ensure()
        p=g.QPainter(self)
        p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        p.drawPixmap(self.rect(),self.background)
        p.end()


def setup_material(root,identifier):
    backdrop=getattr(root,"_zgy_material_backdrop",None)
    if backdrop is None:
        backdrop=MaterialBackdrop(root)
        root._zgy_material_backdrop=backdrop
    backdrop.set_theme(identifier)
    return backdrop


def backdrop_for(widget):
    node=widget
    while node is not None:
        b=getattr(node,"_zgy_material_backdrop",None)
        if b is not None:return b
        node=node.parentWidget()
    return None


class ScrollMaterialController(c.QObject):
    """Coalesce optical redraws until the owning scroll viewport settles."""
    def __init__(self, scroll):
        super().__init__(scroll)
        self.scroll=scroll
        self.timer=c.QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(110)
        self.timer.timeout.connect(self._settle)
        scroll.verticalScrollBar().valueChanged.connect(self._moved)
        scroll.horizontalScrollBar().valueChanged.connect(self._moved)
        scroll.installEventFilter(self)

    def _moved(self, _):
        if self.scroll.isVisible():self.timer.start()

    def _settle(self):
        viewport=self.scroll.viewport()
        if not viewport.isVisible():return
        w.QWidget.update(viewport)
        # Only exposed descendants; isVisible alone also includes rows clipped
        # outside the viewport. No widget walk during each scroll event.
        for widget in viewport.findChildren(w.QWidget):
            if widget.isVisible() and not widget.visibleRegion().isEmpty():
                w.QWidget.update(widget)

    def eventFilter(self, watched, event):
        if watched is self.scroll and event.type()==c.QEvent.Hide:
            self.timer.stop()
        return False


def scrolling_material(widget):
    """Only kit-owned scroll pages opt into the transient material preview."""
    while widget is not None:
        controller=getattr(widget,"_zgy_scroll_material",None)
        if isinstance(controller,ScrollMaterialController) and controller.timer.isActive():return True
        widget=widget.parentWidget()
    return False


class GlassSurface(w.QFrame):
    """Acrylic/frosted surface with a cached material texture.

    A pane's stationary background is rendered once per size/position/theme.
    Child animation repaints only reuse that pixmap. Invisible panes release
    their texture to keep memory bounded across many pages.
    """
    def __init__(self,parent=None,radius=16):
        super().__init__(parent)
        self.radius=float(radius)
        self.setProperty("zgyGlass",True)
        self.setAutoFillBackground(False)
        self._material_key=None
        self._material_pixmap=None
        self.material_builds=0
        self._scroll_preview=False

    def hideEvent(self,event):
        self._material_key=None;self._material_pixmap=None;self._scroll_preview=False
        super().hideEvent(event)

    def _render_material(self,backdrop,t,e,pos):
        width=max(1,self.width());height=max(1,self.height())
        # Frosted color and reflections are inherently low frequency. Cap each
        # pane's cache to 768px longest edge; text is still native Qt, not cached.
        scale=min(1.,768./max(width,height))
        iw=max(1,round(width*scale));ih=max(1,round(height*scale))
        im=g.QImage(iw,ih,g.QImage.Format_ARGB32_Premultiplied);im.fill(c.Qt.transparent)
        p=g.QPainter(im);p.setRenderHint(g.QPainter.Antialiasing,True)
        p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        p.scale(iw/width,ih/height)
        r=c.QRectF(0,0,width,height).adjusted(1.5,1.5,-1.5,-2.5)
        if r.width()<2 or r.height()<2:
            p.end();return g.QPixmap.fromImage(im)
        radius=min(self.radius,r.width()/2,r.height()/2)
        if backdrop and backdrop._content_image is None:
            # Pure achromatic smoked-crystal glass pane (inspired by modern
            # Apple Liquid Glass / liquid-glass-react): grounded soft elevation
            # shadow, crystal-clear neutral smoked body (zero muddy blue fog),
            # razor-sharp 135/315-deg dual-diagonal Fresnel specular rim, and a
            # crisp 1.5px inner total-internal-reflection thickness bevel.
            p.setPen(c.Qt.NoPen)
            p.setBrush(g.QColor(0, 0, 0, 88))
            p.drawRoundedRect(r.translated(0, 2.2), radius, radius)
            p.setBrush(g.QColor(0, 0, 0, 44))
            p.drawRoundedRect(r.adjusted(-1.0, 0.8, 1.0, 3.6), radius + 1.0, radius + 1.0)

            shape = g.QPainterPath()
            shape.addRoundedRect(r, radius, radius)
            p.save()
            p.setClipPath(shape)

            # Clean neutral smoked-crystal body (subtle diagonal luminance only, no hazy blob)
            body = g.QLinearGradient(r.topLeft(), r.bottomRight())
            body.setColorAt(0.0, g.QColor(28, 33, 44, 218))
            body.setColorAt(0.42, g.QColor(18, 22, 30, 228))
            body.setColorAt(0.78, g.QColor(15, 19, 27, 232))
            body.setColorAt(1.0, g.QColor(23, 28, 38, 224))
            p.fillRect(r, body)

            # Subtle neutral crystal glass reflection sweep across top edge (tight, crisp)
            top_sheen = g.QLinearGradient(r.topLeft(), c.QPointF(r.left(), r.top() + min(14.0, r.height() * 0.14)))
            top_sheen.setColorAt(0.0, g.QColor(255, 255, 255, 18))
            top_sheen.setColorAt(1.0, g.QColor(255, 255, 255, 0))
            p.fillRect(r, top_sheen)
            p.restore()

            # Inner total-internal-reflection (TIR) bevel inset 1.4px
            inner = r.adjusted(1.4, 1.4, -1.4, -1.4)
            if inner.width() > 4 and inner.height() > 4:
                inner_edge = g.QLinearGradient(inner.topLeft(), inner.bottomRight())
                inner_edge.setColorAt(0.0, g.QColor(255, 255, 255, 36))
                inner_edge.setColorAt(0.28, g.QColor(0, 0, 0, 48))
                inner_edge.setColorAt(0.72, g.QColor(0, 0, 0, 48))
                inner_edge.setColorAt(1.0, g.QColor(255, 255, 255, 24))
                p.setBrush(c.Qt.NoBrush)
                p.setPen(g.QPen(g.QBrush(inner_edge), 0.85))
                p.drawRoundedRect(inner, max(1.0, radius - 1.4), max(1.0, radius - 1.4))

            # Dual-diagonal grazing Fresnel rim (135 deg top-left & 315 deg bottom-right)
            fresnel = g.QLinearGradient(r.topLeft(), r.bottomRight())
            fresnel.setColorAt(0.0, g.QColor(255, 255, 255, 138))
            fresnel.setColorAt(0.18, g.QColor(255, 255, 255, 42))
            fresnel.setColorAt(0.48, g.QColor(255, 255, 255, 16))
            fresnel.setColorAt(0.82, g.QColor(255, 255, 255, 36))
            fresnel.setColorAt(1.0, g.QColor(255, 255, 255, 96))
            p.setBrush(c.Qt.NoBrush)
            p.setPen(g.QPen(g.QBrush(fresnel), 1.0))
            p.drawPath(shape)

            # Razor-crisp corner specular catches (proportioned cleanly for compact bars too)
            tl_r = min(max(26.0, radius * 2.6), max(26.0, min(r.width(), r.height()) * 0.62))
            tl_cap = g.QRadialGradient(c.QPointF(r.left() + radius * 0.9, r.top() + radius * 0.35), tl_r)
            tl_cap.setColorAt(0.0, g.QColor(255, 255, 255, 130))
            tl_cap.setColorAt(0.55, g.QColor(255, 255, 255, 24))
            tl_cap.setColorAt(1.0, g.QColor(255, 255, 255, 0))
            p.setPen(g.QPen(g.QBrush(tl_cap), 1.1))
            p.drawPath(shape)

            br_r = min(max(22.0, radius * 2.2), max(22.0, min(r.width(), r.height()) * 0.55))
            br_cap = g.QRadialGradient(c.QPointF(r.right() - radius * 0.9, r.bottom() - radius * 0.35), br_r)
            br_cap.setColorAt(0.0, g.QColor(255, 255, 255, 86))
            br_cap.setColorAt(0.55, g.QColor(255, 255, 255, 16))
            br_cap.setColorAt(1.0, g.QColor(255, 255, 255, 0))
            p.setPen(g.QPen(g.QBrush(br_cap), 1.0))
            p.drawPath(shape)

            p.end()
            return g.QPixmap.fromImage(im)
        p.setPen(c.Qt.NoPen)
        p.setBrush(g.QColor(*e["shadow"]))
        p.drawRoundedRect(r.translated(0,1.4),radius,radius)
        shape=g.QPainterPath();shape.addRoundedRect(r,radius,radius)
        p.save();p.setClipPath(shape)
        if backdrop:
            sx=backdrop.blurred.width()/max(1,backdrop.root.width())
            sy=backdrop.blurred.height()/max(1,backdrop.root.height())
            src=c.QRectF((pos.x()+r.x())*sx,(pos.y()+r.y())*sy,r.width()*sx,r.height()*sy)
            p.drawPixmap(r,backdrop.blurred,src)
        else:
            p.fillRect(r,g.QColor(t["surface"]))
        p.fillRect(r,g.QColor(*e["tint"]))
        if backdrop and backdrop.identifier.startswith("liquid-"):
            # A quieter body and broad internal reflection give cards their
            # own elevation over the backdrop, without an opaque panel.
            body=g.QLinearGradient(r.topLeft(),r.bottomLeft())
            body.setColorAt(0,g.QColor(241,250,255,19))
            body.setColorAt(.40,g.QColor(241,250,255,5))
            body.setColorAt(.82,g.QColor(4,15,28,0))
            body.setColorAt(1,g.QColor(4,15,28,30))
            p.fillRect(r,body)
        reflection=g.QLinearGradient(r.topLeft(),r.bottomRight())
        reflection.setColorAt(0,g.QColor(*e["frost"]))
        reflection.setColorAt(.44,_alpha(g.QColor(*e["frost"]),.012))
        reflection.setColorAt(1,_alpha(g.QColor(*e["frost"]),0))
        p.fillRect(r,reflection)
        sheen=g.QRadialGradient(c.QPointF(r.left()+r.width()*.13,r.top()-r.height()*.22),
                               max(48.,r.width()*.64))
        sheen.setColorAt(0,_alpha(g.QColor(*e["frost"]),.065))
        sheen.setColorAt(.48,_alpha(g.QColor(*e["frost"]),.025))
        sheen.setColorAt(1,_alpha(g.QColor(*e["frost"]),0))
        p.fillRect(r,sheen)
        p.restore()
        edge=g.QLinearGradient(r.topLeft(),r.bottomRight())
        edge.setColorAt(0,g.QColor(*e["rim"]))
        edge.setColorAt(.40,_alpha(g.QColor(*e["rim"]),.05))
        edge.setColorAt(1,_alpha(g.QColor(*e["rim"]),.015))
        p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QBrush(edge),0.85))
        p.drawPath(shape)
        if backdrop and backdrop.identifier.startswith("liquid-"):
            cap=g.QRadialGradient(c.QPointF(r.left()+r.width()*.23,r.top()),max(35.,r.width()*.62))
            cap.setColorAt(0,g.QColor(227,248,255,94))
            cap.setColorAt(.48,g.QColor(227,248,255,28));cap.setColorAt(1,g.QColor(227,248,255,0))
            p.setPen(g.QPen(g.QBrush(cap),1.05));p.drawPath(shape)
            inner=r.adjusted(1.5,1.5,-1.5,-1.5)
            if inner.width()>3 and inner.height()>3:
                inner_sheen=g.QLinearGradient(inner.topLeft(),inner.bottomLeft())
                inner_sheen.setColorAt(0,g.QColor(232,251,255,37));inner_sheen.setColorAt(.36,g.QColor(232,251,255,0));inner_sheen.setColorAt(1,g.QColor(0,8,17,26))
                p.setPen(g.QPen(g.QBrush(inner_sheen),.65));p.drawRoundedRect(inner,max(1,radius-1),max(1,radius-1))
        p.end()
        return g.QPixmap.fromImage(im)

    def paintEvent(self,event):
        from .theme import theme_for, parse_color
        backdrop=backdrop_for(self)
        t=theme_for(self)
        tier=quality_tier(self)
        if not backdrop or backdrop.identifier!="liquid-dark" or tier=="minimal":
            # Flat themes and minimal-quality degradation render solid surfaces directly.
            self._material_key=None;self._material_pixmap=None;self._scroll_preview=False
            p=g.QPainter(self);p.setRenderHint(g.QPainter.Antialiasing,True)
            is_liq=bool(backdrop and backdrop.identifier=="liquid-dark")
            p.setPen(g.QPen(parse_color(t["soft_border"]),.9))
            p.setBrush(parse_color(t["panel" if is_liq else "surface"]))
            r=c.QRectF(self.rect()).adjusted(.5,.5,-.5,-.5)
            radius=min(self.radius,self.radius if is_liq else 12.,r.width()/2,r.height()/2)
            p.drawRoundedRect(r,max(0.,radius),max(0.,radius));p.end();return
        e=environment(backdrop.identifier if backdrop else "daiqing-dark")
        if backdrop:
            backdrop.ensure()
            pos=self.mapTo(backdrop.root,c.QPoint(0,0))
            version=(id(backdrop),backdrop.build_count,pos.x(),pos.y())
        else:
            pos=c.QPoint(0,0)
            version=t["surface"]
        key=(self.width(),self.height(),self.radius,version)
        use_optical=bool(backdrop and backdrop.identifier.startswith("liquid-")
                     and (self.property("zgyLiquid") or self.property("dqRole")=="sidebar"))
        resizing=bool(use_optical and backdrop.optical_resizing)
        scrolling=bool(backdrop and scrolling_material(self))
        old=self._material_key
        same_shape_scene=bool(old and old[:3]==key[:3] and backdrop
                              and old[3][:2]==version[:2])
        reuse_scroll=scrolling and same_shape_scene and self._material_pixmap is not None
        if ((old!=key or self._material_pixmap is None or (self._scroll_preview and not scrolling))
                and not reuse_scroll and not (resizing and self._material_pixmap is not None)):
            optical=None
            if use_optical and not resizing and not scrolling:
                from .liquid import render_lens
                optical=render_lens(backdrop,c.QRectF(pos.x(),pos.y(),self.width(),self.height()),
                    self.radius,readable=True,quality=tier)
            self._material_pixmap=optical if optical is not None else self._render_material(backdrop,t,e,pos)
            # Force a proper refractive rebuild after a temporary Frost fallback.
            self._material_key=None if resizing else key
            self._scroll_preview=bool(scrolling)
            self.material_builds+=1
        p=g.QPainter(self)
        p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        p.drawPixmap(self.rect(),self._material_pixmap)
        p.end()
