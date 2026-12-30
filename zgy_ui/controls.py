# -*- coding: utf-8 -*-
"""High-frequency form and layout controls built on native Qt widgets.

SearchField, MotionSlider, EmptyState, Divider, GlassSplitter and ElidedLabel
keep Qt's keyboard, mouse, model and accessibility semantics while using kit
tokens for presentation.
"""
from .qt import QtCore as c, QtGui as g, QtWidgets as w
from .theme import theme_for, is_liquid, parse_color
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
        if event.key() == c.Qt.Key_Escape and self.text() and not self.isReadOnly():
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
        self._apply_orientation_policy()
        self.valueChanged.connect(self._on_value)
        self.rangeChanged.connect(self._on_range)
        self.sliderPressed.connect(self._snap_visual)
        self.sliderReleased.connect(self._snap_visual)

    def _apply_orientation_policy(self):
        self._horizontal = self.orientation() == c.Qt.Horizontal
        if self._horizontal:
            self.setMinimumWidth(0)
            self.setMinimumHeight(CONTROL["height"]["sm"])
            self.setSizePolicy(w.QSizePolicy.Expanding, w.QSizePolicy.Fixed)
        else:
            self.setMinimumHeight(0)
            self.setMinimumWidth(CONTROL["height"]["sm"])
            self.setSizePolicy(w.QSizePolicy.Fixed, w.QSizePolicy.Expanding)

    def setOrientation(self, orientation):
        super().setOrientation(orientation)
        self._apply_orientation_policy()
        self.updateGeometry()
        self.update()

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
        super().mouseReleaseEvent(event)

    def hideEvent(self, event):
        self._dragging = False
        super().hideEvent(event)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == c.QEvent.EnabledChange and not self.isEnabled():
            self._dragging = False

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
        horizontal = self.orientation() == c.Qt.Horizontal
        if horizontal:
            length = max(1.0, rect.width() - 2.0 * margin)
            start = c.QPointF(margin, rect.center().y())
            end = c.QPointF(rect.width() - margin, rect.center().y())
        else:
            length = max(1.0, rect.height() - 2.0 * margin)
            start = c.QPointF(rect.center().x(), rect.height() - margin)
            end = c.QPointF(rect.center().x(), margin)
        fraction = _clamp(self._visual.value)
        if self.invertedAppearance():
            fraction = 1.0 - fraction
        pos = c.QPointF(start.x() + (end.x() - start.x()) * fraction,
                        start.y() + (end.y() - start.y()) * fraction)
        if horizontal:
            groove = c.QRectF(start.x(), start.y() - thickness / 2.0, length, thickness)
            if self.invertedAppearance():
                filled = c.QRectF(pos.x(), start.y() - thickness / 2.0,
                                  max(0.0, end.x() - pos.x()), thickness)
            else:
                filled = c.QRectF(start.x(), start.y() - thickness / 2.0,
                                  max(0.0, pos.x() - start.x()), thickness)
        else:
            groove = c.QRectF(start.x() - thickness / 2.0, end.y(), thickness, length)
            if self.invertedAppearance():
                filled = c.QRectF(start.x() - thickness / 2.0, end.y(),
                                  thickness, max(0.0, pos.y() - end.y()))
            else:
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
        liquid = is_liquid(self)
        if enabled:
            if hover > 0.01 and self._keyboard_focus is False:
                halo = g.QColor(tokens["accent"])
                halo.setAlpha(int(34 * hover))
                painter.setPen(c.Qt.NoPen)
                painter.setBrush(halo)
                painter.drawEllipse(center, radius + 3.4, radius + 3.4)
            shadow = g.QColor(0, 0, 0, 52 if liquid else 28)
            painter.setPen(c.Qt.NoPen)
            painter.setBrush(shadow)
            painter.drawEllipse(c.QPointF(center.x(), center.y() + 1.2), radius + 0.5, radius + 0.5)
            if self._keyboard_focus:
                ring = g.QColor(tokens["accent"])
                ring.setAlpha(200)
                painter.setBrush(c.Qt.NoBrush)
                painter.setPen(g.QPen(ring, 1.6))
                painter.drawEllipse(center, radius + 3.0, radius + 3.0)
            if liquid:
                # Neutral crystal glass droplet knob
                knob_grad = g.QRadialGradient(
                    c.QPointF(center.x() - radius * 0.28, center.y() - radius * 0.30),
                    radius * 1.35,
                )
                knob_grad.setColorAt(0.0, g.QColor(255, 255, 255, 245))
                knob_grad.setColorAt(0.58, g.QColor(232, 238, 246, 224))
                knob_grad.setColorAt(1.0, g.QColor(186, 198, 214, 218))
                painter.setBrush(knob_grad)
                painter.setPen(g.QPen(g.QColor(255, 255, 255, 210), 0.9))
                painter.drawEllipse(center, radius, radius)
            else:
                painter.setPen(g.QPen(g.QColor(tokens["accent"]), 1.4))
                painter.setBrush(g.QColor("#F7FBFE"))
                painter.drawEllipse(center, radius, radius)
        else:
            painter.setPen(g.QPen(g.QColor(tokens["border"]), 1.0))
            painter.setBrush(g.QColor(tokens["disabled"]))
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
    """Native QSplitter with a token-styled grip handle and optional narrow stacking.

    Setting ``stack_below > 0`` (or calling ``setAutoStackWidth(px)``) switches
    a horizontal splitter to vertical automatically in narrow dock panels while
    preserving children and native handle dragging.
    """

    def __init__(self, orientation=c.Qt.Horizontal, parent=None, *, stack_below=0):
        super().__init__(orientation, parent)
        self._preferred_orientation = orientation
        self._stack_below = max(0, int(stack_below))
        self.setHandleWidth(CONTROL["splitter_handle"])

    def autoStackWidth(self):
        return self._stack_below

    def setAutoStackWidth(self, width):
        self._stack_below = max(0, int(width))
        self._sync_orientation(self.width())

    def _sync_orientation(self, width):
        if self._stack_below <= 0 or self._preferred_orientation != c.Qt.Horizontal or width <= 0:
            return
        target = c.Qt.Vertical if width < self._stack_below else c.Qt.Horizontal
        if self.orientation() != target:
            self.setOrientation(target)

    def resizeEvent(self, event):
        self._sync_orientation(event.size().width())
        super().resizeEvent(event)

    def createHandle(self):
        return _SplitterHandle(self.orientation(), self)


class FlowLayout(w.QLayout):
    """Responsive wrapping layout for button rows, badges and filter chips.

    Wraps children cleanly onto multiple rows in narrow dock panels so action
    bars never clip past the right viewport edge. Pure Qt layout, zero timers.
    """

    def __init__(self, parent=None, margin=0, h_spacing=None, v_spacing=None):
        super().__init__(parent)
        self._items = []
        self._h_space = SPACING["sm"] if h_spacing is None else int(h_spacing)
        self._v_space = SPACING["sm"] if v_spacing is None else int(v_spacing)
        self.setContentsMargins(margin, margin, margin, margin)

    def __del__(self):
        items = getattr(self, "_items", None)
        if not items:
            return
        while items:
            item = self.takeAt(0)
            if item is None:
                break

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):
        return c.Qt.Orientations(0) if hasattr(c.Qt, "Orientations") else c.Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(c.QRect(0, 0, max(1, width), 0), test_only=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = c.QSize()
        for item in self._items:
            widget = item.widget()
            if widget is not None and widget.isHidden():
                continue
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += c.QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect, test_only):
        margins = self.contentsMargins()
        effective = rect.adjusted(margins.left(), margins.top(), -margins.right(), -margins.bottom())
        x = effective.x()
        y = effective.y()
        line_height = 0
        for item in self._items:
            widget = item.widget()
            if widget is not None and widget.isHidden():
                continue
            hint = item.sizeHint()
            item_size = c.QSize(hint)
            if effective.width() > 0:
                min_w = item.minimumSize().width()
                item_size.setWidth(max(min_w, min(hint.width(), effective.width())))
            next_x = x + item_size.width() + self._h_space
            if next_x - self._h_space > effective.right() + 1 and line_height > 0:
                x = effective.x()
                y = y + line_height + self._v_space
                next_x = x + item_size.width() + self._h_space
                line_height = 0
            if not test_only:
                item.setGeometry(c.QRect(c.QPoint(x, y), item_size))
            x = next_x
            line_height = max(line_height, item_size.height())
        return y + line_height - rect.y() + margins.bottom()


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


class CompactItemDelegate(w.QStyledItemDelegate):
    """Lightweight token-painted delegate for high-density tables, trees & lists.

    Avoids per-cell QSS pseudo-state re-evaluation during fast scrolling while
    preserving native inline editing, selection/hover/disabled states, icons,
    custom foreground brushes, text alignment, and automatic tooltip display
    when cell text is elided.
    """

    def __init__(self, parent=None, *, row_height=26, elide_mode=c.Qt.ElideRight):
        super().__init__(parent)
        self._row_height = max(20, int(row_height))
        self._elide_mode = elide_mode
        self._cached_tokens = None
        self._colors = None

    def rowHeight(self):
        return self._row_height

    def _palette(self, widget):
        tokens = theme_for(widget)
        if tokens is not self._cached_tokens:
            self._cached_tokens = tokens
            self._colors = (
                parse_color(tokens["selected"]),
                parse_color(tokens["control_hover"]),
                parse_color(tokens["control_bg"]),
                parse_color(tokens["text"]),
                parse_color(tokens["disabled"]),
            )
        return self._colors

    def sizeHint(self, option, index):
        base = super().sizeHint(option, index)
        return c.QSize(max(40, base.width()), max(self._row_height, option.fontMetrics.height() + SPACING["md"]))

    def _text_rect(self, option, index):
        rect = c.QRect(option.rect).adjusted(SPACING["sm"], 0, -SPACING["sm"], 0)
        decoration = index.data(c.Qt.DecorationRole)
        if isinstance(decoration, g.QIcon) and not decoration.isNull():
            rect.setLeft(rect.left() + 20)
        elif isinstance(decoration, g.QPixmap) and not decoration.isNull():
            rect.setLeft(rect.left() + 20)
        return rect

    def paint(self, painter, option, index):
        parent = self.parent()
        widget = option.widget or (parent if isinstance(parent, w.QWidget) else None)
        selected_bg, inactive_bg, hover_bg, text_color, disabled_color = self._palette(widget)
        state = option.state
        enabled = bool(state & w.QStyle.State_Enabled)
        selected = bool(state & w.QStyle.State_Selected)
        hovered = bool(state & w.QStyle.State_MouseOver)

        painter.save()
        if selected:
            active = bool(state & w.QStyle.State_Active)
            painter.fillRect(option.rect, selected_bg if active else inactive_bg)
        elif hovered:
            painter.fillRect(option.rect, hover_bg)
        else:
            bg = index.data(c.Qt.BackgroundRole)
            if isinstance(bg, g.QBrush) and bg.style() != c.Qt.NoBrush:
                painter.fillRect(option.rect, bg)
            elif isinstance(bg, g.QColor) and bg.isValid():
                painter.fillRect(option.rect, bg)

        text_rect = c.QRect(option.rect).adjusted(SPACING["sm"], 0, -SPACING["sm"], 0)
        decoration = index.data(c.Qt.DecorationRole)
        icon = (
            decoration if isinstance(decoration, g.QIcon)
            else g.QIcon(decoration) if isinstance(decoration, g.QPixmap)
            else None
        )
        if icon is not None and not icon.isNull():
            icon_rect = c.QRect(text_rect.left(), option.rect.center().y() - 8, 16, 16)
            icon.paint(painter, icon_rect, mode=g.QIcon.Normal if enabled else g.QIcon.Disabled)
            text_rect.setLeft(text_rect.left() + 20)

        value = index.data(c.Qt.DisplayRole)
        if value is not None:
            font = index.data(c.Qt.FontRole)
            if isinstance(font, g.QFont):
                painter.setFont(font)
                fm = g.QFontMetrics(font)
            else:
                painter.setFont(option.font)
                fm = option.fontMetrics

            fg = index.data(c.Qt.ForegroundRole) if enabled else None
            if isinstance(fg, g.QBrush) and fg.style() != c.Qt.NoBrush:
                painter.setPen(fg.color())
            elif isinstance(fg, g.QColor) and fg.isValid():
                painter.setPen(fg)
            else:
                painter.setPen(text_color if enabled else disabled_color)

            align = index.data(c.Qt.TextAlignmentRole)
            if align is None:
                align = c.Qt.AlignVCenter | c.Qt.AlignLeft
            elided = fm.elidedText(str(value), self._elide_mode, max(1, text_rect.width()))
            painter.drawText(text_rect, align, elided)
        painter.restore()

    def helpEvent(self, event, view, option, index):
        if event is not None and event.type() == c.QEvent.ToolTip and index.isValid():
            explicit = index.data(c.Qt.ToolTipRole)
            if explicit:
                return super().helpEvent(event, view, option, index)
            value = index.data(c.Qt.DisplayRole)
            if value:
                text = str(value)
                rect = self._text_rect(option, index)
                font = index.data(c.Qt.FontRole)
                fm = g.QFontMetrics(font) if isinstance(font, g.QFont) else option.fontMetrics
                if fm.horizontalAdvance(text) > max(1, rect.width()):
                    w.QToolTip.showText(event.globalPos(), text, view)
                    return True
                w.QToolTip.hideText()
                return True
        return super().helpEvent(event, view, option, index)


class StatusBadge(w.QLabel):
    """Compact semantic status pill (neutral, info, success, warning, danger)."""

    TONES = ("neutral", "info", "success", "warning", "danger")

    def __init__(self, text="", tone="neutral", parent=None):
        super().__init__(str(text), parent)
        self.setProperty("dqRole", "badge")
        self.setAlignment(c.Qt.AlignCenter)
        self.setSizePolicy(w.QSizePolicy.Maximum, w.QSizePolicy.Fixed)
        self.setTone(tone)

    def tone(self):
        return self.property("dqTone") or "neutral"

    def setTone(self, tone):
        tone = tone if tone in self.TONES else "neutral"
        if self.property("dqTone") != tone:
            self.setProperty("dqTone", tone)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()
