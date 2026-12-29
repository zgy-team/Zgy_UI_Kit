# -*- coding: utf-8 -*-
"""Semantic colors and scope-local glass styles. No Maya dependency."""
from pathlib import Path
import json
import re
from .tokens import qss_values

_RGBA_RE = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*(\d+))?\s*\)\Z")


def parse_color(value):
    """Parse both ``#RRGGBB`` hex and CSS ``rgba(r,g,b,a)`` into a QColor."""
    from .qt import QtGui as g
    if isinstance(value, g.QColor):
        return g.QColor(value)
    if isinstance(value, str):
        match = _RGBA_RE.fullmatch(value.strip())
        if match:
            r, gr, b, a = match.groups()
            return g.QColor(int(r), int(gr), int(b), 255 if a is None else int(a))
    return g.QColor(value)

ROOT = Path(__file__).resolve().parent / "resources"
PALETTE = json.loads((ROOT / "daiqing_palette.json").read_text(encoding="utf-8"))["rgb"]
THEME_IDS = ("daiqing-dark", "heritage", "liquid-dark")
_LEGACY_IDS = ("daiqing-dark", "daiqing-light", "heritage", "liquid-dark", "liquid-light")
_RETIRED = {"daiqing-light":"daiqing-dark", "liquid-light":"liquid-dark"}
# Palette colors are imported verbatim; derived surfaces and semantic warning
# colors keep text legible against glass layers. Never use app-wide QSS.
THEMES = {
    "daiqing-dark": dict(label="黛青 · 扁平", canvas="#0F1720", base="#0A1017",
        glow="#2A4A5E", surface="#16222E", panel="#1D2C3B", input="#0D151E",
        border="#2B4054", highlight="#4F7896", text="#EAF2F7", muted="#96AEBF",
        subtle="#7897AD", accent="#59B8CE", accent_text="#071720", accent_hover="#71C8DC",
        selected="#243C4E", disabled="#5E7384", good="#7DD3B0", good_bg="#163833",
        warn="#E8C684", warn_bg="#3C3222", danger="#F29CA4", danger_bg="#3F222C",
        danger_border="#8E4453", glass="rgba(22,34,46,255)", glass_edge="rgba(43,64,84,255)",
        glass_top="#16222E", glass_bottom="#16222E",
        scroll_handle="#395368", scroll_hover="#4E6E88", scroll_pressed="#6488A6"),
    "heritage": dict(label="藏青 · 扁平", canvas="#121821", base="#0C1118",
        glow="#2C3A4C", surface="#1A2330", panel="#222D3D", input="#10161F",
        border="#334052", highlight="#8C7A5B", text="#F1ECE1", muted="#A5AAB4",
        subtle="#B8A37E", accent="#D9AC5B", accent_text="#141920", accent_hover="#E6BF76",
        selected="#303B4A", disabled="#66707E", good="#A9CFA0", good_bg="#243628",
        warn="#E6BC7E", warn_bg="#3D3122", danger="#ED9CA2", danger_bg="#3D232A",
        danger_border="#8F3D48", glass="rgba(26,35,48,255)", glass_edge="rgba(51,64,82,255)",
        glass_top="#1A2330", glass_bottom="#1A2330",
        scroll_handle="#3F4C5E", scroll_hover="#55657A", scroll_pressed="#6F8199")
}


# Optical theme: neutral obsidian-crystal ground with achromatic glass optics
# and crisp luminous azure accent (no murky blue-tinted panels).
THEMES["liquid-dark"] = dict(THEMES["daiqing-dark"], label="Liquid Glass",
    canvas="#090C11", base="#05070A", glow="#3A6B8C", surface="#141922", panel="#181E29",
    input="#0B0F16", border="#2D3646", highlight="#8ECAE6", text="#F5F8FC", muted="#B2BECE",
    subtle="#94A3B8", accent="#5BC8F5", accent_text="#06131C", accent_hover="#80D8FA",
    selected="#233244", disabled="#626D7E",
    scroll_handle="rgba(255,255,255,48)", scroll_hover="rgba(255,255,255,86)",
    scroll_pressed="rgba(255,255,255,126)")
# Derived UI material colors. Primary / status colors retain accessible contrast.
for _id, _tokens in THEMES.items():
    liquid = _id == "liquid-dark"
    _tokens.update(
        field_bg="rgba(4,7,12,135)" if liquid else _tokens["input"],
        control_bg="rgba(255,255,255,16)" if liquid else _tokens["panel"],
        control_hover="rgba(255,255,255,30)" if liquid else _tokens["selected"],
        soft_border="rgba(255,255,255,28)" if liquid else ("#223547" if _id == "daiqing-dark" else "#273242"),
        focus_halo=_tokens["accent"],
        primary_start="#7AD8FA" if liquid else _tokens["accent"],
        primary_end="#42B5E8" if liquid else _tokens["accent"],
        progress_start="#309FD9" if liquid else _tokens["accent"],
        progress_end="#74D6FA" if liquid else _tokens["accent"],
    )
    if not liquid:
        _tokens.update(glass=_tokens["surface"], glass_top=_tokens["surface"],
                       glass_bottom=_tokens["surface"], glass_edge=_tokens["soft_border"])

def normalize_theme(value):
    # Retired stored IDs and historical integer indexes resolve to one live theme.
    if isinstance(value,int) and not isinstance(value,bool):
        value=_LEGACY_IDS[value] if 0<=value<len(_LEGACY_IDS) else THEME_IDS[0]
    value=_RETIRED.get(value,value) if isinstance(value,str) else THEME_IDS[0]
    return value if value in THEMES else THEME_IDS[0]

def theme(value="daiqing-dark"):
    return THEMES[normalize_theme(value)]

def is_liquid(widget):
    return theme_for(widget) is THEMES["liquid-dark"]

def theme_for(widget):
    while widget is not None:
        identifier = widget.property("dqTheme")
        if identifier in THEMES:
            return THEMES[identifier]
        widget = widget.parentWidget()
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
    setup_material(root,value)
    root.update()
    return value
