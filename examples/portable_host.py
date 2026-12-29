"""Standalone Qt companion with explicit, restart-safe UI Kit selection.

Run with python -B, not inside a DCC's existing GUI process. Use --probe
for a headless version/binding check; absence of PySide is a safe no-op.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--updater",required=True,type=Path,help="Trusted local standalone updater file")
    p.add_argument("--cache",required=True,type=Path)
    p.add_argument("--builtin",type=Path,help="Trusted bundled zgy_ui package directory")
    p.add_argument("--probe",action="store_true")
    a=p.parse_args()
    spec=importlib.util.spec_from_file_location("kit_startup_bootstrap",str(a.updater))
    updater=importlib.util.module_from_spec(spec);spec.loader.exec_module(updater)
    selected=updater.prepare_startup(a.cache,a.builtin)
    if selected["source"]=="none":
        print(json.dumps(selected));return 0
    sys.path.insert(0,str(Path(selected["package"]).parent))
    import zgy_ui
    from zgy_ui.qt import QtWidgets
    if a.probe:
        print(json.dumps(dict(selected,version=zgy_ui.__version__,qt=QtWidgets.__name__.split(".")[0])))
        return 0
    from zgy_ui.widgets import GlassCard
    app=QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    root=GlassCard("Portable UI Kit companion")
    root.content.addWidget(QtWidgets.QLabel("Version "+zgy_ui.__version__))
    zgy_ui.apply_theme(root,"liquid-dark")
    root.resize(420,200);root.show()
    return (getattr(app,"exec",None) or app.exec_)()


if __name__=="__main__":sys.exit(main())
