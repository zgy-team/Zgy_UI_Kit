# -*- coding: utf-8 -*-
"""Interactive Maya 2024-2027 GUI & standalone Qt verification harness.

Usage inside Maya Script Editor:
    import sys; sys.path.insert(0, r"<repo_root>")
    from tools import maya_gui_verify
    maya_gui_verify.run()

Usage standalone (offscreen CI / local Qt check):
    python tools/maya_gui_verify.py --standalone-check
"""
import argparse
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from zgy_ui.qt import QtCore as c, QtWidgets as w
from zgy_ui.theme import THEME_IDS, apply_theme
from zgy_ui.performance import QUALITY_TIERS, set_quality_tier
from zgy_ui.widgets import GlassCard, button
from zgy_ui import __version__


def _build_panel():
    root = w.QWidget()
    root.setObjectName("zgyUiVerifyRoot")
    layout = w.QVBoxLayout(root)
    card = GlassCard(f"Zgy UI Kit Verification v{__version__}")
    card.content.addWidget(button("Sample Action", lambda: None, "primary"))
    layout.addWidget(card)
    layout.addStretch(1)
    return root


def _collect_env(maya_version=None):
    app = w.QApplication.instance()
    screens = []
    if app is not None:
        for idx, scr in enumerate(app.screens()):
            screens.append({
                "index": idx,
                "name": scr.name(),
                "logical_dpi": round(float(scr.logicalDotsPerInch()), 1),
                "dpr": round(float(scr.devicePixelRatio()), 2),
                "size": f"{scr.size().width()}x{scr.size().height()}",
            })
    qt_name = w.__name__.split(".")[0]
    qt_ver = getattr(c, "qVersion", lambda: "unknown")()
    return {
        "os": platform.platform(),
        "python": platform.python_version(),
        "qt": f"{qt_name} {qt_ver}",
        "maya": maya_version or "none",
        "screens": screens,
    }


def _verify_matrix(root):
    app = w.QApplication.instance()
    global_qss_before = app.styleSheet() if app else ""
    checked = []
    for theme_id in THEME_IDS:
        apply_theme(root, theme_id)
        for tier in QUALITY_TIERS:
            set_quality_tier(root, tier)
            if app is not None:
                app.processEvents()
            checked.append(f"{theme_id}/{tier}")
    global_qss_after = app.styleSheet() if app else ""
    return checked, (global_qss_after == global_qss_before)


def _format_markdown(env, checked, zero_global_qss):
    lines = [
        f"### Zgy UI Kit v{__version__} Host Verification Report",
        f"- OS: `{env['os']}`",
        f"- Python: `{env['python']}`",
        f"- Qt: `{env['qt']}`",
        f"- Maya: `{env['maya']}`",
        f"- Matrix checked ({len(checked)} combos): `{', '.join(checked)}`",
        f"- Zero global QSS pollution: `{'PASS' if zero_global_qss else 'FAIL'}`",
    ]
    for scr in env["screens"]:
        lines.append(
            f"- Screen {scr['index']} (`{scr['name']}`): `{scr['size']}` @ `{scr['logical_dpi']} DPI` (`dpr={scr['dpr']}`)"
        )
    return "\n".join(lines)


def run(dock=True):
    maya_cmds = None
    maya_ver = None
    try:
        import maya.cmds as _cmds
        if hasattr(_cmds, "about"):
            maya_cmds = _cmds
            maya_ver = maya_cmds.about(version=True)
    except (ImportError, AttributeError):
        maya_cmds = None
        maya_ver = None

    app = w.QApplication.instance()
    if app is None:
        if maya_cmds is not None:
            raise RuntimeError("Maya QApplication not initialized")
        app = w.QApplication([])

    root = _build_panel()
    root.resize(420, 300)

    if dock and maya_cmds is not None:
        ctrl = "ZgyUiKitVerifyWorkspaceControl"
        if maya_cmds.workspaceControl(ctrl, exists=True):
            maya_cmds.deleteUI(ctrl, control=True)
        maya_cmds.workspaceControl(ctrl, label=f"Zgy UI Verify v{__version__}", retain=False)
        try:
            from maya import OpenMayaUI as omui
            shiboken = __import__("shiboken6" if w.__name__.startswith("PySide6") else "shiboken2")
            ptr = omui.MQtUtil.findControl(ctrl)
            if ptr is not None:
                parent_widget = shiboken.wrapInstance(int(ptr), w.QWidget)
                parent_layout = parent_widget.layout() or w.QVBoxLayout(parent_widget)
                parent_layout.addWidget(root)
            else:
                root.show()
        except Exception:
            root.show()
    else:
        root.show()

    checked, zero_global_qss = _verify_matrix(root)
    report = _format_markdown(_collect_env(maya_ver), checked, zero_global_qss)
    print(report)
    if not zero_global_qss:
        raise AssertionError("QApplication global styleSheet was mutated!")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standalone-check", action="store_true", help="Run offscreen Qt matrix check and exit.")
    args = parser.parse_args()
    if args.standalone_check:
        run(dock=False)
        print("MAYA_GUI_VERIFY_PASS")
    else:
        run(dock=True)


if __name__ == "__main__":
    main()
