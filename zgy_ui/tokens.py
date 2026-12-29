# -*- coding: utf-8 -*-
"""Design tokens shared by every theme.

Colors live in :mod:`zgy_ui.theme`; this module owns the layout, typography,
interaction-state and motion vocabulary.  Themes may change color only: every
QSS placeholder generated here is identical for all theme IDs, so switching a
theme never shifts spacing, radii, control heights or type sizes.
"""
from __future__ import annotations

TOKENS_SCHEMA = 1

# Preferred UI font families. The host keeps its chosen QFont; the kit sets
# sizes/weights through tokens and never forces an application-wide family.
FONT_FAMILIES = (
    "Microsoft YaHei UI", "PingFang SC", "Noto Sans CJK SC",
    "Segoe UI", "Helvetica Neue", "sans-serif",
)

# role -> pixel size / weight. Roles mirror the dqRole properties in the QSS.
TYPE = {
    "body":       {"size": 13, "weight": 400},
    "small":      {"size": 12, "weight": 400},
    "caption":    {"size": 11, "weight": 400},
    "kicker":     {"size": 11, "weight": 600},
    "section":    {"size": 14, "weight": 600},
    "heading":    {"size": 15, "weight": 600},
    "stat":       {"size": 20, "weight": 700},
    "title":      {"size": 23, "weight": 700},
    "metric":     {"size": 24, "weight": 600},
}

# 4px-based spacing ramp plus the two half-step values still needed for
# compact controls (2px, 3px). Values are device-independent pixels.
SPACING = {
    "xxs": 2, "xs": 4, "sm": 6, "md": 8, "lg": 10,
    "xl": 12, "xxl": 16, "xxxl": 20, "xxxxl": 24,
    "tiny": 3, "roomy": 7,
}

RADIUS = {
    "hair": 3,      # scrollbar handle
    "xs": 4,        # checkbox indicators
    "bar": 4,       # progress bars
    "sm": 5,        # small controls, menu items
    "md": 6,        # inline warnings
    "lg": 8,        # toasts, tooltips, menus
    "control": 7,   # buttons, inputs, comboboxes
    "tile": 9,      # task rows
    "panel": 10,    # stat panels, empty states
    "surface": 14,  # cards, sidebars, dialogs
    "pill": 999,
}

# Outer control heights (border + padding + content).  The QSS template uses
# derived content min-heights so a 30px field stays exactly 30px tall.
CONTROL = {
    "height": {"sm": 30, "md": 33, "lg": 38},
    "field_pad_y": 2, "field_pad_x": 9,
    "button_pad_y": 3, "button_pad_x": 14,
    "border": 1,
    "hit_target": 24,
    "search_inset_left": 28,
    "search_inset_right": 26,
    "tab_pad_y": 6,
    "tab_pad_x": 13,
    "splitter_handle": 8,
}

# Logical states every interactive component exposes.  Values map the state
# to the semantic color key in theme.THEMES.
STATES = ("normal", "hover", "pressed", "focus", "selected", "disabled")
STATE_COLORS = {
    "normal": "text", "hover": "control_hover", "pressed": "input",
    "focus": "accent", "selected": "selected", "disabled": "disabled",
}

MOTION = {
    "durations": {
        "press": 85, "hover": 125, "selection": 155, "progress": 165,
        "panel": 190, "toast": 150, "page": 170,
    },
    "curves": {"standard": "OutCubic", "emphasized": "OutBack"},
    "budget": 6,               # simultaneous custom animations per window
    "design_fps": 60,
    "frame_interval_ms": 16,
    "max_scale": 2.0,
}

TOKENS = {
    "schema": TOKENS_SCHEMA,
    "font_families": FONT_FAMILIES,
    "type": TYPE,
    "spacing": SPACING,
    "radius": RADIUS,
    "control": CONTROL,
    "states": STATES,
    "state_colors": STATE_COLORS,
    "motion": MOTION,
}


def _content_height(total, pad_y, border=CONTROL["border"]):
    return max(0, int(total) - 2 * (int(pad_y) + int(border)))


def qss_values():
    """Metric placeholder values consumed by ``theme.stylesheet``."""
    values = {}
    for role, spec in TYPE.items():
        values["fs_" + role] = "{}px".format(spec["size"])
        values["fw_" + role] = str(spec["weight"])
    for name, value in SPACING.items():
        values["sp_" + name] = "{}px".format(value)
    for name, value in RADIUS.items():
        values["r_" + name] = "{}px".format(value)
    heights = CONTROL["height"]
    values.update(
        h_field=_content_height(heights["sm"], CONTROL["field_pad_y"]),
        h_button=_content_height(heights["md"], CONTROL["button_pad_y"]),
        h_button_primary=_content_height(heights["lg"], CONTROL["button_pad_y"]),
        pad_button_y="{}px".format(CONTROL["button_pad_y"]),
        pad_button_x="{}px".format(CONTROL["button_pad_x"]),
        pad_field_y="{}px".format(CONTROL["field_pad_y"]),
        pad_field_x="{}px".format(CONTROL["field_pad_x"]),
        search_left="{}px".format(CONTROL["search_inset_left"]),
        search_right="{}px".format(CONTROL["search_inset_right"]),
        tab_pad_y="{}px".format(CONTROL["tab_pad_y"]),
        tab_pad_x="{}px".format(CONTROL["tab_pad_x"]),
        splitter_handle="{}px".format(CONTROL["splitter_handle"]),
        hit_target="{}px".format(CONTROL["hit_target"]),
    )
    values.update({k: "{}px".format(v) for k, v in values.items() if isinstance(v, int)})
    return values


def metrics_for(value=None):
    """Public snapshot of the metric tokens (theme-independent)."""
    return {
        "type": {k: dict(v) for k, v in TYPE.items()},
        "spacing": dict(SPACING),
        "radius": dict(RADIUS),
        "control": {k: (dict(v) if isinstance(v, dict) else v) for k, v in CONTROL.items()},
        "states": STATES,
    }
