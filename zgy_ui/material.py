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
        "tint":(10,15,24,84),"frost":(220,238,255,22),"rim":(235,246,255,64),
        "shadow":(0,4,10,96),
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
            # Two-stage smooth blur avoids blocky 1/16 grid artifacts on dark curves.
            step1=im.scaled(max(12,iw//4),max(12,ih//4),c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation)
            step2=step1.scaled(max(8,iw//10),max(8,ih//10),c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation)
            step3=step2.scaled(max(12,iw//4),max(12,ih//4),c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation)
            blur=step3.scaled(iw,ih,c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation)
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

    def _render_material(self,backdrop,t,e,pos,rim_lens=None):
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
            # Architectural dark obsidian-crystal panel: deep surface contrast,
            # tight grounded contact shadow, and knife-edge 1px hairline rim
            # (zero milky grey fog or glowing corner halos).
            p.setPen(c.Qt.NoPen)
            p.setBrush(g.QColor(0, 0, 0, 118))
            p.drawRoundedRect(r.translated(0, 2.0), radius, radius)

            shape = g.QPainterPath()
            shape.addRoundedRect(r, radius, radius)
            p.save()
            p.setClipPath(shape)

            # Deep elevated obsidian body (subtle vertical light falloff, never grey wash)
            body = g.QLinearGradient(r.topLeft(), r.bottomLeft())
            body.setColorAt(0.0, g.QColor(21, 26, 37, 242))
            body.setColorAt(0.45, g.QColor(16, 20, 29, 246))
            body.setColorAt(1.0, g.QColor(13, 17, 25, 248))
            p.fillRect(r, body)
            p.restore()

            # Crisp 1px architectural hairline perimeter
            fresnel = g.QLinearGradient(r.topLeft(), r.bottomRight())
            fresnel.setColorAt(0.0, g.QColor(255, 255, 255, 48))
            fresnel.setColorAt(0.32, g.QColor(255, 255, 255, 20))
            fresnel.setColorAt(0.74, g.QColor(255, 255, 255, 14))
            fresnel.setColorAt(1.0, g.QColor(255, 255, 255, 30))
            p.setBrush(c.Qt.NoBrush)
            p.setPen(g.QPen(g.QBrush(fresnel), 1.0))
            p.drawPath(shape)

            # Knife-edge 1px top specular catchlight (tight, refined, zero haze)
            top_line = g.QLinearGradient(c.QPointF(r.left() + radius, r.top()), c.QPointF(r.right() - radius, r.top()))
            top_line.setColorAt(0.0, g.QColor(255, 255, 255, 0))
            top_line.setColorAt(0.22, g.QColor(255, 255, 255, 58))
            top_line.setColorAt(0.78, g.QColor(255, 255, 255, 34))
            top_line.setColorAt(1.0, g.QColor(255, 255, 255, 0))
            p.setPen(g.QPen(g.QBrush(top_line), 1.0))
            p.drawLine(c.QPointF(r.left() + radius, r.top() + 0.6), c.QPointF(r.right() - radius, r.top() + 0.6))

            p.end()
            return g.QPixmap.fromImage(im)
        # 1. Dual contact shadow
        p.setPen(c.Qt.NoPen)
        p.setBrush(g.QColor(0,0,0,64))
        p.drawRoundedRect(r.translated(0,1.4),radius,radius)
        p.setBrush(g.QColor(0,0,0,46))
        p.drawRoundedRect(r.adjusted(-1.0,1.2,1.0,4.5),radius+1.0,radius+1.0)
        shape=g.QPainterPath();shape.addRoundedRect(r,radius,radius)
        p.save();p.setClipPath(shape)
        # 2. Frosted body: cached blurred backdrop
        if backdrop:
            sx=backdrop.blurred.width()/max(1,backdrop.root.width())
            sy=backdrop.blurred.height()/max(1,backdrop.root.height())
            src=c.QRectF((pos.x()+r.x())*sx,(pos.y()+r.y())*sy,r.width()*sx,r.height()*sy)
            p.drawPixmap(r,backdrop.blurred,src)
        else:
            p.fillRect(r,g.QColor(t["surface"]))
        # 3. Luminance lift via Screen blend
        p.setCompositionMode(g.QPainter.CompositionMode_Screen)
        p.fillRect(r,g.QColor(255,255,255,20))
        p.setCompositionMode(g.QPainter.CompositionMode_SourceOver)
        # 4. Neutral dark smoke for effortless text contrast (zero blue cast)
        smoked=g.QLinearGradient(r.topLeft(),r.bottomLeft())
        smoked.setColorAt(0.0,g.QColor(0,0,0,60))
        smoked.setColorAt(1.0,g.QColor(0,0,0,86))
        p.fillRect(r,smoked)
        # 5. Clear ~12px refractive rim band with smooth 5-ring non-overlapping feather
        if rim_lens is not None:
            rim_w=min(16.0,r.width()/5.0,r.height()/3.0)
            if rim_w>2.0:
                def _inner_path(inset):
                    ir=r.adjusted(inset,inset,-inset,-inset)
                    if ir.width()<=2.0 or ir.height()<=2.0:
                        return None
                    path=g.QPainterPath()
                    irad=max(1.0,radius-inset)
                    path.addRoundedRect(ir,irad,irad)
                    return path
                stops=((0.00,0.22,1.00),(0.22,0.42,0.78),(0.42,0.62,0.52),(0.62,0.82,0.28),(0.82,1.00,0.12))
                for f_out,f_in,opacity in stops:
                    outer=_inner_path(rim_w*f_out) if f_out>0. else shape
                    inner=_inner_path(rim_w*f_in)
                    if outer is None:continue
                    band=outer.subtracted(inner) if inner is not None else outer
                    p.save()
                    p.setClipPath(band,c.Qt.IntersectClip)
                    p.setOpacity(opacity)
                    p.drawPixmap(r,rim_lens,c.QRectF(rim_lens.rect()))
                    p.restore()
        # 6a. Subtle top inner crystal catch (zero cloudy haze)
        inner_glow=g.QLinearGradient(r.topLeft(),c.QPointF(r.left(),r.top()+min(24.,r.height()*.15)))
        inner_glow.setColorAt(0.0,g.QColor(255,255,255,28))
        inner_glow.setColorAt(1.0,g.QColor(255,255,255,0))
        p.fillRect(r,inner_glow)
        p.restore()
        # 6b. Directional 1px Fresnel specular rim & top horizontal catchline
        edge=g.QLinearGradient(r.topLeft(),r.bottomRight())
        edge.setColorAt(0.0,g.QColor(255,255,255,150))
        edge.setColorAt(0.26,g.QColor(255,255,255,44))
        edge.setColorAt(0.68,g.QColor(255,255,255,24))
        edge.setColorAt(1.0,g.QColor(255,255,255,70))
        p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QBrush(edge),1.0))
        p.drawPath(shape)
        if r.width()>radius*2+8:
            top_line=g.QLinearGradient(c.QPointF(r.left()+radius,r.top()),c.QPointF(r.right()-radius,r.top()))
            top_line.setColorAt(0.0,g.QColor(255,255,255,0))
            top_line.setColorAt(0.20,g.QColor(255,255,255,96))
            top_line.setColorAt(0.80,g.QColor(255,255,255,52))
            top_line.setColorAt(1.0,g.QColor(255,255,255,0))
            p.setPen(g.QPen(g.QBrush(top_line),1.0))
            p.drawLine(c.QPointF(r.left()+radius,r.top()+0.6),c.QPointF(r.right()-radius,r.top()+0.6))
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
            p.setPen(g.QPen(parse_color(t["soft_border"]),1.0))
            p.setBrush(parse_color(t["panel" if is_liq else "surface"]))
            r=c.QRectF(self.rect()).adjusted(.5,.5,-.5,-.5)
            radius=min(self.radius,self.radius if is_liq else 12.,r.width()/2,r.height()/2)
            p.drawRoundedRect(r,max(0.,radius),max(0.,radius))
            if r.width()>radius*2+4:
                p.setPen(g.QPen(g.QColor(255,255,255,14),1.0))
                p.drawLine(c.QPointF(r.left()+radius,r.top()+1.0),c.QPointF(r.right()-radius,r.top()+1.0))
            p.end();return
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
            rim_lens=None
            if use_optical and not resizing and not scrolling:
                from .liquid import render_lens
                optical=render_lens(backdrop,c.QRectF(pos.x(),pos.y(),self.width(),self.height()),
                    self.radius,readable=True,quality=tier)
            elif (backdrop._content_image is not None and not use_optical
                    and not resizing and not scrolling and tier!="minimal"):
                from .liquid import render_lens
                rim_lens=render_lens(
                    backdrop,
                    c.QRectF(pos.x()+1.5,pos.y()+1.5,max(2.,self.width()-3.),max(2.,self.height()-4.)),
                    self.radius,readable=False,strength=18.,quality=tier)
            self._material_pixmap=optical if optical is not None else self._render_material(backdrop,t,e,pos,rim_lens=rim_lens)
            # Force a proper refractive rebuild after a temporary Frost fallback.
            self._material_key=None if resizing else key
            self._scroll_preview=bool(scrolling)
            self.material_builds+=1
        p=g.QPainter(self)
        p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        p.drawPixmap(self.rect(),self._material_pixmap)
        p.end()
