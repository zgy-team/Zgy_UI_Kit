# -*- coding: utf-8 -*-
"""Pixel-level, cached optical refraction for Qt tools.

This is an independent renderer, not Apple's native material/API. It operates
only on the app-owned backdrop image. NumPy is optional (Maya commonly ships
it); when absent callers gracefully retain Frost. No desktop capture, QML GL
context or continuous full-window shader redraw is required.
"""
try:
    import numpy as np
except ImportError:
    np=None
from .qt import QtCore as c,QtGui as g,QtWidgets as w
from .material import backdrop_for, GlassSurface, scrolling_material
from .theme import theme_for
from .motion import MotionValue,motion_scale
from .performance import quality_tier
from .interaction import InteractionState,surface_rect,paint_feedback


def available():return np is not None


def rgba_image(rgba):
    """Copy RGBA pixels into Qt-owned storage (safe on PySide2 and PySide6)."""
    height,width=rgba.shape[:2]
    image=g.QImage(width,height,g.QImage.Format_RGBA8888)
    if image.isNull():raise MemoryError("Could not allocate optical image")
    bits=image.bits()
    if hasattr(bits,"setsize"):bits.setsize(image.bytesPerLine()*height)
    target=np.frombuffer(bits,dtype=np.uint8).reshape(height,image.bytesPerLine())
    target[:,:width*4]=np.ascontiguousarray(rgba,dtype=np.uint8).reshape(height,width*4)
    return image


def lens_map(width,height,radius,pixels_w,pixels_h,strength=20.):
    """Rounded-rect signed distance, normals and edge-lensing displacement.

    All geometric quantities are in logical pixels, not texture pixels.
    """
    if np is None:raise RuntimeError("NumPy unavailable")
    radius=max(1.,min(float(radius),width/2,height/2))
    yy,xx=np.mgrid[:pixels_h,:pixels_w].astype(np.float32)
    x=(xx+.5)*(width/pixels_w)-width/2
    y=(yy+.5)*(height/pixels_h)-height/2
    ax=np.abs(x)-(width/2-radius)
    ay=np.abs(y)-(height/2-radius)
    dx=np.maximum(ax,0.);dy=np.maximum(ay,0.)
    norm=np.sqrt(dx*dx+dy*dy)
    sdf=norm+np.minimum(np.maximum(ax,ay),0.)-radius
    corner=norm>1e-5
    nx=np.sign(x)*np.where(corner,dx/np.maximum(norm,1e-5),(ax>=ay).astype(np.float32))
    ny=np.sign(y)*np.where(corner,dy/np.maximum(norm,1e-5),(ay>ax).astype(np.float32))
    distance=np.maximum(0.,-sdf)
    bevel=max(6.,min(21.,radius*.82))
    # Strong, bounded displacement only near curved glass edges. Mid-body
    # remains close to the original background; text is never refracted.
    weight=np.exp(-np.square(distance/(bevel*.70)))
    offset=weight*min(float(strength),bevel*1.32)
    return x+width/2,y+height/2,sdf,nx,ny,weight,offset


def _source(backdrop):
    if backdrop._optical_source is not None:return backdrop._optical_source
    image=backdrop.background.toImage().convertToFormat(g.QImage.Format_RGBA8888)
    arr=np.frombuffer(bytes(image.bits()),dtype=np.uint8).reshape(image.height(),image.bytesPerLine())
    rgb=arr[:,:image.width()*4].reshape(image.height(),image.width(),4)[:,:,:3].copy()
    # Fine mild diffusion, distinct from the heavily softened Frost layer.
    low=image.scaled(max(8,image.width()//3),max(8,image.height()//3),
                     c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation).scaled(
                     image.width(),image.height(),c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation)
    arr2=np.frombuffer(bytes(low.bits()),dtype=np.uint8).reshape(low.height(),low.bytesPerLine())
    softened=arr2[:,:low.width()*4].reshape(low.height(),low.width(),4)[:,:,:3].copy()
    # Bilinear resampling commutes with a linear sharp/soft blend. Build the
    # two optical source variants once rather than sampling both every lens.
    readable=(rgb.astype(np.float32)*np.float32(.71)+softened.astype(np.float32)*np.float32(.29))
    clear=(rgb.astype(np.float32)*np.float32(.90)+softened.astype(np.float32)*np.float32(.10))
    backdrop._optical_source=(rgb,readable,clear)
    return backdrop._optical_source


def _sample(image,x,y):
    """Bilinear RGB sample, clamped to the actual app texture."""
    h,w=image.shape[:2]
    x=np.clip(x,0,w-1.001);y=np.clip(y,0,h-1.001)
    x0=x.astype(np.int32);y0=y.astype(np.int32)
    a=(x-x0).astype(np.float32)[...,None];b=(y-y0).astype(np.float32)[...,None]
    return (image[y0,x0]*(1-a)*(1-b)+image[y0,x0+1]*a*(1-b)+
            image[y0+1,x0]*(1-a)*b+image[y0+1,x0+1]*a*b).astype(np.float32)


def _channel(image,index,x,y):
    h,w=image.shape[:2]
    x=np.clip(x,0,w-1.001);y=np.clip(y,0,h-1.001)
    x0=x.astype(np.int32);y0=y.astype(np.int32)
    a=(x-x0).astype(np.float32);b=(y-y0).astype(np.float32)
    values=image[:,:,index]
    return values[y0,x0]*(1-a)*(1-b)+values[y0,x0+1]*a*(1-b)+values[y0+1,x0]*(1-a)*b+values[y0+1,x0+1]*a*b


def _saturate(color, factor):
    """Luminance-preserving saturation boost (Rec.709), inspired by liquid-glass-react."""
    if abs(factor - 1.0) < 1e-3:
        return color
    luma = (color[..., 0:1] * np.float32(0.2126)
            + color[..., 1:2] * np.float32(0.7152)
            + color[..., 2:3] * np.float32(0.0722))
    return np.clip(luma + (color - luma) * np.float32(factor), 0.0, 255.0)


def render_lens(backdrop,rect,radius=21.,readable=False,strength=21.,quality="full",
                saturation=1.35,aberration=1.0):
    """Render one cached lens, in app-root coordinates. Returns QPixmap or None."""
    if np is None or quality=="minimal":return None
    # Source and geometry are static during material generation. Interactive
    # controls reuse this texture and move/illuminate it by compositing.
    backdrop.ensure()
    rgb,readable_source,clear_source=_source(backdrop)
    width=max(2.,float(rect.width()));height=max(2.,float(rect.height()))
    # Supersample only tiny optical parts (switch thumbs). Under reduced
    # quality, trim cache resolution and skip chromatic dispersion.
    if quality=="reduced":
        ratio=min(.65,480./max(width,height),np.sqrt(70000./(width*height)))
    else:
        cap=1.5 if max(width,height)<=32. else 1.
        ratio=min(cap,720./max(width,height), np.sqrt(170000./(width*height)))
    ow=max(2,round(width*ratio));oh=max(2,round(height*ratio))
    x,y,sdf,nx,ny,edge,displacement=lens_map(width,height,radius,ow,oh,strength)
    sx=(rgb.shape[1]-1)/max(1,backdrop.root.width())
    sy=(rgb.shape[0]-1)/max(1,backdrop.root.height())
    # Opposite radial refraction across the near perimeter reproduces bending,
    # with subtle 3-channel chromatic aberration in the curved bevel band.
    u=(rect.x()+x+nx*displacement)*sx
    v=(rect.y()+y+ny*displacement)*sy
    source_img=readable_source if readable else clear_source
    color=_sample(source_img,u,v)
    if strength>0 and quality=="full" and aberration>0:
        ab=float(aberration)*(.65 if readable else 1.15)
        red=_channel(rgb,0,u+nx*edge*1.35*ab*sx,v+ny*edge*1.35*ab*sy)
        blue=_channel(rgb,2,u-nx*edge*1.15*ab*sx,v-ny*edge*1.15*ab*sy)
        mix=edge*(.22 if readable else .38)
        color[...,0]=color[...,0]*(1.-mix)+red*mix
        color[...,2]=color[...,2]*(1.-mix)+blue*mix
    # Enrich refracted colors like real optical glass (saturation ~135%).
    color=_saturate(color,float(saturation) if not readable else (1.0+(float(saturation)-1.0)*0.72))
    light=backdrop.identifier=="liquid-light"
    # Luminous transmissive glass body lift so raised lenses sit crisply above
    # cards on a calm canvas while staying transparent over explicit imagery.
    has_image=backdrop._content_image is not None
    tint=np.array((240,251,255) if light else (46,80,112),dtype=np.float32)
    if has_image:
        amount=(.22 if light else .24) if readable else (.10 if light else .12)
    else:
        amount=(.26 if light else .48) if readable else (.14 if light else .38)
    color=color*(1.-amount)+tint*amount
    distance=np.maximum(0.,-sdf)
    u_norm=x/width;v_norm=y/height

    # Curved overhead studio sky-dome reflection (smooth convex glass volume).
    dome=np.exp(-np.square((v_norm-.06)/.25))*(.58+.42*np.exp(-np.square((u_norm-.32)/.52)))
    dome_color=np.array((255,255,255) if light else (196,236,255),dtype=np.float32)
    dome_amt=dome*(.18 if readable else .25)
    color=color*(1.-dome_amt[...,None])+dome_color*dome_amt[...,None]

    # Internal lower-curve caustic return (refracted light exiting bottom bevel).
    caustic_band=np.exp(-np.square((distance-3.2)/2.5))*np.maximum(0.,ny)
    caustic_arc=np.exp(-np.square((v_norm-.91)/.16))*(.48+.52*np.exp(-np.square((u_norm-.68)/.46)))
    caustic_amt=np.clip(caustic_band*.24+caustic_arc*.16,0.,.36)*(.82 if readable else 1.)
    caustic_color=np.array((220,246,255) if light else (120,220,252),dtype=np.float32)
    color=color*(1.-caustic_amt[...,None])+caustic_color*caustic_amt[...,None]

    # Subtle curved glass thickness depth shadow just inside the bevel.
    bevel_depth=np.exp(-np.square((distance-2.4)/1.7))*(.48*np.maximum(0.,ny)+.24*np.abs(nx))*(.08 if light else .15)
    color=color*(1.-bevel_depth[...,None])

    # Dual-layer Fresnel specular meniscus (inspired by liquid-glass-react):
    # crisp grazing highlight at opposing curved arcs, soft along flat edges.
    facing=np.maximum(0.,-.44*nx-.90*ny)
    opposite=np.maximum(0.,.56*nx+.83*ny)
    upper=np.exp(-((u_norm-.22)**2/.14+(v_norm-.05)**2/.28))
    lower=np.exp(-((u_norm-.82)**2/.16+(v_norm-.95)**2/.28))
    rim=np.exp(-distance/.98)
    inner=np.exp(-np.square((distance-2.4)/1.8))
    grazing=np.exp(-distance/1.5)
    shine=(rim*(.09+.86*(facing**1.7)*upper+.68*(opposite**2.0)*lower+.18*facing+.08*opposite)
           +inner*(.28*facing*upper+.18*opposite*lower)
           +grazing*(.09*(facing**2)+.07*(opposite**2)))*(.90 if readable else 1.)
    shine=np.clip(shine,0.,.94)
    spec=np.array((255,255,255) if light else (234,250,255),dtype=np.float32)
    color=color*(1.-shine[...,None])+spec*shine[...,None]

    # Subtle prism dispersion along curved outer specular arcs (R outward, B inward).
    if quality=="full" and strength>0 and aberration>0:
        ab_scale=float(aberration)*(.12 if readable else .20)
        outer_arc=np.exp(-np.square((distance-.75)/.75))*(facing*upper+opposite*lower*.8)
        inner_arc=np.exp(-np.square((distance-2.1)/1.1))*(facing*upper+opposite*lower*.8)
        color[...,0]=np.clip(color[...,0]+outer_arc*ab_scale*115.,0,255)
        color[...,1]=np.clip(color[...,1]+(outer_arc*.35+inner_arc*.45)*ab_scale*55.,0,255)
        color[...,2]=np.clip(color[...,2]+inner_arc*ab_scale*135.,0,255)
    # AA against rounded silhouette; QImage owns a copy of the byte buffer.
    alpha=np.clip(.5-sdf*ratio,0,1)
    rgba=np.empty((oh,ow,4),dtype=np.uint8)
    rgba[:,:,:3]=np.clip(color,0,255).astype(np.uint8)
    rgba[:,:,3]=(alpha*255).astype(np.uint8)
    image=rgba_image(rgba)
    return g.QPixmap.fromImage(image)


class LensCache:
    """One material sample per geometry and scene revision; no frame rebuild."""
    def __init__(self,widget):
        self.widget=widget;self.key=None;self.pixmap=None;self.build_count=0

    def clear(self):
        self.key=None;self.pixmap=None

    def sample(self,rect,radius,readable=False,force=False):
        backdrop=backdrop_for(self.widget)
        if backdrop is None or not available():return None
        if not force and not backdrop.identifier.startswith("liquid-"):return None
        tier=quality_tier(self.widget)
        if tier=="minimal":
            self.clear();return None
        if backdrop.optical_resizing:return self.pixmap
        backdrop.ensure()
        pos=self.widget.mapTo(backdrop.root,c.QPoint(0,0))
        absolute=c.QRectF(rect).translated(pos.x(),pos.y())
        key=(id(backdrop),backdrop.build_count,tuple(round(x,2) for x in
             (absolute.x(),absolute.y(),absolute.width(),absolute.height(),radius)),bool(readable))
        if scrolling_material(self.widget):
            # Reuse same-scene/same-size optics during scrolling. Newly
            # exposed controls use the existing theme fallback until idle.
            old=self.key
            if old is not None and old[:2]==key[:2] and old[2][2:]==key[2][2:] and old[3]==key[3]:
                return self.pixmap
            return None
        if key!=self.key or self.pixmap is None:
            # Never invalidate an already-cached lens when stepping full->reduced;
            # apply reduced resolution only to newly built caches.
            self.pixmap=render_lens(backdrop,absolute,radius,readable,quality=tier)
            self.key=key;self.build_count+=1
        return self.pixmap


def set_liquid_backdrop(root,image):
    """Optional app-owned visual content under the lenses; never captures a host."""
    backdrop=getattr(root,"_zgy_material_backdrop",None)
    if backdrop is None:raise RuntimeError("Apply a Zgy UI theme first")
    backdrop.set_content_texture(image)
    w.QWidget.update(root)
    # Qt6 item views shadow QWidget.update() with update(QModelIndex).
    # Hidden pages pick up the new scene revision on their next paint.
    for widget in root.findChildren(w.QWidget):
        if widget.isVisible():w.QWidget.update(widget)


class LiquidSurface(GlassSurface):
    """Explicit refractive navigation/control surface in Liquid themes."""
    def __init__(self,parent=None,radius=22):
        super().__init__(parent,radius=radius)
        self.setProperty("zgyLiquid",True)


class LiquidButton(w.QAbstractButton):
    """Clear capsule with pointer reflection and reversible elastic press."""
    def __init__(self,text,parent=None):
        super().__init__(parent);self.setText(text);self.setAccessibleName(text)
        self.setFocusPolicy(c.Qt.StrongFocus);self.setCursor(c.Qt.PointingHandCursor)
        self.setMouseTracking(True);self.setMinimumHeight(42)
        self.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Fixed)
        self._lens=LensCache(self)
        self._interaction=InteractionState(self)
        self._press=self._interaction.press
        self._hover=self._interaction.hover

    def sizeHint(self):return c.QSize(max(100,g.QFontMetrics(self.font()).horizontalAdvance(self.text())+36),43)
    def hideEvent(self,event):
        self._lens.clear();self._interaction.reset()
        super().hideEvent(event)
    def paintEvent(self,event):
        t=theme_for(self)
        r=c.QRectF(self.rect()).adjusted(2,2,-2,-2)
        lens=self._lens.sample(r,r.height()/2,readable=True) if self.isEnabled() else None
        p=g.QPainter(self);p.setRenderHint(g.QPainter.Antialiasing,True)
        p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        surface=surface_rect(r,self._interaction)
        p.setPen(c.Qt.NoPen)
        from .theme import is_liquid
        if is_liquid(self):
            shadow=g.QColor(0,5,14,68 if self.isEnabled() else 16);p.setBrush(shadow);p.drawRoundedRect(surface.translated(0,1.8),surface.height()/2,surface.height()/2)
        if lens is not None:
            p.drawPixmap(surface,lens,c.QRectF(lens.rect()))
            if self.isEnabled():
                # Soft luminous glaze so the clear crystal capsule floats above cards.
                glaze=g.QLinearGradient(surface.topLeft(),surface.bottomLeft())
                glaze.setColorAt(0,g.QColor(215,244,255,34));glaze.setColorAt(.52,g.QColor(165,220,250,10));glaze.setColorAt(1,g.QColor(115,212,248,26))
                p.setBrush(glaze);p.drawRoundedRect(surface,surface.height()/2,surface.height()/2)
        else:
            p.setBrush(g.QColor(t["panel"] if self.isEnabled() else t["surface"]))
            if not is_liquid(self):
                p.setPen(g.QPen(g.QColor(t["border"] if self.isEnabled() else t["soft_border"]),.9))
                p.drawRoundedRect(surface.adjusted(.5,.5,-.5,-.5),max(1.,surface.height()/2-.5),max(1.,surface.height()/2-.5))
                p.setPen(c.Qt.NoPen)
            else:
                p.drawRoundedRect(surface,surface.height()/2,surface.height()/2)
        paint_feedback(p,surface,surface.height()/2,self._interaction)
        if self.hasFocus():
            p.setPen(g.QPen(g.QColor(t["accent"]),1.,c.Qt.DotLine));p.setBrush(c.Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(1,1,-1,-1),r.height()/2,r.height()/2)
        font=g.QFont(self.font());font.setBold(True);p.setFont(font)
        p.setPen(g.QColor(t["text"] if self.isEnabled() else t["disabled"]))
        p.drawText(r,c.Qt.AlignCenter,self.text());p.end()


class LiquidSwitch(w.QCheckBox):
    """Native checkbox logic; a translucent track and moving optical thumb."""
    def __init__(self,text="",parent=None):
        super().__init__(text,parent);self.setAccessibleName(text)
        self.setCursor(c.Qt.PointingHandCursor);self.setMinimumHeight(36)
        self._position=MotionValue(self,float(self.isChecked()),lambda _:self.update())
        self._interaction=InteractionState(self)
        self._track=LensCache(self);self._left=LensCache(self);self._right=LensCache(self)
        self.stateChanged.connect(self._state_changed)

    def _state_changed(self,_):
        state=self.checkState()
        target=0. if state==c.Qt.Unchecked else .5 if state==c.Qt.PartiallyChecked else 1.
        self._position.to(target,"selection")

    def sizeHint(self):return c.QSize(g.QFontMetrics(self.font()).horizontalAdvance(self.text())+77,36)
    def hitButton(self,pos):return self.rect().contains(pos)
    def hideEvent(self,event):
        self._track.clear();self._left.clear();self._right.clear()
        self._interaction.reset()
        super().hideEvent(event)

    def paintEvent(self,event):
        t=theme_for(self);p=g.QPainter(self)
        p.setRenderHint(g.QPainter.Antialiasing,True);p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        track=c.QRectF(2,(self.height()-26)/2,58,26)
        pos=max(0.,min(1.,self._position.value));enabled=self.isEnabled()
        from .theme import is_liquid
        if not is_liquid(self):
            # Clean modern flat switch: muted neutral thumb when Off, vibrant
            # accent track with crisp light thumb when On.
            from .motion import blend
            if not enabled:
                track_fill=g.QColor(t["input"]);track_fill.setAlpha(185)
                track_edge=g.QColor(t["border"]);track_edge.setAlpha(120)
                thumb_fill=g.QColor(t["disabled"])
            else:
                track_fill=blend(t["input"],t["accent"],pos)
                track_edge=blend(t["border"],t["accent"],pos)
                thumb_fill=blend(t["muted"],"#F8FCFF",pos)
            p.setPen(g.QPen(track_edge,1.));p.setBrush(track_fill)
            p.drawRoundedRect(track.adjusted(.5,.5,-.5,-.5),12.5,12.5)
            thumb=c.QRectF(track.x()+3+28*pos,track.y()+3,20,20)
            p.setPen(c.Qt.NoPen);p.setBrush(thumb_fill)
            p.drawRoundedRect(thumb,10,10)
            paint_feedback(p,track,13,self._interaction,quiet=True)
            if self.hasFocus() and enabled:
                p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QColor(t["accent"]),1,c.Qt.DotLine))
                p.drawRoundedRect(track.adjusted(-1,-1,1,1),14,14)
            p.setPen(g.QColor(t["text"] if enabled else t["disabled"]));p.setFont(self.font())
            p.drawText(c.QRectF(70,0,max(1,self.width()-70),self.height()),c.Qt.AlignVCenter|c.Qt.AlignLeft,
                       g.QFontMetrics(self.font()).elidedText(self.text(),c.Qt.ElideRight,max(0,self.width()-70)))
            p.end();return
        light_theme=g.QColor(t["canvas"]).lightnessF()>.55
        # Inactive and active are semantic states, not merely thumb position.
        # The tint follows the presentation value (never jumps on toggled).
        lens=self._track.sample(track,13,readable=True) if enabled else None
        p.setPen(c.Qt.NoPen)
        if lens is not None:p.drawPixmap(track,lens,c.QRectF(lens.rect()))
        else:
            p.setBrush(g.QColor(t["surface"]));p.drawRoundedRect(track,13,13)
        # Recessed glass channel with luminous accent glow when active.
        neutral=g.QColor(t["input"]);neutral.setAlpha(int((45 if light_theme else 135)*(1-pos)))
        accent=g.QColor(t["accent"]);accent.setAlpha(int((145 if light_theme else 165)*pos*(1 if enabled else .28)))
        p.setBrush(neutral);p.drawRoundedRect(track,13,13)
        p.setBrush(accent);p.drawRoundedRect(track,13,13)
        # Inner channel shadow + subtle bottom catchlight for recessed glass feel.
        shade=g.QLinearGradient(track.topLeft(),track.bottomLeft())
        shade.setColorAt(0,g.QColor(0,8,18,75 if enabled else 28))
        shade.setColorAt(.35,g.QColor(0,8,18,0))
        shade.setColorAt(.82,g.QColor(0,8,18,0))
        shade.setColorAt(1,g.QColor(215,245,255,48 if enabled else 16))
        p.setBrush(shade);p.drawRoundedRect(track,13,13)
        track_rim=g.QLinearGradient(track.topLeft(),track.bottomLeft())
        track_rim.setColorAt(0,g.QColor(180,228,252,32 if enabled else 18))
        track_rim.setColorAt(1,g.QColor(215,245,255,72 if enabled else 28))
        p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QBrush(track_rim),.8))
        p.drawRoundedRect(track.adjusted(.4,.4,-.4,-.4),12.6,12.6)
        p.setPen(c.Qt.NoPen)
        paint_feedback(p,track,13,self._interaction,quiet=True)
        left=c.QRectF(track.x()+2,track.y()+2,24,22)
        right=left.translated(30,0)
        l=self._left.sample(left,11,readable=False) if enabled else None
        r=self._right.sample(right,11,readable=False) if enabled else None
        thumb=left.translated(30*pos,0)
        press=max(0.,min(1.,self._interaction.press.value)) if enabled else 0.
        stretch=3.2*(4*pos*(1-pos))+1.2*press
        thumb.adjust(-stretch/2,.75*stretch/4.4,stretch/2,-.75*stretch/4.4)
        # Keep the elongated thumb inside the track when pressed at an endpoint.
        thumb.moveLeft(max(track.left()+1,min(track.right()-1-thumb.width(),thumb.left())))
        shadow=g.QColor(0,6,14,72 if enabled else 22);p.setBrush(shadow)
        p.drawRoundedRect(thumb.translated(0,1.4),11,11)
        if l is not None and r is not None:
            p.drawPixmap(thumb,l,c.QRectF(l.rect()));p.setOpacity(pos)
            p.drawPixmap(thumb,r,c.QRectF(r.rect()));p.setOpacity(1.)
        else:
            p.setBrush(g.QColor(t["disabled"] if not enabled else t["accent"]));p.drawRoundedRect(thumb,11,11)
        # Luminous crystal-water droplet specular dome + bottom caustic.
        shine=g.QLinearGradient(thumb.topLeft(),thumb.bottomLeft())
        shine.setColorAt(0,g.QColor(255,255,255,232 if enabled else 72))
        shine.setColorAt(.42,g.QColor(232,247,255,155 if enabled else 38))
        shine.setColorAt(.78,g.QColor(175,218,240,108 if enabled else 20))
        shine.setColorAt(1,g.QColor(218,244,255,148 if enabled else 26))
        p.setBrush(shine);p.drawRoundedRect(thumb,11,11)
        drop_spec=g.QRadialGradient(c.QPointF(thumb.left()+thumb.width()*.34,thumb.top()+thumb.height()*.26),thumb.width()*.42)
        drop_spec.setColorAt(0,g.QColor(255,255,255,220 if enabled else 50))
        drop_spec.setColorAt(.55,g.QColor(255,255,255,40 if enabled else 10))
        drop_spec.setColorAt(1,g.QColor(255,255,255,0))
        p.setBrush(drop_spec);p.drawRoundedRect(thumb,11,11)
        rim=g.QLinearGradient(thumb.topLeft(),thumb.bottomRight())
        rim.setColorAt(0,g.QColor(255,255,255,195 if enabled else 58))
        rim.setColorAt(.48,g.QColor(220,244,255,55))
        rim.setColorAt(1,g.QColor(18,44,64,95 if enabled else 35))
        p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QBrush(rim),.75))
        p.drawRoundedRect(thumb.adjusted(.35,.35,-.35,-.35),10.5,10.5)
        if self.hasFocus() and enabled:
            p.setPen(g.QPen(g.QColor(t["accent"]),1,c.Qt.DotLine))
            p.drawRoundedRect(track.adjusted(-1,-1,1,1),14,14)
        p.setPen(g.QColor(t["text"] if enabled else t["disabled"]))
        p.setFont(self.font());p.drawText(c.QRectF(70,0,max(1,self.width()-70),self.height()),
                           c.Qt.AlignVCenter|c.Qt.AlignLeft,
                           g.QFontMetrics(self.font()).elidedText(self.text(),c.Qt.ElideRight,max(0,self.width()-70)))
        p.end()


class LiquidSegments(w.QWidget):
    """Pill navigation, an optical selection lens sliding behind actual buttons."""
    currentChanged=c.Signal(int)

    def __init__(self,labels,parent=None):
        super().__init__(parent)
        self._labels=list(labels)
        if not self._labels:raise ValueError("segments required")
        self._index=0;self._buttons=[];self._feedbacks=[]
        self._track=LensCache(self);self._endpoint_caches=[LensCache(self) for _ in self._labels]
        self._selection=self._endpoint_caches[0]
        self._offset=MotionValue(self,0.,lambda _:self.update())
        self._start_offset=0.
        self._offset._anim.setEasingCurve(c.QEasingCurve.OutBack)
        self._offset.settled.connect(lambda _:self.update())
        self.setMinimumHeight(45)
        self.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Fixed)
        layout=w.QHBoxLayout(self);layout.setContentsMargins(4,4,4,4);layout.setSpacing(1)
        self.group=w.QButtonGroup(self);self.group.setExclusive(True)
        for i,text in enumerate(self._labels):
            b=w.QToolButton();b.setText(text);b.setAccessibleName(text);b.setCheckable(True)
            b.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Expanding)
            b.setCursor(c.Qt.PointingHandCursor)
            b.setStyleSheet("QToolButton{background:transparent;border:0;padding:3px 4px;}"
                            "QToolButton:focus{border:1px dotted rgba(160,205,232,150);border-radius:14px;}")
            b.clicked.connect(lambda checked=False,i=i:self.setCurrentIndex(i))
            self.group.addButton(b,i);self._buttons.append(b);layout.addWidget(b,1)
            self._feedbacks.append(InteractionState(b,self.update))
        self._buttons[0].setChecked(True)

    def currentIndex(self):return self._index
    def setCurrentIndex(self,index):
        if not 0<=index<len(self._buttons) or index==self._index:return
        self._start_offset=self._offset.value
        self._index=index;self._buttons[index].setChecked(True)
        self._selection=self._endpoint_caches[index]
        self._offset.to(float(index),"selection")
        self.currentChanged.emit(index)

    def hideEvent(self,event):
        self._track.clear()
        for cache in self._endpoint_caches:cache.clear()
        super().hideEvent(event)

    def paintEvent(self,event):
        t=theme_for(self);p=g.QPainter(self)
        p.setRenderHint(g.QPainter.Antialiasing,True);p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        r=c.QRectF(self.rect()).adjusted(1,1,-1,-1)
        lens=self._track.sample(r,r.height()/2,readable=True)
        p.setPen(c.Qt.NoPen)
        from .theme import is_liquid
        liq=is_liquid(self)
        if lens is not None:
            p.drawPixmap(r,lens,c.QRectF(lens.rect()))
            # Recessed smoked trough behind the sliding optical pill.
            trough=g.QLinearGradient(r.topLeft(),r.bottomLeft())
            trough.setColorAt(0,g.QColor(4,12,22,128));trough.setColorAt(.45,g.QColor(6,16,28,88));trough.setColorAt(1,g.QColor(12,28,44,68))
            p.setBrush(trough);p.drawRoundedRect(r,r.height()/2,r.height()/2)
        else:
            if liq:
                p.setBrush(g.QColor(t["input"]));p.drawRoundedRect(r,r.height()/2,r.height()/2)
            else:
                p.setBrush(g.QColor(t["input"]));p.setPen(g.QPen(g.QColor(t["soft_border"]),.9))
                p.drawRoundedRect(r.adjusted(.5,.5,-.5,-.5),max(1.,r.height()/2-.5),max(1.,r.height()/2-.5))
                p.setPen(c.Qt.NoPen)
        # Bake every segment endpoint once after the layout settles, so
        # selection never dispatches new NumPy computations in its animation.
        endpoints=[]
        for button,cache in zip(self._buttons,self._endpoint_caches):
            bounds=c.QRectF(button.geometry()).adjusted(1,1,-1,-1)
            endpoints.append(cache.sample(bounds,bounds.height()/2,readable=False))
        target=c.QRectF(self._buttons[self._index].geometry()).adjusted(1,1,-1,-1)
        selected=endpoints[self._index]
        segment=c.QRectF(target)
        first=c.QRectF(self._buttons[0].geometry()).adjusted(1,1,-1,-1)
        last=c.QRectF(self._buttons[-1].geometry()).adjusted(1,1,-1,-1)
        step=(last.x()-first.x())/max(1,len(self._buttons)-1)
        offset=max(-.08,min(len(self._buttons)-1+.08,self._offset.value))
        segment.moveLeft(first.x()+step*offset)
        total=abs(self._index-self._start_offset)
        transit=max(0.,min(1.,abs(offset-self._start_offset)/max(.01,total)))
        stretch=8.*4.*transit*(1.-transit) if self._offset.running else 0.
        segment.adjust(-stretch/2,.25*stretch/8.,stretch/2,-.25*stretch/8.)
        if not self._offset.running:segment=surface_rect(segment,self._feedbacks[self._index])
        clip=g.QPainterPath();clip.addRoundedRect(r,r.height()/2,r.height()/2)
        p.setClipPath(clip)
        if selected is not None:
            p.setBrush(g.QColor(0,6,14,62));p.drawRoundedRect(segment.translated(0,1.2),segment.height()/2,segment.height()/2)
            p.drawPixmap(segment,selected,c.QRectF(selected.rect()))
            glaze=g.QLinearGradient(segment.topLeft(),segment.bottomLeft())
            glaze.setColorAt(0,g.QColor(225,247,255,44));glaze.setColorAt(.52,g.QColor(150,218,248,18));glaze.setColorAt(1,g.QColor(115,212,248,38))
            p.setBrush(glaze);p.drawRoundedRect(segment,segment.height()/2,segment.height()/2)
        else:
            # Clean elevated pill in flat themes; zero muddy translucency.
            p.setBrush(g.QColor(t["selected"]))
            if not liq:
                p.setPen(g.QPen(g.QColor(t["border"]),.85))
                p.drawRoundedRect(segment.adjusted(.5,.5,-.5,-.5),max(1.,segment.height()/2-.5),max(1.,segment.height()/2-.5))
                p.setPen(c.Qt.NoPen)
            else:
                p.drawRoundedRect(segment,segment.height()/2,segment.height()/2)
        # The native segment buttons keep layout, signals and hit areas.
        # Local hover/press reflects on the moving material underneath.
        for i,(button,feedback) in enumerate(zip(self._buttons,self._feedbacks)):
            if feedback.hover.value<=0 and feedback.press.value<=0:continue
            rect=segment if i==self._index else c.QRectF(button.geometry()).adjusted(1,1,-1,-1)
            point=feedback.point+c.QPointF(button.pos())
            paint_feedback(p,rect,rect.height()/2,feedback,quiet=i!=self._index,point=point)
        p.end()

class _GlassOptionDelegate(w.QStyledItemDelegate):
    """Native model roles and selection with a quiet, glass-styled row."""
    def __init__(self,combo,view):
        super().__init__(view);self.combo=combo
    def sizeHint(self,option,index):
        base=super().sizeHint(option,index)
        return c.QSize(base.width()+18,max(30,base.height()+10))
    def paint(self,painter,option,index):
        opt=option
        t=theme_for(self.combo);selected=bool(opt.state&w.QStyle.State_Selected)
        hovered=bool(opt.state&w.QStyle.State_MouseOver)
        enabled=bool(opt.state&w.QStyle.State_Enabled)
        painter.save();painter.setRenderHint(g.QPainter.Antialiasing,True)
        r=c.QRectF(opt.rect).adjusted(4,1,-4,-1)
        if selected or hovered:
            fill=g.QColor(t["accent"])
            fill.setAlpha(65 if selected else 29)
            painter.setPen(c.Qt.NoPen);painter.setBrush(fill);painter.drawRoundedRect(r,8,8)
        text_rect=r.adjusted(10,0,-22,0)
        decoration=index.data(c.Qt.DecorationRole)
        icon=decoration if isinstance(decoration,g.QIcon) else g.QIcon(decoration) if isinstance(decoration,g.QPixmap) else g.QIcon()
        if not icon.isNull():
            square=c.QRect(int(text_rect.left()),int(r.center().y()-8),16,16)
            icon.paint(painter,square,mode=g.QIcon.Normal if enabled else g.QIcon.Disabled)
            text_rect.setLeft(text_rect.left()+23)
        font=index.data(c.Qt.FontRole)
        if not isinstance(font,g.QFont):font=self.combo.font()
        painter.setFont(font);painter.setPen(g.QColor(t["text"] if enabled else t["disabled"]))
        value=index.data(c.Qt.DisplayRole)
        shown=g.QFontMetrics(font).elidedText(str(value) if value is not None else "",c.Qt.ElideRight,max(1,int(text_rect.width())))
        painter.drawText(text_rect,c.Qt.AlignVCenter|c.Qt.AlignLeft,shown)
        if selected and enabled:
            x=r.right()-15;y=r.center().y()
            mark=g.QPainterPath(c.QPointF(x-4,y));mark.lineTo(x-1,y+3);mark.lineTo(x+5,y-3)
            painter.setPen(g.QPen(g.QColor(t["accent"]),1.7,c.Qt.SolidLine,c.Qt.RoundCap,c.Qt.RoundJoin))
            painter.setBrush(c.Qt.NoBrush);painter.drawPath(mark)
        painter.restore()


class _GlassPopupList(w.QListView):
    """Popup uses the combo's app-owned backdrop, never desktop capture."""
    def __init__(self,combo):
        super().__init__(combo)
        self.combo=combo
        self._material=None;self._key=None;self.material_builds=0
        self.setFrameShape(w.QFrame.NoFrame);self.setMouseTracking(True)
        self.setAutoFillBackground(False)
        self.viewport().setAutoFillBackground(False)
        self.viewport().setAttribute(c.Qt.WA_TranslucentBackground,True)
        self.setStyleSheet("QListView{background:transparent;border:0;outline:0;} QListView::item{background:transparent;border:0;}")
        self.setItemDelegate(_GlassOptionDelegate(combo,self))
        self._reveal=MotionValue(self,1.,lambda _:self.viewport().update())

    def showEvent(self,event):
        super().showEvent(event)
        self._reveal.to(0.,immediate=True);self._reveal.to(1.,165)

    def hideEvent(self,event):
        self._material=None;self._key=None;self._reveal.settle()
        super().hideEvent(event)

    def _pixmap(self):
        backdrop=backdrop_for(self.combo)
        if not backdrop or not available() or not backdrop.identifier.startswith("liquid-"):return None
        tier=quality_tier(self.combo)
        if tier=="minimal":
            self._material=None;self._key=None;return None
        backdrop.ensure()
        vp=self.viewport();pos=backdrop.root.mapFromGlobal(vp.mapToGlobal(c.QPoint(0,0)))
        r=c.QRectF(pos.x(),pos.y(),vp.width(),vp.height())
        key=(id(backdrop),backdrop.build_count,r.x(),r.y(),r.width(),r.height())
        if key!=self._key or self._material is None:
            self._material=render_lens(backdrop,r,12,readable=True,quality=tier)
            self._key=key;self.material_builds+=1
        return self._material

    def paintEvent(self,event):
        vp=self.viewport();p=g.QPainter(vp)
        p.setRenderHint(g.QPainter.Antialiasing,True);p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        r=c.QRectF(vp.rect()).adjusted(.5,.5,-.5,-.5)
        t=theme_for(self.combo);lens=self._pixmap()
        p.setPen(c.Qt.NoPen);p.setBrush(g.QColor(t["surface"]))
        p.drawRoundedRect(r,12,12)
        if lens is not None:p.drawPixmap(r,lens,c.QRectF(lens.rect()))
        # Soft material highlight, independent of native popup platform opacity.
        from .theme import is_liquid
        light=g.QColor(t["accent"]);light.setAlpha(int(25*(1-self._reveal.value)) if is_liquid(self.combo) else 0)
        p.setBrush(light);p.drawRoundedRect(r,12,12)
        p.end()
        super().paintEvent(event)


class _PopupWindowClip(c.QObject):
    """Make the *native* popup input/paint window rounded, not just its list.

    On Windows/Maya, the popup may have a rectangular native backing surface
    even when the child viewport paints transparent pixels. A native region
    removes those pixels altogether; it also avoids a square native shadow.
    Qt still owns the actual popup, model, keyboard and mouse interactions.
    """
    RADIUS=12.

    def __init__(self,combo):
        super().__init__(combo)
        self.combo=combo
        self.container=None
        self.view=None
        self._key=None
        self._region=None
        self._original=None
        self._resync=c.QTimer(self)
        self._resync.setSingleShot(True)
        self._resync.timeout.connect(self.sync)

    def prepare(self,view):
        container=view.window()
        if container is self.combo.window():
            return
        if container is not self.container or view is not self.view:
            self.release()
            self.container=container;self.view=view
            self._original=(container.styleSheet(),container.autoFillBackground(),
                            container.testAttribute(c.Qt.WA_TranslucentBackground),
                            container.testAttribute(c.Qt.WA_NoSystemBackground),
                            bool(container.windowFlags() & c.Qt.NoDropShadowWindowHint),
                            container.mask())
            container.installEventFilter(self);view.installEventFilter(self)
        # Do not toggle window flags on a visible popup (Qt would hide it).
        if not container.isVisible() and not (container.windowFlags() & c.Qt.NoDropShadowWindowHint):
            container.setWindowFlag(c.Qt.NoDropShadowWindowHint,True)
        container.setAutoFillBackground(False)
        container.setAttribute(c.Qt.WA_TranslucentBackground,True)
        container.setStyleSheet("QFrame{border:0;background:transparent;}")
        self.sync()

    def sync(self):
        popup=self.container;view=self.view
        if popup is None or view is None:return
        # setView() can delete the previous QListView before the coalesced
        # geometry check executes. Never touch such a stale native wrapper.
        try:
            if self.combo.view() is not view:
                self.release();return
            if popup.width()<3 or popup.height()<3:return
        except RuntimeError:
            self.release();return
        rect=c.QRectF(popup.rect())
        # Qt6 can add a 2px private-container gap above/below the list.
        # Remove only tiny layout gaps; keep native scroll buttons/scrollbars.
        origin=view.mapTo(popup,c.QPoint(0,0))
        vr=c.QRectF(origin.x(),origin.y(),view.width(),view.height())
        if vr.width()>2 and vr.height()>2:
            dx=vr.left()-rect.left();dy=vr.top()-rect.top()
            dr=rect.right()-vr.right();db=rect.bottom()-vr.bottom()
            rect.adjust(dx if 0<=dx<=3 else 0,dy if 0<=dy<=3 else 0,
                        -dr if 0<=dr<=3 else 0,-db if 0<=db<=3 else 0)
        rect.adjust(.5,.5,-.5,-.5)
        if rect.width()<2 or rect.height()<2:return
        key=(rect.x(),rect.y(),rect.width(),rect.height())
        if key!=self._key or self._region is None:
            radius=min(self.RADIUS,rect.width()/2,rect.height()/2)
            path=g.QPainterPath();path.addRoundedRect(rect,radius,radius)
            self._region=g.QRegion(path.toFillPolygon().toPolygon())
            self._key=key
        # Some Windows styles reset the native region during showPopup.
        # Compare the actual widget region, not merely the cached dimensions.
        if not self._region.isEmpty() and popup.mask()!=self._region:
            popup.setMask(self._region)

    def eventFilter(self,obj,event):
        if (obj is self.container or obj is self.view) and event.type() in (c.QEvent.Resize,c.QEvent.Move,c.QEvent.Show,c.QEvent.LayoutRequest):
            self.sync()
            # Event filters run before the private container handles geometry.
            # Coalesce one following check in case the native style resets it.
            if not self._resync.isActive():self._resync.start(0)
        return False

    def release(self):
        popup=self.container;view=self.view;original=self._original
        self._resync.stop()
        self.container=None;self.view=None;self._original=None;self._key=None;self._region=None
        if popup is None:return
        # A custom view may have replaced/deleted the old native container.
        try:
            if view is not None:view.removeEventFilter(self)
        except RuntimeError:
            pass
        try:
            popup.removeEventFilter(self)
            style,fill,translucent,no_system,shadow,mask=original
            popup.setStyleSheet(style);popup.setAutoFillBackground(fill)
            popup.setAttribute(c.Qt.WA_TranslucentBackground,translucent)
            popup.setAttribute(c.Qt.WA_NoSystemBackground,no_system)
            if not popup.isVisible():popup.setWindowFlag(c.Qt.NoDropShadowWindowHint,shadow)
            if mask.isEmpty():popup.clearMask()
            else:popup.setMask(mask)
        except RuntimeError:
            pass


class LiquidComboBox(w.QComboBox):
    """QComboBox API and native popup interaction, with cached optical surfaces.

    Editable/custom views keep Qt's native editor and popup; ordinary model
    items use the app-scoped optical list. NumPy-free and non-Liquid themes
    stay usable with a frosted semantic-color surface.
    """
    def __init__(self,parent=None):
        super().__init__(parent)
        self._lens=LensCache(self)
        self._glass_view=_GlassPopupList(self)
        self.setView(self._glass_view)
        self._popup_clip=_PopupWindowClip(self)
        self._open=False;self._keyboard_focus=False
        self._interaction=InteractionState(self)
        self._hover=self._interaction.hover
        self._press=self._interaction.press
        self._popup_motion=MotionValue(self,0.,lambda _:self.update())
        self.setMouseTracking(True)
        self.setCursor(c.Qt.PointingHandCursor)

    def focusInEvent(self,event):
        self._keyboard_focus=event.reason()!=c.Qt.MouseFocusReason
        super().focusInEvent(event);self.update()

    def focusOutEvent(self,event):
        self._keyboard_focus=False;super().focusOutEvent(event);self.update()

    def mousePressEvent(self,event):
        self._keyboard_focus=False;super().mousePressEvent(event)

    def showPopup(self):
        if self.count()<=0:return
        self._open=True;self._popup_motion.to(1.,155)
        # Qt owns selection, ordering, outside-click dismissal, keyboard,
        # scroll and accessibility. The custom viewport paints only material.
        if self.view() is self._glass_view:
            self._popup_clip.prepare(self.view())
        else:
            self._popup_clip.release()
        super().showPopup()
        if self.view() is self._glass_view:
            self._popup_clip.sync()
            self.view().viewport().update()
        self.update()

    def hidePopup(self):
        super().hidePopup()
        self._open=False;self._interaction.up();self._popup_motion.to(0.,155);self.update()

    def hideEvent(self,event):
        self._lens.clear();self._interaction.reset()
        self._open=False;self._popup_motion.to(0.,immediate=True)
        super().hideEvent(event)

    def paintEvent(self,event):
        from .theme import is_liquid
        if self.isEditable() or not is_liquid(self):
            super().paintEvent(event);return
        t=theme_for(self)
        p=g.QPainter(self);p.setRenderHint(g.QPainter.Antialiasing,True)
        p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        r=c.QRectF(self.rect()).adjusted(1,1,-1,-1)
        radius=min(10.,r.height()/2)
        lens=self._lens.sample(r,radius,readable=True) if self.isEnabled() else None
        p.setPen(c.Qt.NoPen)
        visual=surface_rect(r,self._interaction)
        if lens is not None:p.drawPixmap(visual,lens,c.QRectF(lens.rect()))
        else:
            color=g.QColor(t["input"] if self.isEnabled() else t["surface"])
            if not self.isEnabled():color.setAlpha(135)
            p.setBrush(color);p.drawRoundedRect(visual,radius,radius)
        glow=g.QColor(t["accent"]);glow.setAlpha(int(8+10*self._popup_motion.value) if self.isEnabled() else 0)
        p.setBrush(glow);p.drawRoundedRect(visual,radius,radius)
        edge=g.QColor(t["accent"] if self.hasFocus() and self._keyboard_focus else t["border"])
        edge.setAlpha(190 if self.hasFocus() and self._keyboard_focus and self.isEnabled() else 54 if self.isEnabled() else 28)
        p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(edge,.8));p.drawRoundedRect(visual,radius,radius)
        paint_feedback(p,visual,radius,self._interaction)
        text_rect=r.adjusted(9,0,-24,0)
        icon=self.itemIcon(self.currentIndex()) if self.currentIndex()>=0 else g.QIcon()
        if not icon.isNull():
            square=c.QRect(int(text_rect.left()),int(r.center().y()-8),16,16)
            icon.paint(p,square,mode=g.QIcon.Normal if self.isEnabled() else g.QIcon.Disabled)
            text_rect.setLeft(text_rect.left()+22)
        color=g.QColor(t["text"] if self.isEnabled() else t["disabled"])
        p.setFont(self.font());p.setPen(color)
        shown=g.QFontMetrics(self.font()).elidedText(self.currentText(),c.Qt.ElideRight,max(1,int(text_rect.width())))
        p.drawText(text_rect,c.Qt.AlignVCenter|c.Qt.AlignLeft,shown)
        x=r.right()-12;y=r.center().y()
        sign=1-2*self._popup_motion.value
        arrow=g.QPainterPath(c.QPointF(x-3.5,y-2*sign));arrow.lineTo(x,y+2*sign);arrow.lineTo(x+3.5,y-2*sign)
        p.setPen(g.QPen(color,1.2,c.Qt.SolidLine,c.Qt.RoundCap,c.Qt.RoundJoin));p.setBrush(c.Qt.NoBrush);p.drawPath(arrow)
        p.end()
