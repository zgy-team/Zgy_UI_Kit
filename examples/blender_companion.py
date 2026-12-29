# -*- coding: utf-8 -*-
"""Out-of-process Blender companion adapter for Zgy UI Kit.

Blender's native UI (``bpy.types.Panel`` / ``bpy.types.Operator``) is NOT Qt
and cannot embed ``QWidget`` directly.  This example shows the recommended
architecture:

1. **Inside Blender (stdlib only, zero Qt imports)**: use ``CompanionClient``
   from a Blender operator/timer to spawn an external Python environment that
   has PySide2/PySide6 + ``zgy_ui``, exchange newline-delimited JSON messages
   over ``stdin``/``stdout`` (no open network port, no credentials), and close
   the companion cleanly when Blender exits.
2. **External Companion Process (Python + PySide + zgy_ui)**: runs a normal
   ``QApplication`` with Zgy UI Kit widgets, receives host commands on a
   blocking reader thread bridged via Qt signals (zero busy-wait timers), and
   emits user actions back to the host as JSON lines.

Usage:
    python examples/blender_companion.py --probe
    QT_QPA_PLATFORM=offscreen python examples/blender_companion.py --demo-pipe
    python examples/blender_companion.py --serve --theme liquid-dark
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

PROTOCOL_VERSION = 1


def encode_message(payload):
    if not isinstance(payload, dict):
        raise ValueError("companion message must be a JSON object")
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"


def decode_message(line):
    data = json.loads(line)
    if not isinstance(data, dict):
        raise ValueError("companion message must be a JSON object")
    return data


class CompanionClient:
    """Stdlib-only host client safe to import inside Blender (no Qt required)."""

    def __init__(self, python_exe, script_path=None, *, theme="liquid-dark", env=None):
        self.python_exe = str(python_exe)
        self.script_path = str(script_path or Path(__file__).resolve())
        self.theme = theme
        self.env = env
        self.proc = None

    def start(self):
        if self.proc is not None and self.proc.poll() is None:
            return self.proc
        child_env = dict(os.environ if self.env is None else self.env)
        repo_root = str(Path(self.script_path).resolve().parent.parent)
        existing = child_env.get("PYTHONPATH", "")
        child_env["PYTHONPATH"] = repo_root + (os.pathsep + existing if existing else "")
        self.proc = subprocess.Popen(
            [self.python_exe, "-u", self.script_path, "--serve", "--theme", self.theme],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
            env=child_env,
        )
        return self.proc

    def send(self, payload):
        if self.proc is None or self.proc.poll() is not None:
            raise RuntimeError("companion process is not running")
        self.proc.stdin.write(encode_message(payload))
        self.proc.stdin.flush()

    def recv(self):
        if self.proc is None or self.proc.stdout is None:
            return None
        line = self.proc.stdout.readline()
        if not line:
            return None
        return decode_message(line)

    def close(self, timeout=5.0):
        if self.proc is None:
            return 0
        try:
            if self.proc.poll() is None:
                try:
                    self.send({"cmd": "quit"})
                except OSError:
                    pass
                try:
                    self.proc.stdin.close()
                except OSError:
                    pass
                self.proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            self.proc.wait(timeout=2.0)
        finally:
            for stream in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except OSError:
                        pass
        return self.proc.returncode


def _run_companion_server(theme_id):
    """Run the external Qt companion window driven by stdin JSON commands."""
    import zgy_ui
    from zgy_ui.qt import QtCore as c, QtWidgets as w
    from zgy_ui.theme import THEME_IDS, apply_theme, normalize_theme
    from zgy_ui.widgets import GlassCard, button, label, row
    from zgy_ui.controls import SearchField, ElidedLabel, EmptyState
    from zgy_ui.components import ToastBar

    def emit(payload):
        sys.stdout.write(encode_message(payload))
        sys.stdout.flush()

    class PipeBridge(c.QObject):
        commandReceived = c.Signal(object)
        streamClosed = c.Signal()

    app = w.QApplication.instance() or w.QApplication([])
    root = w.QWidget()
    root.setWindowTitle("Zgy UI Kit · Blender Companion")
    root.resize(520, 440)
    layout = w.QVBoxLayout(root)
    layout.setContentsMargins(16, 14, 16, 14)
    layout.setSpacing(10)

    card = GlassCard("Blender Out-of-Process Companion")
    layout.addWidget(card, 1)
    status = ElidedLabel("Connected via stdio JSON-lines (no bpy/Qt cross-thread coupling)", c.Qt.ElideMiddle, "muted")
    card.content.addWidget(status)

    search = SearchField("筛选场景对象…")
    card.content.addWidget(search)
    listing = w.QListWidget()
    listing.setAccessibleName("Blender 场景列表")
    card.content.addWidget(listing, 1)
    empty = EmptyState("暂无同步对象", "等待 Blender 推送场景列表或清空筛选。", "清空筛选", search.clear_text)
    empty.setVisible(False)
    card.content.addWidget(empty)

    toast = ToastBar()
    layout.addWidget(toast)

    def apply_filter(text):
        needle = (text or "").strip().lower()
        visible = 0
        for i in range(listing.count()):
            item = listing.item(i)
            hidden = bool(needle) and needle not in item.text().lower()
            item.setHidden(hidden)
            visible += 0 if hidden else 1
        listing.setVisible(visible > 0)
        empty.setVisible(visible == 0)

    search.textChanged.connect(apply_filter)

    def send_selected():
        item = listing.currentItem()
        if item is not None:
            emit({"event": "select", "name": item.text()})
            toast.show_message("已发送选择：" + item.text(), tone="info")

    actions = row(
        card.content,
        button("同步选中到宿主", send_selected, "primary"),
        button("关闭", root.close, "ghost"),
    )
    actions.addStretch(1)

    active_theme = apply_theme(root, normalize_theme(theme_id))
    root.show()
    app.processEvents()

    bridge = PipeBridge(root)

    def on_command(msg):
        cmd = msg.get("cmd")
        if cmd == "ping":
            emit({"event": "pong", "version": zgy_ui.__version__, "theme": root.property("dqTheme")})
        elif cmd == "set_items":
            listing.clear()
            for name in msg.get("items", []):
                listing.addItem(str(name))
            if listing.count() > 0:
                listing.setCurrentRow(0)
            apply_filter(search.text())
            emit({"event": "items_updated", "count": listing.count()})
        elif cmd == "set_theme":
            chosen = apply_theme(root, normalize_theme(msg.get("theme", THEME_IDS[0])))
            emit({"event": "theme_changed", "theme": chosen})
        elif cmd == "select_current":
            send_selected()
        elif cmd == "quit":
            emit({"event": "closing"})
            root.close()
            app.quit()

    bridge.commandReceived.connect(on_command)
    bridge.streamClosed.connect(lambda: (root.close(), app.quit()))

    def reader():
        for raw in sys.stdin:
            raw = raw.strip()
            if not raw:
                continue
            try:
                bridge.commandReceived.emit(decode_message(raw))
            except Exception as exc:
                emit({"event": "error", "detail": str(exc)})
        bridge.streamClosed.emit()

    thread = threading.Thread(target=reader, name="zgy-companion-stdin", daemon=True)
    thread.start()

    emit({
        "event": "ready",
        "protocol": PROTOCOL_VERSION,
        "version": zgy_ui.__version__,
        "qt": w.__name__.split(".")[0],
        "theme": active_theme,
    })
    return (getattr(app, "exec", None) or app.exec_)()


def run_demo_pipe(python_exe=None):
    """Self-test the host <-> companion JSON-lines protocol without Blender."""
    env = dict(os.environ)
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    client = CompanionClient(python_exe or sys.executable, Path(__file__).resolve(), theme="liquid-dark", env=env)
    client.start()
    try:
        ready = client.recv()
        assert ready and ready.get("event") == "ready", ready
        client.send({"cmd": "ping"})
        pong = client.recv()
        assert pong and pong.get("event") == "pong", pong
        client.send({"cmd": "set_items", "items": ["Camera", "HeroMesh", "GroomCurves"]})
        updated = client.recv()
        assert updated == {"event": "items_updated", "count": 3}, updated
        client.send({"cmd": "set_theme", "theme": "heritage"})
        themed = client.recv()
        assert themed == {"event": "theme_changed", "theme": "heritage"}, themed
        client.send({"cmd": "select_current"})
        selected = client.recv()
        assert selected == {"event": "select", "name": "Camera"}, selected
        client.send({"cmd": "quit"})
        closing = client.recv()
        assert closing == {"event": "closing"}, closing
        code = client.close()
        assert code == 0, code
        return {"ready": ready, "pong": pong, "updated": updated, "themed": themed, "selected": selected}
    finally:
        client.close()


def _ensure_repo_on_path():
    repo_root = str(Path(__file__).resolve().parent.parent)
    if (Path(repo_root) / "zgy_ui" / "__init__.py").is_file() and repo_root not in sys.path:
        sys.path.insert(0, repo_root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true", help="Print host/Qt probe JSON without launching UI")
    parser.add_argument("--serve", action="store_true", help="Run the Qt companion window driven by stdin")
    parser.add_argument("--demo-pipe", action="store_true", help="Run an automated host<->companion round-trip check")
    parser.add_argument("--theme", default="liquid-dark")
    args = parser.parse_args()

    if args.probe:
        _ensure_repo_on_path()
        import zgy_ui
        from zgy_ui._qt_binding import detect_qt
        print(json.dumps({
            "protocol": PROTOCOL_VERSION,
            "version": zgy_ui.__version__,
            "qt": detect_qt(),
            "native_bpy_qt_supported": False,
            "mode": "out-of-process-companion",
        }))
        return 0
    if args.demo_pipe:
        result = run_demo_pipe()
        print(json.dumps(result, ensure_ascii=False))
        return 0
    if args.serve:
        _ensure_repo_on_path()
        return _run_companion_server(args.theme)
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
