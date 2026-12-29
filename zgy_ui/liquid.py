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
    """Rounded-rect signed distance, normals and convex-squircle Snell lens displacement.

    Uses a physical convex squircle thickness profile ``h(u) = (1-(1-u)^4)^(1/4)``
    across the curved bevel band so the center stays distortion-free while the
    perimeter pulls and bends light like real refractive glass (IOR ~ 1.52).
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
    bevel=max(7.,min(24.,radius*.88))
    # Physical convex-lens bevel (high-index crystal n=1.68): rich magnification
    # across the curved perimeter while staying strictly 0.0 in the flat center.
    u=np.clip(distance/bevel,0.,1.)
    one_minus_u=1.-u
    base_h=np.maximum(1e-4,1.-np.power(one_minus_u,3.))
    slope=np.power(one_minus_u,2.)*np.power(base_h,-.67)
    sin_i=slope/np.sqrt(1.+slope*slope)
    sin_t=sin_i/np.float32(1.68)
    cos_i=np.sqrt(np.maximum(1e-4,1.-sin_i*sin_i))
    cos_t=np.sqrt(np.maximum(1e-4,1.-sin_t*sin_t))
    raw_bend=(sin_i*cos_t-cos_i*sin_t)/np.maximum(.18,cos_i*cos_t+sin_i*sin_t)
    bend=np.clip(np.tanh(raw_bend*np.float32(1.75))/np.float32(0.9413),0.,1.)
    weight=np.where(u<1.,bend,np.float32(0.))
    offset=weight*min(float(strength),bevel*1.38)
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
                saturation=1.18,aberration=1.0):
    """Render one cached crystal lens in app-root coordinates.

    Physical convex-squircle Snell refraction + Cauchy RGB chromatic dispersion
    + neutral achromatic crystal transmission + razor-sharp dual-diagonal
    Fresnel specular rim (inspired by rdev/liquid-glass-react and modern optical
    glass). Zero opaque blue fog or noisy wallpaper.
    """
    if np is None or quality=="minimal":return None
    backdrop.ensure()
    rgb,readable_source,clear_source=_source(backdrop)
    width=max(2.,float(rect.width()));height=max(2.,float(rect.height()))
    if quality=="reduced":
        ratio=min(.65,480./max(width,height),np.sqrt(70000./(width*height)))
    else:
        cap=1.5 if max(width,height)<=32. else 1.
        ratio=min(cap,720./max(width,height), np.sqrt(170000./(width*height)))
    ow=max(2,round(width*ratio));oh=max(2,round(height*ratio))
    x,y,sdf,nx,ny,edge,displacement=lens_map(width,height,radius,ow,oh,strength)
    sx=(rgb.shape[1]-1)/max(1,backdrop.root.width())
    sy=(rgb.shape[0]-1)/max(1,backdrop.root.height())
    # Physical Snell displacement along the curved squircle bevel.
    u=(rect.x()+x+nx*displacement)*sx
    v=(rect.y()+y+ny*displacement)*sy
    source_img=readable_source if readable else clear_source
    color=_sample(source_img,u,v)
    # True 3-channel Cauchy RGB dispersion along the refracted bevel.
    if strength>0 and quality=="full" and aberration>0:
        ab=float(aberration)*(.75 if readable else 1.35)
        red=_channel(rgb,0,u+nx*edge*1.8*ab*sx,v+ny*edge*1.8*ab*sy)
        blue=_channel(rgb,2,u-nx*edge*1.6*ab*sx,v-ny*edge*1.6*ab*sy)
        mix=edge*(.26 if readable else .45)
        color[...,0]=color[...,0]*(1.-mix)+red*mix
        color[...,2]=color[...,2]*(1.-mix)+blue*mix
    # Enrich refracted colors like real crystal glass (saturation ~150%).
    color=_saturate(color,float(saturation) if not readable else (1.0+(float(saturation)-1.0)*0.75))

    light=backdrop.identifier=="liquid-light"
    has_image=backdrop._content_image is not None
    # Contrast-preserving dark crystal transmission: instead of washing dark
    # backgrounds into milky grey with a flat white veil, lift midtone/highlight
    # energy multiplicatively so dark areas stay velvety deep while refracted
    # forms glow naturally like real polished glass.
    crystal=np.array((255,255,255),dtype=np.float32)
    if not light:
        if has_image:
            # Lift refracted light slightly on dark imagery (never murky/darker than bg)
            gain=np.float32(1.12 if readable else 1.18)
            color=np.clip(color*gain,0.,255.)
            veil=np.float32(.012 if readable else .008)
        else:
            veil=np.float32(.018 if readable else .014)
    else:
        veil=np.float32(.16 if readable else .08)
    color=color*(1.-veil)+crystal*veil

    distance=np.maximum(0.,-sdf)
    # Tucked internal total-internal-reflection (TIR) bevel shadow: subtle enough
    # not to form a muddy black moat on dark backgrounds.
    tir=np.exp(-np.square((distance-1.8)/.95))*(.10 if light else (.11 if has_image else .18))
    color=color*(1.-tir[...,None])

    # Anisotropic dual-diagonal Fresnel specular rim (135 deg top-left & 315 deg
    # bottom-right): bright light-catching corners tapering cleanly to a whisper
    # hairline along straight edges (never a uniform flat grey box).
    dot_tl=np.maximum(0.,-.62*nx-.78*ny)
    dot_br=np.maximum(0.,.62*nx+.78*ny)
    corner_focus=1.+.52*np.abs(nx*ny)
    outer_rim=np.exp(-distance/.54)
    inner_rim=np.exp(-np.square((distance-1.7)/.68))
    rim_luma=(outer_rim*(.025+.62*np.power(dot_tl,2.2)*corner_focus+.38*np.power(dot_br,2.6)*corner_focus)
              +inner_rim*(.11*np.power(dot_tl,2.0)+.07*np.power(dot_br,2.4)))
    # Ultra-clean whisper top specular catch (zero milky haze).
    v_norm=y/height
    sheen=np.exp(-np.square((v_norm-.015)/.085))*(.028 if readable else .042)*(1.-np.clip(distance/12.,0.,1.)*.55)
    shine=np.clip(rim_luma*(.88 if readable else 1.)+sheen,0.,.90)
    spec=np.array((255,255,255),dtype=np.float32)
    color=color*(1.-shine[...,None])+spec*shine[...,None]

    # Delicate micro-prism chromatic sparkle ONLY at the brightest curved arcs.
    if quality=="full" and strength>0 and aberration>0:
        ab_k=float(aberration)*(.14 if readable else .24)
        arc=(np.power(dot_tl,2.4)+.75*np.power(dot_br,2.6))*corner_focus
        r_ring=np.exp(-np.square((distance-.65)/.55))*arc
        b_ring=np.exp(-np.square((distance-1.85)/.75))*arc
        color[...,0]=np.clip(color[...,0]+r_ring*ab_k*95.,0,255)
        color[...,2]=np.clip(color[...,2]+b_ring*ab_k*115.,0,255)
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


def ambient_backdrop(width=960,height=720):
    """Synthesize a neutral graphite-grey defocused studio backdrop for Liquid Glass.

    Recognizable softly-defocused light-grey spheres and a sweeping satin ribbon
    sit over a neutral graphite gradient so thick refractive rims visibly bend
    background forms while keeping text clear and avoiding blue/purple glare.
    """
    w_px=max(64,int(width));h_px=max(64,int(height))
    img=g.QImage(w_px,h_px,g.QImage.Format_ARGB32_Premultiplied)
    img.fill(g.QColor("#2A2C30"))
    p=g.QPainter(img);p.setRenderHint(g.QPainter.Antialiasing,True)
    p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
    p.setPen(c.Qt.NoPen)

    # Neutral graphite base gradient (#3A3C41 top -> #232528 bottom)
    base=g.QLinearGradient(0,0,0,h_px)
    base.setColorAt(0.0,g.QColor("#3A3C41"))
    base.setColorAt(1.0,g.QColor("#232528"))
    p.fillRect(c.QRectF(0,0,w_px,h_px),base)

    # Two dark-grey depth pools (#1A1B1E ~60% alpha) for contrast separation
    for cx,cy,rx_f,ry_f,alpha in (
        (0.10, 0.88, 0.40, 0.34, 155),
        (0.92, 0.14, 0.36, 0.30, 148),
    ):
        center=c.QPointF(w_px*cx,h_px*cy)
        rad=max(w_px*rx_f,h_px*ry_f)
        pool=g.QRadialGradient(center,rad)
        pool.setColorAt(0.0,g.QColor(26,27,30,alpha))
        pool.setColorAt(0.60,g.QColor(26,27,30,int(alpha*0.55)))
        pool.setColorAt(1.0,g.QColor(26,27,30,0))
        p.setBrush(pool)
        p.drawEllipse(center,w_px*rx_f,h_px*ry_f)

    # Broad diagonal satin light-grey ribbon (lower-left -> upper-right)
    ribbon=g.QPainterPath()
    ribbon.moveTo(-w_px*0.08,h_px*0.86)
    ribbon.cubicTo(w_px*0.24,h_px*0.64,w_px*0.52,h_px*0.30,w_px*1.08,h_px*0.14)
    ribbon.lineTo(w_px*1.08,h_px*0.32)
    ribbon.cubicTo(w_px*0.58,h_px*0.46,w_px*0.32,h_px*0.80,w_px*0.04,h_px*1.02)
    ribbon.closeSubpath()
    rgrad=g.QLinearGradient(0,h_px*0.92,w_px,h_px*0.16)
    rgrad.setColorAt(0.0,g.QColor(122,126,132,38))
    rgrad.setColorAt(0.28,g.QColor(126,130,136,142))
    rgrad.setColorAt(0.68,g.QColor(118,122,128,128))
    rgrad.setColorAt(1.0,g.QColor(112,116,122,42))
    p.setBrush(rgrad)
    p.drawPath(ribbon)

    # Three recognizable softly-defocused light-grey spheres (#8C9096 -> #6A6E74)
    # holding tone out to ~0.78-0.88 radius so rims visibly refract their arcs.
    scale_dim=min(w_px,h_px)
    spheres=(
        (0.23, 0.27, 0.23, 198),  # behind card 1 buttons / search
        (0.79, 0.44, 0.26, 178),  # behind card 2 right & card 3 upper edge
        (0.62, 0.80, 0.22, 190),  # behind card 3 empty state
    )
    for cx,cy,rf,alpha in spheres:
        r=scale_dim*rf
        center=c.QPointF(w_px*cx,h_px*cy)
        focal=c.QPointF(center.x()-r*0.24,center.y()-r*0.26)
        grad=g.QRadialGradient(center,r,focal)
        grad.setColorAt(0.0,g.QColor(140,144,150,alpha))
        grad.setColorAt(0.72,g.QColor(116,120,126,int(alpha*0.88)))
        grad.setColorAt(0.86,g.QColor(106,110,116,int(alpha*0.58)))
        grad.setColorAt(1.0,g.QColor(106,110,116,0))
        p.setBrush(grad)
        p.drawEllipse(center,r,r)

    # Top header safety veil (top 12% darkened so luminance <= #34363A)
    header_veil=g.QLinearGradient(0,0,0,h_px*0.14)
    header_veil.setColorAt(0.0,g.QColor(22,23,26,118))
    header_veil.setColorAt(0.68,g.QColor(26,27,30,52))
    header_veil.setColorAt(1.0,g.QColor(26,27,30,0))
    p.fillRect(c.QRectF(0,0,w_px,h_px*0.14),header_veil)
    p.end()

    # Gentle 1/3 optical defocus keeps shapes recognisable yet soft.
    s1=img.scaled(max(24,w_px//3),max(24,h_px//3),c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation)
    s2=s1.scaled(w_px,h_px,c.Qt.IgnoreAspectRatio,c.Qt.SmoothTransformation)
    return s2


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
    """Machined crystal button with pointer rim specular and reversible micro-press."""
    def __init__(self,text,parent=None):
        super().__init__(parent);self.setText(text);self.setAccessibleName(text)
        self.setFocusPolicy(c.Qt.StrongFocus);self.setCursor(c.Qt.PointingHandCursor)
        self.setMouseTracking(True);self.setMinimumHeight(33)
        self.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Fixed)
        self._lens=LensCache(self)
        self._interaction=InteractionState(self)
        self._press=self._interaction.press
        self._hover=self._interaction.hover
        self._keyboard_focus=False

    def focusInEvent(self,event):
        self._keyboard_focus=event.reason()!=c.Qt.MouseFocusReason
        super().focusInEvent(event);self.update()

    def focusOutEvent(self,event):
        self._keyboard_focus=False;super().focusOutEvent(event);self.update()

    def mousePressEvent(self,event):
        self._keyboard_focus=False;super().mousePressEvent(event)

    def sizeHint(self):return c.QSize(max(96,g.QFontMetrics(self.font()).horizontalAdvance(self.text())+32),33)
    def hideEvent(self,event):
        self._lens.clear();self._interaction.reset()
        super().hideEvent(event)
    def paintEvent(self,event):
        t=theme_for(self)
        r=c.QRectF(self.rect()).adjusted(1.5,1.5,-1.5,-1.5)
        radius=min(8.0,r.height()/2)
        lens=self._lens.sample(r,radius,readable=True) if self.isEnabled() else None
        p=g.QPainter(self);p.setRenderHint(g.QPainter.Antialiasing,True)
        p.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
        surface=surface_rect(r,self._interaction)
        srad=min(8.0,surface.height()/2)
        p.setPen(c.Qt.NoPen)
        from .theme import is_liquid
        backdrop=backdrop_for(self)
        has_img=bool(backdrop and backdrop._content_image is not None)
        if is_liquid(self):
            p.setBrush(g.QColor(0,0,0,108 if self.isEnabled() else 24))
            p.drawRoundedRect(surface.translated(0,1.6),srad,srad)
        if lens is not None:
            p.drawPixmap(surface,lens,c.QRectF(lens.rect()))
            if self.isEnabled():
                if has_img:
                    # Crystal-clear liquid lens: subtle top specular + crisp bottom caustic bounce.
                    glaze=g.QLinearGradient(surface.topLeft(),surface.bottomLeft())
                    glaze.setColorAt(0,g.QColor(255,255,255,24));glaze.setColorAt(.48,g.QColor(255,255,255,3));glaze.setColorAt(.86,g.QColor(255,255,255,2));glaze.setColorAt(1,g.QColor(255,255,255,14))
                    p.setBrush(glaze);p.drawRoundedRect(surface,srad,srad)
                    rim=g.QLinearGradient(surface.topLeft(),surface.bottomRight())
                    rim.setColorAt(0,g.QColor(255,255,255,148));rim.setColorAt(.36,g.QColor(255,255,255,36));rim.setColorAt(.72,g.QColor(255,255,255,26));rim.setColorAt(1,g.QColor(255,255,255,96))
                    p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QBrush(rim),1.0))
                    p.drawRoundedRect(surface.adjusted(.5,.5,-.5,-.5),max(1.,srad-.5),max(1.,srad-.5))
                    p.setPen(c.Qt.NoPen)
                else:
                    # Machined dark obsidian crystal fill (tactile, deep, never grey haze)
                    body=g.QLinearGradient(surface.topLeft(),surface.bottomLeft())
                    body.setColorAt(0,g.QColor(38,46,64,210));body.setColorAt(.52,g.QColor(25,31,44,225));body.setColorAt(1,g.QColor(19,24,35,232))
                    p.setBrush(body);p.drawRoundedRect(surface,srad,srad)
                    rim=g.QLinearGradient(surface.topLeft(),surface.bottomLeft())
                    rim.setColorAt(0,g.QColor(255,255,255,78));rim.setColorAt(.35,g.QColor(255,255,255,26));rim.setColorAt(1,g.QColor(255,255,255,18))
                    p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QBrush(rim),1.0))
                    p.drawRoundedRect(surface.adjusted(.5,.5,-.5,-.5),max(1.,srad-.5),max(1.,srad-.5))
                    p.setPen(c.Qt.NoPen)
        else:
            if self.isEnabled():
                body=g.QLinearGradient(surface.topLeft(),surface.bottomLeft())
                body.setColorAt(0,g.QColor(t["btn_top"]));body.setColorAt(1,g.QColor(t["btn_bottom"]))
                p.setBrush(body)
            else:
                p.setBrush(g.QColor(t["surface"]))
            p.setPen(g.QPen(g.QColor(t["btn_border"] if self.isEnabled() else t["soft_border"]),1.0))
            p.drawRoundedRect(surface.adjusted(.5,.5,-.5,-.5),max(1.,srad-.5),max(1.,srad-.5))
            p.setPen(c.Qt.NoPen)
        paint_feedback(p,surface,srad,self._interaction)
        if self.hasFocus() and self._keyboard_focus:
            p.setPen(g.QPen(g.QColor(t["accent"]),1.2));p.setBrush(c.Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(.6,.6,-.6,-.6),radius,radius)
        font=g.QFont(self.font());font.setWeight(g.QFont.DemiBold if hasattr(g.QFont,"DemiBold") else g.QFont.Bold);p.setFont(font)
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
        # Compact 54x24 track keeps x=31 strictly inside the exposed channel between thumbs.
        track=c.QRectF(2,(self.height()-24)/2,54,24)
        pos=max(0.,min(1.,self._position.value));enabled=self.isEnabled()
        from .theme import is_liquid
        if not is_liquid(self):
            from .motion import blend
            if not enabled:
                track_fill=g.QColor(t["input"]);track_fill.setAlpha(185)
                track_edge=g.QColor(t["soft_border"]);track_edge.setAlpha(150)
                thumb_fill=g.QColor(t["disabled"])
            else:
                track_fill=blend(t["input"],t["accent"],pos)
                track_edge=blend(t["border"],t["accent"],pos)
                thumb_fill=blend("#B8C4D4","#FFFFFF",pos)
            p.setPen(g.QPen(track_edge,1.));p.setBrush(track_fill)
            p.drawRoundedRect(track.adjusted(.5,.5,-.5,-.5),11.5,11.5)
            thumb=c.QRectF(track.x()+3+30*pos,track.y()+3,18,18)
            p.setPen(c.Qt.NoPen)
            if enabled:
                p.setBrush(g.QColor(0,0,0,60));p.drawEllipse(thumb.translated(0,1.0))
            p.setBrush(thumb_fill);p.drawEllipse(thumb)
            paint_feedback(p,track,12,self._interaction,quiet=True)
            if self.hasFocus() and enabled:
                p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QColor(t["accent"]),1,c.Qt.DotLine))
                p.drawRoundedRect(track.adjusted(-1,-1,1,1),13,13)
            p.setPen(g.QColor(t["text"] if enabled else t["disabled"]));p.setFont(self.font())
            p.drawText(c.QRectF(66,0,max(1,self.width()-66),self.height()),c.Qt.AlignVCenter|c.Qt.AlignLeft,
                       g.QFontMetrics(self.font()).elidedText(self.text(),c.Qt.ElideRight,max(0,self.width()-66)))
            p.end();return
        # Liquid Glass switch: deep obsidian recessed track + vibrant sapphire active fill
        # + pure luminous pearl thumb (zero dark-grey marble look).
        lens=self._track.sample(track,12,readable=True) if enabled else None
        p.setPen(c.Qt.NoPen)
        if lens is not None:p.drawPixmap(track,lens,c.QRectF(lens.rect()))
        else:
            p.setBrush(g.QColor(t["input"]));p.drawRoundedRect(track,12,12)
        neutral=g.QColor(6,9,14,int(195*(1-pos)))
        accent=g.QColor(t["accent"]);accent.setAlpha(int(235*pos*(1 if enabled else .28)))
        p.setBrush(neutral);p.drawRoundedRect(track,12,12)
        p.setBrush(accent);p.drawRoundedRect(track,12,12)
        shade=g.QLinearGradient(track.topLeft(),track.bottomLeft())
        shade.setColorAt(0,g.QColor(0,0,0,75 if enabled else 30))
        shade.setColorAt(.42,g.QColor(0,0,0,0))
        shade.setColorAt(1,g.QColor(255,255,255,26 if enabled else 10))
        p.setBrush(shade);p.drawRoundedRect(track,12,12)
        track_rim=g.QColor(255,255,255,44 if enabled else 20)
        p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(track_rim,.9))
        p.drawRoundedRect(track.adjusted(.45,.45,-.45,-.45),11.5,11.5)
        p.setPen(c.Qt.NoPen)
        paint_feedback(p,track,12,self._interaction,quiet=True)
        left=c.QRectF(track.x()+3,track.y()+3,18,18)
        right=left.translated(30,0)
        self._left.sample(left,9,readable=False) if enabled else None
        self._right.sample(right,9,readable=False) if enabled else None
        thumb=left.translated(30*pos,0)
        press=max(0.,min(1.,self._interaction.press.value)) if enabled else 0.
        stretch=2.8*(4*pos*(1-pos))+1.0*press
        thumb.adjust(-stretch/2,.6*stretch/4.4,stretch/2,-.6*stretch/4.4)
        thumb.moveLeft(max(track.left()+2,min(track.right()-2-thumb.width(),thumb.left())))
        p.setBrush(g.QColor(0,0,0,96 if enabled else 24))
        p.drawRoundedRect(thumb.translated(0,1.2),9,9)
        if enabled:
            pearl=g.QLinearGradient(thumb.topLeft(),thumb.bottomLeft())
            pearl.setColorAt(0,g.QColor("#FFFFFF"))
            pearl.setColorAt(.65,g.QColor("#EEF3FA"))
            pearl.setColorAt(1,g.QColor("#D8E2F0"))
            p.setBrush(pearl);p.drawRoundedRect(thumb,9,9)
            p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QColor(255,255,255,220),.8))
            p.drawRoundedRect(thumb.adjusted(.4,.4,-.4,-.4),8.6,8.6)
        else:
            p.setBrush(g.QColor(t["disabled"]));p.drawRoundedRect(thumb,9,9)
        if self.hasFocus() and enabled:
            p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QColor(t["accent"]),1,c.Qt.DotLine))
            p.drawRoundedRect(track.adjusted(-1,-1,1,1),13,13)
        p.setPen(g.QColor(t["text"] if enabled else t["disabled"]))
        p.setFont(self.font());p.drawText(c.QRectF(66,0,max(1,self.width()-66),self.height()),
                           c.Qt.AlignVCenter|c.Qt.AlignLeft,
                           g.QFontMetrics(self.font()).elidedText(self.text(),c.Qt.ElideRight,max(0,self.width()-66)))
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
        self.setMinimumHeight(34)
        self.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Fixed)
        layout=w.QHBoxLayout(self);layout.setContentsMargins(3,3,3,3);layout.setSpacing(2)
        self.group=w.QButtonGroup(self);self.group.setExclusive(True)
        for i,text in enumerate(self._labels):
            b=w.QToolButton();b.setText(text);b.setAccessibleName(text);b.setCheckable(True)
            b.setSizePolicy(w.QSizePolicy.Expanding,w.QSizePolicy.Expanding)
            b.setCursor(c.Qt.PointingHandCursor)
            b.setStyleSheet("QToolButton{background:transparent;border:0;padding:2px 6px;min-height:0px;}"
                            "QToolButton:focus{border:1px dotted rgba(160,205,232,150);border-radius:6px;}")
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
        tray_rad=min(8.5,r.height()/2)
        seg_rad=min(6.5,max(2.,tray_rad-2.0))
        lens=self._track.sample(r,tray_rad,readable=True)
        p.setPen(c.Qt.NoPen)
        from .theme import is_liquid
        liq=is_liquid(self)
        backdrop=backdrop_for(self)
        has_img=bool(backdrop and backdrop._content_image is not None)
        if lens is not None:
            p.drawPixmap(r,lens,c.QRectF(lens.rect()))
            # Over imagery keep the trough genuinely translucent smoked glass;
            # on solid dark canvas keep deep crisp contrast.
            trough=g.QColor(10,11,13,92 if has_img else 215)
            p.setBrush(trough);p.drawRoundedRect(r,tray_rad,tray_rad)
            if not has_img:
                p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QColor(255,255,255,26),1.0))
                p.drawRoundedRect(r.adjusted(.5,.5,-.5,-.5),max(1.,tray_rad-.5),max(1.,tray_rad-.5))
                p.setPen(c.Qt.NoPen)
        else:
            p.setBrush(g.QColor(t["input"]))
            p.setPen(g.QPen(g.QColor(t["soft_border"]),1.0))
            p.drawRoundedRect(r.adjusted(.5,.5,-.5,-.5),max(1.,tray_rad-.5),max(1.,tray_rad-.5))
            p.setPen(c.Qt.NoPen)
        endpoints=[]
        for button,cache in zip(self._buttons,self._endpoint_caches):
            bounds=c.QRectF(button.geometry()).adjusted(1,1,-1,-1)
            endpoints.append(cache.sample(bounds,seg_rad,readable=False))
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
        stretch=6.*4.*transit*(1.-transit) if self._offset.running else 0.
        segment.adjust(-stretch/2,.2*stretch/8.,stretch/2,-.2*stretch/8.)
        if not self._offset.running:segment=surface_rect(segment,self._feedbacks[self._index])
        clip=g.QPainterPath();clip.addRoundedRect(r,tray_rad,tray_rad)
        p.setClipPath(clip)
        if selected is not None:
            p.setBrush(g.QColor(0,0,0,64 if has_img else 92));p.drawRoundedRect(segment.translated(0,1.2),seg_rad,seg_rad)
            p.drawPixmap(segment,selected,c.QRectF(selected.rect()))
            if has_img:
                glaze=g.QLinearGradient(segment.topLeft(),segment.bottomLeft())
                glaze.setColorAt(0,g.QColor(255,255,255,26));glaze.setColorAt(.6,g.QColor(255,255,255,4));glaze.setColorAt(1,g.QColor(255,255,255,10))
                p.setBrush(glaze);p.drawRoundedRect(segment,seg_rad,seg_rad)
            else:
                pill=g.QLinearGradient(segment.topLeft(),segment.bottomLeft())
                pill.setColorAt(0,g.QColor(42,50,68,235));pill.setColorAt(1,g.QColor(28,34,48,242))
                p.setBrush(pill);p.drawRoundedRect(segment,seg_rad,seg_rad)
                rim=g.QLinearGradient(segment.topLeft(),segment.bottomLeft())
                rim.setColorAt(0,g.QColor(255,255,255,74));rim.setColorAt(1,g.QColor(255,255,255,18))
                p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QBrush(rim),.95))
                p.drawRoundedRect(segment.adjusted(.45,.45,-.45,-.45),max(1.,seg_rad-.45),max(1.,seg_rad-.45))
                p.setPen(c.Qt.NoPen)
        else:
            pill=g.QLinearGradient(segment.topLeft(),segment.bottomLeft())
            pill.setColorAt(0,g.QColor(t["btn_top"]));pill.setColorAt(1,g.QColor(t["btn_bottom"]))
            p.setBrush(pill)
            p.setPen(g.QPen(g.QColor(t["btn_border"]),.95))
            p.drawRoundedRect(segment.adjusted(.45,.45,-.45,-.45),max(1.,seg_rad-.45),max(1.,seg_rad-.45))
            p.setPen(c.Qt.NoPen)
        for i,(button,feedback) in enumerate(zip(self._buttons,self._feedbacks)):
            if feedback.hover.value<=0 and feedback.press.value<=0:continue
            rect=segment if i==self._index else c.QRectF(button.geometry()).adjusted(1,1,-1,-1)
            point=feedback.point+c.QPointF(button.pos())
            paint_feedback(p,rect,seg_rad,feedback,quiet=i!=self._index,point=point)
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
        radius=min(7.0,r.height()/2)
        lens=self._lens.sample(r,radius,readable=True) if self.isEnabled() else None
        p.setPen(c.Qt.NoPen)
        visual=surface_rect(r,self._interaction)
        if lens is not None:
            p.drawPixmap(visual,lens,c.QRectF(lens.rect()))
            backdrop=backdrop_for(self)
            has_img=bool(backdrop and backdrop._content_image is not None)
            body=g.QLinearGradient(visual.topLeft(),visual.bottomLeft())
            if has_img:
                body.setColorAt(0,g.QColor(255,255,255,22))
                body.setColorAt(.55,g.QColor(12,13,15,62))
                body.setColorAt(1,g.QColor(12,13,15,88))
            else:
                body.setColorAt(0,g.QColor(18,24,36,195))
                body.setColorAt(1,g.QColor(10,14,22,215))
            p.setBrush(body);p.drawRoundedRect(visual,radius,radius)
        else:
            color=g.QColor(t["input"] if self.isEnabled() else t["surface"])
            if not self.isEnabled():color.setAlpha(155)
            p.setBrush(color);p.drawRoundedRect(visual,radius,radius)
        if self.isEnabled() and self._popup_motion.value>0.01:
            glow=g.QColor(t["accent"]);glow.setAlpha(int(18*self._popup_motion.value))
            p.setBrush(glow);p.drawRoundedRect(visual,radius,radius)
        backdrop=backdrop_for(self)
        has_img=bool(backdrop and backdrop._content_image is not None)
        if ((self.hasFocus() and self._keyboard_focus) or self._open) and self.isEnabled():
            edge=g.QColor(t["accent"]);edge.setAlpha(215)
            p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(edge,1.0))
        elif has_img and self.isEnabled():
            rim=g.QLinearGradient(visual.topLeft(),visual.bottomRight())
            rim.setColorAt(0,g.QColor(255,255,255,115));rim.setColorAt(.45,g.QColor(255,255,255,34));rim.setColorAt(1,g.QColor(255,255,255,72))
            p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(g.QBrush(rim),1.0))
        else:
            edge=g.QColor(t["btn_border"]);edge.setAlpha(190 if self.isEnabled() else 80)
            p.setBrush(c.Qt.NoBrush);p.setPen(g.QPen(edge,1.0))
        p.drawRoundedRect(visual.adjusted(.5,.5,-.5,-.5),max(1.,radius-.5),max(1.,radius-.5))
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
