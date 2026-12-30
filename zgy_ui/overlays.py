# -*- coding: utf-8 -*-
"""Floating and modal overlay surfaces: GlassMenu, GlassDialog, Tooltip helpers.

All overlays stay strictly window-scoped (no QApplication global stylesheet),
inherit theme and motion-scale policy from their owning window, preserve native
Qt keyboard/focus semantics, and settle animations on hide/close.
"""
import html
from .qt import QtCore as c, QtGui as g, QtWidgets as w
from .theme import THEMES, THEME_IDS, apply_theme, normalize_theme, stylesheet
from .tokens import RADIUS, SPACING
from .motion import MotionValue, motion_scale, set_motion_scale
from .performance import quality_mode, set_quality_tier
from .widgets import MotionButton, label, role
from .controls import Divider


def _resolve_theme_id(widget=None, theme_id=None):
    if theme_id is not None:
        return normalize_theme(theme_id)
    node = widget
    while node is not None:
        try:
            identifier = node.property("dqTheme")
            if identifier in THEMES:
                return identifier
            node = node.parentWidget()
        except RuntimeError:
            break
    return THEME_IDS[0]


def attach_tooltip(widget, text, *, wrap=True):
    """Attach a readable tooltip to *widget* without touching global QSS.

    Long plain-text tips are wrapped in ``<qt>`` with HTML escaping so Qt's
    rich-text engine word-wraps them instead of stretching across the screen.
    """
    if not text:
        widget.setToolTip("")
        return widget
    text = str(text)
    if wrap and not text.lstrip().startswith("<"):
        escaped = html.escape(text).replace("\n", "<br/>")
        widget.setToolTip("<qt>{}</qt>".format(escaped))
    else:
        widget.setToolTip(text)
    return widget


class GlassMenu(w.QMenu):
    """Native QMenu with local theme inheritance and rounded native silhouette.

    Never writes to ``QApplication.styleSheet()``. Applying a rounded native
    window mask prevents square black corners on Windows/Maya while keeping
    every action hit target, submenu, check indicator, and keyboard shortcut
    100% native.
    """

    RADIUS = float(RADIUS["lg"])

    def __init__(self, title="", parent=None, *, theme_id=None):
        if isinstance(title, w.QWidget) and parent is None:
            parent = title
            title = ""
        super().__init__(title, parent)
        self._theme_override = normalize_theme(theme_id) if theme_id is not None else None
        self._mask_key = None
        self._mask_region = None
        self._applied_theme = None
        self._theme_source = None
        self._resync = c.QTimer(self)
        self._resync.setSingleShot(True)
        self._resync.timeout.connect(self._sync_mask)
        if not self.isVisible():
            self.setWindowFlag(c.Qt.NoDropShadowWindowHint, True)
        self.setAutoFillBackground(False)
        self.setAttribute(c.Qt.WA_TranslucentBackground, True)
        self.sync_theme(parent)

    def sync_theme(self, source=None):
        if source is not None:
            import weakref
            self._theme_source = weakref.ref(source)
        remembered = self._theme_source() if self._theme_source is not None else None
        if remembered is not None:
            try:
                remembered.property("dqTheme")
            except RuntimeError:
                remembered = None
                self._theme_source = None
        resolved = _resolve_theme_id(source or remembered or self.parentWidget(), self._theme_override)
        if resolved != self._applied_theme or not self.styleSheet():
            tokens = THEMES[resolved]
            self.setProperty("dqTheme", resolved)
            palette = self.palette()
            palette.setColor(g.QPalette.Window, g.QColor(tokens["surface"]))
            palette.setColor(g.QPalette.WindowText, g.QColor(tokens["text"]))
            palette.setColor(g.QPalette.Text, g.QColor(tokens["text"]))
            self.setPalette(palette)
            self.setStyleSheet(stylesheet(resolved))
            self._applied_theme = resolved
        return resolved

    def addGlassMenu(self, title):
        """Create and attach a themed submenu inheriting this menu's theme."""
        submenu = GlassMenu(title, self, theme_id=self._theme_override)
        self.addMenu(submenu)
        return submenu

    def _sync_mask(self):
        if self.width() < 4 or self.height() < 4:
            return
        rect = c.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if rect.width() < 2 or rect.height() < 2:
            return
        key = (round(rect.width(), 2), round(rect.height(), 2))
        if key != self._mask_key or self._mask_region is None:
            radius = min(self.RADIUS, rect.width() / 2.0, rect.height() / 2.0)
            path = g.QPainterPath()
            path.addRoundedRect(rect, radius, radius)
            self._mask_region = g.QRegion(path.toFillPolygon().toPolygon())
            self._mask_key = key
        if not self._mask_region.isEmpty() and self.mask() != self._mask_region:
            self.setMask(self._mask_region)

    def showEvent(self, event):
        self.sync_theme()
        super().showEvent(event)
        self._sync_mask()
        if not self._resync.isActive():
            self._resync.start(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_mask()

    def hideEvent(self, event):
        self._resync.stop()
        super().hideEvent(event)


class GlassDialog(w.QDialog):
    """Host-safe themed dialog with structured header, body and action bar.

    Inherits the owning window's theme and motion-scale policy without setting
    any global QSS. Preserves native Escape-to-reject, default-button Enter,
    focus traversal, and settles all local animations cleanly on hide/close.
    """

    def __init__(self, title="", subtitle="", parent=None, *, theme_id=None, modal=True):
        super().__init__(parent)
        self.setProperty("dqRole", "dialog")
        self.setModal(bool(modal))
        self.setWindowTitle(title)
        self._actions = []

        outer = w.QVBoxLayout(self)
        outer.setContentsMargins(SPACING["xxxl"], SPACING["xxl"], SPACING["xxxl"], SPACING["xxl"])
        outer.setSpacing(SPACING["lg"])

        header = w.QVBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(SPACING["xs"])
        self.title_label = label(title, "heading", True)
        self.title_label.setMinimumWidth(0)
        self.title_label.setVisible(bool(title))
        self.subtitle_label = label(subtitle, "muted", True)
        self.subtitle_label.setMinimumWidth(0)
        self.subtitle_label.setVisible(bool(subtitle))
        header.addWidget(self.title_label)
        header.addWidget(self.subtitle_label)
        outer.addLayout(header)

        self.body_widget = w.QWidget(self)
        self.body_widget.setProperty("dqRole", "block")
        self.body_widget.setMinimumWidth(0)
        self.body = w.QVBoxLayout(self.body_widget)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(SPACING["md"])
        outer.addWidget(self.body_widget, 1)

        self.footer_divider = Divider(c.Qt.Horizontal, self)
        self.footer_divider.setVisible(False)
        outer.addWidget(self.footer_divider)

        self.actions_layout = w.QHBoxLayout()
        self.actions_layout.setContentsMargins(0, 0, 0, 0)
        self.actions_layout.setSpacing(SPACING["md"])
        self.actions_layout.addStretch(1)
        outer.addLayout(self.actions_layout)

        self._sync_accessibility()
        resolved = _resolve_theme_id(parent, theme_id)
        apply_theme(self, resolved)
        if parent is not None:
            set_motion_scale(self, motion_scale(parent))
            set_quality_tier(self, quality_mode(parent))
        self.setMinimumWidth(280)
        self.resize(420, 210)

    def _sync_accessibility(self):
        self.setAccessibleName(self.title_label.text())
        self.setAccessibleDescription(self.subtitle_label.text())

    def setTitle(self, text):
        text = "" if text is None else str(text)
        self.setWindowTitle(text)
        self.title_label.setText(text)
        self.title_label.setVisible(bool(text))
        self._sync_accessibility()

    def setSubtitle(self, text):
        text = "" if text is None else str(text)
        self.subtitle_label.setText(text)
        self.subtitle_label.setVisible(bool(text))
        self._sync_accessibility()

    def add_action(self, text, callback=None, *, kind="accentOutline",
                   accept=False, reject=False, default=False):
        btn = MotionButton(text, self)
        btn.setCursor(c.Qt.PointingHandCursor)
        if kind:
            role(btn, kind)
        btn.setDefault(bool(default))
        btn.setAutoDefault(bool(default))

        def _handle(_checked=False):
            if callback is not None:
                callback()
            if accept:
                self.accept()
            elif reject:
                self.reject()

        btn.clicked.connect(_handle)
        self.footer_divider.setVisible(True)
        self.actions_layout.addWidget(btn)
        self._actions.append(btn)
        return btn

    def action_buttons(self):
        return list(self._actions)

    def _settle_motion(self):
        for motion in self.findChildren(MotionValue):
            motion.settle()

    def hideEvent(self, event):
        self._settle_motion()
        super().hideEvent(event)

    def closeEvent(self, event):
        self._settle_motion()
        super().closeEvent(event)


def confirm_dialog(parent=None, title="确认操作", message="", *,
                   confirm_text="确认", cancel_text="取消",
                   tone="primary", theme_id=None):
    """Build a themed confirmation dialog (caller invokes ``exec`` / ``show``)."""
    dialog = GlassDialog(title, "", parent, theme_id=theme_id, modal=True)
    if message:
        body_text = label(message, "preview", True)
        body_text.setMinimumWidth(0)
        dialog.body.addWidget(body_text)
    dialog.add_action(cancel_text, kind="ghost", reject=True)
    dialog.add_action(confirm_text, kind=tone, accept=True, default=True)
    return dialog


def message_dialog(parent=None, title="提示", message="", *,
                   ok_text="知道了", theme_id=None):
    """Build a themed informational dialog (caller invokes ``exec`` / ``show``)."""
    dialog = GlassDialog(title, "", parent, theme_id=theme_id, modal=True)
    if message:
        body_text = label(message, "preview", True)
        body_text.setMinimumWidth(0)
        dialog.body.addWidget(body_text)
    dialog.add_action(ok_text, kind="primary", accept=True, default=True)
    return dialog
