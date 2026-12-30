# -*- coding: utf-8 -*-
"""Bounded, cancelable Qt micro-interactions; no animation worker or polling."""
import math
import time
from .qt import QtCore as c
from .tokens import MOTION
from .performance import quality_tier, record_frame_time, should_probe_recovery

DURATION = dict(MOTION["durations"])
POLICY_PROPERTY = "zgyMotionScale"
DEFAULT_BUDGET = MOTION["budget"]


def motion_scale(widget):
    while widget is not None:
        value = widget.property(POLICY_PROPERTY)
        if isinstance(value, (int,float)) and not isinstance(value,bool) and math.isfinite(value):
            return max(0., min(2.,float(value)))
        widget=widget.parentWidget()
    return 1.


def _scope(widget):
    node=widget
    while node is not None:
        if node.property("dqRoot") or node.property(POLICY_PROPERTY) is not None:
            return node
        node=node.parentWidget()
    return widget.window()


def active_motion_count(widget):
    root=_scope(widget)
    return sum(value.running for value in root.findChildren(MotionValue))


def _has_budget(widget, allow_minimal=False):
    # No timer or registry: scan only before scheduling a transition, and only
    # within the owning tool. Burst updates snap once the per-window budget
    # is exhausted rather than starting dozens of repainting animations.
    tier = quality_tier(widget)
    if tier == "minimal":
        return allow_minimal and active_motion_count(widget) < 1
    limit = max(1, DEFAULT_BUDGET // 2) if tier == "reduced" else DEFAULT_BUDGET
    return active_motion_count(widget) < limit


def set_motion_scale(root, scale):
    """Scope to a single window. 0 settles all active animations synchronously."""
    scale=float(scale)
    if not math.isfinite(scale) or not 0 <= scale <= 2:
        raise ValueError("motion scale must be between 0 and 2")
    root.setProperty(POLICY_PROPERTY,scale)
    # Existing transitions settle when the policy changes. No QApplication-wide changes.
    for value in root.findChildren(MotionValue):
        value.settle()
    return scale


class MotionValue(c.QObject):
    """One bounded scalar animation, retargeted from its current presentation.

    Parent ownership cancels it on deletion. Hidden or disabled widgets never
    keep animating. Logical widget state remains authoritative, not this value.
    """
    settled = c.Signal(float)

    def __init__(self, widget, value, changed):
        super().__init__(widget)
        self._widget=widget
        self.value=float(value)
        self.target=self.value
        self._changed=changed
        self._anim=c.QVariantAnimation(self)
        self._anim.setEasingCurve(c.QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._set)
        self._anim.finished.connect(self._finish)
        self._last_tick=None
        widget.installEventFilter(self)

    @property
    def running(self):
        return self._anim.state()==c.QAbstractAnimation.Running

    def _set(self,value):
        if self.running:
            now=time.perf_counter()
            if self._last_tick is not None:
                record_frame_time(self._widget,(now-self._last_tick)*1000.0)
                if not self.running:
                    return
            self._last_tick=now
        value=float(value)
        if value != self.value:
            self.value=value
            self._changed(value)

    def _finish(self):
        self._last_tick=None
        self._set(self.target)
        self.settled.emit(self.target)

    def settle(self):
        self._last_tick=None
        self._anim.stop()
        self._finish()

    def to(self, target, duration="selection", *, immediate=False):
        target=float(target)
        if not math.isfinite(target):
            raise ValueError("nonfinite motion target")
        if target == self.target and self.running and not immediate:
            return
        self._anim.stop()
        self._last_tick=None
        self.target=target
        scale=motion_scale(self._widget)
        tier=quality_tier(self._widget)
        duration_ms = DURATION.get(duration, 155) if isinstance(duration,str) else int(duration)
        duration_ms=max(1,round(min(500,max(0,duration_ms))*scale))
        allow_minimal = False
        if (immediate or scale==0 or self.value==target or
                not self._widget.isVisible() or not self._widget.isEnabled()):
            self._finish()
            return
        if tier == "minimal":
            if active_motion_count(self._widget) < 1 and should_probe_recovery(self._widget):
                allow_minimal = True
            else:
                self._finish()
                return
        if not _has_budget(self._widget, allow_minimal=allow_minimal):
            self._finish()
            return
        self._anim.setStartValue(self.value)
        self._anim.setEndValue(target)
        self._anim.setDuration(duration_ms)
        self._anim.start()

    def eventFilter(self, watched,event):
        if watched is self._widget:
            if event.type()==c.QEvent.Hide or (event.type()==c.QEvent.EnabledChange and not watched.isEnabled()):
                if self.running or self.value!=self.target:
                    self.settle()
        return False


def blend(a,b,t):
    from .qt import QtGui as g
    from .theme import parse_color
    a,b=parse_color(a),parse_color(b)
    t=max(0.,min(1.,float(t)))
    return g.QColor(round(a.red()+(b.red()-a.red())*t),
                    round(a.green()+(b.green()-a.green())*t),
                    round(a.blue()+(b.blue()-a.blue())*t),
                    round(a.alpha()+(b.alpha()-a.alpha())*t))
