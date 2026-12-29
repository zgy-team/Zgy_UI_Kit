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
# High-contrast, low-glare studio palettes. Themes change color/material only;
# layout metrics remain identical across all three themes. Never use app-wide QSS.
THEMES = {
    "daiqing-dark": dict(label="黛青 · 扁平", canvas="#0A0F14", base="#060A0E",
        glow="#1C485C", surface="#111821", panel="#1A2430", input="#090E14",
        border="#2B3D4F", highlight="#466985", text="#EFF5FA", muted="#8FA5B8",
        subtle="#6E879C", accent="#0F8FA6", accent_text="#FFFFFF", accent_hover="#16A6BF",
        selected="#163547", disabled="#55697A", good="#34D399", good_bg="#0E2924",
        good_border="#1B5648", warn="#F5B951", warn_bg="#2D220D", warn_border="#634818",
        danger="#F87171", danger_bg="#2C1419",
        danger_border="#7F2430", glass="rgba(17,24,33,255)", glass_edge="rgba(36,52,68,255)",
        glass_top="#111821", glass_bottom="#111821",
        scroll_handle="#2E4254", scroll_hover="#425E76", scroll_pressed="#5A7C99"),
    "heritage": dict(label="藏青 · 扁平", canvas="#0B0D12", base="#07080C",
        glow="#2A3548", surface="#131722", panel="#1D2231", input="#0B0E16",
        border="#323A4E", highlight="#786A50", text="#F3EFE6", muted="#9EA4B2",
        subtle="#8C8370", accent="#D49A35", accent_text="#111318", accent_hover="#E3AE4D",
        selected="#262F42", disabled="#5E6575", good="#6EE7B7", good_bg="#112A22",
        good_border="#215B48", warn="#F6BD60", warn_bg="#2E220E", warn_border="#664A1B",
        danger="#F87171", danger_bg="#2D1418",
        danger_border="#80242E", glass="rgba(19,23,34,255)", glass_edge="rgba(41,48,66,255)",
        glass_top="#131722", glass_bottom="#131722",
        scroll_handle="#343D52", scroll_hover="#495570", scroll_pressed="#637294")
}


# Optical theme: deep obsidian-crystal ground with razor-clean architectural
# glass edges and rich pro sapphire accent (zero washed-out grey haze).
THEMES["liquid-dark"] = dict(THEMES["daiqing-dark"], label="Liquid Glass",
    canvas="#090C12", base="#050609", glow="#1E4B8A", surface="#121620", panel="#1A202E",
    input="#0A0D14", border="#2E374B", highlight="#4E6385", text="#F3F6FB", muted="#96A2B8",
    subtle="#7B89A1", accent="#0A84FF", accent_text="#FFFFFF", accent_hover="#2D9BFF",
    selected="#1A3254", disabled="#596375",
    good="#34D399", good_bg="#0D2922", good_border="#195244",
    warn="#FBBF24", warn_bg="#2D210B", warn_border="#614515",
    danger="#FB7185", danger_bg="#2D1219", danger_border="#7F2233",
    scroll_handle="rgba(255,255,255,44)", scroll_hover="rgba(255,255,255,82)",
    scroll_pressed="rgba(255,255,255,120)")
# Derived UI material colors. Primary / status colors retain accessible contrast.
for _id, _tokens in THEMES.items():
    liquid = _id == "liquid-dark"
    _tokens.update(
        field_bg="rgba(5,8,14,126)" if liquid else _tokens["input"],
        control_bg="#1B2130" if liquid else _tokens["panel"],
        control_hover="#242C3F" if liquid else _tokens["selected"],
        soft_border="rgba(255,255,255,24)" if liquid else ("#1F2E3D" if _id == "daiqing-dark" else "#232A3B"),
        hairline="rgba(255,255,255,12)" if liquid else ("#1A2633" if _id == "daiqing-dark" else "#1E2434"),
        focus_halo=_tokens["accent"],
        btn_top="#252C3D" if liquid else ("#222E3D" if _id == "daiqing-dark" else "#262C3E"),
        btn_bottom="#1B202E" if liquid else ("#192330" if _id == "daiqing-dark" else "#1C2130"),
        btn_hover_top="#2D364B" if liquid else ("#29384A" if _id == "daiqing-dark" else "#2E364C"),
        btn_hover_bottom="#22293A" if liquid else ("#202D3D" if _id == "daiqing-dark" else "#23293C"),
        btn_border="#364057" if liquid else ("#304458" if _id == "daiqing-dark" else "#384158"),
        btn_hover_border="#4B5978" if liquid else ("#435E78" if _id == "daiqing-dark" else "#4E5A78"),
        primary_start="#2A8CFF" if liquid else ("#149EB8" if _id == "daiqing-dark" else "#DFA53E"),
        primary_end="#0969E3" if liquid else ("#0C7D93" if _id == "daiqing-dark" else "#BC8324"),
        primary_border="#4EA3FF" if liquid else ("#28B5CF" if _id == "daiqing-dark" else "#EDB855"),
        progress_start="#0A84FF" if liquid else _tokens["accent"],
        progress_end="#38BDF8" if liquid else _tokens["accent_hover"],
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
