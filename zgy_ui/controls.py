# -*- coding: utf-8 -*-
"""High-frequency form and layout controls built on native Qt widgets.

SearchField, MotionSlider, EmptyState, Divider, GlassSplitter and ElidedLabel
keep Qt's keyboard, mouse, model and accessibility semantics while using kit
tokens for presentation.
"""
from .qt import QtCore as c, QtGui as g, QtWidgets as w
from .theme import theme_for
from .tokens import CONTROL, RADIUS, SPACING
from .motion import MotionValue, blend
from .interaction import InteractionState
from .widgets import MotionButton, role


def _clamp(value):
    return max(0.0, min(1.0, float(value)))


class _ClearGlyph(w.QAbstractButton):
    """Small, quiet clear action; no layout impact and no hover animation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._hover = False
        self.setCursor(c.Qt.PointingHandCursor)
        self.setFocusPolicy(c.Qt.NoFocus)
        self.setFixedSize(20, 20)
        self.setAccessibleName("清除搜索")
        self.setToolTip("清除 (Esc)")

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def sizeHint(self):
        return c.QSize(20, 20)

    def paintEvent(self, event):
        painter = g.QPainter(self)
        painter.setRenderHint(g.QPainter.Antialiasing, True)
        tokens = theme_for(self)
        rect = c.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.isDown() or self._hover:
            fill = g.QColor(tokens["text"])
            fill.setAlpha(46 if self.isDown() else 24)
            painter.setPen(c.Qt.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(rect, RADIUS["sm"], RADIUS["sm"])
        color = g.QColor(tokens["text"] if self.isEnabled() else tokens["disabled"])
        color.setAlpha(220 if self._hover or self.isDown() else 175)
        pen = g.QPen(color, 1.4)
        pen.setCapStyle(c.Qt.RoundCap)
        painter.setPen(pen)
        center = rect.center()
        delta = 3.1
        painter.drawLine(center + c.QPointF(-delta, -delta), center + c.QPointF(delta, delta))
        painter.drawLine(center + c.QPointF(-delta, delta), center + c.QPointF(delta, -delta))


class SearchField(w.QLineEdit):
    """QLineEdit with a painted leading glyph and an accessible clear action.

    All QLineEdit signals and behaviour remain native. Escape clears non-empty
    text and emits ``textEdited``; when empty it falls through to the host.
    """

    def __init__(self, placeholder="搜索…", text="", parent=None):
        super().__init__(text, parent)
        self.setProperty("dqRole", "search")
        self.setPlaceholderText(placeholder)
        self.setClearButtonEnabled(False)
        self.setAccessibleName("搜索")
        self._clear = _ClearGlyph(self)
        self._clear.clicked.connect(self.clear_text)
        self.textChanged.connect(self._sync_clear)
        self._sync_clear()

    def clear_text(self):
        if self.text():
            self.setText("")
            self.textEdited.emit("")
        self.setFocus(c.Qt.OtherFocusReason)

    def setReadOnly(self, readonly):
        super().setReadOnly(readonly)
        if hasattr(self, "_clear"):
            self._sync_clear()

    def _sync_clear(self, *_args):
        show = bool(self.text()) and self.isEnabled() and not self.isReadOnly()
        self._clear.setVisible(show)
        self._clear.setEnabled(show)
        self._place_clear()

    def _place_clear(self):
        if self._clear is None:
            return
        size = self._clear.width()
        x = max(0, self.width() - size - 5)
        y = max(0, (self.height() - size) // 2)
        self._clear.move(x, y)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place_clear()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == c.QEvent.EnabledChange:
            self._sync_clear()

    def keyPressEvent(self, event):
        if event.key() == c.Qt.Key_Escape and self.text():
            self.clear_text()
            event.accept()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = g.QPainter(self)
        painter.setRenderHint(g.QPainter.Antialiasing, True)
        tokens = theme_for(self)
        if not self.isEnabled():
            color = g.QColor(tokens["disabled"])
        elif self.hasFocus():
            color = g.QColor(tokens["accent"])
        else:
            color = g.QColor(tokens["muted"])
        pen = g.QPen(color, 1.6)
        pen.setCapStyle(c.Qt.RoundCap)
        pen.setJoinStyle(c.Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(c.Qt.NoBrush)
        center = c.QPointF(13.3, self.height() / 2.0 - 0.7)
        radius = 4.1
        painter.drawEllipse(center, radius, radius)
        offset = radius * 0.707
        painter.drawLine(center + c.QPointF(offset, offset), center + c.QPointF(offset + 2.5, offset + 2.5))


class MotionSlider(w.QSlider):
    """Native QSlider with token-painted track and a short, cancelable fill glide.

    Drag, wheel, keyboard and programmatic values stay native. Only the visual
    position eases when the value changes programmatically; dragging is exact.
    The hit rectangle is the whole widget and never moves.
    """

    def __init__(self, orientation=c.Qt.Horizontal, parent=None):
        super().__init__(orientation, parent)
        self._feedback = InteractionState(self)
        self._visual = MotionValue(self, self._fraction(), lambda _value: self.update())
        self._keyboard_focus = False
        self._dragging = False
        self._horizontal = orientation == c.Qt.Horizontal
        if self._horizontal:
            self.setMinimumHeight(CONTROL["height"]["sm"])
            self.setSizePolicy(w.QSizePolicy.Expanding, w.QSizePolicy.Fixed)
        else:
            self.setMinimumWidth(CONTROL["height"]["sm"])
            self.setSizePolicy(w.QSizePolicy.Fixed, w.QSizePolicy.Expanding)
        self.valueChanged.connect(self._on_value)
        self.rangeChanged.connect(self._on_range)
        self.sliderPressed.connect(self._snap_visual)
        self.sliderReleased.connect(self._snap_visual)

    def sizeHint(self):
        return c.QSize(180, CONTROL["height"]["sm"]) if self._horizontal else c.QSize(CONTROL["height"]["sm"], 180)

    def minimumSizeHint(self):
        return self.sizeHint()

    def _fraction(self, value=None):
        span = float(self.maximum() - self.minimum())
        if span <= 0.0:
            return 0.0
        current = float(self.value() if value is None else value)
        return _clamp((current - self.minimum()) / span)

    def _on_value(self, value):
        self._visual.to(self._fraction(value), "selection", immediate=self.isSliderDown() or self._dragging)

    def _on_range(self, _minimum, _maximum):
        self._visual.to(self._fraction(), "selection", immediate=True)

    def _snap_visual(self):
        self._visual.to(self._fraction(), "selection", immediate=True)

    def focusInEvent(self, event):
        self._keyboard_focus = event.reason() != c.Qt.MouseFocusReason
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        self._keyboard_focus = False
        super().focusOutEvent(event)
        self.update()

    def mousePressEvent(self, event):
        self._keyboard_focus = False
        if event.button() == c.Qt.LeftButton:
            self._dragging = True
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == c.Qt.LeftButton and self._dragging:
            self._dragging = False
            self.sliderReleased.emit()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        painter = g.QPainter(self)
        painter.setRenderHint(g.QPainter.Antialiasing, True)
        tokens = theme_for(self)
        enabled = self.isEnabled()
        hover = _clamp(self._feedback.hover.value)
        press = _clamp(self._feedback.press.value)
        rect = c.QRectF(self.rect())
        margin = 10.0
        thickness = 4.0
        if self._horizontal:
            length = max(1.0, rect.width() - 2.0 * margin)
            start = c.QPointF(margin, rect.center().y())
            end = c.QPointF(rect.width() - margin, rect.center().y())
        else:
            length = max(1.0, rect.height() - 2.0 * margin)
            start = c.QPointF(rect.center().x(), rect.height() - margin)
            end = c.QPointF(rect.center().x(), margin)
        fraction = _clamp(self._visual.value)
        pos = c.QPointF(start.x() + (end.x() - start.x()) * fraction,
                        start.y() + (end.y() - start.y()) * fraction)
        if self._horizontal:
            groove = c.QRectF(start.x(), start.y() - thickness / 2.0, length, thickness)
            filled = c.QRectF(start.x(), start.y() - thickness / 2.0,
                              max(0.0, pos.x() - start.x()), thickness)
        else:
            groove = c.QRectF(start.x() - thickness / 2.0, end.y(), thickness, length)
            filled = c.QRectF(start.x() - thickness / 2.0, pos.y(),
                              thickness, max(0.0, start.y() - pos.y()))

        groove_color = g.QColor(tokens["input"] if enabled else tokens["surface"])
        edge = g.QColor(tokens["border"] if enabled else tokens["disabled"])
        edge.setAlpha(150 if enabled else 70)
        painter.setPen(g.QPen(edge, 1.0))
        painter.setBrush(groove_color)
        painter.drawRoundedRect(groove, thickness / 2.0, thickness / 2.0)

        if filled.width() > 0.01 and filled.height() > 0.01:
            fill = g.QColor(tokens["accent"] if enabled else tokens["disabled"])
            if not enabled:
                fill.setAlpha(130)
            painter.setPen(c.Qt.NoPen)
            painter.setBrush(fill)
            painter.drawRoundedRect(filled, thickness / 2.0, thickness / 2.0)

        radius = max(5.0, min(8.2, 7.0 + 0.9 * hover - 1.3 * press))
        center = c.QPointF(pos.x(), pos.y())
        if enabled:
            if hover > 0.01 and self._keyboard_focus is False:
                halo = g.QColor(tokens["accent"])
                halo.setAlpha(int(26 * hover))
                painter.setPen(c.Qt.NoPen)
                painter.setBrush(halo)
                painter.drawEllipse(center, radius + 3.2, radius + 3.2)
            shadow = g.QColor(0, 0, 0, 34)
            painter.setPen(c.Qt.NoPen)
            painter.setBrush(shadow)
            painter.drawEllipse(c.QPointF(center.x(), center.y() + 1.1), radius + 0.4, radius + 0.4)
            if self._keyboard_focus:
                ring = g.QColor(tokens["accent"])
                ring.setAlpha(190)
                painter.setBrush(c.Qt.NoBrush)
                painter.setPen(g.QPen(ring, 1.6))
                painter.drawEllipse(center, radius + 3.0, radius + 3.0)
            knob = g.QColor(tokens["text"])
            knob_edge = g.QColor(tokens["border"])
        else:
            knob = g.QColor(tokens["disabled"])
            knob_edge = g.QColor(tokens["border"])
        painter.setPen(g.QPen(knob_edge, 1.0))
        painter.setBrush(knob)
        painter.drawEllipse(center, radius, radius)


class _EmptyGlyph(w.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(48, 48)
        self.setAttribute(c.Qt.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        painter = g.QPainter(self)
        painter.setRenderHint(g.QPainter.Antialiasing, True)
        tokens = theme_for(self)
        enabled = self.isEnabled()
        disc = g.QColor(tokens["selected"])
        disc.setAlpha(150 if enabled else 70)
        painter.setPen(c.Qt.NoPen)
        painter.setBrush(disc)
        painter.drawEllipse(c.QRectF(2, 2, 44, 44))
        color = g.QColor(tokens["muted"] if enabled else tokens["disabled"])
        pen = g.QPen(color, 1.6)
        pen.setCapStyle(c.Qt.RoundCap)
        pen.setJoinStyle(c.Qt.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(c.Qt.NoBrush)
        painter.drawRoundedRect(c.QRectF(15.5, 20.5, 17.0, 11.0), 2.5, 2.5)
        path = g.QPainterPath()
        path.moveTo(15.5, 26.2)
        path.lineTo(20.3, 26.2)
        path.lineTo(21.8, 28.3)
        path.lineTo(26.2, 28.3)
        path.lineTo(27.7, 26.2)
        path.lineTo(32.5, 26.2)
        painter.drawPath(path)


class EmptyState(w.QWidget):
    """Centered empty-state block with optional primary action.

    Labels wrap within narrow layouts; the action keeps native button focus
    and keyboard activation. No timers or decorative background in use.
    """

    def __init__(self, title="暂无内容", description="", action_text=None, on_action=None, parent=None):
        super().__init__(parent)
        self.setProperty("dqRole", "emptyState")
        self.setSizePolicy(w.QSizePolicy.Expanding, w.QSizePolicy.Preferred)
        self.setMinimumWidth(0)
        self._callback = on_action
        self._glyph = _EmptyGlyph(self)
        self._title = role(w.QLabel(title), "heading")
        self._title.setWordWrap(True)
        self._title.setAlignment(c.Qt.AlignHCenter | c.Qt.AlignTop)
        self._title.setMinimumWidth(0)
        self._description = role(w.QLabel(description), "muted")
        self._description.setWordWrap(True)
        self._description.setAlignment(c.Qt.AlignHCenter | c.Qt.AlignTop)
        self._description.setMinimumWidth(0)
        self._description.setVisible(bool(description))
        self._action = MotionButton("")
        role(self._action, "primary")
        self._action.clicked.connect(self._emit_action)
        layout = w.QVBoxLayout(self)
        layout.setContentsMargins(SPACING["xxl"], SPACING["xxxl"], SPACING["xxl"], SPACING["xxxl"])
        layout.setSpacing(SPACING["sm"])
        layout.addWidget(self._glyph, 0, c.Qt.AlignHCenter)
        layout.addWidget(self._title)
        layout.addWidget(self._description)
        layout.addSpacing(SPACING["xs"])
        layout.addWidget(self._action, 0, c.Qt.AlignHCenter)
        self.setAction(action_text, on_action)
        self._sync_accessibility()

    def _emit_action(self):
        if self._callback is not None and self.isEnabled():
            self._callback()

    def _sync_accessibility(self):
        self.setAccessibleName(self._title.text())
        self.setAccessibleDescription(self._description.text())

    def setTitle(self, text):
        self._title.setText(text)
        self._sync_accessibility()

    def setDescription(self, text):
        self._description.setText(text)
        self._description.setVisible(bool(text))
        self._sync_accessibility()

    def setAction(self, text, callback=None):
        if callback is not None:
            self._callback = callback
        if text:
            self._action.setText(text)
            self._action.setVisible(True)
        else:
            self._action.setVisible(False)

    def titleLabel(self):
        return self._title

    def descriptionLabel(self):
        return self._description

    def actionButton(self):
        return self._action


class Divider(w.QFrame):
    """One-pixel token-colored separator for horizontal or vertical layouts."""

    def __init__(self, orientation=c.Qt.Horizontal, parent=None):
        super().__init__(parent)
        self.setProperty("dqRole", "divider")
        self.setFrameShape(w.QFrame.NoFrame)
        self.setAttribute(c.Qt.WA_TransparentForMouseEvents, True)
        self.setAccessibleName("")
        if orientation == c.Qt.Vertical:
            self.setFixedWidth(1)
            self.setSizePolicy(w.QSizePolicy.Fixed, w.QSizePolicy.Expanding)
        else:
            self.setFixedHeight(1)
            self.setSizePolicy(w.QSizePolicy.Expanding, w.QSizePolicy.Fixed)


class _SplitterHandle(w.QSplitterHandle):
    """Restrained grip indicator on a native splitter handle; no hit-box shift."""

    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)
        self._feedback = InteractionState(self)
        self.setCursor(c.Qt.SplitHCursor if orientation == c.Qt.Horizontal else c.Qt.SplitVCursor)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = g.QPainter(self)
        painter.setRenderHint(g.QPainter.Antialiasing, True)
        tokens = theme_for(self)
        enabled = self.isEnabled()
        hover = _clamp(self._feedback.hover.value) if enabled else 0.0
        press = _clamp(self._feedback.press.value) if enabled else 0.0
        rect = c.QRectF(self.rect())
        if not enabled:
            color = g.QColor(tokens["disabled"])
            color.setAlpha(85)
        else:
            base = blend(tokens["border"], tokens["highlight"], hover)
            color = blend(base, tokens["accent"], press)
            color.setAlpha(int(120 + 80 * hover + 55 * press))
        painter.setPen(c.Qt.NoPen)
        painter.setBrush(color)
        if self.orientation() == c.Qt.Horizontal:
            grip_w = min(3.0, max(2.0, rect.width() - 4.0))
            grip_h = min(28.0, max(8.0, rect.height() * 0.34))
        else:
            grip_w = min(28.0, max(8.0, rect.width() * 0.34))
            grip_h = min(3.0, max(2.0, rect.height() - 4.0))
        grip = c.QRectF(
            rect.center().x() - grip_w / 2.0,
            rect.center().y() - grip_h / 2.0,
            grip_w,
            grip_h,
        )
        painter.drawRoundedRect(grip, min(grip_w, grip_h) / 2.0, min(grip_w, grip_h) / 2.0)
        painter.end()


class GlassSplitter(w.QSplitter):
    """Native QSplitter with a token-styled grip handle and full Qt semantics."""

    def __init__(self, orientation=c.Qt.Horizontal, parent=None):
        super().__init__(orientation, parent)
        self.setHandleWidth(CONTROL["splitter_handle"])

    def createHandle(self):
        return _SplitterHandle(self.orientation(), self)


class ElidedLabel(w.QLabel):
    """Single-line label that elides cleanly in narrow layouts with auto-tooltip.

    Preserves native QLabel text/font styling while never forcing horizontal
    overflow on long unbroken paths or identifiers. Sets its tooltip to the
    untruncated text only while actually elided (unless an explicit tooltip was
    provided by the caller).
    """

    def __init__(self, text="", elide_mode=c.Qt.ElideRight, kind=None, parent=None):
        super().__init__("", parent)
        self._full_text = str(text)
        self._elide_mode = elide_mode
        self._explicit_tooltip = None
        self._auto_tooltip = False
        self.setWordWrap(False)
        self.setMinimumWidth(0)
        self.setSizePolicy(w.QSizePolicy.Preferred, w.QSizePolicy.Fixed)
        if kind:
            role(self, kind)
        self._update_elided()

    def fullText(self):
        return self._full_text

    def elideMode(self):
        return self._elide_mode

    def setElideMode(self, mode):
        if mode != self._elide_mode:
            self._elide_mode = mode
            self._update_elided()

    def setText(self, text):
        self._full_text = "" if text is None else str(text)
        self._update_elided()
        self.updateGeometry()

    def setToolTip(self, text):
        self._explicit_tooltip = text if text else None
        self._auto_tooltip = False
        super().setToolTip("" if text is None else str(text))

    def minimumSizeHint(self):
        fm = self.fontMetrics()
        margins = self.contentsMargins()
        return c.QSize(0, fm.height() + margins.top() + margins.bottom())

    def sizeHint(self):
        fm = self.fontMetrics()
        margins = self.contentsMargins()
        width = fm.horizontalAdvance(self._full_text) + margins.left() + margins.right() + 2
        height = fm.height() + margins.top() + margins.bottom()
        return c.QSize(max(0, width), max(1, height))

    def _update_elided(self):
        margins = self.contentsMargins()
        available = max(0, self.width() - margins.left() - margins.right())
        fm = self.fontMetrics()
        if available > 0 and self._full_text:
            shown = fm.elidedText(self._full_text, self._elide_mode, available)
        else:
            shown = self._full_text
        w.QLabel.setText(self, shown)
        self.setAccessibleName(self._full_text)
        if self._explicit_tooltip is None:
            truncated = bool(self._full_text) and available > 0 and shown != self._full_text
            if truncated:
                w.QLabel.setToolTip(self, self._full_text)
                self._auto_tooltip = True
            elif self._auto_tooltip:
                w.QLabel.setToolTip(self, "")
                self._auto_tooltip = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_elided()

    def showEvent(self, event):
        super().showEvent(event)
        self._update_elided()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (c.QEvent.FontChange, c.QEvent.StyleChange, c.QEvent.Polish):
            self._update_elided()
