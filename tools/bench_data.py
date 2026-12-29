# -*- coding: utf-8 -*-
"""Long-list/table scroll, dialog teardown & RSS benchmark (offscreen Qt)."""
import ctypes
import os
import statistics
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from zgy_ui.qt import QtCore as c, QtWidgets as w
from zgy_ui.theme import apply_theme
from zgy_ui.motion import MotionValue
from zgy_ui.overlays import confirm_dialog


def rss_mb():
    """Return current process resident set size in MiB (Windows or Linux)."""
    if sys.platform == "win32":
        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        kernel32 = ctypes.windll.kernel32
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi = ctypes.windll.psapi
        psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        handle = kernel32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
            return counters.WorkingSetSize / (1024.0 * 1024.0)
        return 0.0
    try:
        with open("/proc/self/statm", encoding="utf-8") as fh:
            pages = int(fh.read().split()[1])
        return (pages * os.sysconf("SC_PAGE_SIZE")) / (1024.0 * 1024.0)
    except OSError:
        return 0.0


def p95(values):
    ordered = sorted(values)
    return ordered[int(0.95 * (len(ordered) - 1))]


def main():
    rows = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    app = w.QApplication.instance() or w.QApplication([])
    rss_start = rss_mb()

    root = w.QWidget()
    root.resize(860, 620)
    layout = w.QVBoxLayout(root)
    tabs = w.QTabWidget()
    layout.addWidget(tabs, 1)

    table = w.QTableWidget(rows, 3)
    table.setHorizontalHeaderLabels(["Asset", "Category", "State"])
    table.setAlternatingRowColors(True)
    table.setSelectionBehavior(w.QAbstractItemView.SelectRows)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setStretchLastSection(True)
    for i in range(rows):
        table.setItem(i, 0, w.QTableWidgetItem(f"shot_{i:05d}_hair_cache.abc"))
        table.setItem(i, 1, w.QTableWidgetItem("Alembic" if i % 2 == 0 else "Curve"))
        table.setItem(i, 2, w.QTableWidgetItem("Ready"))
    tabs.addTab(table, f"Table ({rows})")

    listing = w.QListWidget()
    listing.addItems([f"component_item_{i:05d}" for i in range(rows)])
    tabs.addTab(listing, f"List ({rows})")

    apply_theme(root, "liquid-dark")
    root.show()
    app.processEvents()
    root.grab()
    rss_loaded = rss_mb()

    # 60 scroll steps on the 5,000-row table
    bar = table.verticalScrollBar()
    step = max(1, bar.maximum() // 60)
    table_times = []
    for k in range(1, 61):
        t0 = time.perf_counter()
        bar.setValue(min(bar.maximum(), k * step))
        app.processEvents()
        table.viewport().grab()
        table_times.append((time.perf_counter() - t0) * 1000.0)

    # 60 scroll steps on the 5,000-row list
    tabs.setCurrentIndex(1)
    app.processEvents()
    lbar = listing.verticalScrollBar()
    lstep = max(1, lbar.maximum() // 60)
    list_times = []
    for k in range(1, 61):
        t0 = time.perf_counter()
        lbar.setValue(min(lbar.maximum(), k * lstep))
        app.processEvents()
        listing.viewport().grab()
        list_times.append((time.perf_counter() - t0) * 1000.0)

    rss_after_scroll = rss_mb()

    # Warm up one dialog so one-time optional imports (e.g. NumPy) are outside steady-state delta.
    warm = confirm_dialog(root, "Warmup", "One-time warmup.")
    warm.show(); app.processEvents(); warm.grab(); warm.reject(); warm.deleteLater()
    app.sendPostedEvents(None, c.QEvent.DeferredDelete); app.processEvents()
    rss_before_dialogs = rss_mb()

    # 20 dialog open/grab/close/destroy cycles
    dlg_times = []
    for k in range(20):
        t0 = time.perf_counter()
        dlg = confirm_dialog(root, f"Confirm #{k}", "Verify dialog creation, theme sync and teardown.")
        dlg.show()
        app.processEvents()
        dlg.grab()
        dlg.reject()
        dlg.deleteLater()
        app.sendPostedEvents(None, c.QEvent.DeferredDelete)
        app.processEvents()
        dlg_times.append((time.perf_counter() - t0) * 1000.0)

    rss_end = rss_mb()
    running = sum(v.running for v in root.findChildren(MotionValue))
    print(
        f"rows={rows} qt={w.__name__} dpr={root.devicePixelRatioF():.2f} "
        f"table_median_ms={statistics.median(table_times):.2f} table_p95_ms={p95(table_times):.2f} "
        f"list_median_ms={statistics.median(list_times):.2f} list_p95_ms={p95(list_times):.2f} "
        f"dialog_median_ms={statistics.median(dlg_times):.2f} dialog_p95_ms={p95(dlg_times):.2f} "
        f"rss_start_mb={rss_start:.1f} rss_scroll_mb={rss_after_scroll:.1f} "
        f"rss_dlg_before_mb={rss_before_dialogs:.1f} rss_dlg_after_mb={rss_end:.1f} "
        f"idle_running={running}"
    )
    assert running == 0
    assert not app.styleSheet()
    root.close()


if __name__ == "__main__":
    main()
