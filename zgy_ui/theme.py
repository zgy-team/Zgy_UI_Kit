# -*- coding: utf-8 -*-
"""Semantic colors and scope-local glass styles. No Maya dependency.

Theme palettes are loaded from the bundled ``resources/design_tokens.json``
generated from ``design-tokens/tokens.json`` so Python/PySide and Web/Vue
stay visually aligned without adding any external runtime dependency.
"""
from pathlib import Path
import json
import re
from .tokens import qss_values

_RGBA_RE = re.compile(
    r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*(\d+(?:\.\d+)?))?\s*\)\Z"
)


def parse_color(value):
    """Parse both ``#RRGGBB`` hex and CSS/Qt ``rgba(r,g,b,a)`` into a QColor."""
    from .qt import QtGui as g
    if isinstance(value, g.QColor):
        return g.QColor(value)
    if isinstance(value, str):
        match = _RGBA_RE.fullmatch(value.strip())
        if match:
            r, gr, b, a = match.groups()
            if a is None:
                alpha = 255
            elif "." in a or a == "1":
                alpha = max(0, min(255, round(float(a) * 255)))
            else:
                alpha = max(0, min(255, int(a)))
            return g.QColor(int(r), int(gr), int(b), alpha)
    return g.QColor(value)


ROOT = Path(__file__).resolve().parent / "resources"
PALETTE = json.loads((ROOT / "daiqing_palette.json").read_text(encoding="utf-8"))["rgb"]
_TOKEN_BUNDLE = json.loads((ROOT / "design_tokens.json").read_text(encoding="utf-8"))

THEME_IDS = tuple(_TOKEN_BUNDLE["theme_ids"])
_LEGACY_IDS = tuple(_TOKEN_BUNDLE["legacy_theme_ids"])
_RETIRED = dict(_TOKEN_BUNDLE["theme_aliases"])

# High-contrast, low-glare studio palettes. Themes change color/material only;
# layout metrics remain identical across all three themes. Never use app-wide QSS.
THEMES = {tid: dict(_TOKEN_BUNDLE["themes"][tid]) for tid in THEME_IDS}


def normalize_theme(value):
    # Retired stored IDs and historical integer indexes resolve to one live theme.
    if isinstance(value, int) and not isinstance(value, bool):
        value = _LEGACY_IDS[value] if 0 <= value < len(_LEGACY_IDS) else THEME_IDS[0]
    value = _RETIRED.get(value, value) if isinstance(value, str) else THEME_IDS[0]
    return value if value in THEMES else THEME_IDS[0]


def theme(value="daiqing-dark"):
    return THEMES[normalize_theme(value)]


def is_liquid(widget):
    return theme_for(widget) is THEMES["liquid-dark"]


def theme_for(widget):
    while widget is not None:
        try:
            identifier = widget.property("dqTheme")
            if identifier in THEMES:
                return THEMES[identifier]
            parent_fn = getattr(widget, "parentWidget", None)
            widget = parent_fn() if callable(parent_fn) else None
        except RuntimeError:
            break
    return theme()


def status_colors(tokens, status):
    return {
        "等待": (tokens["panel"], tokens["text"]),
        "导出中": (tokens["accent"], tokens["accent_text"]),
        "完成": (tokens["good_bg"], tokens["good"]),
        "部分完成": (tokens["warn_bg"], tokens["warn"]),
        "中断": (tokens["warn_bg"], tokens["warn"]),
        "失败": (tokens["danger_bg"], tokens["danger"]),
    }.get(status, (tokens["panel"], tokens["text"]))


def stylesheet(value):
    t = theme(value)
    check = ROOT / "check-dark.svg"
    arrow = ROOT / "arrow-dark.svg"
    arrow_up = ROOT / "arrow-up.svg"
    arrow_right = ROOT / "arrow-right.svg"
    qss = (ROOT / "glass.qss").read_text(encoding="utf-8")
    replacements = dict(qss_values())
    replacements.update(t)
    replacements.update(
        check=check.as_posix().replace('"', '\\"'),
        arrow=arrow.as_posix().replace('"', '\\"'),
        arrow_up=arrow_up.as_posix().replace('"', '\\"'),
        arrow_right=arrow_right.as_posix().replace('"', '\\"'),
    )
    for key, val in replacements.items():
        qss = qss.replace("{{" + key + "}}", val)
    if "{{" in qss:
        raise RuntimeError("Missing design token")
    return qss


def apply_theme(root, value="daiqing-dark"):
    from .qt import QtCore, QtGui
    value = normalize_theme(value)
    t = THEMES[value]
    root.setProperty("dqRoot", True)
    root.setProperty("dqTheme", value)
    root.setAttribute(QtCore.Qt.WA_StyledBackground, True)
    palette = root.palette()
    palette.setColor(QtGui.QPalette.Window, QtGui.QColor(t["canvas"]))
    palette.setColor(QtGui.QPalette.WindowText, QtGui.QColor(t["text"]))
    palette.setColor(QtGui.QPalette.Base, QtGui.QColor(t["input"]))
    palette.setColor(QtGui.QPalette.Text, QtGui.QColor(t["text"]))
    root.setPalette(palette)
    root.setAutoFillBackground(True)
    root.setStyleSheet(stylesheet(value))
    from .material import setup_material
    setup_material(root, value)
    root.update()
    return value
