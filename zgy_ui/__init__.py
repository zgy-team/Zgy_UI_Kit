"""Zgy UI Kit — standalone, host-agnostic PySide design system.

Importing ``zgy_ui`` does NOT import PySide2/PySide6 or start a QApplication.
Qt-dependent symbols are resolved lazily on attribute access so CLI updaters
and non-Qt hosts (such as Blender's stdlib bridge) can inspect version, tokens
and theme metadata safely.
"""
__version__ = "1.13.12"

from .theme import PALETTE, THEMES, THEME_IDS, theme, theme_for, apply_theme, normalize_theme
from .tokens import TOKENS, metrics_for
from .performance import (
    QUALITY_TIERS,
    QUALITY_MODES,
    quality_tier,
    quality_mode,
    set_quality_tier,
    record_frame_time,
    performance_snapshot,
    reset_performance,
)

_LAZY_EXPORTS = {
    # motion
    "MotionValue": ".motion",
    "motion_scale": ".motion",
    "set_motion_scale": ".motion",
    # materials
    "GlassSurface": ".material",
    "LiquidSurface": ".liquid",
    "LiquidButton": ".liquid",
    "LiquidSwitch": ".liquid",
    "LiquidSegments": ".liquid",
    "LiquidComboBox": ".liquid",
    "ambient_backdrop": ".liquid",
    "set_liquid_backdrop": ".liquid",
    # core widgets & animated components
    "GlassCard": ".widgets",
    "GlassCheckBox": ".widgets",
    "MotionButton": ".widgets",
    "SidebarPages": ".widgets",
    "scroll_page": ".widgets",
    "role": ".widgets",
    "label": ".widgets",
    "button": ".widgets",
    "row": ".widgets",
    "AnimatedSwitch": ".components",
    "AnimatedProgressBar": ".components",
    "CollapsiblePanel": ".components",
    "ToastBar": ".components",
    # form & layout controls
    "SearchField": ".controls",
    "MotionSlider": ".controls",
    "EmptyState": ".controls",
    "Divider": ".controls",
    "GlassSplitter": ".controls",
    "FlowLayout": ".controls",
    "ElidedLabel": ".controls",
    "CompactItemDelegate": ".controls",
    "StatusBadge": ".controls",
    # overlays
    "GlassMenu": ".overlays",
    "GlassDialog": ".overlays",
    "confirm_dialog": ".overlays",
    "message_dialog": ".overlays",
    "attach_tooltip": ".overlays",
}

__all__ = (
    "__version__",
    "PALETTE", "THEMES", "THEME_IDS", "theme", "theme_for", "apply_theme", "normalize_theme",
    "TOKENS", "metrics_for",
    "QUALITY_TIERS", "QUALITY_MODES",
    "quality_tier", "quality_mode", "set_quality_tier",
    "record_frame_time", "performance_snapshot", "reset_performance",
    *tuple(_LAZY_EXPORTS.keys()),
)


def __getattr__(name):
    module_name = _LAZY_EXPORTS.get(name)
    if module_name is not None:
        from importlib import import_module
        module = import_module(module_name, __name__)
        return getattr(module, name)
    raise AttributeError("module {!r} has no attribute {!r}".format(__name__, name))
