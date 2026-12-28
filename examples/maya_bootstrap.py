# -*- coding: utf-8 -*-
"""Offline loader for a cache installed explicitly by tools/cache_install.py."""
from pathlib import Path
import sys
import importlib


def load_zgy_ui(cache_root, version="1.1.0"):
    target=Path(cache_root).expanduser().resolve()/("v"+version)
    package=target/"zgy_ui"/"__init__.py"
    if not package.is_file():
        raise RuntimeError("请先在 Maya 外运行 cache_install.py 安装该版本")
    loaded=sys.modules.get("zgy_ui")
    if loaded is not None:
        if getattr(loaded,"__version__",None)!=version or Path(loaded.__file__).resolve()!=package.resolve():
            raise RuntimeError("另一版本 Zgy UI 已加载；请重启 Maya 后切换版本")
        return loaded
    sys.path.insert(0,str(target))
    try:
        kit=importlib.import_module("zgy_ui")
        if kit.__version__!=version or Path(kit.__file__).resolve()!=package.resolve():
            raise RuntimeError("Zgy UI 缓存版本不匹配")
        return kit
    except Exception:
        # Only remove modules from our failed first import, never other live tools.
        for name in tuple(sys.modules):
            if name=="zgy_ui" or name.startswith("zgy_ui."):
                sys.modules.pop(name,None)
        raise
    finally:
        if str(target) in sys.path:sys.path.remove(str(target))
