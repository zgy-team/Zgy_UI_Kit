# -*- coding: utf-8 -*-
"""Window-scoped adaptive performance guard — zero background timers.

Targets 60fps interaction by monitoring actual observed frame/tick intervals
on each owning root window and degrading optical/motion detail smoothly when
sustained latency exceeds budget:

- ``full``: full optical refraction cache + standard motion budget (6).
- ``reduced``: lower optical cache resolution, no chromatic dispersion, half
  motion budget (3), no page-cue overlay.
- ``minimal``: skips NumPy optical lenses and settles custom transitions
  immediately; native Qt controls and logical state remain 100% responsive.

No QTimer, background thread, or QApplication-wide state is created. Callers
can pin a tier explicitly via ``set_quality_tier(root, tier)`` or leave the
default ``"auto"`` mode active.
"""
from collections import deque
import math
import time

QUALITY_TIERS = ("full", "reduced", "minimal")
QUALITY_MODES = ("auto",) + QUALITY_TIERS
POLICY_PROPERTY = "zgyQualityMode"
_GUARD_ATTR = "_zgy_performance_guard"

# Hysteresis thresholds (milliseconds). Set above Windows' 2x 15.6ms OS timer
# quantum (~31.25ms) so normal 60fps animation jitter never falsely degrades,
# while genuine sustained frame drops (<28fps / <20fps) degrade cleanly.
FULL_TO_REDUCED_P95_MS = 34.0
FULL_TO_REDUCED_STREAK_MS = 36.0
REDUCED_TO_MINIMAL_P95_MS = 50.0
REDUCED_TO_MINIMAL_STREAK_MS = 55.0
MINIMAL_TO_REDUCED_RECOVER_MS = 24.0
REDUCED_TO_FULL_RECOVER_MS = 18.0
DEGRADE_STREAK = 4
RECOVER_STREAK = 8
MIN_WINDOW_FOR_P95 = 8
MAX_SAMPLE_MS = 1000.0
MINIMAL_PROBE_COOLDOWN_S = 8.0


def _scope(widget):
    if widget is None:
        return None
    node = widget
    while node is not None:
        if node.property("dqRoot") or node.property(POLICY_PROPERTY) is not None:
            return node
        node = node.parentWidget()
    return widget.window()


def _p95(values):
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[int(0.95 * (len(ordered) - 1))]


class PerformanceGuard:
    """Per-window rolling latency observer with hysteresis and zero timers."""

    def __init__(self):
        self.mode = "auto"
        self.tier = "full"
        self.samples = deque(maxlen=16)
        self._slow_streak = 0
        self._fast_streak = 0
        self._minimal_since = None
        self.degrade_count = 0
        self.recover_count = 0

    def reset(self):
        self.samples.clear()
        self._slow_streak = 0
        self._fast_streak = 0
        self._minimal_since = None
        if self.mode == "auto":
            self.tier = "full"
        else:
            self.tier = self.mode

    def set_mode(self, mode):
        if mode not in QUALITY_MODES:
            raise ValueError("quality mode must be one of " + ", ".join(QUALITY_MODES))
        previous = self.tier
        self.mode = mode
        self._minimal_since = None
        if mode == "auto":
            self._slow_streak = 0
            self._fast_streak = 0
            self.tier = "full"
        else:
            self.tier = mode
        return self.tier != previous

    def record(self, duration_ms):
        try:
            ms = float(duration_ms)
        except (TypeError, ValueError):
            return self.tier, False
        if not math.isfinite(ms) or ms < 0.0 or ms > MAX_SAMPLE_MS:
            return self.tier, False
        self.samples.append(ms)
        if self.mode != "auto":
            return self.tier, False

        previous = self.tier
        window_ready = len(self.samples) >= MIN_WINDOW_FOR_P95
        window_p95 = _p95(self.samples) if window_ready else 0.0

        if self.tier == "full":
            if ms >= FULL_TO_REDUCED_STREAK_MS:
                self._slow_streak += 1
            else:
                self._slow_streak = 0
            if self._slow_streak >= DEGRADE_STREAK or (window_ready and window_p95 >= FULL_TO_REDUCED_P95_MS):
                self.tier = "reduced"
                self._slow_streak = 0
                self._fast_streak = 0
                self.samples.clear()
                self.degrade_count += 1
        elif self.tier == "reduced":
            if ms >= REDUCED_TO_MINIMAL_STREAK_MS:
                self._slow_streak += 1
                self._fast_streak = 0
            elif ms <= REDUCED_TO_FULL_RECOVER_MS:
                self._fast_streak += 1
                self._slow_streak = 0
            else:
                self._slow_streak = 0
                self._fast_streak = 0
            if self._slow_streak >= DEGRADE_STREAK or (window_ready and window_p95 >= REDUCED_TO_MINIMAL_P95_MS):
                self.tier = "minimal"
                self._minimal_since = time.monotonic()
                self._slow_streak = 0
                self._fast_streak = 0
                self.samples.clear()
                self.degrade_count += 1
            elif self._fast_streak >= RECOVER_STREAK:
                self.tier = "full"
                self._fast_streak = 0
                self.samples.clear()
                self.recover_count += 1
        else:  # minimal
            if ms <= MINIMAL_TO_REDUCED_RECOVER_MS:
                self._fast_streak += 1
            else:
                self._fast_streak = 0
            if self._fast_streak >= RECOVER_STREAK:
                self.tier = "reduced"
                self._minimal_since = None
                self._fast_streak = 0
                self.samples.clear()
                self.recover_count += 1

        return self.tier, self.tier != previous

    def snapshot(self):
        return {
            "mode": self.mode,
            "tier": self.tier,
            "samples": len(self.samples),
            "p95_ms": round(_p95(self.samples), 2),
            "degrade_count": self.degrade_count,
            "recover_count": self.recover_count,
        }


def _guard_for(widget, create=True):
    root = _scope(widget)
    if root is None:
        return None, None
    guard = getattr(root, _GUARD_ATTR, None)
    if guard is None and create:
        guard = PerformanceGuard()
        setattr(root, _GUARD_ATTR, guard)
    return root, guard


def _on_tier_changed(root, tier):
    if root is None:
        return
    if tier == "minimal":
        from .motion import MotionValue
        for motion in root.findChildren(MotionValue):
            motion.settle()
    from .qt import QtWidgets as w
    w.QWidget.update(root)
    for child in root.findChildren(w.QWidget):
        if child.isVisible():
            w.QWidget.update(child)


def quality_tier(widget):
    """Return active quality tier (``full``, ``reduced`` or ``minimal``)."""
    _, guard = _guard_for(widget, create=False)
    return guard.tier if guard is not None else "full"


def quality_mode(widget):
    """Return configured quality mode (``auto`` or a pinned tier)."""
    _, guard = _guard_for(widget, create=False)
    return guard.mode if guard is not None else "auto"


def set_quality_tier(root, mode="auto"):
    """Pin a quality tier or restore ``"auto"`` adaptive management on *root*."""
    if mode not in QUALITY_MODES:
        raise ValueError("quality mode must be one of " + ", ".join(QUALITY_MODES))
    root.setProperty(POLICY_PROPERTY, mode)
    guard = getattr(root, _GUARD_ATTR, None)
    if guard is None:
        guard = PerformanceGuard()
        setattr(root, _GUARD_ATTR, guard)
    changed = guard.set_mode(mode)
    if changed or guard.tier == "minimal":
        _on_tier_changed(root, guard.tier)
    return guard.tier


def record_frame_time(widget, duration_ms):
    """Feed an observed frame duration (ms) into the window's guard."""
    root, guard = _guard_for(widget, create=True)
    if guard is None:
        return "full"
    tier, changed = guard.record(duration_ms)
    if changed:
        _on_tier_changed(root, tier)
    return tier


def performance_snapshot(widget):
    """Return a read-only diagnostic snapshot for the owning window."""
    _, guard = _guard_for(widget, create=False)
    if guard is None:
        return {
            "mode": "auto", "tier": "full", "samples": 0,
            "p95_ms": 0.0, "degrade_count": 0, "recover_count": 0,
        }
    return guard.snapshot()


def should_probe_recovery(widget):
    """Allow one motion tick to probe recovery after sitting in auto minimal past cooldown."""
    _, guard = _guard_for(widget, create=False)
    if guard is None or guard.mode != "auto" or guard.tier != "minimal" or guard._minimal_since is None:
        return False
    now = time.monotonic()
    if now - guard._minimal_since >= MINIMAL_PROBE_COOLDOWN_S:
        guard._minimal_since = now
        return True
    return False


def reset_performance(root):
    """Clear latency history and restore initial tier for *root*."""
    guard = getattr(root, _GUARD_ATTR, None)
    if guard is not None:
        previous = guard.tier
        guard.reset()
        if guard.tier != previous:
            _on_tier_changed(root, guard.tier)
    return quality_tier(root)
