# -*- coding: utf-8 -*-
"""Design tokens shared by every theme.

Loaded strictly from the bundled ``resources/design_tokens.json`` generated
from ``design-tokens/tokens.json`` so Python/PySide and Web/Vue share one
canonical design vocabulary while remaining 100% standalone.

Colors live in :mod:`zgy_ui.theme`; this module owns the layout, typography,
interaction-state and motion vocabulary.  Themes may change color only: every
QSS placeholder generated here is identical for all theme IDs, so switching a
theme never shifts spacing, radii, control heights or type sizes.
"""
from __future__ import annotations

import json
from pathlib import Path

_TOKEN_PATH = Path(__file__).resolve().parent / "resources" / "design_tokens.json"
_RAW = json.loads(_TOKEN_PATH.read_text(encoding="utf-8"))

TOKENS_SCHEMA = int(_RAW["schema"])

# Preferred UI font families. The host keeps its chosen QFont; the kit sets
# sizes/weights through tokens and never forces an application-wide family.
FONT_FAMILIES = tuple(_RAW["font_families"])

# role -> pixel size / weight. Roles mirror the dqRole properties in the QSS.
TYPE = {
    role: {"size": int(spec["size"]), "weight": int(spec["weight"])}
    for role, spec in _RAW["type"].items()
}

# 4px-based spacing ramp plus the two half-step values still needed for
# compact controls (2px, 3px). Values are device-independent pixels.
SPACING = {name: int(value) for name, value in _RAW["spacing"].items()}

RADIUS = {name: int(value) for name, value in _RAW["radius"].items()}

# Outer control heights (border + padding + content).  The QSS template uses
# derived content min-heights so a 30px field stays exactly 30px tall.
CONTROL = {
    key: ({k: int(v) for k, v in value.items()} if isinstance(value, dict) else int(value))
    for key, value in _RAW["control"].items()
}

# Logical states every interactive component exposes.  Values map the state
# to the semantic color key in theme.THEMES.
STATES = tuple(_RAW["states"])
STATE_COLORS = dict(_RAW["state_colors"])

_MOTION_RAW = _RAW["motion"]
MOTION = {
    "durations": {k: int(v) for k, v in _MOTION_RAW["durations"].items()},
    "curves": dict(_MOTION_RAW["curves"]),
    "budget": int(_MOTION_RAW["budget"]),
    "design_fps": int(_MOTION_RAW["design_fps"]),
    "frame_interval_ms": int(_MOTION_RAW["frame_interval_ms"]),
    "max_scale": float(_MOTION_RAW["max_scale"]),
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
